"""Serialize Blender playback with standard glTF morphs plus an offline, lossless gzip copy."""
from pathlib import Path
import json,struct,base64,numpy as np,gzip
PALETTE={'skin':'f0b897','mouth':'431a1c','sclera':'fff6ec','iris':'76362a','pupil':'100c14','ink':'19111a','line':'4c2425','shine':'ffffff','bounce':'ffca9f','wet':'fdd6bf','tear':'cb785f','crease':'985542','brow':'28191c','tuft':'392126','metal':'ede3d8','crimson':'e21725','acetate':'17131a','lens':'fbd9b9','ash':'c3b1b4','ivory':'fff8f1','silver':'f4e9ea','cream':'fff7e8','silk':'29232b','seam':'48343a','leather':'32282e','ridge':'503c3e','gusset':'1c1219'}
PALETTE.update(knit='241f23',stripe='fff7ee',braid='503638',pants='292530',boot='281f24',
    limbus='1d0e14',vent='080608',eyelet='6c5751',thread='8b7675',temple='d2c1bf')

def category(n,m,group):
    if n.startswith(('Jacket  /  continuous','Forearm + cuff')):
        return {'Limestone':'stripe','Piping':'braid'}.get(m,'knit')
    if n.startswith('Pants'):return 'pants' if m=='Felt' else 'seam'
    if n.startswith('Belt') and m=='Hardware':return 'metal'
    if n.startswith(('Belt','Shoe')):return 'boot' if m=='Glove' else 'gusset'
    if n.startswith('Glove  /  perforations'):return 'vent'
    if n.startswith('Glove  /  rolled'):return 'eyelet'
    if n.startswith('Glove  /  saddle'):return 'thread'
    if n.startswith(('Temple cut','Fitted cap')):return 'temple'
    if n.startswith(('Saddle.','Hinge seam.')):return 'acetate'
    if n.startswith(('Enamel','Left tab')):return 'crimson'
    if n.startswith(('Sleeve stud','Collar stud')) and 'crown' in n:return 'metal'
    if n.startswith(('Cotton','Crew binding','Neckline welt')):return 'cream'
    if n.startswith(('Hinge seam','Saddle')):return 'acetate'
    if n.startswith('Limbus'):return 'limbus'
    if n.startswith('Pinna'):return 'skin'
    if n.startswith('Hinge +'):return 'acetate'
    if n.startswith('Glove  /  raised'):return 'ridge'
    if n.startswith(('Glove  /  fourchette','Glove  /  thumb')):return 'gusset'
    if n.startswith(('Leather return','Piped stitch','Topstitch')):return 'crimson'
    if n.startswith(('Slider','Zipper pull','Keeper','Left hoop','Bail')):return 'metal'
    if m in ('Limestone','Chalk') and group!='Head':return 'cream'
    return {'Kaolin':'skin','Sclera':'sclera','Edge':'ink','Stroma':'iris','Pupil core':'pupil',
        'Eye light':'shine','Iris bounce':'bounce','Iris strip':'bounce','Wet rim':'wet',
        'Lid margin':'line','Canthus':'tear','Lid shade':'crease','Fold':'crease','Brow core':'ink',
        'Brows':'brow','Brow ridge':'tuft','Hardware':'metal','Insert':'gusset','Frame':'acetate',
        'Lens placeholder':'lens','Piping':'seam','Short hair':'ash','Limestone':'ivory','Chalk':'silver',
        'Felt':'silk','Glove':'leather','Soft shade':'seam','Lip seam':'mouth'}.get(m,'silk')

