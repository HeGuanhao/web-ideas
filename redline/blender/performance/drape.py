"""Resolve a pinned raglan jacket and two sleeves in Blender Cloth.

A separate scene uses the same pattern vertices, before the two subdivision
levels. The offset, faired inner shells are colliders for the undershirt,
deltoids and lower arms. The other four scenes use the baked displacements.
"""
import bpy
import numpy as np
import sys, time, argparse
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi

HERE=Path(__file__).resolve().parent
SOURCE=('Jacket  /  continuous raglan','Forearm + cuff.L','Forearm + cuff.R')
def values(mesh,prop='co'):
    a=np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get(prop,a)
    return a.reshape((-1,3))

def neighbors(edges,n):
    a,b=np.asarray(list(edges)).T
    u=np.concatenate((a,b));v=np.concatenate((b,a))
    total=np.maximum(1.,np.bincount(u,minlength=n))
    def average(raw):
        return np.column_stack([np.bincount(u,weights=r[v],minlength=n)/total for r in raw.T])
    return average

def patch(source):
    length=24*80 if source.name.startswith('Forearm') else len(source.data.vertices)
    p=values(source.data)[:length].copy()
    n=values(source.data,'normal')[:length].copy()
    faces=[list(f.vertices) for f in source.data.polygons if max(f.vertices)<length]
    use={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            k=tuple(sorted((a,b)))
            use[k]=use.get(k,0)+1
    pins=set(i for pair,number in use.items() if number==1 for i in pair)
    if 'Jacket' in source.name:
        for v in source.data.vertices:
            g=[source.vertex_groups[u.group].name for u in v.groups]
            x,y,z=v.co
            if (any('Raglan cut' in a for a in g) or z<-.446 or z>-.17 or
                 abs(x)<.025 or abs(x)<.046 and y<-.043 or
                 y>.147 or x>.305 and z<-.278):
                pins.add(v.index)
    else:
        for v in source.data.vertices[:length]:
            x,y,z=v.co
            if v.index//80<3 or v.index//80>20 or (x>.35 and z<-.299):pins.add(v.index)
    median=neighbors(use,len(p))
    normal=n
    for i in range(4):
        normal=.25*normal+.75*median(normal)
    normal/=np.maximum(1e-7,np.linalg.norm(normal,axis=1,keepdims=True))
    # A reserve for folding at the elbow, less ease over the sleeve crown.
    q=p.copy()
    for j in range(7):
        q=.52*q+.48*median(q)
    inset=.0083 if 'Jacket' in source.name else .006
    q-=inset*normal
    # Pin full weight at seams and feather it into the shaped panels.
    fixed=np.zeros(len(p),'f')
    fixed[list(pins)]=1.
    for j in range(6):
        fixed=np.maximum(fixed,median(fixed[:,None])[:,0]*.99)
    return p,q,faces,fixed,median

def build_mesh(sc,name,points,faces):
    data=bpy.data.meshes.new(name)
    data.from_pydata(points.tolist(),[],faces);data.update()
    ob=bpy.data.objects.new(name,data)
    sc.collection.objects.link(ob)
    return ob

def solver(sc,source,i,last,wind):
    p,inner,faces,fixed,mean=patch(source)
    surface=build_mesh(sc,'Cloth • '+source.name,p,faces)
    surface['pattern']=source.name
    lining=build_mesh(sc,('Thorax & upper arms','Left forearm','Right forearm')[i]+' • contact',inner,faces)
    lining.display_type='WIRE'
    lining.hide_render=True
    lining.modifiers.new('Body contact','COLLISION')
    lining.collision.thickness_outer=.0011
    lining.collision.thickness_inner=.0008
    lining.collision.cloth_friction=4.
    vg=surface.vertex_groups.new(name='Constrain bindings and seams')
    for j,weight in enumerate(fixed):
        vg.add([j],float(.035+.965*weight),'REPLACE')
    sim=surface.modifiers.new('Jersey • wind response','CLOTH')
    sim.point_cache.frame_start=1
    sim.point_cache.frame_end=last
    opt=sim.settings
    opt.quality=6
    opt.mass=.038
    opt.tension_stiffness=27.
    opt.compression_stiffness=16.
    opt.shear_stiffness=9.
    opt.bending_stiffness=.115
    opt.tension_damping=6.
    opt.compression_damping=6.
    opt.shear_damping=5.
    opt.bending_damping=.75
    opt.vertex_group_mass=vg.name
    opt.pin_stiffness=12.
    opt.air_damping=2.85
    opt.effector_weights.wind=wind
    opt.effector_weights.gravity=.82
    coll=sim.collision_settings
    coll.use_collision=True
    coll.collision_quality=3
    coll.distance_min=.0018
    coll.impulse_clamp=2.5
    print('CLOTH',source.name,len(p),'pinned',np.sum(fixed>.999),flush=True)
    return surface,p,inner,faces,fixed,mean

def setup(tag,last,wind,keys=None):
    room=bpy.data.scenes[2]
    objects=[room.objects[name] for name in SOURCE]
    sc=bpy.data.scenes.new('05   /   Cloth lab')
    sc.render.fps=42
    sc.frame_start=1
    sc.frame_end=last
    sc.gravity=(0,0,-9.81)
    bpy.context.window.scene=sc
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    sc['output_cache']=tag
    # Register the physics graph before adding animated effector channels.
    bpy.ops.rigidbody.world_add()
    bpy.ops.object.effector_add(type='WIND',location=(.19,-.88,-.35))
    flow=bpy.context.object
    flow.name='Air • windscreen wake'
    flow.empty_display_size=.08
    field=flow.field
    field.noise=0
    field.flow=0.
    for i,s,yaw,lift in keys or [(1,0.,.03,.02),(15,17.,-.16,.17),(22,32.,-.31,.27),(29,56.,.22,.115),
           (37,39.,.35,.05),(41,54.,.27,.42),(46,112.,-.52,.47),(49,163.,-.31,.23),
           (53,82.,.38,.06),(61,52.,.33,.28),(70,32.,-.24,.09),(76,53.,-.13,.25),
           (89,27.,.28,.22),(97,31.,.22,.16),(106,33.,-.2,.112),(115,26.,-.22,.2)]:
        field.strength=s
        field.keyframe_insert(data_path='strength',frame=i)
        flow.rotation_euler=Vector((yaw,1,lift)).to_track_quat('Z','Y').to_euler()
        flow.keyframe_insert(data_path='rotation_euler',frame=i)
    units=[solver(sc,o,i,last,wind) for i,o in enumerate(objects)]
    return sc,units

def run(args):
    path=HERE.parent/'scratch'/args.tag
    path.mkdir(parents=True,exist_ok=True)
    sc,units=setup(args.tag,args.frames,args.wind,getattr(args,'keys',None))
    data=[[] for _ in units]
    start=time.monotonic()
    for frame in range(1,args.frames+1):
        sc.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        line=[]
        for j,(cloth,p,proxy,faces,pins,mean) in enumerate(units):
            x=values(cloth.evaluated_get(dg).data)
            if not np.isfinite(x).all():raise ValueError('Cloth diverged')
            delta=x-p
            move=np.linalg.norm(delta,axis=1)*1000
            stats=np.percentile(move,[50,95,100])
            gust=np.linalg.norm(delta-data[j][19],axis=1)*1000 if frame>20 else move*0
            line.append(tuple(round(float(a),2) for a in [stats[-1],np.percentile(gust,95),gust.max()]))
            data[j].append(delta)
        if frame<=3 or frame%5==0 or frame==args.frames:
            print('FRAME',frame,'peak drape / p95 & peak gust mm',line,'s',round(time.monotonic()-start,1),flush=True)
    np.savez_compressed(path/'motion.npz',**{'sim'+str(i):np.array(track) for i,track in enumerate(data)})
    print('DONE',path,flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--tag',required=True)
    a.add_argument('--frames',type=int,default=110)
    a.add_argument('--wind',type=float,default=540.)
    run(a.parse_args(sys.argv[sys.argv.index('--')+1:]))
