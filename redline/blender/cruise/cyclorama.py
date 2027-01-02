"""Still proof studio. The shots all use the same figure and driving rig."""
from pathlib import Path
import math, hashlib, json
import bpy, numpy as np
from mathutils import Vector
from assemble import gpu
from anatomy import stage as scene_coords
from buck import coat
def light_sweep(t,inputs):
    # Match the paper behind the model to its floor. The same soft field
    # continues over the horizon in orthographic and perspective cameras.
    coord=t.nodes.new('ShaderNodeTexCoord');coord.location=(-1230,725)
    r=t.nodes.new('ShaderNodeVectorMath');r.operation='DISTANCE';r.location=(-1020,725)
    r.inputs[1].default_value=(.292,.224,0.)
    t.links.new(coord.outputs['Window'],r.inputs[0])
    s=t.nodes.new('ShaderNodeValToRGB');s.location=(-798,725)
    s.color_ramp.interpolation='EASE'
    a,b=s.color_ramp.elements
    a.position=.075;a.color=(.503,.387,.395,1)
    b.position=.967;b.color=(.297,.214,.239,1)
    t.links.new(r.outputs['Value'],s.inputs[0])
    for dest in inputs:t.links.new(s.outputs[0],dest)

def studio(sc):
    sc.render.engine='CYCLES'
    sc.cycles.device=gpu()
    # The cages are already dense. Keep at most one render subdivision
    # on any object so the study can be reopened on a 16 GB workstation.
    sc.render.use_simplify=True
    sc.render.simplify_subdivision=1
    sc.render.simplify_subdivision_render=1
    sc.cycles.max_bounces=6
    sc.cycles.diffuse_bounces=2
    sc.cycles.transparent_max_bounces=16
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.color_mode='RGB'
    sc.render.resolution_percentage=100
    sc.render.film_transparent=False
    sc.view_settings.exposure=-.58
    sc.cycles.seed=127
    sc.cycles.use_animated_seed=False
    room=bpy.data.collections.new('71   /   Sweep')
    sc.collection.children.link(room)
    def fill(label,xyz,power,w,h,target,color=(1.,.943,.936),gloss=False):
        ld=bpy.data.lights.new(label,type='AREA')
        ld.shape='RECTANGLE';ld.size=w;ld.size_y=h
        ld.color=color;ld.energy=power
        ob=bpy.data.objects.new(label,ld);room.objects.link(ob)
        ob.location=xyz
        ob.visible_glossy=gloss
        ob.rotation_euler=(Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    fill('Front bounce',(.417,.71,1.53),12.,1.31,1.15,(-.41,-.437,1.))
    fill('Leg softbox',(-1.053,.5,.48),9.,.73,.57,(-.31,-.14,.456))
    fill('Heel rim',(.745,-.83,.37),12.3,.32,.865,(-.36,-.2,.5),gloss=True)
    fill('Rail silk',(-1.53,-1.03,.837),8.4,.118,.956,(-.45,-.26,.65),gloss=True)
    fill('Footwell card',(-.24,-.06,.721),.65,.29,.15,(-.36,.39,.345),gloss=True)
    fill('Door • long silk',(-1.032,.59,1.338),6.47,.52,.985,(-.552,-.397,.944),color=(1.,.854,.797))
    fill('Sleeve • narrow rim',(-1.378,-.377,1.678),7.6,.23,1.16,(-.555,-.451,.881),color=(1.,.931,.847))
    fill('Toe • softbox',(.137,.784,.645),2.47,.204,.58,(-.27,.437,.371),color=(.95,.91,1.))
    world=bpy.data.worlds.new('Warm cyclorama')
    sc.world=world
    world.use_nodes=True
    t=world.node_tree
    sky=t.nodes.get('Background')
    sky.inputs[0].default_value=(.332,.307,.335,1)
    sky.inputs[1].default_value=.476
    base=(.418,.321,.332,1)
    back=t.nodes.new('ShaderNodeBackground')
    back.inputs[0].default_value=base
    light_sweep(t,[back.inputs[0]])
    ray=t.nodes.new('ShaderNodeLightPath')
    mix=t.nodes.new('ShaderNodeMixShader')
    t.links.new(ray.outputs['Is Camera Ray'],mix.inputs[0])
    t.links.new(sky.outputs[0],mix.inputs[1]);t.links.new(back.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes.get('World Output').inputs[0])
    mesh=bpy.data.meshes.new('Sweep')
    mesh.from_pydata([(-100.,-100.,.20844),(100.,-100.,.20844),(100.,100.,.20844),(-100.,100.,.20844)],[],[(0,1,2,3)])
    floor=bpy.data.objects.new('Sweep',mesh);room.objects.link(floor)
    mat=coat('Cyclorama',(.364,.287,.292),0.,.895)
    mat.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=base
    mat.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.19
    mesh.materials.append(mat)
    t=mat.node_tree
    n=t.nodes.new;link=t.links.new
    b=n('ShaderNodeEmission')
    b.inputs[0].default_value=base
    g=n('ShaderNodeNewGeometry')
    vec=n('ShaderNodeVectorMath');vec.operation='DISTANCE'
    vec.inputs[1].default_value=(-.36,-.18,.208)
    link(g.outputs['Position'],vec.inputs[0])
    fall=n('ShaderNodeMapRange');fall.interpolation_type='SMOOTHSTEP'
    fall.inputs[1].default_value=.535;fall.inputs[2].default_value=2.35
    link(vec.outputs['Value'],fall.inputs[0])
    # Soft ambient contact on the paper sweep. It should receive the
    # pedestal shadow but no specular rectangles from the automotive rig.
    occlusion=n('ShaderNodeAmbientOcclusion')
    occlusion.samples=8
    occlusion.inputs['Distance'].default_value=.382
    levels=n('ShaderNodeMapRange')
    levels.inputs[3].default_value=.115;levels.inputs[4].default_value=.986
    link(occlusion.outputs['AO'],levels.inputs[0])
    ambient=n('ShaderNodeEmission');ambient.inputs[0].default_value=base
    link(levels.outputs[0],ambient.inputs[1])
    light_sweep(t,[ambient.inputs[0],b.inputs[0]])
    mix=n('ShaderNodeMixShader')
    link(fall.outputs[0],mix.inputs[0])
    link(ambient.outputs[0],mix.inputs[1]);link(b.outputs[0],mix.inputs[2])
    link(mix.outputs[0],t.nodes.get('Material Output').inputs[0])

SHOTS={}
def camera_set(sc):
    cams=bpy.data.collections.new('72   /   Cameras')
    sc.collection.children.link(cams)
    for name,(yaw,pitch,ratio,centre,height,dist,clip) in SHOTS.items():
        lens=bpy.data.cameras.new('Study • '+name)
        camera=bpy.data.objects.new(lens.name,lens);cams.objects.link(camera)
        a,e=np.radians([yaw,pitch])
        v=Vector((-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
        camera.location=Vector(scene_coords(np.array(centre)))+v*((dist or 5100.)*.001)
        camera.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        lens.type='PERSP' if dist else 'ORTHO'
        lens.dof.use_dof=False;lens.sensor_fit='VERTICAL';lens.ortho_scale=height*.001
        if dist:lens.lens=lens.sensor_height*dist/height
        lens.clip_start=clip*.001;lens.clip_end=150.
        lens.display_size=.12;lens.passepartout_alpha=1.
        camera['aspect']=ratio
        camera['focus_mm']=list(centre)
        camera['azimuth']=yaw
        camera['elevation']=pitch

def view(sc,name,w):
    sc.camera=sc.objects['Study • '+name]
    sc.render.resolution_x=w
    sc.render.resolution_y=round(w/sc.camera['aspect'])
def fit(sc):
    """One sheet margin for every full-body view, including the pedal stand.
    Use exact bounds of the buck and a dense sample of the driver. Move
    only the camera on its image plane. Leave the subject fixed."""
    from anatomy import OUT,BIND
    pts=[]
    for i,e in enumerate(BIND):
        path=OUT/'panels'/(str(i)+'.npy')
        q=np.load(path)
        pts.append(scene_coords(q[::max(1,len(q)//1800)]))
    for c in sc.collection.children:
        if not c.name.startswith('70 '):continue
        for o in c.all_objects:
            a=np.empty((len(o.data.vertices),3),'f')
            o.data.vertices.foreach_get('co',a.ravel())
            pts.append(a)
    P=np.vstack(pts)
    for name in ['door','profile','front','rear','wheel','back','plan']:
        o=sc.objects['Study • '+name]
        B=np.array(o.rotation_euler.to_matrix())
        a=(P-np.array(o.location))@B
        ratio=o['aspect']
        persp=o.data.type=='PERSP'
        for _ in range(4):
            uv=a[:,:2]/(-a[:,2:3]) if persp else a[:,:2]
            span=uv.max(0)-uv.min(0)
            cent=uv.min(0)+.5*span
            d=cent*(-np.median(a[:,2]) if persp else 1.)
            o.location+=Vector(B[:,:2]@d)
            a[:,:2]-=d
        h=max(span[0]/ratio,span[1])/.9265
        if persp:o.data.lens=o.data.sensor_height/h
        else:o.data.ortho_scale=h

def show_rest(sc,buck):
    # Keep the two inspection states in one file. Hide the assembled
    # furniture in the neutral standing state. The floor follows the soles.
    for o in list(buck.objects):
        for f in (1,49):
            o.hide_render=o.hide_viewport=f==1
            o.keyframe_insert(data_path='hide_render',frame=f)
            o.keyframe_insert(data_path='hide_viewport',frame=f)
    floor=next(o for c in sc.collection.children if c.name.startswith('71 ') for o in c.objects if o.type=='MESH')
    for f in (1,49):
        floor.location.z=-.8475 if f==1 else 0.
        floor.keyframe_insert(data_path='location',frame=f)
    sc.frame_set(49)
    sc.cycles.samples=44
    sc.cycles.adaptive_threshold=.007
    sc.render.filepath='//renders/door.png'
    bpy.context.view_layer.update()
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type!='VIEW_3D':continue
            ar.spaces.active.region_3d.view_perspective='CAMERA'
            ar.spaces.active.region_3d.view_camera_zoom=6.
            ar.spaces.active.overlay.show_overlays=False
            ar.spaces.active.shading.color_type='MATERIAL'

def render(sc,folder,w,samples,names):
    sc.cycles.device=gpu()
    if samples<=17:sc.render.simplify_subdivision_render=0
    sc.cycles.samples=samples
    sc.cycles.adaptive_threshold=.02 if samples<24 else .006
    sc.render.use_persistent_data=True
    path=Path(folder).resolve()
    path.mkdir(parents=True,exist_ok=True)
    for name in names:
        f=1 if name in ('rest','standing') else 49
        if sc.frame_current!=f:sc.frame_set(f)
        view(sc,name,w)
        sc.render.filepath=str(path/(name+'.png'))
        print('RENDER',name,flush=True)
        bpy.ops.render.render(write_still=True)
