"""Serialise the posed REDLINE mesh as standalone glTF 2 and an offline copy."""
from pathlib import Path
import json,struct,base64,numpy as np
PALETTE={'skin':'f0b897','mouth':'431a1c','sclera':'fff6ec','iris':'76362a','pupil':'100c14','ink':'19111a','line':'4c2425','shine':'ffffff','bounce':'ffca9f','wet':'fdd6bf','tear':'cb785f','crease':'985542','brow':'28191c','tuft':'392126','metal':'ede3d8','crimson':'e21725','acetate':'17131a','lens':'fbd9b9','ash':'c3b1b4','ivory':'fff8f1','silver':'f4e9ea','cream':'fff7e8','silk':'29232b','seam':'48343a','leather':'32282e','ridge':'503c3e','gusset':'1c1219'}
def glb(parts,lights,output):
    doc={'asset':{'version':'2.0','generator':'REDLINE / Blender portrait'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'materials':[],'meshes':[],'accessors':[],'bufferViews':[]}
    buf=bytearray()
    def add(data,kind,typ,norm=False):
        i=len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer':0,'byteOffset':len(buf),'byteLength':data.nbytes,'target':34963 if kind=='SCALAR' else 34962})
        buf.extend(data.tobytes())
        buf.extend(bytes(-len(buf)%4))
        ac={'bufferView':i,'count':len(data),'type':kind,'componentType':typ}
        if norm:ac['normalized']=True
        if kind=='VEC3':ac.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        doc['accessors'].append(ac)
        return i
    for key,(p,n,u,faces) in parts.items():
        assert np.isfinite(p).all() and np.isfinite(n).all()
        assert faces.max()<len(p)
        colors=np.column_stack((lights[key],u,np.ones(len(u))))
        attrs={'POSITION':add(p.astype('<f4'),'VEC3',5126),'NORMAL':add(n.astype('<f4'),'VEC3',5126),'_LIGHT':add(np.clip(colors*255+.5,0,255).astype('u1'),'VEC4',5121,True)}
        ix=add(faces.ravel().astype('<u2' if len(p)<65536 else '<u4'),'SCALAR',5123 if len(p)<65536 else 5125)
        j=len(doc['meshes'])
        color=[(int(PALETTE[key][i:i+2],16)/255.)**2.2 for i in (0,2,4)]
        material={'name':key,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':color+[.055 if key=='lens' else 1.],'metallicFactor':.94 if key=='metal' else .02,'roughnessFactor':.21 if key in ['acetate','metal','lens'] else .7}}
        if key=='lens':material['alphaMode']='BLEND'
        doc['materials'].append(material)
        doc['scenes'][0]['nodes'].append(j)
        doc['nodes'].append({'mesh':j,'name':'Driver / '+key})
        doc['meshes'].append({'name':key,'primitives':[{'attributes':attrs,'indices':ix,'material':j}]})
    doc['buffers']=[{'byteLength':len(buf)}]
    meta=json.dumps(doc,separators=(',',':')).encode()
    meta+=b' '*(-len(meta)%4)
    data=struct.pack('<4sIII4s',b'glTF',2,28+len(meta)+len(buf),len(meta),b'JSON')+meta+struct.pack('<I4s',len(buf),b'BIN\x00')+buf
    (output/'driver-web.glb').write_bytes(data)
    (output/'driver-web.js').write_text('globalThis.RedlineMesh="'+base64.b64encode(data).decode()+'";\n','ascii')
    print('PACK',len(data),sum(len(v[3]) for v in parts.values()))
