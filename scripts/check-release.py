#!/usr/bin/env python3
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import tarfile
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('folder', type=pathlib.Path)
parser.add_argument('--equivalent-recipes', action='store_true')
args = parser.parse_args()
folder = args.folder
version = (root / 'VERSION').read_text().strip()
targets = ['darwin-arm64', 'darwin-x64', 'linux-x64', 'win32-x64', 'win32-ia32']
base = f'spotdeck-ffmpeg-{version}'
archives = [f'{base}-{target}.zip' for target in targets]
canonical = f'{base}-sources.tar.gz'
extra_pattern = re.compile(re.escape(base) + r'-sources-([0-9a-f]{40})\.tar\.gz')
extra = sorted(p.name for p in folder.iterdir() if extra_pattern.fullmatch(p.name))
if extra and not args.equivalent_recipes:
    raise RuntimeError('Fontes de commits distintos exigem validação explícita de receitas equivalentes')
source_archives = [canonical, *extra]
expected = {name for archive in archives + source_archives for name in (archive, archive + '.sha256')}
if {p.name for p in folder.iterdir()} != expected:
    raise RuntimeError('Conjunto de assets incompleto ou inesperado')


def git(*argv):
    return subprocess.check_output(['git', '-C', str(root), *argv])


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


for name in archives + source_archives:
    with (folder / name).open('rb') as stream:
        actual = digest(stream)
    if (folder / (name + '.sha256')).read_text().split() != [actual, name]:
        raise RuntimeError(f'Hash de asset divergente: {name}')

sources_by_commit = {}
source_names = {}
for name in source_archives:
    with tarfile.open(folder / name, 'r:gz') as tar:
        source_manifest = json.load(tar.extractfile('./sources/sources-verified.json'))
        commit = tar.extractfile('./build-commit.txt').read().decode().strip()
        if not re.fullmatch(r'[0-9a-f]{40}', commit) or commit in sources_by_commit:
            raise RuntimeError(f'Commit de fontes inválido ou duplicado: {name}')
        if name != canonical and extra_pattern.fullmatch(name).group(1) != commit:
            raise RuntimeError(f'Nome de fontes não corresponde ao commit: {name}')
        for source in source_manifest.values():
            with tar.extractfile('./sources/' + source['file']) as stream:
                if digest(stream) != source['sha256']:
                    raise RuntimeError(f'Fonte correspondente divergente: {source["file"]}')
        if args.equivalent_recipes:
            for path in ('VERSION', 'config/sources.json', 'scripts/build.sh', 'scripts/sources.py', '.github/workflows/build.yml'):
                if tar.extractfile('./' + path).read() != git('show', f'{commit}:{path}'):
                    raise RuntimeError(f'Receita arquivada divergente: {commit} {path}')
        sources_by_commit[commit] = source_manifest
        source_names[commit] = name
        if name == canonical:
            canonical_commit = commit

if args.equivalent_recipes:
    allowed_changes = {'.github/workflows/verify-existing.yml', 'scripts/verify.py', 'README.md', 'docs/MANUTENCAO.md'}
    for commit, manifest in sources_by_commit.items():
        if manifest != sources_by_commit[canonical_commit]:
            raise RuntimeError(f'Insumos diferentes entre receitas: {commit}')
        subprocess.run(['git', '-C', str(root), 'merge-base', '--is-ancestor', commit, 'HEAD'], check=True)
        changed = set(git('diff', '--name-only', '--no-renames', canonical_commit, commit).decode().splitlines())
        if not changed <= allowed_changes:
            raise RuntimeError(f'Commits com alterações não autorizadas para reaproveitamento: {changed - allowed_changes}')

used_commits = set()
for target, archive in zip(targets, archives):
    with zipfile.ZipFile(folder / archive) as z:
        manifest = json.loads(z.read('manifest.json'))
        commit = manifest['buildCommit']
        if commit not in sources_by_commit or (manifest['target'], manifest['distribution'], manifest['sources']) != (target, version, sources_by_commit[commit]):
            raise RuntimeError(f'Manifesto inconsistente: {target}')
        used_commits.add(commit)
        executable = 'ffmpeg.exe' if target.startswith('win32-') else 'ffmpeg'
        if manifest['file'] != executable or manifest['status'] != 'verificado-tecnicamente-na-ci; homologacao-manual-pendente':
            raise RuntimeError(f'Estado ou executável inválido: {target}')
        with z.open(executable) as stream:
            if digest(stream) != manifest['sha256']:
                raise RuntimeError(f'Executável divergente: {target}')
        if z.getinfo(executable).file_size != manifest['bytes']:
            raise RuntimeError(f'Tamanho divergente: {target}')
        for entry in ['reports/license.txt', 'reports/buildconf.txt', 'reports/smoke.txt', 'reports/toolchain.txt', 'reports/linked-libraries.txt']:
            if entry not in z.namelist():
                raise RuntimeError(f'Evidência ausente: {entry}')
        if z.read('reports/build-commit.txt').decode().strip() != commit:
            raise RuntimeError(f'Relatório de build divergente: {target}')
        if commit != canonical_commit:
            if not target.startswith('win32-') or 'reports/revalidation.txt' not in z.namelist():
                raise RuntimeError(f'Variante de commit anterior sem revalidação: {target}')
            provenance = dict(line.split('=', 1) for line in z.read('reports/revalidation.txt').decode('utf-8-sig').splitlines() if line)
            if provenance.get('buildCommit') != commit or provenance.get('verifyCommit') != canonical_commit or not re.fullmatch(r'[0-9]+', provenance.get('sourceRun', '')):
                raise RuntimeError(f'Proveniência da revalidação divergente: {target}')
        print(f'{target}: {commit} — {source_names[commit]}')
if used_commits != set(sources_by_commit):
    raise RuntimeError('Pacote de fontes sem variante correspondente')
print('Cinco variantes e fontes correspondentes consistentes. Homologação manual continua pendente.')
