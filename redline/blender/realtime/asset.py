"""Small, deterministic glTF 2 writer for this take.

No application-specific extensions for motion: skin + normalized weights and
sparse morph accessors.  All metres, Y up, right-handed. Image bytes are packed
into the same buffer. The resulting file can be opened outside the review page.
"""
from common import *
from collections import Counter
import struct, gzip

COMP={'float32':5126,'uint32':5125,'uint16':5123,'uint8':5121}
TYPE={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}
def full(a):
    return np.vstack((a,a[:1]))
def pad(arr,b=b'\0'):
    return arr+b*((-len(arr))%4)
def toc(v):
    return np.asarray(v,'f').tolist()

def shading_frame(p,n,t,uv):
    # Average triangle derivatives by corner angle within each UV chart,
    # retain mirrored handedness, then Gram-Schmidt against the transferred
    # normal. Degenerate triangles fall back to a stable transverse axis.
    a,b,c=np.asarray(p,dtype=float)[t].transpose(1,0,2)
    u,v,w=np.asarray(uv,dtype=float)[t].transpose(1,0,2)
    d=b-a;e=c-a;s=v-u;r=w-u
    det=s[:,0]*r[:,1]-s[:,1]*r[:,0]
    sign=np.sign(det)[:,None]
    x=unit((d*r[:,1:]-e*s[:,1:])*sign)
    y=unit((e*s[:,:1]-d*r[:,:1])*sign)
    tangent=np.zeros_like(n);bitangent=np.zeros_like(n)
    for k,(q1,q2) in enumerate([(b-a,c-a),(c-b,a-b),(a-c,b-c)]):
        val=np.arccos(np.clip((unit(q1)*unit(q2)).sum(1),-1.,1.))
        np.add.at(tangent,t[:,k],val[:,None]*x)
        np.add.at(bitangent,t[:,k],val[:,None]*y)
    tangent-=n*(n*tangent).sum(1,keepdims=True)
    lost=length(tangent)<1.e-7
    tangent[lost]=np.cross(n[lost],np.eye(3)[np.argmin(abs(n[lost]),1)])
    tangent=unit(tangent)
    handed=(np.cross(n,tangent)*bitangent).sum(1)
    return np.c_[tangent,np.where(handed<0.,-1.,1.)].astype('f')

