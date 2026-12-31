"""Build a portable GLB with the seated Blender meshes and vertex lighting.
Run in a throwaway Blender process. No external packages or textures.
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
    print('WEB',round(time.monotonic()-start,2),*a,flush=True)
def category(n,m,group):
    if n.startswith(('Enamel','Left tab')):return 'crimson'
    if n.startswith(('Sleeve stud','Collar stud')) and 'crown' in n:return 'metal'
    if n.startswith(('Cotton','Crew binding','Neckline welt')):return 'cream'
    if n.startswith(('Hinge seam','Saddle')):return 'acetate'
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
def geometry(group,ob,transform):
    n=ob.name
    ob.hide_viewport=False
    for mod in ob.modifiers:
        if mod.type=='SUBSURF':
            mod.levels=2 if group=='Skin' else 1
    if group!='Skin' and len(ob.data.materials)==1 and len(ob.data.vertices)>105 and not n.startswith(('Iris','Limbus','Pupil','Scleral','Hinge','Optical','Brow','Acetate','Upper lash','Lower rim')):
        m=ob.modifiers.new('Web reduction','DECIMATE')
        m.ratio=.49 if n.startswith(('Pinna','Glove  /  fitted')) else .35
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
pack={}
for sc in [car,room]:
    bpy.context.window.scene=sc
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for group,ob,matrix in items:
        if (sc==car)!=(group=='Skin'):continue
        mesh=ob.evaluated_get(dg).data
        mesh.calc_loop_triangles()
        nv=len(mesh.vertices)
        pos=np.empty(nv*3,'f');mesh.vertices.foreach_get('co',pos)
        nor=np.empty(nv*3,'f');mesh.vertices.foreach_get('normal',nor)
        mat=np.array(matrix,dtype='f')
        xyz=pos.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
        nrm=nor.reshape(-1,3)@np.linalg.inv(mat[:3,:3])
        nrm/=np.maximum(1e-12,np.linalg.norm(nrm,axis=1,keepdims=True))
        nt=len(mesh.loop_triangles)
        ind=np.empty(nt*3,'i');mesh.loop_triangles.foreach_get('vertices',ind)
        ind=ind.reshape(-1,3)
        mi=np.empty(nt,'i');mesh.loop_triangles.foreach_get('material_index',mi)
        stroma=np.zeros(nv,'f')
        if 'Striae' in mesh.color_attributes:
            vals=np.empty(nv*4,'f');mesh.color_attributes['Striae'].data.foreach_get('color',vals)
            stroma=np.clip(vals.reshape(-1,4)[:,0]*6,0.,1.)
        for j in np.unique(mi):
            material=mesh.materials[j].name.split(' / ')[-1]
            what=category(ob.name,material,group)
            if len(mesh.materials)>1:note(ob.name,material,what)
            idx,sub=np.unique(ind[mi==j].ravel(),return_inverse=True)
            pack.setdefault(what,[]).append((xyz[idx],nrm[idx],stroma[idx],sub.reshape(-1,3)))
def merge(parts):
    off=0
    idx=[]
    for p,n,v,i in parts:
        idx.append(i+off)
        off+=len(p)
    return tuple(np.concatenate(a) for a in list(zip(*parts))[:3])+(np.concatenate(idx),)
parts={k:merge(v) for k,v in pack.items()}
note([(k,len(p),len(i)) for k,(p,n,u,i) in parts.items()])
note('building visibility')
x,n,u,tri=merge([mesh for key,mesh in parts.items() if key not in ('lens','shine','bounce')])
tree=BVHTree.FromPolygons(x.tolist(),tri.tolist(),all_triangles=True)
note('visibility ready')
dirs=[]
N=44
for j in range(N):
    a=j*2.399963
    h=(j+.5)/N*2-1
    dirs.append(Vector((math.cos(a)*math.sqrt(1-h*h),h,math.sin(a)*math.sqrt(1-h*h))))
key=Vector((-.36,.81,-.49)).normalized()
ray=tree.ray_cast
def light(k,p,n,i):
    out=np.ones((len(p),2),dtype='f')
    if k not in ('skin','leather','silk','cream','silver','ivory','ash','acetate','metal','crimson','seam','ridge'):return out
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

sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer import glb
glb(parts,lights,OUT)
