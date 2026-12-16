#!/usr/bin/env python3
import hashlib
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile

TARGET = sys.argv[1]
OUT = pathlib.Path(sys.argv[2]).resolve()
BIN = OUT / ('ffmpeg.exe' if TARGET.startswith('win32-') else 'ffmpeg')
REPORTS = OUT / 'reports'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(*args):
    result = subprocess.run([str(BIN), *map(str, args)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90)
    require(result.returncode == 0, f'FFmpeg falhou: {args}\n{result.stderr[-4000:]}')
    return result.stdout + '\n' + result.stderr


def architecture():
    with BIN.open('rb') as stream:
        header = stream.read(64)
        if TARGET.startswith('win32-'):
            require(header[:2] == b'MZ', 'Formato PE ausente')
            stream.seek(struct.unpack_from('<I', header, 60)[0])
            pe = stream.read(6)
            require(pe[:4] == b'PE\0\0', 'Assinatura PE inválida')
            machine = struct.unpack_from('<H', pe, 4)[0]
            require(machine == (0x8664 if TARGET.endswith('x64') else 0x14c), 'Arquitetura PE incorreta')
        elif TARGET.startswith('darwin-'):
            require(header[:4] == b'\xcf\xfa\xed\xfe', 'Mach-O 64 bits esperado')
            cpu = struct.unpack_from('<I', header, 4)[0]
            require(cpu == (0x0100000c if TARGET.endswith('arm64') else 0x01000007), 'Arquitetura Mach-O incorreta')
        elif TARGET == 'linux-x64':
            require(header[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', header, 18)[0] == 62, 'ELF x64 esperado')
        else:
            raise RuntimeError('Alvo desconhecido')


def dependencies():
    text = (REPORTS / 'linked-libraries.txt').read_text(encoding='utf-8', errors='replace')
    if TARGET.startswith('darwin-'):
        for line in text.splitlines()[1:]:
            lib = line.strip().split(' (', 1)[0]
            if lib:
                require(lib.startswith(('/usr/lib/', '/System/Library/')), f'Biblioteca macOS externa: {lib}')
    elif TARGET.startswith('win32-'):
        dlls = re.findall(r'DLL Name:\s*(\S+)', text, re.I)
        require(dlls, 'Nenhuma DLL registrada')
        allowed = set('advapi32 avicap32 bcrypt crypt32 gdi32 iphlpapi kernel32 msvcrt ntdll ole32 oleaut32 psapi secur32 shell32 shlwapi user32 userenv version winmm ws2_32 wldap32 normaliz setupapi ucrtbase'.split())
        dlls = sorted(set(dll.lower() for dll in dlls))
        names = {dll: dll.removesuffix('.dll') for dll in dlls}
        unapproved = [dll for dll, name in names.items() if name not in allowed and not name.startswith('api-ms-win-crt-')]
        (REPORTS / 'windows-dlls.txt').write_text('\n'.join(dlls) + '\n', encoding='utf-8')
        require(not unapproved, 'DLLs não aprovadas: ' + ', '.join(unapproved))
    else:
        require('not found' not in text, 'Biblioteca Linux ausente')
        allowed = re.compile(r'^(?:linux-vdso\.so\.1|ld-linux-x86-64\.so\.2|lib(?:c|m|dl|pthread|rt|gcc_s|atomic|resolv)\.so(?:\.\d+)*)$')
        for line in text.splitlines():
            lib = line.strip().split()[0] if line.strip() else ''
            if lib:
                require(allowed.fullmatch(pathlib.PurePosixPath(lib).name), f'Biblioteca Linux externa: {lib}')


def inventory(option, required, mode):
    result = run(option)
    (REPORTS / (option[1:] + '.txt')).write_text(result, encoding='utf-8')
    names = set()
    for line in result.splitlines():
        fields = line.split()
        if mode == 'protocol' and len(fields) == 1:
            names.add(fields[0])
        elif mode != 'protocol' and len(fields) >= 2:
            names.update(fields[1].split(','))
    require(set(required) <= names, f'{option}: faltam {set(required) - names}')


def smoke():
    with tempfile.TemporaryDirectory(prefix='SpotDeck áudio ') as directory:
        p = pathlib.Path(directory)
        quiet = ['-nostdin', '-hide_banner', '-loglevel', 'error', '-y']
        wave = p / 'amostra mono.wav'
        run(*quiet, '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=44100:duration=3', '-c:a', 'pcm_s16le', wave)
        webm = p / 'entrada.webm'
        run(*quiet, '-i', wave, '-c:a', 'libopus', '-ar', '48000', webm)
        for name, codec, fmt, sample in [('mp3','libmp3lame','mp3','44100'), ('aac','aac','adts','44100'), ('opus','libopus','ogg','48000'), ('vorbis','libvorbis','ogg','44100'), ('wav','pcm_s16le','wav','44100')]:
            dest = p / f'{name}.audio'
            run(*quiet, '-i', webm, '-vn', '-c:a', codec, '-ar', sample, '-ac', '2', '-f', fmt, dest)
            require(dest.stat().st_size > 0, f'Saída vazia: {name}')
            run(*quiet, '-i', dest, '-f', 'null', '-')
        run(*quiet, '-i', webm, '-c:a', 'copy', p / 'copia.webm')
        for codec, suffix in [('flac','flac'), ('alac','m4a')]:
            dest = p / f'entrada.{suffix}'
            run(*quiet, '-i', wave, '-c:a', codec, dest)
            run(*quiet, '-i', dest, '-f', 'null', '-')
        raw = p / 'mix.f32le'
        run(*quiet, '-i', wave, '-af', 'pan=stereo|c0=c0|c1=c0', '-ar', '44100', '-ac', '2', '-c:a', 'pcm_f32le', '-f', 'f32le', raw)
        require(raw.stat().st_size == 3 * 44100 * 2 * 4, 'PCM do Studio incorreto')
        common = ['-nostdin','-hide_banner','-nostats','-f','f32le','-ar','44100','-ac','2','-i',str(raw)]
        measured = run(*common, '-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-')
        match = re.search(r'\{\s*"input_i".*?\}', measured, re.S)
        require(match is not None, 'JSON loudnorm não encontrado')
        data = json.loads(match.group())
        filter_args = 'loudnorm=I=-16:TP=-1.5:LRA=11:' + ':'.join(f'{key}={data[value]}' for key,value in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')]) + ':linear=true:print_format=json'
        run(*common, '-af', filter_args, '-ar','44100','-ac','2','-c:a','libmp3lame','-b:a','192k',p/'studio.mp3')
        run(*common,'-af','aresample=176400,volume=3dB,alimiter=limit=0.79433:attack=5:release=60:level=disabled,aresample=44100','-f','null','-')
        run(*quiet,'-i',wave,'-af','loudnorm=I=-16:TP=-1.5:LRA=11','-ar','22050','-ac','1','-c:a','pcm_s16le',p/'voice.wav')
        report = run('-nostdin','-hide_banner','-nostats','-i',p/'voice.wav','-af','ebur128=peak=true:framelog=verbose','-f','null','-')
        require('Integrated loudness:' in report and 'True peak:' in report, 'Relatório ebur128 incompatível')
        (REPORTS / 'smoke.txt').write_text('OK: MP3/AAC/Opus/Vorbis/WAV; WebM/copy; FLAC/ALAC; PCM; loudnorm JSON e duas passagens; alimiter; ebur128.\nNão homologa destinos reais, qualidade perceptiva, assinatura final ou Player.\n', encoding='utf-8')


architecture()
dependencies()
version = run('-version')
license_text = run('-L')
buildconf = run('-buildconf')
expected = (OUT / 'VERSION').read_text(encoding='utf-8').strip()
require(re.search(r'(?m)^ffmpeg version ' + re.escape(expected[1:].split('-sd.')[0]) + r'-spotdeck-' + re.escape(expected.split('-sd.')[1]) + r'\b', version), 'Versão do executável divergente')
require('GNU Lesser General Public License' in license_text and 'version 3' in license_text.lower(), 'LGPL v3 não identificada')
require(not re.search(r'--enable-(gpl|nonfree)(?:\s|$)|nonfree and unredistributable', version + license_text + buildconf, re.I), 'Configuração incompatível')
for option in ['--enable-version3','--enable-libmp3lame','--enable-libopus','--enable-libvorbis','--enable-openssl','--enable-zlib','--disable-autodetect']:
    require(option in buildconf, f'Configuração ausente: {option}')
for name, value in [('version',version),('license',license_text),('buildconf',buildconf)]:
    (REPORTS / f'{name}.txt').write_text(value, encoding='utf-8')
inventory('-encoders',['libmp3lame','aac','libopus','libvorbis','pcm_s16le','pcm_f32le'],'table')
inventory('-decoders',['mp3','aac','opus','vorbis','flac','alac','pcm_s16le','pcm_f32le'],'table')
inventory('-muxers',['mp3','adts','ogg','wav','webm','f32le','null'],'table')
inventory('-demuxers',['mp3','aac','ogg','wav','webm','f32le','flac','mov'],'table')
inventory('-filters',['loudnorm','ebur128','aresample','volume','alimiter','pan','sine'],'table')
inventory('-protocols',['file','pipe','http','https','tcp','tls','icecast'],'protocol')
smoke()
with BIN.open('rb') as stream:
    digest = hashlib.file_digest(stream, 'sha256').hexdigest()
manifest = {'distribution':expected,'target':TARGET,'file':BIN.name,'bytes':BIN.stat().st_size,'sha256':digest,'license':'LGPL-3.0-or-later (declaração do executável verificada; revisão de conformidade pendente)','buildCommit':(REPORTS/'build-commit.txt').read_text(encoding='utf-8').strip(),'sources':json.loads((REPORTS/'sources-verified.json').read_text(encoding='utf-8')),'status':'verificado-tecnicamente-na-ci; homologacao-manual-pendente'}
(OUT/'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n',encoding='utf-8')
print(f'OK: {TARGET} {expected} {digest}')
