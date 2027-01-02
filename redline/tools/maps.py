"""Bundle Poly Haven's nine JPEGs for a direct file: checkout. No re-encoding."""
from pathlib import Path
import base64,json
ROOT=Path(__file__).resolve().parents[1]/'textures'
MATERIALS=(('hide','brown_leather'),('wool','knitted_fleece'),('veneer','dark_wood'))
LAYERS=(('Color','Diffuse'),('Normal','nor_gl'),('Properties','arm'))
JPEG_COUNT=len(MATERIALS)*len(LAYERS)

def build():
    data={}
    for label,stem in MATERIALS:
        for suffix,source in LAYERS:
            v=base64.b64encode((ROOT/(stem+'_'+source+'.jpg')).read_bytes()).decode('ascii')
            data[label+suffix]='data:image/jpeg;base64,'+v
    return 'globalThis.RedlineMaps='+json.dumps(data,separators=(',',':'))+';\n'

if __name__=='__main__':
    value=build()
    (ROOT/'maps.js').write_text(value,encoding='ascii',newline='\n')
    print('Packed',len(value),'characters')
