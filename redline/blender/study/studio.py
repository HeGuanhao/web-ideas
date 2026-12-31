"""Build the editable Blender maquette and render stills from the saved cameras.
Run with Blender --background --factory-startup --python-exit-code 1 -P blender/study/studio.py -- ...
"""
import sys, argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PROJECT=BASE.parent
sys.path.insert(0,str(HERE))
from meshkit import *
from sculpture import sculpt

def parse():
    ap=argparse.ArgumentParser()
    ap.add_argument('--stage',choices=('face','look','body','cockpit'),default='cockpit')
    ap.add_argument('--tag',default='proof')
    ap.add_argument('--views',default='front,three,profile')
    ap.add_argument('--size',type=int,default=600)
    ap.add_argument('--samples',type=int,default=6)
    ap.add_argument('--save',action='store_true')
    ap.add_argument('--publish',action='store_true')
    ap.add_argument('--cpu',action='store_true')
    ap.add_argument('--plain',action='store_true')
    ap.add_argument('--webp',action='store_true',help='Save compact additional review stills')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not args.tag.replace('_','').replace('-','').isalnum():
        ap.error('Short tag required')
    return args

def gpu():
    pref=bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX','CUDA','HIP','METAL'):
        try:
            pref.compute_device_type=backend
            pref.refresh_devices()
            if any(d.type==backend for d in pref.devices):
                for d in pref.devices:
                    d.use=d.type==backend
                print('Rendering with',backend)
                return True
        except TypeError:
            continue
    return False

def setup(sc,opt,dev):
    sc.render.engine='CYCLES'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.cycles.device='GPU' if dev else 'CPU'
    sc.cycles.samples=opt.samples
    sc.cycles.preview_samples=16
    sc.cycles.max_bounces=4
    sc.cycles.transmission_bounces=3
    sc.cycles.diffuse_bounces=2
    sc.cycles.glossy_bounces=2
    sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.019 if opt.publish else .055
    sc.render.resolution_percentage=100
    sc.render.film_transparent=False
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.compression=25
    sc.render.use_persistent_data=True
    sc.render.filter_size=1.23
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=0
    world=bpy.data.worlds.new('Porcelain cyc  /  '+sc.name)
    sc.world=world
    world.use_nodes=True
    nt=world.node_tree
    nodes=nt.nodes
    lk=nt.links.new
    env=nodes['Background']
    env.inputs[0].default_value=(.84,.88,.97,1)
    env.inputs[1].default_value=.124 if 'Seated' in sc.name else .153
    back=nodes.new('ShaderNodeBackground')
    bkg=nodes.new('ShaderNodeTexCoord')
    bkg.location=(-1110,10)
    distance=nodes.new('ShaderNodeVectorMath')
    distance.operation='DISTANCE'
    distance.location=(-920,10)
    car='Seated' in sc.name
    distance.inputs[1].default_value=(.386 if car else .427,.546,0)
    curve=nodes.new('ShaderNodeValToRGB')
    curve.location=(-722,10)
    curve.color_ramp.interpolation='EASE'
    for i,(x,v) in enumerate([(0,.156 if car else .253),(.775,.025 if car else .041)]):
        curve.color_ramp.elements[i].position=x
        curve.color_ramp.elements[i].color=(v,v,v,1)
    lk(bkg.outputs['Window'],distance.inputs[0])
    lk(distance.outputs['Value'],curve.inputs[0])
    lk(curve.outputs[0],back.inputs[0])
    bkg.label='Screen coordinates'
    curve.label='Neutral sweep  /  camera rays only'
    back.inputs[1].default_value=.78
    mix=nodes.new('ShaderNodeMixShader')
    light=nodes.new('ShaderNodeLightPath')
    lk(light.outputs['Is Camera Ray'],mix.inputs[0])
    lk(env.outputs[0],mix.inputs[1])
    lk(back.outputs[0],mix.inputs[2])
    lk(mix.outputs[0],nodes['World Output'].inputs[0])
    env.location=(-360,100)
    light.location=(-676,450)
    back.location=(-360,-50)
    mix.location=(-100,150)
    nodes['World Output'].location=(150,150)

def turn(o,target):
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()

