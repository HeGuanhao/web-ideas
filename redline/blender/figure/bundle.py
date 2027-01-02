"""Pack a portable studio with the saved models, sources and review images.
Uses Python's standard library. Never includes scratch, caches or Blender backups.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import zipfile
from build_review import BASE, ROOT, BLEND, HEAD, LIGHTS, RAKE, SHEETS, SIDE_SHEETS

PREFIX = 'REDLINE-V2-B'
RENDERS = Path('blender/renders/driver-v2-b')
NOTES = """REDLINE   /   车手 B   ·   穿衣站姿

看图
双击本目录的 REDLINE-V2-B-Review.html，无需联网或另装软件。
切到「裤装」，选「搭在鞋面」或「膝侧」，用 L 键交替查看两组灯光。
点「对照原稿」或「对照上一版」，拖动红线。按住空格临时显示整张左图。
滚轮缩放，双击看局部，按 0 复位。环视可拖动或播放。

工程
用 Blender 5.3.1 打开 blender/driver-v2-standing-b-hands.blend。图片已内嵌。
时间轴 1 到 6 是六台全身相机。小键盘 0 进入相机，按 F12 渲染。
blender/driver-head-v2-athlete.blend 是独立头部稿，保留了重做身体的起点。
art/driver-v2 存放设计稿。blender/figure/README.md 说明材质、制作过程和验证方法。
blender/renders/driver-v2-b 存放无损原图、第二组灯光、环视帧和测量记录。
SHA256SUMS.txt 记录其余文件的校验值。

本工程是静态穿衣高模。衣服覆盖处未建立完整的人体内部结构。布褶在静态求解后存入网格。
审阅页的环视由同一模型的连续角度渲染构成。未包含坐姿绑定或实时模拟。
"""

def names(batches):
    return [key.split('@')[0] for spec, _ in batches for key in spec.split()[2:]]

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('zip', type=Path)
    cli.add_argument('--renders', type=Path, default=ROOT / RENDERS)
    cli.add_argument('--previous', type=Path)
    cli.add_argument('--previous-hands', type=Path)
    opt = cli.parse_args()
    stills = opt.renders.resolve()
    files = {}
    def put(path, dest=None):
        if not path.is_file() or path.stat().st_size < 1:
            raise FileNotFoundError(path)
        key = Path(dest or path.relative_to(ROOT)).as_posix()
        assert key not in files and '..' not in Path(key).parts and not Path(key).is_absolute()
        files[key] = path
    for f in (BLEND, HEAD, ROOT/'models/driver-blockout.glb', ROOT/'tools/package.json',
              ROOT/'tools/package-lock.json'):
        put(f)
    for folder, types in ((BASE, ['*.py','*.npz','README.md']),
                          (BASE/'review', ['*.html','*.js','*.css','*.mjs']),
                          (BASE.parent/'portrait', ['*.py','*.npz','*.png']),
                          (ROOT/'art/driver-v2', ['*.md','*.png']),
                          (ROOT/'textures', ['knitted_fleece_*.jpg','brown_leather_*.jpg'])):
        for mask in types:
            for f in sorted(folder.glob(mask)):
                put(f)
    # Archive a single SVG wordmark so the reviewer can be rebuilt on
    # machines which do not have the full realtime website installed.
    svg = 'blender/figure/review/brand.svg'
    if (ROOT/'index.html').is_file():
        match = re.search(r'<svg class="brand"[\s\S]*?</svg>',(ROOT/'index.html').read_text('utf8'))
        if not match:raise ValueError('Wordmark missing')
        files[svg] = match[0].encode('utf8')
    else:
        put(ROOT/svg)
    page = PREFIX+'-Review.html'
    put(stills/page,page)
    put(stills/'measurements.json',RENDERS/'measurements.json')
    for key in (*SHEETS,*SIDE_SHEETS):
        name = f'{PREFIX}-{key}.png'
        put(stills/name,RENDERS/name)
    for folder, spec in [('plates',LIGHTS),('raking',RAKE)]:
        for label in names(spec):
            name = label+'.png'
            put(stills/folder/name,RENDERS/folder/name)
            if folder != 'plates':continue
            hand = label.startswith(('cuff','glove'))
            old = opt.previous_hands if hand else opt.previous
            if old and (old/name).is_file():
                put(old/name,RENDERS/('previous-hands' if hand else 'previous')/name)
    for i in range(60):
        name = 'spin_%03d.webp'%i
        put(stills/'turn60'/name,RENDERS/'turn60'/name)
    files['先读我.txt'] = NOTES.encode('utf-8-sig')
    opt.zip.parent.mkdir(parents=True,exist_ok=True)
    archive = opt.zip.with_suffix('.inprogress.zip')
    sums = []
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name, value in files.items():
            data = value if isinstance(value,bytes) else value.read_bytes()
            sums.append(sha256(data).hexdigest()+'  '+name)
            keep = name.endswith(('.blend','.npz','.jpg','.webp','.png'))
            z.writestr(PREFIX+'/'+name,data,compress_type=zipfile.ZIP_STORED if keep else None)
        z.writestr(PREFIX+'/SHA256SUMS.txt',('\n'.join(sums)+'\n').encode('utf8'))
    with zipfile.ZipFile(archive) as z:
        failure = z.testzip()
        if failure:raise RuntimeError('CRC mismatch in '+failure)
    archive.replace(opt.zip)
    print('STUDIO',opt.zip, len(files)+1, 'files',opt.zip.stat().st_size,'bytes',flush=True)

if __name__ == '__main__':
    main()
