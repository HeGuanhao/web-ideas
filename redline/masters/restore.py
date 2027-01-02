"""Retrieve locked Blender documents, without changing any working copy."""
from pathlib import Path
import hashlib, json, os, shutil, sys, tempfile, urllib.request

HERE = Path(__file__).resolve().parent
INDEX = json.loads((HERE / 'release.json').read_text(encoding='utf-8'))

def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()

def restore(name):
    if name not in INDEX['files'] or Path(name).name != name:
        raise ValueError(name)
    out = HERE.parent / 'blender' / name
    checksum = INDEX['files'][name]
    if out.exists():
        if digest(out) != checksum:
            raise FileExistsError('Local file differs, leaving it untouched: ' + str(out))
    else:
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            part = Path(tmp) / name
            with urllib.request.urlopen(INDEX['base'] + name, timeout=180) as src, part.open('wb') as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            if digest(part) != checksum:
                raise ValueError('Checksum mismatch: ' + name)
            os.link(part, out)
    print('OK', name)

if __name__ == '__main__':
    for item in sys.argv[1:] or INDEX['files']:
        restore(item)