def softboxes(col,mat,car=False):
    for name,location,size,energy,colr in [
        ('North window',(-.53,-.64,.75),1.255,24.29,(1.,.962,.914)),
        ('Bounce card',(.49,-.61,.14),.72,3.96,(.925,.955,1)),
        ('Shoulder edge',(.47,.29,.49),.33,16.25,(.935,.964,1)),
        ('Top strip',(-.21,.34,.63),.46,6.1,(1,.988,.958))]:
        light=bpy.data.lights.new(name,'AREA')
        light.shape='DISK'
        light.size=size
        if car:
            energy={'North window':19.45,'Bounce card':3.11,'Shoulder edge':19.2,'Top strip':6.8}[name]
            if name=='North window':
                location=(-.61,-.56,.75)
                light.size=.58
        light.energy=energy
        light.color=colr
        obj=bpy.data.objects.new(name,light)
        col.objects.link(obj)
        obj.location=mat@V(location)
        turn(obj,mat@V((0,0,-.045)))
        obj.hide_set(True)

CAM={}
def camera(col,key,az,el,target,scale,ratio=.8,mat=Matrix.Identity(4),dist=None,roll=0):
    cam=bpy.data.cameras.new(key)
    caption={'front':'0° 正面','three':'40° 四分之三','profile':'90° 侧面',
             'hero':'低机位肖像','close':'驾驶位近景','seat':'驾驶位双手',
             'pose':'双手与转向盘','car':'人车比例','carRear':'车尾视角'}
    if key in caption:
        cam['view']=caption[key]
    cam['aspect_width_over_height']=ratio
    cam['azimuth_deg']=az
    cam['elevation_deg']=el
    cam.clip_start=.004
    cam.clip_end=100
    cam.display_size=.08
    cam.passepartout_alpha=.94
    cam.sensor_fit='HORIZONTAL'
    if dist:
        cam.type='PERSP'
        cam.lens=36*dist/scale
    else:
        dist=1.4
        cam.type='ORTHO'
        cam.ortho_scale=scale
    az,el=radians(az),radians(el)
    dst=mat@xyz(target)
    o=bpy.data.objects.new('CAM   /   '+key,cam)
    col.objects.link(o)
    o.location=dst+mat.to_3x3()@V((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))*dist
    turn(o,dst)
    if roll:
        o.rotation_euler.rotate_axis('Z',radians(roll))
    o.hide_set(True)
    CAM[key]=(bpy.context.scene,o,ratio)
    return o

def seat_reference(sc):
    ref=collection('80   Reference  •  redline-blockout.glb',sc.collection,6)
    old=collection('89   Original Pilot  •  hidden',sc.collection,1)
    bpy.ops.import_scene.gltf(filepath=str(PROJECT/'models'/'redline-blockout.glb'))
    bpy.context.view_layer.update()
    pilot=bpy.data.objects['Pilot']
    car=bpy.data.objects['Roadster']
    head=bpy.data.objects['Head']
    wheel=bpy.data.objects['Walnut_001'].parent
    pose=head.matrix_world.translation.copy()
    original=set([pilot]+list(pilot.children_recursive))
    pts=[ob.matrix_world@v.co for ob in car.children_recursive if ob.type=='MESH' for v in ob.data.vertices]
    ext=tuple(round((max(p[i] for p in pts)-min(p[i] for p in pts))*1000,2) for i in range(3))
    assert abs(ext[1]-4665.15)<.1 and abs(ext[0]-1949.94)<.1
    sc['ref_xyz_mm']=ext
    sc['ref_head_mm']=tuple(pose*1000)
    sc['ref_steering_mm']=tuple(wheel.matrix_world.translation*1000)
    print('REFERENCE mm',ext,sc['ref_head_mm'][:],sc['ref_steering_mm'][:])
    for ob in [car]+list(car.children_recursive):
        for co in list(ob.users_collection):
            co.objects.unlink(ob)
        (old if ob in original else ref).objects.link(ob)
        ob.hide_select=True
        if ob.type=='EMPTY':
            ob.empty_display_size=.002
        if ob.type=='MESH' and ob not in original:
            k=ob.data.materials[0].name
            choice={'Windscreen':'glass','Walnut':'rim','Oxblood leather':'seat','Polished nickel':'alloy',
                    'Brushed steel':'soft','Vermilion enamel':'trim','Ivory':'light','Black rubber':'rubber',
                    'Carbon':'slate','Fluted lens':'bright'}.get(k,'vehicle')
            if choice=='glass':
                ob.hide_set(True)   # Keep the cockpit clear in Solid view.
            ob.material_slots[0].link='OBJECT'
            ob.material_slots[0].material=MAT[choice]
    old.hide_render=True
    old.hide_viewport=True
    # The pose is defined from the imported rest landmarks. No new geometry is parented to Pilot.
    T=Matrix.Translation(pose)@Matrix.Rotation(pi,4,'Z')
    controls=T.inverted()@wheel.matrix_world
    return T,controls,ref

