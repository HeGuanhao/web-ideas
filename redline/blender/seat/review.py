"""Render observation plates from the actual animated driver.
Blender --background SOURCE.blend --python blender/seat/review.py -- folder width samples names...
The working scene is never saved. Hide the vehicle for all rays.
Light the entire seated actor, including the normally enclosed footwell.
"""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble import gpu

def studio(sc):
    sc.cycles.device=gpu()
    sc.cycles.max_bounces=4
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    sc.render.image_settings.file_format='PNG'
    sc.render.resolution_percentage=100
    sc.timeline_markers.clear()
    for col in sc.collection.children:
        if col.name.startswith('80'):
            col.hide_render=True
        if col.name.startswith('90'):
            for ob in col.all_objects:
                if ob.type=='MESH':ob.visible_camera=False
    def fill(label,xyz,power,w,h,target):
        ld=bpy.data.lights.new(label,type='AREA')
        ld.shape='RECTANGLE';ld.size=w;ld.size_y=h
        ld.color=(1.,.968,.966);ld.energy=power
        ob=bpy.data.objects.new(label,ld);sc.collection.objects.link(ob)
        ob.location=xyz
        ob.visible_glossy=False
        ob.rotation_euler=(Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    fill('Front bounce',(.417,.71,1.53),10.4,1.31,1.15,(-.41,-.437,1.))
    fill('Leg softbox',(-1.053,.5,.351),7.55,.73,.57,(-.31,-.14,.456))
    fill('Heel rim',(.645,-.65,.37),10.3,.32,.865,(-.36,-.2,.5))
    for label in ('Bounce   /   shoe','Wrist bounce'):
        if label in sc.objects:sc.objects[label].data.energy*=.27
    # A neutral sweep for camera rays. Don't use it to light the character.
    tree=sc.world.node_tree
    out=next(n for n in tree.nodes if n.type=='OUTPUT_WORLD')
    old=out.inputs[0].links[0].from_socket
    mix=tree.nodes.new('ShaderNodeMixShader')
    view=tree.nodes.new('ShaderNodeLightPath')
    tint=tree.nodes.new('ShaderNodeBackground')
    tint.inputs[0].default_value=(.341,.312,.319,1.)
    tint.inputs[1].default_value=.92
    tree.links.new(view.outputs['Is Camera Ray'],mix.inputs[0])
    tree.links.new(old,mix.inputs[1])
    tree.links.new(tint.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],out.inputs[0])

# Face in the forward-driving rest pose, neutral neck. Same long
# lens, centres, light and camera height for every facial observation.
FACE=((-0.351,-0.518,1.18),1.655,.374,.898)
# Orthographic inspection removes the magnification of the near hand.
BODY=((-0.405,-0.296,.962),0.,.832,1.25)
SEAT=((-0.409,-0.130,.813),0.,1.197,1.112)
SHOTS={
    'front':(270,5.,1.35,FACE),'turn':(270,42.5,1.35,FACE),
    'profile':(270,95.,1.35,FACE),'left':(270,-32.5,1.35,FACE),
    'front-body':(1,0.,2.,BODY),'turn-body':(1,39.,2.,BODY),
    'side-body':(1,90.,2.,BODY),'back-body':(1,155.,2.,BODY),
    'rest-body':(270,0.,2.,BODY),'rest-side':(270,90.,2.,BODY),
    'seat':(1,78.,3.,SEAT),'seat-front':(1,18.,3.,SEAT),
    'seat-back':(1,-143.,3.,SEAT),
}
def render(sc,folder,res,samples,shots,before_shot=None):
    path=Path(folder).resolve()
    path.mkdir(parents=True,exist_ok=True)
    studio(sc)
    sc.cycles.samples=int(samples)
    sc.cycles.adaptive_threshold=.02 if int(samples)<24 else .0072
    lens=bpy.data.cameras.new('Review')
    ob=bpy.data.objects.new('Review',lens)
    sc.collection.objects.link(ob)
    for tag in shots:
        frame,angle,pitch,(target,d,h,ratio)=SHOTS[tag]
        sc.frame_set(frame)
        if before_shot:before_shot(tag)
        sc.camera=ob
        a,e=math.radians(angle),math.radians(pitch)
        direction=Vector((-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
        pos=Vector(target)+direction*(d or 3.81)
        ob.location=pos
        ob.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
        lens.type='PERSP' if d else 'ORTHO'
        lens.dof.use_dof=False
        lens.sensor_fit='VERTICAL'
        lens.ortho_scale=h
        if d:lens.lens=lens.sensor_height*d/h
        sc.render.resolution_x=int(res)
        sc.render.resolution_y=round(int(res)/ratio)
        sc.render.filepath=str(path/(tag+'.png'))
        print('REVIEW',tag,flush=True)
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    folder,res,samples,*names=sys.argv[sys.argv.index('--')+1:]
    render(bpy.context.scene,folder,res,samples,names or list(SHOTS))
