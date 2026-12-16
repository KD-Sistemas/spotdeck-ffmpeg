#!/usr/bin/env python3
import hashlib
import json
import pathlib
import sys
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
target = sys.argv[1]
folder = root / 'dist' / target
manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
version = (root / 'VERSION').read_text(encoding='utf-8').strip()
if manifest['target'] != target or manifest['distribution'] != version:
    raise RuntimeError('Manifesto divergente')
with (folder / manifest['file']).open('rb') as stream:
    if hashlib.file_digest(stream, 'sha256').hexdigest() != manifest['sha256']:
        raise RuntimeError('Executável alterado após verificação')
output = root / 'dist' / 'release'
output.mkdir(exist_ok=True)
archive = output / f'spotdeck-ffmpeg-{version}-{target}.zip'
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zip_file:
    for file in sorted(folder.rglob('*')):
        if file.is_file():
            zip_file.write(file, file.relative_to(folder))
with archive.open('rb') as stream:
    digest = hashlib.file_digest(stream, 'sha256').hexdigest()
(archive.with_suffix('.zip.sha256')).write_text(f'{digest}  {archive.name}\n')
