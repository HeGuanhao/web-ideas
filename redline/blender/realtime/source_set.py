"""Extract the approved B2 car, cameras and registration. Do not save the high file.
The stored corners preserve UV seams, hard shading and split normals on re-export.
"""
from pathlib import Path
import sys,hashlib
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from source import aget
from frames import record
ROOT=CODE.parents[1]
CAR=RT/'roadster'
CAR.mkdir(exist_ok=True,parents=True)

def geometry(obj,dg):
    g=obj.evaluated_get(dg)
    mesh=g.to_mesh()
    try:
        mesh.calc_loop_triangles()
        m=np.array(g.matrix_world)
        p=aget(mesh.vertices,'co',3)@m[:3,:3].T+m[:3,3]
        p=local(p)
        corners=aget(mesh.loops,'vertex_index',1,'i')
        t=aget(mesh.loop_triangles,'loops',3,'i')
        n=aget(mesh.corner_normals,'vector',3)@np.linalg.inv(m[:3,:3])
        n=unit(n*AXIS)
        uv=None
        if mesh.uv_layers.active and len(mesh.uv_layers.active.uv)==len(n):
            uv=aget(mesh.uv_layers.active.uv,'vector',2)
            uv[:,1]=1.-uv[:,1]
        ids=aget(mesh.loop_triangles,'material_index',1,'i')
        assert len(t)>0 and len(mesh.materials)>0,obj.name
        for i in np.unique(ids):
            data=dict(p=p,n=n,c=corners,t=t[ids==i])
            if uv is not None:data['uv']=uv
            yield data,mesh.materials[i].name
    finally:g.to_mesh_clear()

def cameras(sc):
    lenses={}
    for ob in sc.objects:
        if ob.type!='CAMERA' or 'aspect' not in ob:continue
        m=np.array(ob.matrix_world)
        lens=ob.data
        aspect=ob['aspect']
        if ob.name.startswith('Study • '):
            name=ob.name.split(' • ',1)[1]
            if 'focus_mm' not in ob:continue
            target=world(np.array(ob['focus_mm']))
        elif ob.name.startswith(('Driver ','Orbit ')) or ob.name in ('Focus','Cabinet','Controls'):
            name=ob.name.lower().replace(' ','-')
            if name.startswith('orbit'):radius=10.58
            elif name.startswith('driver'):radius=4.04
            else:radius={'controls':1.44,'cabinet':1.43,'focus':3.973}[name]
            target=YUP@(m[:3,3]-radius*m[:3,2])
        else:continue
        vert=lens.sensor_fit=='VERTICAL' or (lens.sensor_fit=='AUTO' and aspect<1.)
        span=(lens.sensor_height if lens.sensor_fit=='VERTICAL' else lens.sensor_width)
        scale=1. if vert else 1./aspect
        fovy=np.degrees(2.*np.arctan(.5*span*scale/lens.lens))
        lenses[name]=dict(position=(YUP@m[:3,3]).tolist(),rotation=(YUP@m[:3,:3]).tolist(),target=target.tolist(),
              aspect=aspect,ortho=lens.ortho_scale*scale if lens.type=='ORTHO' else 0.,
              fov=fovy,near=lens.clip_start,dx=lens.shift_x*(1./aspect if vert else 1.),dy=lens.shift_y/scale)
    write(CAR/'cameras.json',lenses,True)
    log('Cameras',len(lenses))

def main(sc):
    lock=read(ROOT/'masters'/'ensemble-v2.lock.json')
    with open(bpy.data.filepath,'rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    if digest!=lock['sha256'] or lock['status']!='approved':raise RuntimeError('Open the approved Stage 3 ensemble')
    sc.frame_set(STILL);bpy.context.view_layer.update()
    assert record(sc)['pose']==lock['pose']
    cameras(sc)
    dg=bpy.context.evaluated_depsgraph_get()
    # Verify every source point of the current transfer, including actual hairs.
    offmesh(sc);bpy.context.view_layer.update()
    high=[];peak=0.
    for j,e in enumerate(BIND):
        g=sc.objects[e['name']].evaluated_get(dg)
        v=pos(g)
        a=raw(j)['p']
        assert len(v)==len(a)
        error=float(length(v-a).max())
        high.append((e['name'],len(a),error))
        peak=max(error,peak)
    log('Source comparison at 131',len(high),'parts',sum(x[1] for x in high),'points',peak,'mm')
    assert peak<.002
    write(CAR/'registration.json',dict(approved=digest,pose=lock['pose'],frame=STILL,driver=high),True)
    scene=[];nt=0
    for col in sc.collection.children:
        key=int(col.name.split()[0])
        if not 70<=key<=80 or key in (71,72):continue
        for ob in col.objects:
            if ob.hide_render or ob.type not in {'MESH','CURVE'}:continue
            for geo,mat in geometry(ob,dg):
                idx=len(scene)
                save(CAR/f'H{idx}.npz',**geo)
                scene.append(dict(index=idx,name=ob.name,group=key,sub=col.name.split('/')[-1].strip(),
                                  mat=mat.split('/')[-1].strip(),points=len(geo['p']),faces=len(geo['t'])))
                nt+=len(geo['t'])
    write(CAR/'parts.json',scene,True)
    log('Approved car',len(scene),'pieces',nt,'triangles')

if __name__=='__main__':main(bpy.context.scene)
