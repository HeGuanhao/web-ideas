"""Extract posed geometry, UV seams, and position/normal blendshapes for playback.
Launch this exporter only in a temporary background Blender process.
"""
import bpy,sys,math,os,base64,json,struct,time
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

OUT=Path(__file__).resolve().parents[2]/'models'
C=Matrix.Rotation(-math.pi/2,4,'X')
_,car,room,_=list(bpy.data.scenes)[:4]
items=[]
start=time.monotonic()
def note(*a):
    print('EXPORT',round(time.monotonic()-start,2),*a,flush=True)
sys.path.insert(0,str(Path(__file__).resolve().parent))
from takes import category,glb
def geometry(group,ob,transform):
    n=ob.name
    ob.hide_viewport=False
    for mod in list(ob.modifiers):
        if mod.type=='SOLIDIFY' and n.startswith('Jacket'):ob.modifiers.remove(mod);continue
        if mod.type=='SUBSURF':
            # The silhouette of the relaxed fingertips and the valleys of the
            # folded glove are visible at the same magnification as the face.
            mod.levels=2 if group=='Skin' or n.startswith('Glove  /  fitted') else 1
    if not (ob.get('motion') or ob.get('expression')) and group!='Skin' and len(ob.data.materials)==1 and len(ob.data.vertices)>105 and not n.startswith(('Iris','Limbus','Pupil','Scleral','Hinge','Optical','Brow','Acetate','Upper lash','Lower rim')):
        m=ob.modifiers.new('Web reduction','DECIMATE')
        m.ratio=.44 if n.startswith('Glove  /  fitted') else .58 if n.startswith('Pinna') else .35
    if ob.get('motion') or ob.get('expression'):
        ob.data.shape_keys.animation_data_clear()
        for key in ob.data.shape_keys.key_blocks[1:]:key.value=0.
    items.append((group,ob,transform))
bpy.context.window.scene=car
bpy.context.view_layer.update()
placement=[(o,o.matrix_world.copy()) for o in car.objects if o.name.startswith('Driver   /')]
for o,world in placement:
    assert (world.translation-Vector((-.322,-.418,1.145))).length<.0001
    if not o.name.startswith('Driver   /'):continue
    if o.instance_collection:
        g=o.name.split('/   ')[-1]
        for ob in list(o.instance_collection.all_objects):
            if ob.type=='MESH':geometry(g,ob,C@world@ob.matrix_world)
    else:
        geometry('Skin',o,C@world)

clip=json.loads(bpy.data.texts['Motion channels.json'].as_string())
def vecs(mesh,prop):
    a=np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get(prop,a)
    return a.reshape(-1,3)
def vertex_data(mesh,matrix):
    pos=vecs(mesh,'co')@matrix[:3,:3].T+matrix[:3,3]
    nor=vecs(mesh,'normal')@np.linalg.inv(matrix[:3,:3])
    nor/=np.maximum(1e-12,np.linalg.norm(nor,axis=1,keepdims=True))
    return pos,nor

