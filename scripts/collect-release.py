#!/usr/bin/env python3
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
repo = os.environ['GITHUB_REPOSITORY']
version = (root / 'VERSION').read_text().strip()
base = f'spotdeck-ffmpeg-{version}'
output = pathlib.Path(sys.argv[1]).resolve()
output.mkdir(parents=True, exist_ok=False)


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True)


def runs(workflow):
    pages = json.loads(gh('api', '--paginate', '--slurp', f'repos/{repo}/actions/workflows/{workflow}/runs?branch=main&event=workflow_dispatch&per_page=100'))
    return [run for page in pages for run in page['workflow_runs']]


def get_run(items, number, workflow, conclusion):
    if not re.fullmatch(r'[0-9]+', number):
        raise RuntimeError('Número de execução inválido')
    matches = [r for r in items if r['run_number'] == int(number)]
    if len(matches) != 1:
        raise RuntimeError(f'Execução não encontrada: {workflow} #{number}')
    run = matches[0]
    if (run['head_repository']['full_name'] != repo or run['head_branch'] != 'main' or run['event'] != 'workflow_dispatch' or run['path'].split('@')[0] != f'.github/workflows/{workflow}' or run['status'] != 'completed' or run['conclusion'] != conclusion or not re.fullmatch(r'[0-9a-f]{40}', run['head_sha'])):
        raise RuntimeError(f'Origem ou resultado inválido: {workflow} #{number}')
    return run


def download(run, artifact, directory, archive):
    directory.mkdir()
    subprocess.run(['gh', 'run', 'download', str(run['id']), '--repo', repo, '--name', artifact, '--dir', str(directory)], check=True)
    if {p.name for p in directory.iterdir()} != {archive, archive + '.sha256'}:
        raise RuntimeError(f'Conteúdo inesperado: {artifact}')
    path = directory / archive
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if (directory / (archive + '.sha256')).read_text().split() != [digest, archive]:
        raise RuntimeError(f'Hash divergente: {artifact}')
    return path, digest


def copy_asset(path, digest, name):
    destination = output / name
    if destination.exists():
        raise RuntimeError(f'Asset duplicado: {name}')
    shutil.copyfile(path, destination)
    (output / (name + '.sha256')).write_text(f'{digest}  {name}\n')


