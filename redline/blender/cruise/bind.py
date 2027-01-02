"""Bind directly from driver-v2-standing-b-hands.blend. This file does not
read a seated body mesh. The stage coordinate change is a rigid 180° turn.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
from skin import follower
from assemble import exposed_wrist
import json
def mesh_bind(o,rig,w):
    for j,n in enumerate(NAMES):
        u=np.rint(w[:,j]*1024.).astype('i')
        if not u.any():continue
        g=o.vertex_groups.new(name=n)
        assert g.name==n
        ix=np.argsort(u,kind='stable')
        for ids in np.split(ix,np.flatnonzero(np.diff(u[ix]))+1):
            if u[ids[0]]:g.add(ids.tolist(),float(u[ids[0]])/1024.,'REPLACE')
    m=o.modifiers.new('01 • Bind   /   Standing B','ARMATURE')
    m.object=rig;m.use_bone_envelopes=False
    m.use_vertex_groups=True;m.use_deform_preserve_volume=False
    o.modifiers.move(len(o.modifiers)-1,0)

def thread_graph(indices,bases):
    # Identical per-point blend channels for thread curves and cloth.
    tree=bpy.data.node_groups.new('Bind • '+', '.join(NAMES[i] for i in indices),'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(kind,n,x,y):
        o=tree.nodes.new(kind);o.label=o.name=n
        o.location=(x,y);return o
    link=tree.links.new
    geo=node('NodeGroupInput','Source',-981,472).outputs[0]
    p=node('GeometryNodeInputPosition','Position',-935,244).outputs[0]
    result=None
    for j,i in enumerate(indices):
        y=50-367*j
        n=NAMES[i]
        ref=node('GeometryNodeObjectInfo','Joint '+n,-703,y);ref.transform_space='RELATIVE'
        ref.inputs['Object'].default_value=bases[i]
        v=node('FunctionNodeTransformPoint','Skin '+n,-492,y)
        link(p,v.inputs['Vector']);link(ref.outputs['Transform'],v.inputs['Transform'])
        w=node('GeometryNodeInputNamedAttribute','Weight '+n,-481,y-143)
        w.data_type='FLOAT';w.inputs['Name'].default_value='W '+n
        scaled=node('ShaderNodeVectorMath','Weight',-260,y);scaled.operation='SCALE'
        link(v.outputs[0],scaled.inputs[0]);link(w.outputs[0],scaled.inputs['Scale'])
        a=scaled.outputs[0]
        if result is not None:
            plus=node('ShaderNodeVectorMath','Sum',5+j*176,227);plus.operation='ADD'
            link(result,plus.inputs[0]);link(a,plus.inputs[1]);a=plus.outputs[0]
        result=a
    send=node('GeometryNodeSetPosition','Follow',len(indices)*176+44,398)
    link(geo,send.inputs[0]);link(result,send.inputs['Position'])
    link(send.outputs[0],node('NodeGroupOutput','Corrected',len(indices)*176+252,398).inputs[0])
    return tree

def skin_curve(ob,w,bases,groups):
    ids=tuple(int(v) for v in np.flatnonzero(w.max(0)>0.))
    for i in ids:
        a=ob.data.attributes.new('W '+NAMES[i],'FLOAT','POINT')
        a.data.foreach_set('value',w[:,i].astype('f'))
    if ids not in groups:groups[ids]=thread_graph(ids,bases)
    mod=ob.modifiers.new('01 • Bind   /   Stitching','NODES');mod.node_group=groups[ids]
    ob.modifiers.move(len(ob.modifiers)-1,0)
def save(path):
    f=Path(path).resolve()
    assert f!=Path(bpy.data.filepath).resolve()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True,relative_remap=False)
def setup():
    sc=bpy.context.scene
    assert 'relaxed hands' in sc['release']
    rig=build(sc)
    report=check(sc,rig)
    sc.frame_set(1)
    print('BIND standing',len(BIND),flush=True)
    for c in list(sc.collection.children):
        if c.name.startswith(('96','97','91')):
            sc.collection.children.unlink(c)
    keys={e['name'] for e in BIND}
    for o in list(sc.objects):
        if o.name not in keys and o.type in ('MESH','CURVES') and not o.name.startswith('Beauty mark'):
            o.hide_viewport=True;o.hide_render=True
    # Keep original skin references for object-space material sampling.
    followers=[follower(rig,n) for n in NAMES]
    graphs={}
    global_change=Matrix.Diagonal(Vector((-1.,-1.,1.,1.)))
    global_change.translation=point([0.,0.,0.])
    mark=sc.objects.get('Beauty mark  /  left')
    if mark:
        m=global_change@mark.matrix_world
        mark.parent=followers[4];mark.matrix_parent_inverse=Matrix.Identity(4);mark.matrix_basis=m
    for i,e in enumerate(BIND):
        k=e['group'];o=sc.objects[e['name']]
        if 1<k<7:
            # Strand groom, brow, lashes, skeleton of the glasses and eyes
            # are rigid in skull space. No vertex/curve resampling.
            target=global_change@o.matrix_world
            o.parent=followers[4];o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=target
            continue
        p=rest(i)
        if k==1:
            a=o.data.attributes.new('Portrait space','FLOAT_VECTOR','POINT')
            co=np.empty(p.shape,'f');o.data.vertices.foreach_get('co',co.ravel())
            a.data.foreach_set('vector',co.ravel())
        if i in (208,242):exposed_wrist(o)
        w=weights(p,k,e['name'])
        o.parent=None;o.matrix_world=Matrix.Identity(4)
        o.data.attributes['position'].data.foreach_set('vector',stage(p).astype('f').ravel())
        if e['kind']=='MESH':
            o.data.update();mesh_bind(o,rig,w)
        else:skin_curve(o,w,followers,graphs)
        if i in (0,109,167,208,276):print('BIND',i,e['name'],flush=True)
    from volume import helpers
    helpers(rig,mesh_bind)
    sc.name='B    /    Standing to seated'
    sc['release']='B • standing bind • four non-stretch IK chains'
    sc['landmarks']=json.dumps(report)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    return rig
if __name__=='__main__':
    target=sys.argv[sys.argv.index('--')+1]
    setup()
    save(target)