def add_instance(col,c,name,transform):
    ob=empty(name,col)
    ob.instance_type='COLLECTION'
    ob.instance_collection=c
    ob.matrix_world=transform
    return ob

def portrait(opt,dev):
    sc=bpy.context.scene
    sc.name='01   /   Portrait'
    setup(sc,opt,dev)
    hd=collection('10   HEAD   /   editable',sc.collection,4)
    body=collection('20   JACKET   /   editable',sc.collection,5)
    details=collection('11   Face accents + silhouette',hd,4)
    face,orn=sculpt(hd,details)
    if opt.stage!='face':
        from coiffure import build_look
        build_look(details,face)
    if opt.stage in ('body','cockpit'):
        from tailoring import torso
        torso(body)
    lights=collection('90   Softboxes',sc.collection,2)
    softboxes(lights,Matrix.Identity(4))
    cams=collection('91   Portrait cameras',sc.collection,4)
    sc['eye_line_mm']=0.
    scale=.269 if opt.stage=='face' else .368
    z=-6 if opt.stage=='face' else -31
    for key,ang in [('front',0),('three',40),('profile',90),('other',-52),('back',157),('rear',180)]:
        camera(cams,key,ang,0,(0,18,z),scale,.855)
    camera(cams,'hero',30,-8,(0,25,-11),.357,ratio=.87,roll=-6)
    camera(cams,'high',-32,22,(0,9,-1),.368)
    camera(cams,'low',51,-18,(0,9,-5),.368)
    camera(cams,'eyes',17,0,(0,88,-4),.205,1.84)
    camera(cams,'ear',72,0,(72,-2,-20),.106,.88)
    camera(cams,'mouth',33,-9,(0,87,-63),.142,1.35)
    camera(cams,'jacket',24,4,(0,0,-170),.64,1.0)
    camera(cams,'back_seam',148,8,(0,0,-166),.64,1.0)
    camera(cams,'collar',33,7,(12,44,-161),.282,1.6)
    camera(cams,'shoulder',68,29,(148,-14,-215),.367,1.33)
    camera(cams,'neck',75,-19,(36,0,-95),.284,1.5)
    return sc,hd,body,face

def fitting_skin(face,mount,T,R):
    # The seated view is a linked copy of the same cage. Counter-rotate only
    # the shirt end of the neck. This is a static fitting aid, with no rig.
    posed=face.copy()
    posed.name='Driver   /   Skin • shares portrait cage'
    mount.objects.link(posed)
    posed.matrix_world=T@R
    graph=bpy.data.node_groups.new('Static fitting  /  keep collar in place','GeometryNodeTree')
    graph.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    graph.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(kind,x,y):
        n=graph.nodes.new(kind)
        n.location=(x,y)
        return n
    link=graph.links.new
    input_node=node('NodeGroupInput',-680,280)
    position=node('GeometryNodeInputPosition',-680,-100)
    weight=node('GeometryNodeInputNamedAttribute',-680,100)
    weight.data_type='FLOAT'
    weight.inputs['Name'].default_value='Clavicle falloff'
    turn=node('ShaderNodeVectorRotate',-460,-150)
    turn.rotation_type='EULER_XYZ'
    turn.invert=True
    turn.inputs['Rotation'].default_value=R.to_euler()
    mix=node('ShaderNodeMix',-170,85)
    mix.data_type='VECTOR'
    set_pos=node('GeometryNodeSetPosition',140,270)
    output=node('NodeGroupOutput',380,270)
    link(position.outputs[0],turn.inputs['Vector'])
    link(weight.outputs[0],mix.inputs[0])
    link(position.outputs[0],mix.inputs[4])
    link(turn.outputs[0],mix.inputs[5])
    link(input_node.outputs[0],set_pos.inputs['Geometry'])
    link(mix.outputs[1],set_pos.inputs['Position'])
    link(set_pos.outputs[0],output.inputs[0])
    md=posed.modifiers.new('Seated neck  /  static preview','NODES')
    md.node_group=graph
    posed.modifiers.move(len(posed.modifiers)-1,0)
    return posed

