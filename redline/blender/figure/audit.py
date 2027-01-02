"""Independent measurements on a reopened standing study. No SciPy needed."""
from pathlib import Path
import bpy
import json
import numpy as np
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from clearance import first,Shape
from pattern import length,TO

def vertices(ob):
    p=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',p.ravel())
    return (p@np.array(ob.matrix_world.to_3x3()).T+np.array(ob.matrix_world.translation))/TO

def chart(ob,render_surface=False):
    """Directly read the stored per-loop UVs. Compare the two principal
    stretches with the physical area of each triangle as the weight.
    Either mirrored or regular UV charts are valid.
    """
    if render_surface:ob=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ob.data
    m.calc_loop_triangles()
    tr=np.empty((len(m.loop_triangles),3),'i')
    v=np.empty(len(m.loops),'i')
    uv=np.empty((len(m.loops),2),'f')
    m.loop_triangles.foreach_get('loops',tr.ravel())
    m.loops.foreach_get('vertex_index',v)
    m.uv_layers.active.data.foreach_get('uv',uv.ravel())
    p=vertices(ob)
    if render_surface and ob.modifiers[-1].type=='SOLIDIFY':
        # Only the outer surface carries the mapped face of the fabric.
        tr=tr[np.max(v[tr],axis=1)<len(p)//2]
    x=p[v[tr]]
    u=uv[tr].astype(float)*180.
    a=x[:,1]-x[:,0]
    b=x[:,2]-x[:,0]
    len1=length(a)
    area2=length(np.cross(a,b))
    if np.min(area2)<=1.e-9:raise ValueError('Collapsed triangle '+ob.name)
    du=(u[:,1]-u[:,0])/len1[:,None]
    db=(a*b).sum(1)/len1
    dv=(u[:,2]-u[:,0]-du*db[:,None])*(len1/area2)[:,None]
    plus=np.hypot(du[:,0]+dv[:,1],du[:,1]-dv[:,0])*.5
    minus=np.hypot(du[:,0]-dv[:,1],du[:,1]+dv[:,0])*.5
    error=np.maximum(abs((plus+minus)-1.),abs(abs(plus-minus)-1.))
    assert np.isfinite(error).all()
    order=error.argsort()
    percentiles=error[order[np.searchsorted(area2[order].cumsum(),area2.sum()*np.array([.50,.95,.99]))]]
    return dict(area_cm2=round(float(area2.sum()*.005),2),
                relative_error_percent_p50_p95_p99=np.round(100.*percentiles,3).tolist(),
                triangles=len(area2))

def distances(sign):
    """Nearest distance for the folded hem and actual shoe meshes. This is
    a vertex-to-triangle sample, complementary to triangle intersections.
    """
    side='.L' if sign==1 else '.R'
    dg=bpy.context.evaluated_depsgraph_get()
    hem=vertices(first('Trousers   /   continuous fork').evaluated_get(dg))
    hem=hem[(hem[:,2]>1650.)&(sign*hem[:,0]>0.)]
    least=np.full(len(hem),np.inf)
    for name in ('sculpted last','saddle','rolled apron','hand roll'):
        mesh=Shape(first('Loafer   /   '+name+side))
        dist=np.array([mesh.tree.find_nearest(point)[3] for point in hem.tolist()])
        least=np.minimum(least,dist)
        del mesh
    cuff=Shape(first('Cuff   /   folded rib'+side))
    hand=vertices(first('Glove   /   continuous glove'+side).evaluated_get(dg))
    wrist=hand[hand[:,2]<803.]
    seam=min(cuff.tree.find_nearest(point)[3] for point in wrist.tolist())
    front=hem[hem[:,1]>15.]
    return dict(hem_to_shoe_min_mm=round(float(least.min()),3),
                hem_vertices_under_2mm=int(sum(least<2.)),
                hem_vertices_checked=len(hem),
                front_lift_mm=round(float(np.max(hem[:,2])-np.max(front[:,2])),2),
                glove_to_cuff_min_mm=round(float(seam),3))

def report(sc):
    charts={}
    for label in ['Shell   /   sewn jacket','Sleeve   /   racing line','Trousers   /   continuous fork']:
        for ob in sc.objects:
            if not ob.name.startswith(label):continue
            q=charts[ob.name]={}
            for key,live in [('control',False),('subdivision',True)]:q[key]=chart(ob,live)
            print('AUDIT',ob.name,q['subdivision']['relative_error_percent_p50_p95_p99'],flush=True)
    assert len(charts)==7
    facets=sum(len(ob.data.polygons) for ob in sc.objects if ob.type=='MESH' and not ob.hide_render)
    data=dict(file=Path(bpy.data.filepath).name,blender=bpy.app.version_string,
              neutral_pose=True,mesh_faces_before_modifiers=facets,
              fibres=int(sc['short fibres']),
              packed=[img.name for img in bpy.data.images if img.packed_file],
              grain=charts)
    offsets={}
    for sign in [1,-1]:
        side='L' if sign==1 else 'R'
        offsets[side]=distances(sign)
        print('FIT',side,offsets[side],flush=True)
    data['clearances']=offsets
    return data

if __name__=='__main__':
    assert bpy.context.scene.get('sewn shell')
    result=report(bpy.context.scene)
    if '--' in sys.argv:
        file=Path(sys.argv[-1]).resolve()
        if file.suffix!='.json':raise ValueError('Use a .json destination')
        file.parent.mkdir(exist_ok=True,parents=True)
        file.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
