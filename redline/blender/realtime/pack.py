"""Strip-wise transport filter for the embedded GLB in the offline player.
The editable GLBs remain standard uncompressed glTF. Browser reconstructs the
same typed accessors before GLTFLoader runs. No shader-side skinning codec.
"""
from pathlib import Path
import gzip,sys,struct,json,os
from collections import Counter
import numpy as np

root=Path(os.environ['REDLINE_TRANSFER'])/'release'
stride={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def pack(label):
    source=(root/('Redline-'+label+'.glb')).read_bytes()
    n=struct.unpack_from('<I',source,12)[0]
    doc=json.loads(source[20:20+n]);start=28+n
    view=doc['bufferViews']
    attrs=doc['accessors'];rules={}
    for m in doc['meshes']:
        for pr in m['primitives']:
            rules[pr['indices']]=('index',0)
            for k,i in pr['attributes'].items():
                s={'POSITION':125000,'NORMAL':4096,'TANGENT':4096,'TEXCOORD_0':65536}.get(k,0)
                rules[i]=(k,s)
            for target in pr.get('targets',[]):
                for k,i in target.items():rules[i]=('d'+k,2000000 if k=='POSITION' else 384)
    for a in doc['animations']:
        for c in a['channels']:
            if c['target']['path']=='weights':
                rules[a['samplers'][c['sampler']]['output']]=('influence',32768)
    stream=bytearray(source);meta=[];totals=Counter()
    for i,a in enumerate(attrs):
        key,scale=rules.get(i,('',0))
        if not key:continue
        index=a.get('bufferView')
        if 'sparse'in a:index=a['sparse']['values']['bufferView']
        if index is None:continue
        v=view[index]
        offset=v['byteOffset']+start
        dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        width=stride[a['type']]
        vals=np.frombuffer(source,dtype=dtype,offset=offset,count=v['byteLength']//np.dtype(dtype).itemsize).reshape(-1,width)
        if scale:
            q=np.rint(vals.astype('d')*scale).astype('<i4')
            assert np.max(abs(q.astype('d')/scale-vals))<=.50001/scale
        else:
            q=vals.copy()
        if q.dtype.itemsize==1:continue
        q[1:]-=q[:-1].copy()
        body=q.view('B').T.copy().tobytes()
        assert len(body)==v['byteLength']
        stream[offset:offset+len(body)]=body
        meta.append([offset,len(vals),width,q.dtype.itemsize,scale])
        totals[key]+=len(body)
    desc=json.dumps(meta,separators=(',',':')).encode()
    data=gzip.compress(struct.pack('<I',len(desc))+desc+stream,9,mtime=0)
    (root/(label+'.r4')).write_bytes(data)
    print(label,len(source),'->',len(data),'bytes',len(meta),'blocks',flush=True)

for label in sys.argv[1:] or ['tour','detail']:pack(label)
