"""Permanent pose targets in each panel's bind space.
The correction is upstream of the armature. The same order applies to every
row of stitches, including trim on the trouser and leather wristband.
No runtime scripting or auto-execution is required in a delivered .blend.
"""
import bpy
import numpy as np
from armature import SEATED
FIELD='At wheel  /  Pre-skin delta'
STITCH='00   /   Fit before skin'
def weight(socket,prop):
    for f,val in ((1,0.),(SEATED,1.)):
        setattr(socket,prop,val)
        socket.keyframe_insert(data_path=prop,frame=f)
def stitch_graph():
    exists=bpy.data.node_groups.get(STITCH)
    if exists:return exists
    ng=bpy.data.node_groups.new(STITCH,'GeometryNodeTree')
    ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(kind,name,x,y):
        a=ng.nodes.new(kind);a.name=a.label=name;a.location=x,y;return a
    link=ng.links.new
    tab=node('GeometryNodeInputNamedAttribute','Tailored push',-510,53)
    tab.data_type='FLOAT_VECTOR';tab.inputs['Name'].default_value=FIELD
    scale=node('ShaderNodeVectorMath','Seated fit',-280,45)
    scale.operation='SCALE'
    link(tab.outputs['Attribute'],scale.inputs[0])
    weight(scale.inputs['Scale'],'default_value')
    geo=node('GeometryNodeSetPosition','Sew',46,209)
    link(node('NodeGroupInput','Standing',-512,258).outputs[0],geo.inputs[0])
    link(scale.outputs[0],geo.inputs['Offset'])
    link(geo.outputs[0],node('NodeGroupOutput','To rig',306,224).inputs[0])
    return ng
def correct(ob,data,label='49  /  At wheel'):
    base=np.empty_like(data)
    ob.data.attributes['position'].data.foreach_get('vector',base.ravel())
    if not np.isfinite(data).all() or not len(data):
        raise ValueError(ob.name)
    delta=data-base
    if np.max(np.abs(delta))<.00000032:return
    if ob.type=='MESH':
        if not ob.data.shape_keys:ob.shape_key_add(name='01  /  Standing B',from_mix=False)
        key=ob.shape_key_add(name=label,from_mix=False)
        key.data.foreach_set('co',data.ravel())
        weight(key,'value')
        ob.data.update()
    elif ob.type=='CURVES':
        attr=ob.data.attributes.new(FIELD,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',delta.ravel())
        mod=ob.modifiers.new(STITCH,'NODES')
        mod.node_group=stitch_graph()
        ob.modifiers.move(len(ob.modifiers)-1,0)
    else:raise RuntimeError(ob.type)
    ob.data.update_tag()
