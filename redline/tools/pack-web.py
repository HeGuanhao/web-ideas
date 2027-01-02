"""Pack an offline REDLINE page. Takes an optional destination HTML file."""
from pathlib import Path
import base64
import re
import gzip
import maps
import sys

ROOT = Path(__file__).resolve().parents[1]
ART = ('00-driver.png', '01-redline.png', '02-close-up.png', '03-departure.png')


def script(match, wallpaper=False, art=ART, fallback='blender/review/live/poster-12.webp'):
    source = match.group(1)
    code = (ROOT/source).read_text('utf-8')
    if source == 'src/main.js':
        for name in (() if wallpaper else art):
            encoded = base64.b64encode((ROOT/'art'/name).read_bytes()).decode('ascii')
            code = code.replace(repr(name), repr('data:image/png;base64,' + encoded))
        code = code.replace("'art/'+files[i]", 'files[i]')
        encoded=base64.b64encode((ROOT/fallback).read_bytes()).decode('ascii')
        code=code.replace(fallback,'data:image/webp;base64,'+encoded)
    elif source == 'vendor/three.min.js':
        license = (ROOT/'vendor/three-LICENSE.txt').read_text('utf-8')
        code = '/*\n' + license + '\n*/\n' + code
    elif source == 'textures/maps.js':
        if code!=maps.build():raise ValueError('Rebuild with python tools/maps.py')
    elif source == 'models/driver-web.js':
        data = code.split('"')[1]
        if gzip.decompress(base64.b64decode(data, validate=True)) != (ROOT/'models/driver-web.glb').read_bytes():
            raise ValueError('GLB and offline mesh differ. Rebuild with blender/performance/broadcast.py')
    return '<script>' + code.replace('</script', '<\\/script') + '</script>'


def package(path,wallpaper=False):
    template = (ROOT/'index.html').read_text('utf-8')
    if wallpaper:
        template = template.replace('<html lang="zh-CN">','<html lang="zh-CN" class="wallpaper">')
        template = template.replace('<title>REDLINE · 破镜</title>','<title>REDLINE · 动态壁纸</title>')
    css = (ROOT/'src/style.css').read_text('utf-8')
    html = template.replace('<link rel="stylesheet" href="src/style.css">', '<style>' + css + '</style>')
    html = re.sub(r'<script src="(.*?)"></script>', lambda m:script(m,wallpaper), html)
    if ('script src=' in html or 'rel="stylesheet"' in html or "'art/'+files[i]" in html
            or html.count('data:image/png;base64,') != (0 if wallpaper else len(ART))
            or html.count('data:image/jpeg;base64,') != maps.JPEG_COUNT
            or html.count('data:image/webp;base64,') != 2 or 'globalThis.RedlineBreeze=' not in html
            or 'globalThis.RedlineThumbs=' not in html or 'globalThis.RedlineWallPicker=' not in html
            or 'globalThis.RedlineArchive="' not in html):
        raise ValueError('Offline assets are missing')
    path = path.expanduser().resolve()
    if path == ROOT/'index.html' or path.suffix.lower() != '.html':
        raise ValueError('Choose a new .html file outside the source entry point')
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix('.html.part')
    pending.write_bytes(html.encode('utf-8'))
    pending.replace(path)
    print(path, path.stat().st_size, 'bytes')


if __name__ == '__main__':
    args=[a for a in sys.argv[1:] if a!='--wallpaper']
    mode='--wallpaper' in sys.argv
    package(Path(args[0]) if args else ROOT/'dist'/('Wallpaper.html' if mode else 'REDLINE.html'),mode)
