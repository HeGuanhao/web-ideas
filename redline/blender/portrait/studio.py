"""Portrait studio. Metres in Blender, millimetres in the sketch and camera tables."""
import bpy, math, os
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
WORK=P.parent/'scratch'/'portrait2'
WORK.mkdir(exist_ok=True, parents=True)
V=Vector
DETAIL=os.getenv('REDLINE_STUDY','0')=='1'
def pt(a):
    return V((a[0],-a[1],a[2]))*.001
def local(p):
    return np.array(p)*[1000.,-1000.,1000.]
def collection(name,parent=None):
    c=bpy.data.collections.new(name)
    (parent if parent!=None else bpy.context.scene.collection).children.link(c)
    return c
def flat(name,colour,rough=.48,spec=.30,metal=0.,coat=0.):
    if isinstance(colour,(float,int)): colour=(colour,)*3
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*colour,1)
    m.use_nodes=True
    s=m.node_tree.nodes['Principled BSDF']
    for label,val in [('Base Color',(*colour,1)),('Roughness',rough),('Specular IOR Level',spec),('Metallic',metal),('Coat Weight',coat)]:
        s.inputs[label].default_value=val
    return m
def setmat(o,m):
    o.data.materials.clear()
    o.data.materials.append(m)
def gpu():
    pref=bpy.context.preferences.addons['cycles'].preferences
    for dev in ['OPTIX','CUDA','HIP','METAL']:
        try:
            pref.compute_device_type=dev
            pref.refresh_devices()
            if any(d.type==dev for d in pref.devices):
                for d in pref.devices:d.use=d.type==dev
                return 'GPU'
        except TypeError: pass
    return 'CPU'
