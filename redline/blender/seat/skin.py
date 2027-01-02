"""Mesh and stitch binding for the editable four-chain rig.

Meshes get native vertex groups and an armature modifier. Hair-curves objects
cannot use those groups. For the sewing threads we read the very same pose
matrices in Geometry Nodes. No callbacks or Python drivers at playback.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Matrix
from skeleton import make,audit,RIG,names,FIX
from acting import score
from reference import entries,TMP
import limbs

def follower(rig,name):
    collection=rig.users_collection[0]
    o=bpy.data.objects.new('Seam basis   /   '+name,None)
    collection.objects.link(o)
    o.hide_render=True
    o.empty_display_size=.002
    o.hide_select=True
    o.hide_set(True)
    b=rig.data.bones[name]
    o.parent=rig;o.parent_type='BONE'
    o.parent_bone=name
    o.matrix_parent_inverse=(b.matrix_local@Matrix.Translation((0.,b.length,0.))).inverted()
    o.matrix_basis=Matrix.Identity(4)
    return o

def thread_tree(label,bases):
    tree=bpy.data.node_groups.new('B   /   Sewing • '+label,'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(kind,n,x,y):
        o=tree.nodes.new(kind)
        o.label=o.name=n
        o.location=(x,y)
        return o
    link=tree.links.new
    geom=node('NodeGroupInput','Seam',-130,505).outputs[0]
    pos=node('GeometryNodeInputPosition','Position',-968,365).outputs[0]
    weight=node('GeometryNodeInputNamedAttribute','Weights',-1010,-425)
    weight.data_type='FLOAT_VECTOR'
    weight.inputs['Name'].default_value='Seam weights'
    w=node('ShaderNodeSeparateXYZ','Channels',-816,-460)
    link(weight.outputs[0],w.inputs[0])
    result=None
    for j,ob in enumerate(bases):
        y=99-374*j
        ref=node('GeometryNodeObjectInfo','Basis '+str(j),-655,y)
        ref.transform_space='RELATIVE'
        ref.inputs['Object'].default_value=ob
        p=node('FunctionNodeTransformPoint','Move '+str(j),-393,y)
        link(pos,p.inputs['Vector'])
        link(ref.outputs['Transform'],p.inputs['Transform'])
        offset=node('ShaderNodeVectorMath','Delta '+str(j),-159,y)
        offset.operation='SUBTRACT'
        link(p.outputs[0],offset.inputs[0]);link(pos,offset.inputs[1])
        scale=node('ShaderNodeVectorMath','Blend '+str(j),53,y)
        scale.operation='SCALE'
        link(offset.outputs[0],scale.inputs[0]);link(w.outputs[j],scale.inputs['Scale'])
        a=scale.outputs[0]
        if result is not None:
            add=node('ShaderNodeVectorMath','Sum '+str(j),179+j*198,278)
            add.operation='ADD'
            link(result,add.inputs[0]);link(a,add.inputs[1])
            a=add.outputs[0]
        result=a
    send=node('GeometryNodeSetPosition','Pull thread',803,505)
    link(geom,send.inputs[0]);link(result,send.inputs['Offset'])
    link(send.outputs[0],node('NodeGroupOutput','Following seams',1013,505).inputs[0])
    return tree

def insert(ob,m):
    # Deform the cut panels before smoothing, thickness and bevels.
    i=sum(k.name.startswith('Performance') for k in ob.modifiers)
    ob.modifiers.move(len(ob.modifiers)-1,i)

def mesh_weights(ob,rig,index,weights):
    def group(name,values):
        if not values.any():return
        g=ob.vertex_groups.new(name=name)
        assert g.name==name
        order=np.argsort(values,kind='stable')
        for ids in np.split(order,np.flatnonzero(np.diff(values[order]))+1):
            v=values[ids[0]]
            if v:g.add(ids.tolist(),float(v)/1024.,'REPLACE')
    # Round the running sum so all four weights add up to exactly one.
    cum=np.rint(np.cumsum(weights,axis=1)*1024.).astype(np.int32)
    parts=np.diff(cum,axis=1,prepend=0)
    for i in np.unique(index):
        for n,raw in zip(names(i),parts.T):
            group(n,raw*(index==i))
    group(FIX,1024-cum[:,-1])
    mod=ob.modifiers.new('Planted limbs   /   LBS','ARMATURE')
    mod.object=rig
    mod.use_deform_preserve_volume=False
    mod.use_vertex_groups=True;mod.use_bone_envelopes=False
    insert(ob,mod)

def install(check=False):
    sc=bpy.context.scene
    if RIG in sc.objects:return sc.objects[RIG]
    assert sc.get('seated performance')
    action=score(sc['pose yaw'],sc['pose pitch'])
    rig=make(action)
    if check:audit(rig,action)
    lookup={}
    meshes=curves=0
    for e in entries():
        k=e['group']
        if k not in (8,10,11,12):continue
        ob=sc.objects[e['name']]
        assert np.allclose(np.array(ob.matrix_world),np.eye(4))
        p=np.load(TMP/'posed'/(e['key']+'.npy')).astype(float)
        idx,wt=limbs.bind(p,k)
        total=wt.sum(axis=1)
        if not np.any(total>1.e-5):continue
        # The rib cage and the arm are two weights on the same shoulder
        # cloth. Remove the transported share of the old trunk motion.
        if k==8:
            for ch in ('Rib cage','Rib arc','Respiration'):
                field=ob.data.attributes.get(ch)
                if field is None:continue
                vector=np.empty(p.shape,dtype='f')
                field.data.foreach_get('vector',vector.ravel())
                vector*=(1.-total[:,None])
                field.data.foreach_set('vector',vector.ravel())
        if ob.type=='MESH':
            mesh_weights(ob,rig,idx,wt)
            meshes+=1
        else:
            active=np.unique(idx[total>1.e-5])
            if len(active)!=1:raise ValueError((ob.name,'bipartite seam',active))
            i=int(active[0])
            if i not in lookup:
                lookup[i]=thread_tree(limbs.LABELS[i],[follower(rig,n) for n in names(i)])
            val=ob.data.attributes.new('Seam weights','FLOAT_VECTOR','POINT')
            val.data.foreach_set('vector',wt.astype('f').ravel())
            mod=ob.modifiers.new('Planted limbs   /   Sewing','NODES')
            mod.node_group=lookup[i]
            insert(ob,mod)
            curves+=1
    rig['surface_count']=meshes
    rig['seam_count']=curves
    rig['rest_mm']=limbs.LINKS.ravel().tolist()
    sc['planted limbs']='B • 4 two-link chains / no stretch'
    sc.frame_set(1)
    bpy.context.view_layer.update()
    print('SKIN',meshes,'panels and fittings,',curves,'seams.',flush=True)
    return rig

if __name__=='__main__':
    path=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    assert path!=Path(bpy.data.filepath).resolve()
    rig=install()
    for n in range(4):
        for name in names(n):
            target=bpy.data.objects.get('Seam basis   /   '+name)
            if not target:continue
            b=rig.pose.bones[name]
            assert np.allclose(np.array(target.matrix_world),np.array(b.matrix@b.bone.matrix_local.inverted()),atol=.000004),name
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