def glb(parts,lights,output,clip,classes,charts,targets):
    doc={'asset':{'version':'2.0','generator':'REDLINE / Slipstream'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'materials':[],'meshes':[],'accessors':[],'bufferViews':[]}
    buf=bytearray()
    def add(data,kind,typ,norm=False,animation=False):
        i=len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer':0,'byteOffset':len(buf),'byteLength':data.nbytes,'target':34963 if kind=='SCALAR' else 34962})
        if animation:del doc['bufferViews'][-1]['target']
        buf.extend(data.tobytes())
        buf.extend(bytes(-len(buf)%4))
        ac={'bufferView':i,'count':len(data),'type':kind,'componentType':typ}
        if norm:ac['normalized']=True
        if animation:ac.update(min=[float(data.min())],max=[float(data.max())])
        if kind=='VEC3':ac.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        doc['accessors'].append(ac)
        return i
    anim={'name':'Slipstream','channels':[],'samplers':[]}
    doc['animations']=[anim]
    sampler={}
    for name,block in clip.items():
        sampler[name]=len(anim['samplers'])
        t=add(np.arange(len(block['weights']),dtype='<f4')/42.,'SCALAR',5126,animation=True)
        w=add(np.array(block['weights'],dtype='<f4').ravel(),'SCALAR',5126,animation=True)
        anim['samplers'].append({'input':t,'output':w,'interpolation':'LINEAR'})
    for key,(p,n,u,faces) in parts.items():
        assert np.isfinite(p).all() and np.isfinite(n).all()
        assert faces.max()<len(p)
        colors=np.column_stack((lights[key],u))
        attrs={'POSITION':add(p.astype('<f4'),'VEC3',5126),'NORMAL':add(n.astype('<f4'),'VEC3',5126),'_LIGHT':add(np.clip(colors*255+.5,0,255).astype('u1'),'VEC4',5121,True)}
        if key in charts:attrs['TEXCOORD_0']=add(charts[key].astype('<f4'),'VEC2',5126)
        ix=add(faces.ravel().astype('<u2' if len(p)<65536 else '<u4'),'SCALAR',5123 if len(p)<65536 else 5125)
        j=len(doc['meshes'])
        color=[(int(PALETTE[key][i:i+2],16)/255.)**2.2 for i in (0,2,4)]
        material={'name':key,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':color+[.055 if key=='lens' else 1.],'metallicFactor':.94 if key=='metal' else .02,'roughnessFactor':.21 if key in ['acetate','metal','lens'] else .7}}
        if key=='lens':material['alphaMode']='BLEND'
        doc['materials'].append(material)
        doc['scenes'][0]['nodes'].append(j)
        doc['nodes'].append({'mesh':j,'name':'Driver / '+key})
        doc['meshes'].append({'name':key,'primitives':[{'attributes':attrs,'indices':ix,'material':j}]})
        channel=classes.get(key)
        if channel:
            mesh=doc['meshes'][j]
            morphs=[]
            for v in targets[key]:
                # Bound quantisation error below 4 microns and 0.03 degrees.
                # Values remain standard float32 in GLB, also for offline importers.
                dp=(np.rint(v[:,:3]*131072)/131072).astype('<f4')
                dn=(np.rint(v[:,3:]*2048)/2048).astype('<f4')
                assert np.isfinite(dp).all() and np.isfinite(dn).all()
                dp[dp==0]=0
                dn[dn==0]=0
                morphs.append({'POSITION':add(dp,'VEC3',5126),'NORMAL':add(dn,'VEC3',5126)})
            mesh.update(weights=clip[channel]['weights'][0],extras={'targetNames':clip[channel]['keys'],'wind':channel})
            mesh['primitives'][0]['targets']=morphs
            anim['channels'].append({'sampler':sampler[channel],'target':{'node':j,'path':'weights'}})
    doc['buffers']=[{'byteLength':len(buf)}]
    meta=json.dumps(doc,separators=(',',':')).encode()
    meta+=b' '*(-len(meta)%4)
    data=struct.pack('<4sIII4s',b'glTF',2,28+len(meta)+len(buf),len(meta),b'JSON')+meta+struct.pack('<I4s',len(buf),b'BIN\x00')+buf
    (output/'driver-web.glb').write_bytes(data)
    (output/'driver-web.js').write_text('globalThis.RedlineArchive="'+base64.b64encode(gzip.compress(data,compresslevel=6,mtime=0)).decode()+'";\n','ascii')
    print('PACK',len(data),sum(len(v[3]) for v in parts.values()))
