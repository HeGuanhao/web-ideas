"""Bake the approved Cycles shaders in isolation, without studio lighting.
Uses the actual high-mesh coordinates, portrait attributes and unwrapped head.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy

def paint(size,items):
    scene=bpy.context.scene
    assert windows(scene)
    offmesh(scene)
    scene.frame_set(STILL)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    tmp=bpy.data.scenes.new('Transfer  •  CPU')
    tmp.render.engine='CYCLES'
    tmp.cycles.device='CPU'
    tmp.cycles.samples=1
    tmp.render.use_persistent_data=False
    tmp.render.bake.use_clear=True
    tmp.render.bake.use_selected_to_active=False
    tmp.render.bake.margin=20
    tmp.render.bake.margin_type='EXTEND'
    clones={}
    for i in items:
        o=scene.objects[BIND[i]['name']].evaluated_get(dg)
        me=bpy.data.meshes.new_from_object(o,preserve_all_data_layers=True,depsgraph=dg)
        a=bpy.data.objects.new(o.name+' / capture',me)
        tmp.collection.objects.link(a)
        a.matrix_world=o.matrix_world.copy()
        clones[i]=a
    bpy.context.window.scene=tmp
    for i,a in clones.items():
        me=a.data
        m=me.materials[0]
        tree=m.node_tree
        shader=tree.nodes.get('Principled BSDF')
        out=tree.nodes.get('Material Output')
        log(i,m.name,'UV',len(me.uv_layers),'attributes',[x.name for x in me.attributes][:30])
        a.select_set(True)
        bpy.context.view_layer.objects.active=a
        emit=tree.nodes.new('ShaderNodeEmission')
        prev=out.inputs[0].links[0].from_socket
        base=shader.inputs['Base Color']
        assert base.is_linked
        def channel(name):
            tree.links.new(emit.outputs[0],out.inputs[0])
            socket=shader.inputs[name]
            if socket.is_linked:tree.links.new(socket.links[0].from_socket,emit.inputs['Color'])
            else:
                for l in list(emit.inputs['Color'].links):tree.links.remove(l)
                value=socket.default_value
                emit.inputs['Color'].default_value=[value]*3+[1.] if isinstance(value,float) else value
        if i==0:
            node=tree.nodes.new('ShaderNodeTexImage')
            tree.nodes.active=node
            for name,kind,srgb in [('Base Color','EMIT',True),('Roughness','EMIT',False),('Normal','NORMAL',False)]:
                side=size if name!='Roughness' else max(512,size//2)
                path=LAB/(name.replace(' ','-')+'-'+str(size)+'.png')
                if kind=='NORMAL':tree.links.new(prev,out.inputs[0])
                else:channel(name)
                texture=bpy.data.images.new('Transfer',width=side,height=side,alpha=False,float_buffer=False,is_data=not srgb)
                texture.colorspace_settings.name='sRGB' if srgb else 'Non-Color'
                node.image=texture
                tree.nodes.active=node
                texture.filepath_raw=str(path)
                texture.file_format='PNG'
                log('Baking',name,side)
                result=bpy.ops.object.bake(type=kind,target='IMAGE_TEXTURES',normal_space='TANGENT')
                assert 'FINISHED' in result
                texture.save()
                node.image=None
                bpy.data.images.remove(texture)
            tree.nodes.remove(node)
        else:
            layer=me.color_attributes.new(name='Baked pigment',type='FLOAT_COLOR',domain='POINT')
            me.color_attributes.active_color=layer
            for name in ('Base Color','Emission Color'):
                channel(name)
                result=bpy.ops.object.bake(type='EMIT',target='VERTEX_COLORS')
                assert 'FINISHED' in result
                buf=np.empty((len(me.vertices),4),'f')
                layer.data.foreach_get('color',buf.ravel())
                np.save(LAB/f'eye-{i}-{name.split()[0]}.npy',buf[:,:3])
                log(i,name,np.percentile(buf[:,:3],[1,25,50,75,99]))
        tree.links.new(prev,out.inputs[0])
        tree.nodes.remove(emit)
        a.select_set(False)
        a.hide_render=True
if __name__=='__main__':
    size,*items=map(int,sys.argv[sys.argv.index('--')+1:])
    paint(size,items or [1,8,0])
