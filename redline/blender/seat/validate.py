"""Test the stored, self-contained turn rig in a fresh Blender process."""
from pathlib import Path
import sys,math,bpy,numpy as np
from mathutils import Vector
sc=bpy.context.scene
def audit():
    print('SCENE',sc.name,sc['release'],sc.frame_start,sc.frame_end,sc.render.fps)
    print('LOOK',sc.view_settings.view_transform,sc.view_settings.look,sc.view_settings.exposure,sc.world.name)
    for o in sc.objects:
        if o.type=='LIGHT':
            print('LIGHT',o.name,o.data.energy,round(o.data.size,3),np.array(o.location).round(2))
        if o.name.startswith('Studio'):print('SET',o.name,o.hide_render)
    for m in bpy.data.materials:
        if not m.users or not m.node_tree:continue
        n=m.node_tree.nodes
        p=n.get('Principled BSDF')
        base=p.inputs['Base Color'] if p else None
        bs=base.links[0].from_node.name if base and base.is_linked else (np.array(base.default_value[:3]).round(4).tolist() if base else 'none')
        active=[k.name for k in n if k.type.startswith('BSDF') or k.type=='EMISSION']
        print('MAT',m.name,'--',bs,active)
        if m.name.startswith(('01 ','02 ','06 ')) and len(n)>6:
            print('    nodes', [k.name for k in n if k.type not in ('MATH','VECT_MATH','TEX_COORD','OUTPUT_MATERIAL','BSDF_PRINCIPLED')][:32])
    for m in bpy.data.images:
        if m.source=='FILE':print('IMAGE',m.name,bool(m.packed_file),m.size[:],m.users)
    print('WORLD',[(n.name,[str(s.default_value) for s in n.inputs if hasattr(s,'default_value') and not s.is_linked]) for n in sc.world.node_tree.nodes])
def verify():
    arm=bpy.data.objects['B   /   Shoulder and head']
    ctrl=next(o for o in sc.objects if o.name.startswith('Look  /'))
    face=next(o for o in sc.objects if o.type=='MESH' and o.data.attributes.get('Portrait space'))
    assert face.vertex_groups.get('Skull') and face.vertex_groups.get('Collar')
    assert face.data.shape_keys and len(face.data.shape_keys.key_blocks)>1
    assert any(m.type=='ARMATURE' and m.object==arm for m in face.modifiers)
    assert sc.frame_end>=264 and len(sc.timeline_markers)>=16
    assert sc.render.fps==24
    assert not bpy.data.libraries
    for im in bpy.data.images:
        if im.source=='FILE' and im.users:assert im.packed_file,im.name
    assert not [o for o in sc.objects if o.type=='CURVES' and not o.hide_render and o.parent!=ctrl and o.users_collection[0].name.startswith('06')]
    src=np.empty((len(face.data.vertices),3),'f')
    face.data.vertices.foreach_get('co',src.ravel())
    lower=np.empty(len(src))
    idx=face.vertex_groups['Skull'].index
    for i,vert in enumerate(face.data.vertices):
        lower[i]=next((w.weight for w in vert.groups if w.group==idx),0.)
    assert lower.min()==0. and lower.max()==1. and np.any((lower>0)&(lower<1.))
    topo=np.asarray(face.matrix_world)
    neutral=src@topo[:3,:3].T+topo[:3,3]
    shapes=[]
    for key in list(face.data.shape_keys.key_blocks)[1:]:
        delta=np.empty_like(src)
        key.data.foreach_get('co',delta.ravel())
        shapes.append((key,(delta-src)@topo[:3,:3].T))
    marker=bpy.data.objects['Beauty mark  /  left']
    assert marker.parent==ctrl
    skinned=next(m for m in face.modifiers if m.type=='ARMATURE')
    for m in face.modifiers:m.show_viewport=m==skinned
    for frame in (1,25,52,76,95,133,169,194,246,264):
        sc.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        actual=face.evaluated_get(dg).data
        world=np.empty_like(src)
        assert len(actual.vertices)==len(src)
        actual.vertices.foreach_get('co',world.ravel())
        world=world@topo[:3,:3].T+topo[:3,3]
        expected=np.asarray(ctrl.matrix_world@marker.matrix_parent_inverse)
        expression=neutral+sum(key.value*d for key,d in shapes)
        delta=world-(expression@expected[:3,:3].T+expected[:3,3])
        top=np.percentile(np.linalg.norm(delta[lower>.999],axis=1),90)*1000.
        bottom=np.linalg.norm((expression-world)[lower<.001],axis=1).max()*1000.
        spot=np.linalg.norm(world-np.asarray(marker.matrix_world.translation),axis=1).min()*1000.
        print('CHECK',frame,np.degrees(ctrl.rotation_euler[:]).round(2),'mm',round(top,5),round(bottom,5),round(spot,5))
        assert np.all(np.isfinite(world)) and top<.04 and bottom<.02 and spot<2.
    print('RIG OK')
if __name__=='__main__':
    if '--list' in sys.argv:audit()
    verify()
