"""Check staged blobs, including files force-added despite .gitignore."""
import subprocess
from pathlib import PurePosixPath

entries = subprocess.check_output(['git', 'ls-files', '--stage', '-z']).split(b'\0')
files = []
for entry in filter(None, entries):
    meta, path = entry.split(b'\t', 1)
    files.append((meta.split()[1], path.decode(errors='replace')))
sizes = subprocess.check_output(['git', 'cat-file', '--batch-check=%(objectsize)'],
                                input=b''.join(oid + b'\n' for oid, _ in files))
blocked = set('png jpg jpeg gif webp avif heic bmp tif tiff mp4 mov webm mkv pdf tgz gz tar zip pem key log tmp swp pyc'.split())
folders = set('node_modules .venv __pycache__ .cache .rbnx rbnx-boot dist build coverage'.split())
failed = False
for (_, name), size in zip(files, sizes.splitlines()):
    path = PurePosixPath(name.lower())
    if (path.suffix[1:] in blocked or folders.intersection(path.parts)
            or path.name.startswith('.env') or path.name == '.ds_store'
            or str(path) == 'client.js' or int(size) > 1024 * 1024):
        print(f'Blocked generated, private, media or oversized file (>1 MiB limit): {name!r}')
        failed = True
raise SystemExit(int(failed))