def geometry_base(group,ob,transform,dg):
    mesh=ob.evaluated_get(dg).data
    mesh.calc_loop_triangles()
    mat=np.asarray(transform,dtype='f')
    p,n=vertex_data(mesh,mat)
    nv=len(p)
    nt=len(mesh.loop_triangles)
    stroma=np.zeros(nv,'f')
    if 'Striae' in mesh.color_attributes:
        vals=np.empty(nv*4,'f');mesh.color_attributes['Striae'].data.foreach_get('color',vals)
        stroma=np.clip(vals.reshape(-1,4)[:,0]*6,0.,1.)
    # Last channel permits deformation of the neck between the shirt and the jaw.
    bend=np.full(nv,float(group=='Head'),'f')
    if group=='Skin':
        w=np.clip((p[:,1]-1.008)/.062,0.,1.)
        bend=w*w*(3.-2.*w)
    aux=np.stack((stroma,bend),axis=1)
    mi=np.empty(nt,'i');mesh.loop_triangles.foreach_get('material_index',mi)
    if ob.get('motion'):
        chart=mesh.uv_layers[0]
        uv=np.empty(len(mesh.loops)*2,'f')
        chart.data.foreach_get('uv',uv)
        uv=uv.reshape(-1,2)
        li=np.empty(3*nt,'i');mesh.loop_triangles.foreach_get('loops',li)
        verts=np.empty(len(mesh.loops),'i');mesh.loops.foreach_get('vertex_index',verts)
        # Split discontinuous UVs while preserving the original normal.
        raw=np.column_stack((verts,np.rint(uv*1.e6).astype('i')))
        _,pick,inverse=np.unique(raw,axis=0,return_index=True,return_inverse=True)
        uv=uv[pick]
        remap=verts[pick]
        tri=inverse.ravel()[li].reshape(-1,3)
    else:
        tri=np.empty(3*nt,'i');mesh.loop_triangles.foreach_get('vertices',tri)
        tri=tri.reshape(-1,3)
        uv=np.zeros((nv,2),'f')
        remap=np.arange(nv)
    groups=[]
    for mat_id in np.unique(mi):
        label=mesh.materials[mat_id].name.split(' / ')[-1]
        key=category(ob.name,label,group)
        if ob.get('motion')=='Breeze' and key not in ('ivory','silver','ash'):key='ash'
        if len(mesh.materials)>1:note(ob.name,label,key)
        idx,sub=np.unique(tri[mi==mat_id].ravel(),return_inverse=True)
        ids=remap[idx]
        groups.append((key,ids,uv[idx],sub.reshape(-1,3).astype('i')))
    return {'group':group,'ob':ob,'matrix':mat,'pos':p,'nor':n,'aux':aux,'groups':groups,
           'channel':ob.get('motion') or ob.get('expression'),'targets':[]}

source=[]
for sc in [car,room]:
    bpy.context.window.scene=sc
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for group,ob,matrix in items:
        if (sc==car)!=(group=='Skin'):continue
        source.append(geometry_base(group,ob,matrix,dg))
    moving=[r for r in source if r['channel'] and ((sc==car)==(r['group']=='Skin'))]
    # Re-evaluate the limit surface of each key, with identical vertex indexing.
    # Delta normals are essential for light travel over the knitted sleeves.
    for index in range(max(len(clip[it['channel']]['keys']) for it in moving)):
        for item in moving:
            keys=item['ob'].data.shape_keys.key_blocks
            for j,k in enumerate(keys[1:]):k.value=float(j==index)
        bpy.context.view_layer.update()
        for item in moving:
            if index>=len(clip[item['channel']]['keys']):continue
            mesh=item['ob'].evaluated_get(dg).data
            p,n=vertex_data(mesh,item['matrix'])
            item['targets'].append(np.column_stack((p-item['pos'],n-item['nor'])))
        note(sc.name,'morph',index+1)
# A motion-bearing part must occur once in the presented pose even if it is
# instanced in several Blender scenes. Check the actual set, including new locks.
from collections import Counter
expected=Counter({(ob.data.name,ob.get('motion') or ob.get('expression')) for ob in bpy.data.objects
                 if ob.get('motion') or ob.get('expression')})
found=Counter((r['ob'].data.name,r['channel']) for r in source if r['channel'])
assert expected==found,(expected-found,found-expected)
assert set(clip)=={label for _,label in found}
note('motion sources',len(found))
pack={};classes={}
for item in source:
    for key,ids,uv,tri in item['groups']:
        if item['channel']:
            assert classes.setdefault(key,item['channel'])==item['channel'],(item['ob'].name,key)
        t=np.array([a[ids] for a in item['targets']],dtype='f') if item['channel'] else None
        pack.setdefault(key,[]).append((item['pos'][ids],item['nor'][ids],item['aux'][ids],tri,uv,t))

