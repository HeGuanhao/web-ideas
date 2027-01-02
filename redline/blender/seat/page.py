"""Pack a self-contained page without replacing the released portrait or index."""
from pathlib import Path
import sys
import base64
import gzip
import runpy
import re

ROOT=Path(__file__).resolve().parents[2]
TMP=ROOT/'blender'/'scratch'/'seat'
sys.path.insert(0,str(ROOT/'tools'))
pack=runpy.run_path(str(ROOT/'tools'/'pack-web.py'))
BAR="""<div class="lookControls">
      <button id="lookMode" aria-pressed="true" aria-keyshortcuts="G"><i></i><span>随视角</span></button>
      """
def seated(path,wallpaper=False):
    template=(ROOT/'index.html').read_text('utf8')
    template=template.replace('<title>REDLINE · 破镜</title>','<title>REDLINE · 回眸</title>')
    template=template.replace('<button class="quiet" id="open"',BAR+'<button class="quiet" id="open"').replace('</header>','</div></header>')
    if wallpaper:template=template.replace('<html lang="zh-CN">','<html lang="zh-CN" class="wallpaper">')
    css=(ROOT/'src'/'style.css').read_text('utf8')+(ROOT/'src'/'story.css').read_text('utf8')
    template=template.replace('<script src="src/main.js">','<script src="src/story.js"></script><script src="src/main.js">')
    template=template.replace('<link rel="stylesheet" href="src/style.css">','<style>'+css+'</style>')
    asset=(TMP/'driver-seated.glb.gz').read_bytes()
    assert gzip.decompress(asset)==(TMP/'driver-seated.glb').read_bytes()
    def script(match):
        name=match.group(1)
        if name=='models/driver-web.js':
            return '<script>globalThis.RedlineArchive="'+base64.b64encode(asset).decode('ascii')+'";</script>'
        if name=='models/breeze.js':return ''
        if name=='src/pilot.js':return ''.join('<script>'+(ROOT/'src'/f).read_text('utf8')+'</script>' for f in ('dermis.js','rhythm.js','seat.js'))
        code=pack['script'](match,wallpaper,('driver-v2/REDLINE-V2-AtWheel.png','01-redline.png','driver-v2/REDLINE-V2-Window.png','03-departure.png'),'art/driver-v2/window.webp')
        return code
    html=re.sub(r'<script src="(.*?)"></script>',script,template)
    assert 'script src=' not in html and 'globalThis.RedlineAttention' in html
    path=Path(path).resolve()
    if path.suffix!='.html' or path==ROOT/'index.html':raise ValueError('Separate HTML target required')
    path.parent.mkdir(parents=True,exist_ok=True)
    pending=path.with_suffix('.html.part')
    pending.write_bytes(html.encode('utf8'));pending.replace(path)
    print(path,path.stat().st_size)
if __name__=='__main__':
    seated(sys.argv[1] if len(sys.argv)>1 else ROOT/'dist'/'REDLINE-V2-Seated.html','--wallpaper' in sys.argv)