def setup(sc,samples=16,coloured=False):
    sc.render.engine='CYCLES'
    sc.cycles.device=gpu()
    sc.cycles.max_bounces=5
    sc.cycles.diffuse_bounces=2
    sc.cycles.glossy_bounces=2
    sc.cycles.transmission_bounces=4
    sc.cycles.transparent_max_bounces=8
    sc.cycles.samples=samples
    sc.cycles.use_denoising=True
    sc.cycles.adaptive_threshold=.017
    sc.cycles.use_preview_denoising=True
    sc.render.resolution_percentage=100
    sc.render.film_transparent=False
    sc.render.use_stamp=False
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.03
    w=bpy.data.worlds.new('Pearl  /  cyclorama')
    sc.world=w
    w.use_nodes=True
    n=w.node_tree.nodes; link=w.node_tree.links.new
    bg=n['Background']
    bg.inputs[1].default_value=1
    mix=n.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.30,.315,.355,1) if coloured else (.088,.088,.088,1)
    mix.inputs[2].default_value=(.20,.204,.224,1) if coloured else (.185,.185,.185,1)
    link(n.new('ShaderNodeLightPath').outputs[0],mix.inputs[0])
    # A broad light sweep on the seamless paper. It changes the background
    # only, while the diffuse environment stays uniform on the sculpt.
    tc=n.new('ShaderNodeTexCoord')
    distance=n.new('ShaderNodeVectorMath');distance.operation='DISTANCE'
    distance.inputs[1].default_value=(.38,.63,0.)
    link(tc.outputs['Window'],distance.inputs[0])
    falloff=n.new('ShaderNodeValToRGB')
    falloff.color_ramp.interpolation='EASE'
    a,b=falloff.color_ramp.elements
    a.position=.05;a.color=(.34,.34,.34,1)
    b.position=.837;b.color=(.142,.142,.142,1)
    link(distance.outputs['Value'],falloff.inputs['Fac'])
    link(falloff.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bg.inputs[0])
    tc.location=(-1050,-200);distance.location=(-820,-220)
    falloff.location=(-575,-140);mix.location=(-160,305)
    for node in n:
        if node.type=='LIGHT_PATH':node.location=(-557,440)
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    return sc
def light_rig(parent,target=(0,55,-25),clr=False):
    for key,pos,power,size,sy,col in [
      ('Upper left softbox',(-387,507,415),7.8,.467,.473,(1.,.914,.83)),
      ('Bounce',(435,480,95),1.47,.49,.47,(.78,.875,1.)),
      ('Strip',(320,-325,288),7.52,.21,.48,(1.,.91,.85)),
      ('Low card',(-78,400,-281),.17,.37,.26,(1.,.92,.85)),
      ('Eye light',(-79,502,107),.276,.075,.063,(1.,1.,1.)),
      ('Glint',(-244,482,77),.061,.038,.04,(1.,1.,1.)),
      ('Kicker',(-370,-186,86),3.34,.19,.36,(.86,.87,1.))]:
        if DETAIL:
            cfg={'Upper left softbox':((-336,535,391),7.72,.36,.485),
                 'Bounce':((440,405,153),1.12,.42,.43),
                 'Eye light':((-128,518,113),.30,.068,.051),
                 'Glint':((124,480,57),.058,.028,.031),
                 'Strip':((284,-331,293),6.38,.226,.523),
                 'Kicker':((-367,-187,78),2.69,.185,.473)}
            pos,power,size,sy=cfg.get(key,(pos,power,size,sy))
        l=bpy.data.lights.new(key,'AREA'); l.energy=power
        l.shape='RECTANGLE'; l.size=size; l.size_y=sy
        if key in ('Eye light','Glint'):l.shape='DISK'
        if clr:l.color=col
        o=bpy.data.objects.new(key,l); parent.objects.link(o)
        if key in ('Bounce','Low card'):o.visible_glossy=False
        o.location=pt(pos)
        o.rotation_euler=(pt(target)-o.location).to_track_quat('-Z','Y').to_euler()
    if DETAIL:
        # A narrow real reflector, kept below the upper rims in view of
        # both corneas. Keep the large key reflection for the tear film.
        l=bpy.data.lights.new('Low strip   /   eye return','AREA');l.energy=.026
        l.shape='RECTANGLE';l.size=.058;l.size_y=.027
        ob=bpy.data.objects.new(l.name,l);parent.objects.link(ob)
        ob.location=pt((-52,515,58))
        ob.rotation_euler=(pt((0,97,-.45))-ob.location).to_track_quat('-Z','Y').to_euler()

def cam(c,key,az,el=0.,target=(0,10,-28),width=260,ar=.8,dist=None,anchor=None):
    d=bpy.data.cameras.new(key)
    d.clip_start=.005;d.clip_end=100
    o=bpy.data.objects.new('CAM   /   '+key,d);c.objects.link(o)
    d.type='PERSP' if dist else 'ORTHO'
    d.sensor_fit='HORIZONTAL'
    d.ortho_scale=width*.001
    if dist:d.lens=36*dist/width
    a,b=map(math.radians,(az,el))
    v=V((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
    mat=Matrix.Translation(pt(target)+v*(dist or 1200)*.001)@(-v).to_track_quat('-Z','Y').to_matrix().to_4x4()
    o.matrix_world=(anchor@mat) if anchor is not None else mat
    o['width/height']=ar
    return o
def shoot(sc, camera, width, path, samples=None):
    sc.camera=camera
    sc.render.resolution_x=width
    sc.render.resolution_y=round(width/camera['width/height'])
    if samples is not None:sc.cycles.samples=samples
    path=Path(path).resolve()
    path.parent.mkdir(exist_ok=True,parents=True)
    sc.render.filepath=str(path)
    if path.suffix=='.webp':
        sc.render.image_settings.file_format='WEBP'
        sc.render.image_settings.quality=95
    else:sc.render.image_settings.file_format='PNG'
    bpy.context.window.scene=sc
    bpy.ops.render.render(write_still=True,scene=sc.name)
    print('PROOF',path,flush=True)
