"""Six fixed 60 degree stations on a circular studio. The subject never rotates."""
from math import sin,cos,radians,pi
import bpy, numpy as np
from mathutils import Vector
from finish import finish
ANGLES=(30,90,150,210,270,330)
CENTRE=(.106,.079,.621)
def collection(sc,title):
    c=bpy.data.collections.new(title)
    sc.collection.children.link(c)
    return c
def camera(col,label,centre,degree,radius,lens,up,aspect=1.89):
    a,b=radians(degree),radians(up)
    source=Vector(centre)+Vector((-sin(a)*cos(b),cos(a)*cos(b),sin(b)))*radius
    dst=Vector(centre)
    data=bpy.data.cameras.new(label);data.lens=lens;data.clip_start=.018;data.clip_end=150.
    obj=bpy.data.objects.new(label,data);col.objects.link(obj)
    obj.location=source
    obj.rotation_euler=(dst-source).to_track_quat('-Z','Y').to_euler()
    obj['azimuth']=float(degree)
    obj['aspect']=aspect
    data.display_size=.16
    data.passepartout_alpha=1.
    return obj
def aim(sc):
    c=collection(sc,'82   /   Orbit • 60°')
    for a in ANGLES:
        wide=camera(c,'Orbit %03d'%a,CENTRE,a,10.58,71.7,15.25)
        # Offset the sensor, not the subject, for the near bumper in perspective.
        wide.data.shift_x=-.049*sin(radians(2*a))
        wide.data.shift_y=-.008-.044*cos(radians(a))**2
        camera(c,'Driver %03d'%a,(-.308,-.345,1.033),a,4.04,74.,18.4,1.62)
    camera(c,'Controls',(-.047,.133,.646),203.,1.44,42.,43.,1.68)
    camera(c,'Cabinet',(.11,-.12,.564),239.,1.43,42.,46.,1.68)
    camera(c,'Focus',(-.326,-.316,1.01),54.,3.973,94.,6.2,1.57)
    sc.camera=sc.objects['Orbit 030']
    sc.render.resolution_x=2304;sc.render.resolution_y=1220
    sc.render.resolution_percentage=100
    sc.render.film_transparent=False
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.filepath='//../masters/previews/'
    sc.render.use_border=False;sc.render.use_crop_to_border=False
    sc.render.use_multiview=False;sc.render.use_motion_blur=False
    sc.render.use_simplify=False
    sc.cycles.samples=56;sc.cycles.max_bounces=7
    sc.cycles.glossy_bounces=3;sc.cycles.use_denoising=True
    sc.cycles.use_animated_seed=False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                if space.region_3d:
                    space.region_3d.view_perspective='CAMERA'
                    space.region_3d.view_camera_zoom=11.
                    space.region_3d.view_camera_offset=(0.,0.)
                    space.region_3d.view_distance=5.8
                    space.region_3d.view_location=CENTRE
                    space.camera=sc.camera
                space.shading.type='SOLID'
                space.shading.color_type='MATERIAL'
                space.shading.show_cavity=True
                space.shading.cavity_type='WORLD'

