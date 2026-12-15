#!/usr/bin/env python3
import hashlib
import json
import pathlib
import sys
import tarfile
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
folder = pathlib.Path(sys.argv[1])
version = (root / 'VERSION').read_text().strip()
targets = ['darwin-arm64','darwin-x64','linux-x64','win32-x64','win32-ia32']
base = f'spotdeck-ffmpeg-{version}'
archives = [f'{base}-{target}.zip' for target in targets] + [f'{base}-sources.tar.gz']
expected = {name for archive in archives for name in (archive, archive + '.sha256')}
if {p.name for p in folder.iterdir()} != expected:
    raise RuntimeError('Conjunto de assets incompleto ou inesperado')
for name in archives:
    with (folder / name).open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if (folder / (name + '.sha256')).read_text().split() != [digest, name]:
        raise RuntimeError(f'Hash de asset divergente: {name}')
with tarfile.open(folder / archives[-1], 'r:gz') as tar:
    source_manifest = json.load(tar.extractfile('./sources/sources-verified.json'))
    commit = tar.extractfile('./build-commit.txt').read().decode().strip()
    for source in source_manifest.values():
        with tar.extractfile('./sources/' + source['file']) as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != source['sha256']:
                raise RuntimeError(f'Fonte correspondente divergente: {source["file"]}')
for target, archive in zip(targets, archives):
    with zipfile.ZipFile(folder / archive) as z:
        manifest = json.loads(z.read('manifest.json'))
        if (manifest['target'], manifest['distribution'], manifest['buildCommit'], manifest['sources']) != (target, version, commit, source_manifest):
            raise RuntimeError(f'Manifesto inconsistente: {target}')
        executable = 'ffmpeg.exe' if target.startswith('win32-') else 'ffmpeg'
        if manifest['file'] != executable or manifest['status'] != 'verificado-tecnicamente-na-ci; homologacao-manual-pendente':
            raise RuntimeError(f'Estado ou executável inválido: {target}')
        with z.open(executable) as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != manifest['sha256']:
                raise RuntimeError(f'Executável divergente: {target}')
        if z.getinfo(executable).file_size != manifest['bytes']:
            raise RuntimeError(f'Tamanho divergente: {target}')
        for entry in ['reports/license.txt','reports/buildconf.txt','reports/smoke.txt','reports/toolchain.txt','reports/linked-libraries.txt']:
            if entry not in z.namelist():
                raise RuntimeError(f'Evidência ausente: {entry}')
print('Cinco variantes e fontes correspondentes consistentes. Homologação manual continua pendente.')
