"""Package the reviewed Git snapshot and its evidence; never calls a model API."""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'shapley-coop-reproduction'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def main():
    if git('status', '--porcelain', '--untracked-files=normal').strip():
        raise SystemExit('Commit the reviewed changes before building a release.')
    entries = git('ls-files', '--stage', '-z').decode('utf-8').split('\0')
    files = []
    for entry in filter(None, entries):
        metadata, name = entry.split('\t', 1)
        mode = metadata.split()[0]
        if mode not in ('100644', '100755'):
            raise SystemExit('Release requires ordinary tracked files: ' + name)
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or any(p in {
                '.git', '.local', '.conda', '.venv', '__pycache__', 'archive', 'dist'
        } for p in path.parts) or (path.name.startswith('.env') and path.name != '.env.example'):
            raise SystemExit('Unexpected release path: ' + name)
        resolved = (ROOT / name).resolve()
        if ROOT not in resolved.parents:
            raise SystemExit('Path leaves repository: ' + name)
        files.append((name, resolved))

    subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, '-B', 'scripts/validate_pilot_artifacts.py'], cwd=ROOT, check=True)
    if git('diff', '--name-only', 'HEAD').strip():
        raise SystemExit('Validation changed tracked content; review and commit first.')

    output = ROOT / 'dist'
    output.mkdir(exist_ok=True)
    archive = output / (PREFIX + '.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, source in sorted(files):
            item = zipfile.ZipInfo(PREFIX + '/' + name, date_time=(1980, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            bundle.writestr(item, source.read_bytes())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(digest + '  ' + archive.name + '\n', encoding='utf-8')
    print(json.dumps({'archive': str(archive), 'files': len(files), 'bytes': archive.stat().st_size,
                      'sha256': digest, 'commit': git('rev-parse', 'HEAD').decode().strip()}, indent=2))


if __name__ == '__main__':
    main()