class Asset:
    def __init__(self,label):
        self.raw=bytearray()
        self.doc=dict(asset=dict(version='2.0',generator='REDLINE / B2 • Blender motion transfer'),
                      scene=0, scenes=[dict(name=label,nodes=[])],nodes=[],buffers=[],bufferViews=[],
                      meshes=[],accessors=[],materials=[],images=[],samplers=[],textures=[])
        self.mat={};self.img={};self.sam={};self.ext=set()
        self.stats=Counter()
    def add(self,kind,obj):
        idx=len(self.doc[kind]);self.doc[kind].append(obj)
        return idx
    def view(self,data,*,target=None):
        at=len(self.raw)
        buf=dict(buffer=0,byteOffset=at,byteLength=len(data))
        if target:buf['target']=target
        self.raw+=pad(data)
        return self.add('bufferViews',buf)
    def attr(self,v,target=None,limits=False,normalized=False,sparse=False):
        a=np.ascontiguousarray(v)
        if a.dtype.kind=='f':a=a.astype('<f4',copy=False)
        assert a.dtype.name in COMP and np.all(np.isfinite(a)),a.dtype
        a=a.reshape(len(a),-1)
        tag=dict(type=TYPE[a.shape[1]],componentType=COMP[a.dtype.name],count=len(a))
        if normalized:tag['normalized']=True
        if limits:
            tag.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        if sparse:
            use=np.flatnonzero(np.any(a!=0,axis=1)).astype('<u2' if len(a)<=65535 else '<u4')
            if not use.size:
                # No bufferView means a zero-initialized accessor.
                return self.add('accessors',tag)
            if use.size*(a.strides[0]+use.dtype.itemsize)<a.nbytes*.965:
                ids=dict(bufferView=self.view(use.tobytes()),componentType=COMP[use.dtype.name])
                vals=dict(bufferView=self.view(a[use].tobytes()))
                tag['sparse']=dict(count=len(use),indices=ids,values=vals)
                self.stats['sparse_channels']+=1
                return self.add('accessors',tag)
        tag['bufferView']=self.view(a.tobytes(),target=target)
        return self.add('accessors',tag)
    def image(self,file,repeat=True):
        if file not in self.img:
            p=LAB/file
            self.stats['texture_bytes']+=p.stat().st_size
            self.img[file]=self.add('images',dict(name=p.stem,mimeType='image/png' if file.endswith('.png') else 'image/jpeg',
                                                  bufferView=self.view(p.read_bytes())))
        if repeat not in self.sam:
            wrap=10497 if repeat else 33071
            self.sam[repeat]=self.add('samplers',dict(magFilter=9729,minFilter=9987,wrapS=wrap,wrapT=wrap))
        obj=dict(source=self.img[file],sampler=self.sam[repeat])
        if obj in self.doc['textures']:idx=self.doc['textures'].index(obj)
        else:idx=self.add('textures',obj)
        return dict(index=idx)
    def material(self,key,spec):
        if key in self.mat:return self.mat[key]
        def get(k,d=None):return spec.get(k,d)
        base=dict(baseColorFactor=list(map(float,get('color',(1.,1.,1.))))+[get('alpha',1.)],
                  metallicFactor=get('metal',0.),roughnessFactor=get('rough',1.))
        item=dict(name=key,pbrMetallicRoughness=base,doubleSided=get('two',False))
        repeat=get('tile',True)
        for channel,name in [('map','baseColorTexture'),('orm','metallicRoughnessTexture')]:
            if get(channel):base[name]=self.image(get(channel),repeat)
        if get('bump'):item['normalTexture']=dict(**self.image(get('bump'),repeat),scale=get('bumpScale',1.))
        if get('light'):item.update(emissiveTexture=self.image(get('light'),repeat),emissiveFactor=get('emit'))
        elif get('emit'):item['emissiveFactor']=get('emit')
        if get('cut'):item.update(alphaMode='MASK',alphaCutoff=get('cut'))
        elif get('alpha',1)<1.:item.update(alphaMode='BLEND')
        ext={}
        if get('coat'):ext['KHR_materials_clearcoat']=dict(clearcoatFactor=get('coat'),clearcoatRoughnessFactor=get('gloss',.23))
        if get('spec')!=None:ext['KHR_materials_specular']=dict(specularFactor=get('spec'))
        if ext:item['extensions']=ext;self.ext.update(ext.keys())
        self.mat[key]=self.add('materials',item)
        return self.mat[key]
    def node(self,entry,root=True):
        i=self.add('nodes',entry)
        if root:self.doc['scenes'][0]['nodes'].append(i)
        return i
    def init_rig(self,src):
        joints=[]
        ref=STILL-FIRST
        for j,name in enumerate(src['names']):
            joints.append(self.node(dict(name=str(name),translation=toc(src['offset'][ref,j]),rotation=toc(src['rotation'][ref,j])),False))
        for j,parent in enumerate(src['parents']):
            if parent<0:
                root=joints[j];self.doc['scenes'][0]['nodes'].append(root)
            else:self.doc['nodes'][joints[parent]].setdefault('children',[]).append(joints[j])
        self.doc['skins']=[dict(name='B2 • 31 joints',skeleton=root,joints=joints,
                          inverseBindMatrices=self.attr(src['inverse'].transpose(0,2,1)))]
        self.anim=dict(name='B2 • 回眸',channels=[],samplers=[])
        self.doc['animations']=[self.anim]
        self.time=self.attr(np.arange(LENGTH+1,dtype='f')/FPS,limits=True)
        for j in joints:
            if np.ptp(src['offset'][:,j],0).max()>1.e-7:self.channel(j,'translation',src['offset'][:,j])
            if np.ptp(src['rotation'][:,j],0).max()>1.e-7:self.channel(j,'rotation',src['rotation'][:,j])
    def channel(self,node,key,values):
        samples=full(values).astype('f')
        data=self.attr(samples.ravel() if key=='weights' else samples)
        k=len(self.anim['samplers'])
        self.anim['samplers'].append(dict(input=self.time,output=data,interpolation='LINEAR'))
        self.anim['channels'].append(dict(sampler=k,target=dict(node=node,path=key)))
    def geometry(self,label,mat,part):
        p=part['p'];t=part['t']
        assert len(p) and len(t) and t.min()>=0 and t.max()<len(p),(label,len(p),len(t))
        n=unit(vector(part['n']))
        missing=length(n)<.5
        if missing.any():n[missing]=vnorm(vector(p),t)[missing]
        assert abs(length(n)-1.).max()<1.e-5,label
        attr=dict(POSITION=self.attr(world(p),34962,True),NORMAL=self.attr(n,34962))
        if 'normalTexture' in self.doc['materials'][mat]:
            attr['TANGENT']=self.attr(shading_frame(vector(p),n,t,part['uv']),34962)
        if 'tint' in part:
            c=np.clip(np.rint(part['tint']*255.),0,255).astype('B')
            if np.any(c!=255):
                attr['COLOR_0']=self.attr(np.c_[c,np.full(len(c),255,'B')],34962,normalized=True)
        if 'uv' in part:attr['TEXCOORD_0']=self.attr(part['uv'],34962)
        if 'mass' in part:
            assert np.all(part['mass'].sum(1)==65535)
            attr['JOINTS_0']=self.attr(part['ids'].astype('B'),34962)
            attr['WEIGHTS_0']=self.attr(part['mass'].astype('<u2'),34962,normalized=True)
        ix=self.attr(t.ravel().astype('<u2' if len(p)<65535 else '<u4'),34963)
        prim=dict(attributes=attr,indices=ix,material=mat,mode=4)
        mesh=dict(name=label,primitives=[prim])
        if 'mass' in part and 'rates' in part:
            prim['targets']=[]
            for shape,dn in zip(part['shape'],part['normal']):
                dp=self.attr(vector(shape)*.001,34962,True,sparse=True)
                normal=self.attr(vector(dn),34962,sparse=True)
                prim['targets'].append(dict(POSITION=dp,NORMAL=normal))
            mesh['weights']=[0.]*len(prim['targets'])
            mesh['extras']=dict(targetNames=['Mode_%02d'%(u+1) for u in range(len(prim['targets']))])
            self.stats['correctives']+=len(prim['targets'])
        node=dict(mesh=self.add('meshes',mesh),name=label)
        if 'mass' in part:node['skin']=0
        j=self.node(node)
        if 'rates' in part:self.channel(j,'weights',part['rates'])
        self.stats.update(vertices=len(p),triangles=len(t),primitives=1)
        return j
    def finish(self,out):
        blob=self.doc
        if self.ext:blob['extensionsUsed']=sorted(self.ext)
        blob['buffers']=[dict(byteLength=len(self.raw))]
        s=pad(json.dumps(blob,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8'),b' ')
        binary=(struct.pack('<4sIIII',b'glTF',2,28+len(s)+len(self.raw),len(s),0x4e4f534a)+s+
                struct.pack('<II',len(self.raw),0x004e4942)+self.raw)
        out.parent.mkdir(exist_ok=True,parents=True)
        out.write_bytes(binary)
        self.stats.update(bytes=len(binary),gzip=len(gzip.compress(binary,6,mtime=0)),materials=len(self.mat),images=len(self.img))
        log(out.name,self.stats)
        return dict(self.stats)
