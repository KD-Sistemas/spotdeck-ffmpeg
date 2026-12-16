#!/usr/bin/env python3
import argparse
import hashlib
import json
import pathlib
import shutil
import tempfile
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('folder', type=pathlib.Path)
parser.add_argument('notices', type=pathlib.Path)
args = parser.parse_args()
version = (root / 'VERSION').read_text(encoding='utf-8').strip()
if version != 'v6.1.7-sd.1':
    raise RuntimeError('Revisar as versões do toolchain para a nova distribuição')
required = {'gcc/COPYING.RUNTIME', 'gcc/ubuntu-copyright', 'mingw-w64/COPYING', 'mingw-w64/AUTHORS', 'mingw-w64/ubuntu-copyright'}
files = {p.relative_to(args.notices).as_posix(): p.read_bytes() for p in args.notices.rglob('*') if p.is_file()}
if set(files) != required or any(len(data) < 100 for data in files.values()):
    raise RuntimeError('Conjunto de avisos incompleto ou inválido')
if b'GCC RUNTIME LIBRARY EXCEPTION' not in files['gcc/COPYING.RUNTIME'] or b'Version 3.1' not in files['gcc/COPYING.RUNTIME'] or b'Zope Public License' not in files['mingw-w64/COPYING']:
    raise RuntimeError('Textos oficiais inesperados')
for name in ('gcc/ubuntu-copyright', 'mingw-w64/ubuntu-copyright'):
    if b'copyright' not in files[name].lower():
        raise RuntimeError(f'Aviso Ubuntu inválido: {name}')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prepare(archive, target, destination):
    checksum = archive.with_suffix('.zip.sha256')
    original_hash = digest(archive)
    if checksum.read_text(encoding='utf-8').split() != [original_hash, archive.name]:
        raise RuntimeError(f'Hash original divergente: {target}')
    with zipfile.ZipFile(archive) as original:
        names = original.namelist()
        manifest = json.loads(original.read('manifest.json'))
        if len(names) != len(set(names)) or original.testzip() or manifest['target'] != target or manifest['distribution'] != version or manifest['file'] != 'ffmpeg.exe':
            raise RuntimeError(f'Pacote original inválido: {target}')
        binary = original.read('ffmpeg.exe')
        if hashlib.sha256(binary).hexdigest() != manifest['sha256'] or len(binary) != manifest['bytes']:
            raise RuntimeError(f'Executável original divergente: {target}')
        arch = 'x86-64' if target == 'win32-x64' else 'i686'
        toolchain = dict(line.split('\t', 1) for line in original.read('reports/toolchain.txt').decode('utf-8').splitlines() if '\t' in line)
        packages = {'gcc-mingw-w64-base:amd64': '10.3.0-14ubuntu1+24.3', f'gcc-mingw-w64-{arch}-win32': '10.3.0-14ubuntu1+24.3', f'gcc-mingw-w64-{arch}-win32-runtime': '10.3.0-14ubuntu1+24.3', 'mingw-w64-common': '8.0.0-1', f'mingw-w64-{arch}-dev': '8.0.0-1'}
        if any(toolchain.get(name) != value for name, value in packages.items()):
            raise RuntimeError(f'Versão de toolchain divergente: {target}')
        additions = {'licenses/toolchain/' + name: data for name, data in files.items()}
        additions['licenses/toolchain/gcc/COPYING3'] = original.read('licenses/ffmpeg/COPYING.GPLv3')
        additions['licenses/toolchain/LEIA-ME.md'] = (root / 'docs/AVISOS-TOOLCHAIN-WINDOWS.md').read_bytes()
        evidence_name = 'reports/toolchain-notices.json'
        if evidence_name in names or set(additions) & set(names):
            raise RuntimeError(f'Pacote já contém avisos ou entradas conflitantes: {target}')
        evidence = {'target': target, 'buildCommit': manifest['buildCommit'], 'originalArchiveSha256': original_hash, 'binarySha256': manifest['sha256'], 'packages': packages, 'addedFiles': {name: hashlib.sha256(data).hexdigest() for name, data in additions.items()}}
        additions[evidence_name] = (json.dumps(evidence, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
        with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as updated:
            for item in original.infolist():
                updated.writestr(item, original.read(item))
            for name, data in sorted(additions.items()):
                updated.writestr(name, data)
        with zipfile.ZipFile(destination) as updated:
            if updated.testzip() or set(updated.namelist()) != set(names) | set(additions) or any(original.read(name) != updated.read(name) for name in names) or any(updated.read(name) != data for name, data in additions.items()):
                raise RuntimeError(f'Conteúdo original alterado: {target}')
    new_hash = digest(destination)
    destination.with_suffix('.zip.sha256').write_text(f'{new_hash}  {archive.name}\n', encoding='utf-8')
    print(f'{target}: executável preservado {manifest["sha256"]}; novo SHA-256 do ZIP {new_hash}', flush=True)


with tempfile.TemporaryDirectory() as directory:
    staged = pathlib.Path(directory)
    for target in ('win32-x64', 'win32-ia32'):
        name = f'spotdeck-ffmpeg-{version}-{target}.zip'
        prepare(args.folder / name, target, staged / name)
    for path in staged.iterdir():
        shutil.copyfile(path, args.folder / path.name)
