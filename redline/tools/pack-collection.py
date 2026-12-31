"""Build the Windows wallpaper and the full offline edition from a checkout."""
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
WALL = DIST / 'REDLINE-Wallpaper'
MEDIA = ROOT / 'media'
DESKTOP = (
    'REDLINE.exe', 'Preview.exe', 'Wallpaper.html', 'WebView2Loader.dll',
    'Microsoft.Web.WebView2.Core.dll', 'Microsoft.Web.WebView2.WinForms.dll',
    'WebView2-LICENSE.txt', 'WebView2-NOTICE.txt', '使用说明.txt',
)
VIEWS = ('Roadster', 'Driver', 'Cockpit', 'Impact', 'Gaze',
         'Departure', 'Overhead', 'Glove', 'Nape', 'Footwell')


def archive(name, folder, files):
    # Distribute only named files, even when dist contains an older build.
    target = DIST / (name + '.zip')
    pending = target.with_suffix('.zip.part')
    with ZipFile(pending, 'w', compression=ZIP_DEFLATED) as output:
        for dest, src in files.items():
            path = folder + '/' + dest
            if dest == '先读我.txt':
                text = src.read_text(encoding='utf-8').replace('\n', '\r\n')
                output.writestr(path, text.encode('utf-8-sig'))
            else:
                kind = ZIP_STORED if src.suffix in ('.png', '.mp4') else ZIP_DEFLATED
                output.write(src, path, compress_type=kind)
    with ZipFile(pending) as result:
        bad = result.testzip()
        if bad:
            raise RuntimeError('CRC check failed for ' + bad)
    pending.replace(target)
    print(target, len(files), 'files')


def main():
    if sys.platform != 'win32':
        sys.exit('The desktop edition requires Windows x64. Use tools/pack-web.py for HTML.')
    subprocess.run([sys.executable, ROOT / 'tools/pack-web.py'], check=True)
    subprocess.run([sys.executable, ROOT / 'wallpaper/build.py', WALL], check=True)
    wallpaper = {name: WALL / name for name in DESKTOP}
    archive('REDLINE-Wallpaper', WALL.name, wallpaper)
    files = {
        '先读我.txt': ROOT / 'tools/collection.txt',
        'REDLINE.html': DIST / 'REDLINE.html',
        'REDLINE-Motion.mp4': MEDIA / 'REDLINE-Motion.mp4',
        'three-LICENSE.txt': ROOT / 'vendor/three-LICENSE.txt',
    }
    files.update({'REDLINE-Wallpaper/' + name: src for name, src in wallpaper.items()})
    for folder, names in [('Views', VIEWS), ('Prints', ('4K', 'Portrait'))]:
        for name in names:
            photo = MEDIA / folder.lower() / ('REDLINE-' + name + '.png')
            files[folder + '/' + photo.name] = photo
    archive('REDLINE-Collection', 'REDLINE', files)


if __name__ == '__main__':
    main()