def seated(opt,dev,head,body,face):
    sc=bpy.data.scenes.new('02   /   Seated')
    bpy.context.window.scene=sc
    setup(sc,opt,dev)
    T,wheel,ref=seat_reference(sc)
    mount=collection('10   Pilot   /   linked from portrait',sc.collection,4)
    R=Matrix.Rotation(radians(37.25),4,'Z')@Matrix.Rotation(radians(-5.9),4,'Y')@Matrix.Rotation(radians(-4.55),4,'X')
    detail=next(c for c in head.children if c.name.startswith('11   Face'))
    add_instance(mount,detail,'Driver   /   Head',T@R)
    fitting_skin(face,mount,T,R)
    add_instance(mount,body,'Driver   /   Torso',T)
    if opt.stage=='cockpit':
        from tailoring import arms
        sleeves=collection('30   Arms + gloves   /   editable',sc.collection,5)
        arms(sleeves,wheel)
        # Keep **all** edit cages together in the fitting room. The car scene
        # uses the exact same forearms on the original measured datum.
        sc.collection.children.unlink(sleeves)
        add_instance(mount,sleeves,'Driver   /   Forearms',T)
    softboxes(collection('90   Softboxes  •  car',sc.collection,2),T@R,True)
    cams=collection('91   Vehicle cameras',sc.collection,4)
    camera(cams,'seat',74,1.8,(0,154,-107),1.063,16/9,T,dist=2.091,roll=2.16)
    camera(cams,'close',69.3,-1.94,(0,108,-62),.844,16/9,T,dist=1.5,roll=-3.2)
    camera(cams,'grip',14,32,(0,270,-180),.68,1.6,T,dist=.9)
    camera(cams,'wheel',156,37,(0,312,-230),.60,1.52,T,dist=.67)
    camera(cams,'wrist',76,23,(163,356,-168),.276,1.35,T,dist=.53)
    camera(cams,'fit',90,0,(-7,137,-195),.992,1.2,T)
    camera(cams,'overhead',9,73,(0,115,-169),.99,1.15,T,dist=1.35)
    return sc

def scale_stage(col):
    # A neutral floor and two large strips are used only in the scale stills.
    grey=clay('Scale cyclorama',.129,.66)
    sweep=[(-11500,0),(2600,0)]
    sweep+=[(2600+3000*sin(a),3000-3000*cos(a)) for a in [i*pi/48 for i in range(1,25)]]
    sweep.append((5600,10000))
    floor=loft('Floor   /   contact',col,[[(x,19500,z),(x,-19500,z)] for x,z in sweep],grey,0,wrap=False,normal=(0,0,1))
    floor.hide_select=True
    for name,loc,w,h,pow in [('High strip',(-2.6,2.15,4.6),4.86,1.76,385),('Rim strip',(2.2,-1.8,3.3),4.4,1.29,452),
                                 ('Side card',(-3.9,-4.1,2.5),3.2,1.84,220)]:
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.shape='RECTANGLE'
        lamp.size=w
        lamp.size_y=h
        lamp.energy=pow
        o=bpy.data.objects.new(name,lamp)
        col.objects.link(o)
        o.location=V(loc)
        turn(o,V((0,0,.435)))
        o.hide_set(True)

def scale_room(car,opt,dev):
    sc=bpy.data.scenes.new('04   /   Scale')
    bpy.context.window.scene=sc
    setup(sc,opt,dev)
    for col in car.collection.children:
        if col.name.startswith(('10   Pilot','80   Reference')):
            sc.collection.children.link(col)
    T=bpy.data.objects['Driver   /   Torso'].matrix_world.copy()
    face=bpy.data.objects['Driver   /   Head'].matrix_world.copy()
    fill=collection('90   Portrait fill',sc.collection,2)
    softboxes(fill,face,True)
    for o in fill.objects:
        o.data.energy*=.36
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.124
    scale_stage(collection('92   Scale studio',sc.collection,2))
    cams=collection('91   Scale cameras',sc.collection,4)
    camera(cams,'car',62,5,(-376,525,-587),5.7,2.1,T,dist=8.4)
    camera(cams,'carRear',132,8.2,(-255,332,-565),5.63,2.1,T,dist=7.92)
    select_camera('car',1890)
    return sc