def merge(parts):
    off=0
    idx=[]
    for p,n,v,i,*_ in parts:
        idx.append(i+off)
        off+=len(p)
    return tuple(np.concatenate(a) for a in list(zip(*parts))[:3])+(np.concatenate(idx),)
parts={k:merge(v) for k,v in pack.items()}
charts={k:np.concatenate([a[4] for a in v]) for k,v in pack.items() if classes.get(k) in ('Breeze','Jersey')}
targets={k:np.concatenate([a[5] if a[5] is not None else np.zeros((len(clip[classes[k]]['keys']),len(a[0]),6),'f') for a in v],axis=1) for k,v in pack.items() if classes.get(k)}
for k in list(targets):
    if np.abs(targets[k]).max()<.000001:
        del targets[k]
        del classes[k]
for k in targets:
    note('motion',k,'max displacement (mm)',round(float(np.linalg.norm(targets[k][:,:,:3],axis=-1).max()*1000),4))
for k in set(charts)&set(targets):
    q=targets[k][:,:,:3]
    note('channel',classes[k],k,len(charts[k]),'min and max UV',charts[k].min(0).round(4),charts[k].max(0).round(4),'max motion',round(float(np.linalg.norm(q,axis=-1).max()*1000),2))
note('bounds',np.concatenate([m[0] for m in parts.values()]).min(0),np.concatenate([m[0] for m in parts.values()]).max(0))
note([(k,len(p),len(i)) for k,(p,n,u,i) in parts.items()])
note('building visibility')
x,n,u,tri=merge([mesh for key,mesh in parts.items() if key not in ('lens','shine','bounce')])
tree=BVHTree.FromPolygons(x.tolist(),tri.tolist(),all_triangles=True)
note('visibility ready')
dirs=[]
N=64
for j in range(N):
    a=j*2.399963
    h=(j+.5)/N*2-1
    dirs.append(Vector((math.cos(a)*math.sqrt(1-h*h),h,math.sin(a)*math.sqrt(1-h*h))))
key=Vector((-.36,.81,-.49)).normalized()
ray=tree.ray_cast
def light(k,p,n,i):
    out=np.ones((len(p),2),dtype='f')
    if k not in ('skin','leather','silk','cream','silver','ivory','ash','acetate','metal','crimson','seam','ridge','knit','stripe','braid','pants','boot','gusset','eyelet','thread','temple'):return out
    note('occlusion',k,len(p))
    for j,(q,v) in enumerate(zip(p.tolist(),n.tolist())):
        normal=Vector(v)
        pos=Vector(q)+normal*.00032
        v0=0.
        v1=0.
        for d in dirs:
            co=normal.dot(d)
            if co<=0:continue
            e=ray(pos,d,.077)[3]
            v0+=co
            v1+=co if e is None else co*min(1.,e/.07)**.67
        out[j,0]=v1/max(v0,.001)
        out[j,1]=1 if ray(pos,key,.193)[0] is None or normal.dot(key)<.025 else 0.
    for rep in range(3):
        a=i.ravel(); b=i[:,[1,2,0]].ravel()
        count=np.maximum(1.,np.bincount(a,minlength=len(out))+np.bincount(b,minlength=len(out)))
        for ch in range(2):
            mean=(np.bincount(a,weights=out[b,ch],minlength=len(out))+np.bincount(b,weights=out[a,ch],minlength=len(out)))/count
            out[:,ch]=out[:,ch]*.45+mean*.55
    return out
lights={k:light(k,p,n,i) for k,(p,n,u,i) in parts.items()}
note('lighting finished')


destination=OUT
if '--' in sys.argv and sys.argv.index('--')+1<len(sys.argv):
    destination=Path(__file__).resolve().parents[1]/'scratch'/sys.argv[sys.argv.index('--')+1]
    destination.mkdir(parents=True,exist_ok=True)
glb(parts,lights,destination,clip,classes,charts,targets)
note('completed',destination)
