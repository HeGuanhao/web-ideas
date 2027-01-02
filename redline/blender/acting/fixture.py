"""Clip the exact motion-window surface into a removable finger strike plate.
Only the full mechanical rig needs the cutaway. No new collision target is
substituted for the painted door in the hero portrait scene.
"""
import bmesh,bpy
from stage3 import *
from armature import point,axis

def strike_plate(sc):
    data=np.load(next(CACHE.glob('car_*Obs*.npz')))
    q=data['v'];t=data['t'];v=q[t]
    lo=np.array([305.,-34.,368.5]);hi=np.array([402.,283.5,486.])
    inside=((v.max(1)>lo)&(v.min(1)<hi)).all(1)
    idx,remap=np.unique(t[inside],return_inverse=True)
    m=bpy.data.meshes.new('B2   /   Door witness')
    m.from_pydata(stage(q[idx]).tolist(),[],remap.reshape(-1,3)[:,::-1].tolist())
    m.update()
    bm=bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000005)
    for j in (1,2):
        for c,sgn in ((lo,1.),(hi,-1.)):
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                  plane_co=point(c),plane_no=axis(np.eye(3)[j]*sgn),
                                  dist=.00000001,clear_inner=True)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000002)
    bm.normal_update()
    bm.to_mesh(m);bm.free()
    assert len(m.polygons)>16
    for face in m.polygons:face.use_smooth=True
    m.materials.append(bpy.data.materials['Studio   /   Lacquer'])
    plate=bpy.data.objects.new('03   /   Door contact · cutaway',m)
    col=bpy.data.collections.new('74   /   Removable door target')
    sc.collection.children.link(col);col.objects.link(plate)
    thick=plate.modifiers.new('Return • 4 mm','SOLIDIFY')
    thick.thickness=.004
    thick.offset=-1.
    edge=plate.modifiers.new('Rolled rim','BEVEL')
    edge.limit_method='ANGLE';edge.angle_limit=.71
    edge.width=.0009;edge.segments=3
    plate['source']='B2 window · Obsidian coachwork · same coordinates and triangle planes'
    plate['purpose']='拆分门外板，供全身机位核对敲击位置。'
    print('Contact plate',len(m.polygons),'faces',flush=True)