def pose(opt,dev,head,body):
    # A third scene keeps the grip and all garment seams accessible without a door or dash in front.
    sc=bpy.data.scenes.new('03   /   Driver + wheel')
    bpy.context.window.scene=sc
    setup(sc,opt,dev)
    mount=collection('10   Study  /  driver',sc.collection,4)
    T=bpy.data.objects['Driver   /   Torso'].matrix_world.copy()
    mount.children.link(head)
    mount.children.link(body)
    arm=next(c for c in bpy.data.collections if c.name.startswith('30   Arms'))
    mount.children.link(arm)
    rim=collection('80   Steering reference',sc.collection,6)
    for original in bpy.data.objects['Walnut_001'].parent.children_recursive:
        if original.type!='MESH':
            continue
        ob=original.copy()
        ob.parent=None
        rim.objects.link(ob)
        ob.matrix_world=T.inverted()@original.matrix_world
    softboxes(collection('90   Fitting room',sc.collection,2),Matrix.Translation((0,-.15,-.11)))
    cams=collection('91   Fitting cameras',sc.collection,4)
    camera(cams,'pose',40,9,(0,100,-177),.862,1.13)
    camera(cams,'straight',0,0,(0,0,-173),.702,1)
    camera(cams,'reach',90,0,(0,120,-177),.809,1.16)
    camera(cams,'chest',15,3,(0,0,-221),.677,1.23)
    camera(cams,'backjacket',182,9,(0,-24,-250),.713,1.23)
    camera(cams,'underarm',46,-37,(165,61,-318),.337,1.21)
    camera(cams,'poseBack',-135,21,(0,105,-190),.886,1.18)
    camera(cams,'driverPOV',177,39,(0,355,-211),.708,1.52,dist=.286)
    camera(cams,'hands',6,10,(0,363,-210),.564,1.56)
    camera(cams,'gloveL',53,17,(193,331,-254),.251,1.3)
    camera(cams,'gloveR',-21,12,(-117,380,-123),.244,1.3)
    camera(cams,'thumbL',158,-7,(185,339,-231),.212,1.24,dist=.19)
    camera(cams,'thumbR',-156,15,(-103,371,-128),.213,1.24,dist=.21)
    camera(cams,'knuckles',-76,62,(-122,374,-121),.213,1.29)
    camera(cams,'grasp',122,47,(182,342,-253),.235,1.05)
    camera(cams,'elbow',82,-8,(207,104,-335),.558,1.44)
    camera(cams,'stitches',-74,-16,(-178,146,-273),.576,1.44)
    return sc

def include_plates(studio):
    """Keep the two original art plates intact and available offline."""
    bpy.context.window.scene=studio
    plates=collection('88   Design reference  /  原稿',studio.collection,1)
    for title,file,x,z,width in [
        ('A   /   角色三视图  •  Numpad 1','00-driver.png',-.0485,-.0309,.927),
        ('B   /   驾驶位近景','02-close-up.png',-.493,-.057,.672)]:
        pic=bpy.data.images.load(str(PROJECT/'art'/file),check_existing=True)
        pic.pack()
        ob=empty(title,plates,'IMAGE',size=width)
        ob.data=pic
        ob.rotation_euler=(pi/2,0,0)
        ob.location=(x,.205,z)
        ob.empty_image_depth='BACK'
        ob.use_empty_image_alpha=True
        ob.color[3]=.82
        ob.hide_render=True
        ob.hide_select=True
        ob.hide_set(True)
    note=bpy.data.texts.new('00   REDLINE   /   阅读说明')
    note.write("""REDLINE    /    车手灰模    ·    造型校对

01   Portrait     正面中立头颈和上衣。数字键盘 1 看正面，3 看侧面，0 切回摄影机。
     10 HEAD 中的 01 Craniofacial 是连续的脸和颈部网格。
     在 11 下单独开关 04 眼镜和 05 发型。88 内的两张设定已打包，按眼睛图标显示。
     摄像机 front / three / profile 的视幅都是 368 mm，统一按横向取景。

02   Seated       原车尺寸不变。80 内是导入的整车，89 内的旧车手默认禁用。
     新角色通过集合实例与 01、03 共享，转头后用静态节点让颈根留在领口内。
     F12 看车内构图。切换场景后按数字键盘 0 对准相应机位。

03   Driver + wheel     在这里改衣袖、手指和手套。头、衣身和 01 共享。
     方向盘取自原车，按实际倾角就位。握姿是静态的，未做骨骼。
     手指、眼眶、嘴部等可用顶点组选区。细分修改器保留，源网格可编辑。

04   Scale       复用 02 的整车、车手与坐标，在灰色棚里复核整体尺度。
     场景不含网页的灯光、成品材质与动画。

这份双手握盘的上半身灰模供造型校对。当前网页采用单手搭门的彩色版，请打开同目录下的 driver-live.blend。
93 中的局部相机可检查眉眼、口角、耳廓、后颈发束和指节。
进入材质与绑定前另存一份文件，避免重建脚本覆盖后续手动修改。
""")

