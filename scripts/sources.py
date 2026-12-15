#!/usr/bin/env python3
import argparse
import hashlib
import json
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / 'config/sources.json').read_text())


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def download(url, path):
    tmp = path.with_name(path.name + '.part')
    subprocess.run(['curl', '--fail', '--location', '--retry', '3', '--proto', '=https', '--proto-redir', '=https', '--output', str(tmp), url], check=True)
    tmp.replace(path)


def verify_pgp(directory, spec):
    with tempfile.TemporaryDirectory() as home:
        command = ['gpg', '--batch', '--no-tty', '--homedir', home]
        key = directory / 'ffmpeg-devel.asc'
        result = subprocess.run(command + ['--with-colons', '--show-keys', str(key)], check=True, text=True, capture_output=True)
        fingerprints = [line.split(':')[9] for line in result.stdout.splitlines() if line.startswith('fpr:')]
        if not fingerprints or fingerprints[0] != spec['fingerprint'] or sum(line.startswith('pub:') for line in result.stdout.splitlines()) != 1:
            raise RuntimeError('Chave FFmpeg divergente da impressão digital oficial')
        subprocess.run(command + ['--import', str(key)], check=True)
        result = subprocess.run(command + ['--status-fd', '1', '--verify', str(directory / (spec['file'] + '.asc')), str(directory / spec['file'])], check=True, text=True, capture_output=True)
        valid = [line.split() for line in result.stdout.splitlines() if line.startswith('[GNUPG:] VALIDSIG ')]
        if not any(fields[2] == spec['fingerprint'] or fields[-1] == spec['fingerprint'] for fields in valid):
            raise RuntimeError('Assinatura FFmpeg não corresponde à chave fixada')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['fetch', 'verify'])
    parser.add_argument('directory', type=pathlib.Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, spec in SPEC.items():
        file = directory / spec['file']
        if args.action == 'fetch':
            download(spec['url'], file)
            if 'signature' in spec:
                download(spec['signature'], directory / (spec['file'] + '.asc'))
                download('https://ffmpeg.org/ffmpeg-devel.asc', directory / 'ffmpeg-devel.asc')
        actual = digest(file)
        if 'sha256' in spec and actual != spec['sha256']:
            raise RuntimeError(f'SHA-256 divergente: {file.name}')
        if 'signature' in spec:
            verify_pgp(directory, spec)
        manifest[name] = {**spec, 'sha256': actual, 'bytes': file.stat().st_size}
    lock = directory / 'sources-verified.json'
    if args.action == 'fetch':
        lock.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    elif json.loads(lock.read_text()) != manifest:
        raise RuntimeError('Manifesto de fontes divergente')
    print('Fontes verificadas:', ', '.join(manifest))


if __name__ == '__main__':
    main()