def lights(sc):
    col=collection(sc,'81   /   Turntable • lighting')
    for data in sc.objects:
        if data.type=='LIGHT':data.data.energy*=.766
    def area(name,at,target,size,watts,tint,gloss=True,diffuse=True):
        d=bpy.data.lights.new('Sweep • '+name,'AREA')
        d.shape='RECTANGLE';d.size,d.size_y=size
        d.color=tint;d.energy=watts
        o=bpy.data.objects.new(d.name,d)
        col.objects.link(o);o.location=at
        o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
        o.visible_glossy=gloss;o.visible_diffuse=diffuse
    for side in (-1,1):
        x=.106+side*3.5
        area('Side bounce',(x,.26,1.63),(.1,0.,.84),(5.89,.39),97.,(1.,.826,.742) if side<0 else (.796,.858,1.))
        area('Sill',(x*.9,.35,.57),(.1,.35,.51),(4.99,.123),16.,(1.,.215,.167),True,False)
        area('Arch',(x*.6,-.7,3.35),(.1,-.7,.57),(5.51,.432),78.,(.88,.931,1.),True,False)
        area('Skirt',(x*.56,side*2.,1.338),(.1,0.,.51),(1.4,2.18),22.,(1.,.921,.851),False)
        area('End return',(.093,side*4.2,1.83),(.093,side*.951,.68),(3.188,.43),62.,(1.,.806,.762))
        area('Kick',(side*2.673,-side*2.68,1.418),(.13,-side*.466,.83),(.311,2.483),43.,(1.,.78,.741),True,False)
    area('Roof',(.18,1.66,4.13),(.1,.3,.1),(4.,.792),79.,(.813,.863,1.))
    floor=finish('Bordeaux cyclorama',(.032,.006,.009),.411,.006,.0)
    # Curve an actual floor up into a wall outside the car's reflection.
    # Use height and distance in studio coordinates for a soft red horizon.
    g=floor.node_tree;link=g.links.new
    bs=g.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.087
    co=g.nodes.new('ShaderNodeNewGeometry');co.location=(-1180,194)
    distance=g.nodes.new('ShaderNodeVectorMath');distance.operation='DISTANCE';distance.location=(-960,202)
    distance.inputs[1].default_value=(.106,.079,0.)
    link(co.outputs['Position'],distance.inputs[0])
    span=g.nodes.new('ShaderNodeMath');span.operation='MULTIPLY'
    span.inputs[1].default_value=.106;span.location=(-746,205)
    link(distance.outputs[1],span.inputs[0])
    ramp=g.nodes.new('ShaderNodeValToRGB');ramp.location=(-479,222)
    low,high=ramp.color_ramp.elements
    low.color=(.022,.006,.008,1.);high.color=(.017,.002,.004,1.)
    for z,rgb in ((.225,(.023,.005,.009)),(.459,(.117,.008,.014)),(.588,(.28,.018,.029)),(.707,(.081,.004,.009)),(.823,(.017,.001,.004))):
        ramp.color_ramp.elements.new(z).color=(*rgb,1.)
    ramp.color_ramp.interpolation='B_SPLINE'
    link(span.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
    link(ramp.outputs[0],bs.inputs['Emission Color'])
    strength=g.nodes.new('ShaderNodeMapRange');strength.location=(-490,-87)
    for i,v in enumerate((.234,.597,0.,.72)):strength.inputs[i+1].default_value=v
    link(span.outputs[0],strength.inputs[0]);link(strength.outputs[0],bs.inputs['Emission Strength'])
    levels=[(.005,0.),(2.94,0.),(4.87,0.)]+[(5.+2.66*sin(t),2.66*(1.-cos(t))) for t in np.linspace(0.,pi/2,43)]+[(7.66,8.)]
    v=[];t=[];n=256
    for i,(r,h) in enumerate(levels):
        for j in range(n):
            a=2.*pi*j/n
            v.append((.106+r*cos(a),.079+r*sin(a),-.0462+h))
            if i:
                b=(i-1)*n+j;d=(i-1)*n+(j+1)%n
                t.append((b,b+n,d+n,d))
    t.append(tuple(range(n)))
    data=bpy.data.meshes.new('Sweep • studio surface')
    data.from_pydata(v,[],t);data.update();data.materials.append(floor)
    data.polygons.foreach_set('use_smooth',np.ones(len(t),bool))
    ob=bpy.data.objects.new(data.name,data);col.objects.link(ob)
    # Let orbital cameras see into the sound stage from outside the cyclorama.
    geom=g.nodes.new('ShaderNodeBsdfTransparent');geom.location=(252,-363)
    output=g.nodes.get('Material Output');output.location=(835,122)
    outer=g.nodes.new('ShaderNodeMixShader');outer.location=(585,144)
    link(co.outputs['Backfacing'],outer.inputs[0]);link(bs.outputs[0],outer.inputs[1])
    link(geom.outputs[0],outer.inputs[2]);link(outer.outputs[0],output.inputs[0])
    ob.show_transparent=True
    floor.use_backface_culling=True
    ob.hide_set(True)
