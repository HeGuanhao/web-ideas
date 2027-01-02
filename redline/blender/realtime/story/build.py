"""Make a portable, independent contact print and timeline with no network calls."""
import hashlib, base64, os, json, subprocess
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

CODE=Path(__file__).resolve().parent
PLATES=Path(os.environ["REDLINE_PROOFS"])/"plates"
OUT=Path(os.environ["REDLINE_BOARD"])
FONTS=Path(os.getenv("REDLINE_MODULES",Path(os.environ["REDLINE_TRANSFER"])/"node_modules"))/"@fontsource"
SHOTS='title hit stare iris touch grip dash dial shift rim boot tail'.split()
FONT_TABLE=[
   ("RLSans","noto-sans-sc","chinese-simplified",900),
   ("Gauge","ibm-plex-mono","latin",500),
   ("Condensed","anton","latin",400),
]
def encode(data):
    return base64.b64encode(data).decode("ascii")

def faces(words):
    license_data={}
    rules=[]
    for family,name,region,weight in FONT_TABLE:
        folder=FONTS/name
        license_data[name]=(folder/"LICENSE").read_text('utf8')
        file=folder/"files"/f"{name}-{region}-{weight}-normal.woff2"
        if region=='chinese-simplified':
            chars=''.join(sorted(set(c for c in words if ord(c)>255)))
            fingerprint=hashlib.sha256(file.read_bytes()+chars.encode()).hexdigest()[:16]
            cache=PLATES/('letter-'+fingerprint+'.woff2')
            if not cache.exists():
                font=TTFont(file,recalcTimestamp=False)
                sub=subset.Subsetter()
                sub.populate(text=chars)
                sub.subset(font)
                for rec in font['name'].names:
                    if rec.nameID in [1,4,6,16,17]:
                        rec.string=family.encode(rec.getEncoding())
                font.flavor='woff2'
                font.save(cache)
            raw=cache.read_bytes()
        else:
            raw=file.read_bytes()
        rules.append(f"@font-face{{font-family:{family};font-style:normal;font-weight:{weight};font-display:swap;src:url('data:font/woff2;base64,{encode(raw)}') format('woff2')}}")
    return '\n'.join(rules),json.dumps(license_data,ensure_ascii=False)

def make():
    OUT.mkdir(exist_ok=True,parents=True)
    template=(CODE/'film.html').read_text('utf8')
    styles=(CODE/'style.css').read_text('utf8')
    js=subprocess.check_output(['node','-e',"""
const path=require('node:path')
const out=require('esbuild').buildSync({entryPoints:['film.js'],write:false,bundle:true,format:'iife',target:['chrome105','safari16'],minify:true,nodePaths:(process.env.NODE_PATH||'').split(path.delimiter)})
process.stdout.write(out.outputFiles[0].text)
"""],cwd=CODE).decode('utf8')
    words=template+''.join(p.read_text('utf8') for p in CODE.glob('*.js'))+(CODE.parent/'viewer'/'cuts.js').read_text('utf8')
    font,licenses=faces(words)
    audio_free=['drive.mp4','leave.mp4','eyes.mp4','fingers.mp4']
    data={k:encode((PLATES/(k+'.webp')).read_bytes()) for k in SHOTS}
    data.update({clip:encode((PLATES/clip).read_bytes()) for clip in audio_free})
    data["light"]={k:json.loads((PLATES/(k+'.json')).read_text()) for k in ('title','tail')}
    document=template.replace('/*STYLES*/',font+'\n'+styles)
    payload='<script type="application/json" id="licenses">'+licenses+'</script>\n'
    payload+='<script type="application/json" id="photos">'+json.dumps(data,separators=(',',':'))+'</script>\n'
    payload+='<script>'+js.replace('</script','<\\/script')+'</script>\n</body></html>\n'
    f=OUT/'REDLINE.html'
    f.write_bytes(document.replace('<!-- payload -->',payload).encode('utf8'))
    print(f, f.stat().st_size, 'bytes')
if __name__=='__main__':make()