def repair_windows_manifest(path, archive_hash, target, build, verification, directory):
    if not target.startswith('win32-'):
        return path, archive_hash
    with zipfile.ZipFile(path) as z:
        original_manifest = z.read('manifest.json')
        manifest = json.loads(original_manifest)
        report_bytes = z.read('reports/sources-verified.json')
        reported_sources = json.loads(report_bytes)
        if manifest['sources'] == reported_sources:
            return path, archive_hash
        expected = 'LGPL-3.0-or-later (configuração pretendida)'
        damaged = expected.encode('utf-8').decode('cp1252')
        if reported_sources['ffmpeg']['license'] != expected or manifest['sources']['ffmpeg']['license'] != damaged:
            raise RuntimeError(f'Divergência não autorizada no manifesto: {target}')
        corrected_sources = json.loads(json.dumps(manifest['sources']))
        corrected_sources['ffmpeg']['license'] = expected
        if corrected_sources != reported_sources:
            raise RuntimeError(f'Existem divergências além da codificação conhecida: {target}')
        raw = directory / 'original-build'
        raw.mkdir()
        subprocess.run(['gh', 'run', 'download', str(build['id']), '--repo', repo, '--name', 'windows-input-' + target, '--dir', str(raw)], check=True)
        original_report = (raw / 'reports/sources-verified.json').read_bytes()
        original_commit = (raw / 'reports/build-commit.txt').read_text(encoding='utf-8').strip()
        if original_report != report_bytes or original_commit != build['head_sha'] or manifest['buildCommit'] != original_commit:
            raise RuntimeError(f'Proveniência original divergente: {target}')
        with (raw / 'ffmpeg.exe').open('rb') as stream:
            original_binary_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
        with z.open('ffmpeg.exe') as stream:
            binary_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
        if manifest['file'] != 'ffmpeg.exe' or original_binary_hash != binary_hash or binary_hash != manifest['sha256'] or z.getinfo('ffmpeg.exe').file_size != manifest['bytes']:
            raise RuntimeError(f'Executável original divergente: {target}')
        evidence = 'reports/manifest-before-utf8-repair.json'
        repair_report = 'reports/manifest-utf8-repair.json'
        if len(z.namelist()) != len(set(z.namelist())) or evidence in z.namelist() or repair_report in z.namelist():
            raise RuntimeError(f'Entradas inesperadas no ZIP: {target}')
        manifest['sources'] = corrected_sources
        corrected_path = directory / ('utf8-' + path.name)
        with zipfile.ZipFile(corrected_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as corrected:
            for item in z.infolist():
                data = z.read(item)
                if item.filename == 'manifest.json':
                    data = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
                corrected.writestr(item, data)
            corrected.writestr(evidence, original_manifest)
            corrected.writestr(repair_report, json.dumps({
                'field': 'sources.ffmpeg.license',
                'reason': 'UTF-8 decoded as Windows-1252',
                'originalBuildRun': build['id'],
                'verificationRun': verification['id'],
                'buildCommit': original_commit,
                'originalArchiveSha256': archive_hash,
                'originalManifestSha256': hashlib.sha256(original_manifest).hexdigest(),
                'binarySha256': binary_hash,
                'originalReportSha256': hashlib.sha256(original_report).hexdigest(),
            }, indent=2) + '\n')
    with zipfile.ZipFile(corrected_path) as z:
        with z.open('ffmpeg.exe') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != binary_hash:
                raise RuntimeError(f'Executável alterado no reempacotamento: {target}')
    with corrected_path.open('rb') as stream:
        corrected_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    print(f'{target}: corrigida exclusivamente a codificação do manifesto; executável preservado: {binary_hash}', flush=True)
    return corrected_path, corrected_hash


builds = runs('build.yml')
revalidations = runs('verify-existing.yml')
original = get_run(builds, os.environ['RUN_WIN_X64_BUILD'], 'build.yml', 'failure')
revalidated = get_run(revalidations, os.environ['RUN_WIN_X64_VERIFY'], 'verify-existing.yml', 'success')
selected = {'win32-x64': (original, revalidated, 'revalidated-win32-x64')}
for target, key in [('win32-ia32', 'RUN_WIN_IA32'), ('linux-x64', 'RUN_LINUX'), ('darwin-arm64', 'RUN_MAC_ARM64'), ('darwin-x64', 'RUN_MAC_X64')]:
    run = get_run(builds, os.environ[key], 'build.yml', 'success')
    selected[target] = (run, run, 'release-' + target)
canonical_commit = selected['win32-ia32'][0]['head_sha']
if any(build['head_sha'] != canonical_commit for target, (build, _, _) in selected.items() if target != 'win32-x64') or revalidated['head_sha'] != canonical_commit:
    raise RuntimeError('Variantes atuais e revalidação precisam compartilhar o commit de verificação aprovado')
with tempfile.TemporaryDirectory() as work:
    temp = pathlib.Path(work)
    source_runs = {}
    for target, (build, verification, artifact) in selected.items():
        archive = f'{base}-{target}.zip'
        path, digest = download(verification, artifact, temp / target, archive)
        with zipfile.ZipFile(path) as z:
            manifest = json.loads(z.read('manifest.json'))
            if manifest['target'] != target or manifest['buildCommit'] != build['head_sha'] or manifest['distribution'] != version:
                raise RuntimeError(f'Identidade do artefato divergente: {target}')
            if target == 'win32-x64':
                provenance = dict(line.split('=', 1) for line in z.read('reports/revalidation.txt').decode('utf-8-sig').splitlines() if line)
                if provenance != {'sourceRun': str(build['id']), 'buildCommit': build['head_sha'], 'verifyCommit': verification['head_sha']}:
                    raise RuntimeError('Revalidação Windows x64 não corresponde ao build selecionado')
        path, digest = repair_windows_manifest(path, digest, target, build, verification, temp / target)
        copy_asset(path, digest, archive)
        source_runs.setdefault(build['head_sha'], build)
        print(f'{target}: build #{build["run_number"]} ({build["id"]}), artefato de #{verification["run_number"]} ({verification["id"]})', flush=True)
    for commit, run in source_runs.items():
        name = f'{base}-sources.tar.gz'
        path, digest = download(run, 'release-sources', temp / commit, name)
        with tarfile.open(path, 'r:gz') as tar:
            if tar.extractfile('./build-commit.txt').read().decode().strip() != commit:
                raise RuntimeError('Pacote de fontes não corresponde à execução selecionada')
        final_name = name if commit == canonical_commit else f'{base}-sources-{commit}.tar.gz'
        copy_asset(path, digest, final_name)
validation = subprocess.run([sys.executable, str(root / 'scripts/check-release.py'), str(output), '--equivalent-recipes'])
if validation.returncode:
    print('Consolidação bloqueada. Conferindo o artefato intermediário original do Windows x64, sem recompilar.', flush=True)
    try:
        with tempfile.TemporaryDirectory() as diagnostic:
            raw = pathlib.Path(diagnostic)
            subprocess.run(['gh', 'run', 'download', str(original['id']), '--repo', repo, '--name', 'windows-input-win32-x64', '--dir', str(raw)], check=True)
            with (raw / 'ffmpeg.exe').open('rb') as stream:
                original_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
            original_sources = json.loads((raw / 'reports/sources-verified.json').read_text(encoding='utf-8-sig'))
            original_commit = (raw / 'reports/build-commit.txt').read_text(encoding='utf-8-sig').strip()
            with zipfile.ZipFile(output / f'{base}-win32-x64.zip') as z:
                manifest = json.loads(z.read('manifest.json'))
                revalidated_sources = json.loads(z.read('reports/sources-verified.json'))
                with z.open('ffmpeg.exe') as stream:
                    revalidated_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
            name = f'{base}-sources-{original["head_sha"]}.tar.gz' if original['head_sha'] != canonical_commit else f'{base}-sources.tar.gz'
            with tarfile.open(output / name, 'r:gz') as tar:
                archived_sources = json.load(tar.extractfile('./sources/sources-verified.json'))
            print(json.dumps({
                'originalRun': original['id'],
                'originalCommit': original_commit,
                'expectedCommit': original['head_sha'],
                'originalBinarySha256': original_hash,
                'revalidatedBinarySha256': revalidated_hash,
                'manifestBinarySha256': manifest['sha256'],
                'originalReportMatchesRevalidatedReport': original_sources == revalidated_sources,
                'originalReportMatchesSourceArchive': original_sources == archived_sources,
                'revalidatedReportMatchesManifest': revalidated_sources == manifest['sources'],
                'originalSources': original_sources,
            }, ensure_ascii=False, indent=2), flush=True)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile, tarfile.TarError) as error:
        print(f'Diagnóstico complementar indisponível: {error}', flush=True)
    raise SystemExit(validation.returncode)