def viewport(studio,face):
    bpy.context.window.scene=studio
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=face
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':
                continue
            sp=area.spaces.active
            sp.clip_start=.001
            sp.clip_end=200
            sp.overlay.show_overlays=True
            sp.overlay.show_floor=False
            sp.overlay.show_axis_x=False
            sp.overlay.show_axis_y=False
            sp.overlay.show_cursor=False
            sp.overlay.show_relationship_lines=False
            sp.overlay.show_ortho_grid=False
            sp.overlay.show_object_origins=False
            sp.shading.type='SOLID'
            sp.shading.color_type='MATERIAL'
            sp.shading.light='STUDIO'
            sp.shading.studio_light='paint.sl'
            sp.shading.show_specular_highlight=False
            sp.shading.show_cavity=True
            sp.shading.cavity_type='WORLD'
            sp.shading.curvature_ridge_factor=.55
            sp.shading.curvature_valley_factor=.67
            sp.lens=64
            sp.region_3d.view_distance=.53
            sp.region_3d.view_location=(0,0,-.026)
            sp.region_3d.view_rotation=CAM['three'][1].rotation_euler.to_quaternion()
            sp.region_3d.view_perspective='ORTHO'

def select_camera(key,size):
    sc,cam,ratio=CAM[key]
    bpy.context.window.scene=sc
    sc.camera=cam
    sc.render.resolution_x=size
    sc.render.resolution_y=round(size/ratio)
    return sc

def render_stills(opt,out,studio):
    # Additional cameras for manual turn-around inspection are temporary.
    # All of the matched views use the exact same gate, centre and eye line.
    if opt.plain:
        for scene in bpy.data.scenes:
            scene.view_layers[0].material_override=MAT['skin']
        for o in bpy.data.objects:
            if o.type=='MESH' and o.active_material in (MAT['clear'],MAT['glass']):
                o.hide_render=True
    temp=None
    for key in opt.views.split(','):
        if key=='none':
            continue
        hidden=()
        base=key
        for prefix,groups in [('bare_',('04   Acetate','05   Hair')),('open_',('04   Acetate',))]:
            if key.startswith(prefix):
                base=key[len(prefix):]
                hidden=groups
                break
        for c in bpy.data.collections:
            if c.name.startswith(('04   Acetate','05   Hair')):
                c.hide_render=c.name.startswith(hidden)
        if base.startswith('turn') and base[4:].isdigit():
            az=int(base[4:])
            if not 0<=az<360:
                raise ValueError('Angle must be in [0,360)')
            bpy.context.window.scene=studio
            if temp is None:
                temp=collection('Manual angle proofs',studio.collection)
            camera(temp,base,az,0,(0,18,-31),.368,.855)
        sc=select_camera(base,opt.size)
        sc.cycles.samples=opt.samples
        sc.render.use_persistent_data=True
        if opt.webp:
            sc.render.image_settings.file_format='WEBP'
            sc.render.image_settings.quality=94
        sc.render.filepath=str(out/(key+('.webp' if opt.webp else '.png')))
        bpy.ops.render.render(write_still=True,scene=sc.name)
        print('WROTE',sc.render.filepath,flush=True)

def main():
    opt=parse()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    dev=False if opt.cpu else gpu()
    palette()
    studio,hd,body,face=portrait(opt,dev)
    car=seated(opt,dev,hd,body,face)
    if opt.stage=='cockpit':
        pose(opt,dev,hd,body)
        select_camera('pose',1600)
        scale_room(car,opt,dev)
        from evidence import evidence_cameras
        evidence_cameras(sys.modules[__name__],studio,bpy.data.scenes[2],car)
    out=BASE/('review' if opt.publish else 'scratch')/opt.tag
    out.mkdir(parents=True,exist_ok=True)
    if opt.save:
        if opt.stage=='cockpit':
            include_plates(studio)
        select_camera('seat',1920)
        select_camera('three',1440)
        viewport(studio,face)
        for scene in bpy.data.scenes:
            scene.render.filepath='//renders/'+scene.camera.data.name+'.png'
            scene.render.use_persistent_data=False
            scene.cycles.samples=48
        filename=BASE/'driver.blend' if opt.publish else out/'study.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(filename),compress=True)
        print('Saved',filename)
    render_stills(opt,out,studio)

if __name__=='__main__':
    main()
