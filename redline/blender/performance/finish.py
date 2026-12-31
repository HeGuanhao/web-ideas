"""Build the packed, art-directed, editable .blend from the uncoloured performance."""
import sys, math, bpy
from pathlib import Path
from mathutils import Vector, Matrix
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(HERE),str(BASE/'study')]
import studio
import surfaces as finish
from meshkit import collection
from takes import category
D=bpy.data
head,seated,fitting,stage,cloth=list(D.scenes)

def assign():
    # Preserve the imported scale car as a muted layer. The visible shell,
    # mirrors, screen and cabin are now shared directly with the web page.
    bpy.context.window.scene=seated
    reference=next(c for c in seated.collection.children if c.name.startswith('80 '))
    reference.hide_viewport=True
    reference.hide_render=True
    shell=collection('81   Coachwork  •  Roadster',seated.collection,7)
    stage.collection.children.link(shell)
    original=set(D.objects)
    bpy.ops.import_scene.gltf(filepath=str(BASE/'scratch'/'shell.glb'))
    for ob in set(D.objects)-original:
        for c in list(ob.users_collection):c.objects.unlink(ob)
        shell.objects.link(ob)
        if ob.type=='EMPTY':ob.empty_display_size=.004
    bpy.context.view_layer.update()
    trim=next(c for c in seated.collection.children if c.name.startswith('82 '))
    for ob in list(trim.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    original=set(D.objects)
    bpy.ops.import_scene.gltf(filepath=str(BASE/'scratch'/'trim.glb'))
    for ob in set(D.objects)-original:
        for c in list(ob.users_collection):c.objects.unlink(ob)
        trim.objects.link(ob)
        ob.hide_select=True
        if ob.type=='EMPTY':ob.empty_display_size=.004
    bpy.context.view_layer.update()
    for col in D.collections:
        if not col.name.startswith(('80 ','81 ','82 ')):continue
        for o in col.all_objects:
            if o.type!='MESH':continue
            for m,slot in zip(o.data.materials,o.material_slots):
                label=m.name.split(' • ')[1] if m.name.startswith(('Cabin','Shell')) else m.name
                if label[-4:-3]=='.' and label[-3:].isdigit():label=label[:-4]
                slot.link='OBJECT'
                slot.material=finish.coach(label)
                if label=='Windscreen':o.visible_shadow=False
    tagged=set()
    for col in D.collections:
        if col.name.startswith(('10   HEAD','11   Face')):group='Head'
        elif col.name.startswith(('20   JACKET','30   Arms')):group='Apparel'
        elif col.name.startswith('10   Pilot'):group='Skin'
        else:continue
        for o in col.all_objects:
            if o.type!='MESH' or o in tagged:continue
            tagged.add(o)
            for m,slot in zip(o.data.materials,o.material_slots):
                label=m.name.split(' / ')[-1]
                key=category(o.name,label,group)
                if o.get('motion')=='Breeze' and key not in ('ivory','silver','ash'):key='ash'
                slot.link='OBJECT'
                slot.material=finish.driver(key)
                if key=='skin':finish.paint(o)
                if key=='lens':o.visible_shadow=False
    print('ART',len(tagged),'meshes /',len(finish.KEEP),'shaders /',len(finish.MAPS),'textures',flush=True)

def soft(sc,name,pos,target,energy,sz,col):
    rig=next(c for c in sc.collection.children if c.name.startswith('90 '))
    light=D.lights.new(name,'AREA')
    light.energy=energy
    light.color=col
    light.shape='RECTANGLE'
    light.size=sz[0];light.size_y=sz[1]
    ob=D.objects.new(name,light)
    rig.objects.link(ob)
    ob.location=pos
    studio.turn(ob,Vector(target))
    ob.hide_set(True)
    return ob

def grade(sc):
    bpy.context.window.scene=sc
    sc.frame_set(12)
    sc.cycles.samples=84
    sc.cycles.preview_samples=18
    sc.cycles.max_bounces=7
    sc.cycles.transparent_max_bounces=10
    sc.cycles.glossy_bounces=3
    sc.cycles.sample_clamp_indirect=5.5
    sc.cycles.adaptive_threshold=.011
    sc.render.filter_size=1.19
    sc.render.use_persistent_data=False
    sc.render.filepath='//renders/'+sc.camera.data.name+'.png'
    sc.view_settings.view_transform='Khronos PBR Neutral'
    sc.view_settings.look='None'
    sc.view_settings.exposure=-.322
    sc.world.name='Carmine   /   '+sc.name
    nt=sc.world.node_tree
    env=nt.nodes['Background']
    env.inputs[0].default_value=(.82,.874,1.,1)
    env.inputs[1].default_value=.184
    b=nt.nodes['Background.001']
    b.inputs[1].default_value=.704
    ramp=nt.nodes['Color Ramp']
    ramp.label='Crimson   /   reflected studio separate'
    colors=ramp.color_ramp.elements
    colors[0].color=finish.shade('c11621')
    colors[1].color=finish.shade('26060d')
    colors.new(.426).color=finish.shade('78040c')
    nt.nodes['Vector Math'].inputs[1].default_value=(.251,.598,0.)
    for ob in sc.objects:
        if ob.type!='LIGHT':continue
        light=ob.data
        if ob.name.startswith('North window'):
            light.color=(1.,.964,.955)
            light.energy*=.96
            light.shape='RECTANGLE'
            light.size_y=light.size*.746
        if ob.name.startswith('Bounce card'):
            light.color=(.885,.902,1.)
            light.energy*=1.29
        if ob.name.startswith('Shoulder edge'):
            light.color=(1.,.041,.015)
            light.energy*=.769
            light.shape='RECTANGLE'
            light.size=.119;light.size_y=.737
        if ob.name.startswith('Top strip'):
            light.color=(.993,.83,.856)
            light.energy*=.86
        if ob.name.startswith('Rim strip'):light.color=(1.,.155,.146)
        if ob.name.startswith('Side card'):light.color=(1.,.077,.064)
    if sc==seated:
        dst=(-.333,-.31,1.058)
        soft(sc,'Camera left   /   strip',(-.222,.668,1.391),dst,7.61,(.08,1.11),(1.,.073,.041))
        soft(sc,'Open door   /   portrait',(-1.183,.308,1.799),dst,9.86,(.664,.576),(.963,.944,1.))
        soft(sc,'Passenger   /   rake',(.848,-.552,1.738),(.218,-.15,.553),20.12,(.819,.275),(1.,.482,.369))
        soft(sc,'Glove box   /   indirect',(.16,-.264,.832),(.164,.142,.276),3.182,(.327,.112),(1.,.765,.612))
        soft(sc,'Racing line   /   knuckle',(-1.09,.551,.625),(-.837,-.081,.761),6.17,(.055,.432),(1.,.194,.103))
        soft(sc,'Flag   /   toe',(-1.523,-.472,.468),(-.845,-.155,.789),6.15,(.522,.23),(.82,.857,.998))
        soft(sc,'Courtesy   /   floor',(.429,-.054,.619),(.354,.053,.254),.399,(.233,.063),(1.,.664,.45))
    elif sc==stage:
        stage.objects['Floor   /   contact'].data.materials[0]=finish.Surface('Carmine   /   sweep','690813',.415,.183,.48).m
        soft(sc,'Window   /   rake',(-3.81,.2,1.51),(0.,0.,.599),189.,(4.123,.076),(1.,.777,.739))
    elif sc==fitting or sc==head:
        soft(sc,'Veil   /   red silk',(.461,.412,.701),(0.,.02,-.05),6.56,(.651,.196),(1.,.093,.051))

def lenses():
    bpy.context.window.scene=seated
    c=collection('97   Final photography',seated.collection,3)
    matrix=seated.objects['Driver   /   Torso'].matrix_world.copy()
    eye=(-.383,-.351,1.14)
    for key,az,el,ctr,w,ar,dist,roll,stop in [
        ('poster',77.52,2.8,(17,166,-184),1.312,16/9,2.66,-3.25,16.),
        ('glass',82.35,2.9,(17,177,-175),1.343,16/9,2.758,-5.45,18.),
        ('windward',54.75,2.25,(7,193,-177),1.332,16/9,2.865,-3.22,21.),
        ('mirror',63.5,1.75,(81,173,-174),1.356,16/9,2.412,-4.86,19.),
        ('cover',74.48,1.31,(92,78,-151),.48,9/16,1.733,-3.42,12.),
        ('portrait',77.8,-1.8,(88,81,-97),.524,.8,1.645,-2.,13.),
        ('macro',71.4,-4.1,(7,11,12),.403,1.3,1.275,-3.15,22.),
        ('interior',212,41,(-224,296,-400),1.397,1.78,1.416,0,18.),
        ('footwell',205,43,(-270,315,-545),.88,1.25,1.32,0,15.)]:
        o=studio.camera(c,key,az,el,ctr,w,ar,matrix,dist,roll)
        o['ratio']=ar
        d=o.data.dof
        d.use_dof=True
        d.focus_distance=((Vector(eye)-o.location).dot(o.rotation_euler.to_matrix()@Vector((0,0,-1)))) if key in ('macro','portrait','poster','glass','windward','mirror','cover') else dist
        d.aperture_fstop=stop
        d.aperture_blades=8
    seated.camera=studio.CAM['poster'][1]
    seated.render.resolution_x=2560
    seated.render.resolution_y=1440
    for sc in [seated,stage,head,fitting]:
        grade(sc)
    bpy.context.window.scene=seated
    bpy.ops.object.select_all(action='DESELECT')
    for screen in D.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            sp=a.spaces.active
            sp.camera=seated.camera
            sp.clip_start=.003
            sp.shading.color_type='MATERIAL'
            sp.shading.show_specular_highlight=True
            sp.overlay.show_relationship_lines=False
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=1.85
            sp.region_3d.view_location=(-.344,-.27,1.046)
            sp.region_3d.view_rotation=seated.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=8.5
            sp.region_3d.view_perspective='CAMERA'

def notes():
    guide=D.texts['00   REDLINE   /   阅读说明']
    guide.clear()
    guide.write("""REDLINE    /    车手 · 破镜    /    车门倚靠版
左手搭门，右手握盘。彩色 Cycles 工作文件，贴图与两张设定图已打包。
打开时显示实体着色。F12 渲染当前帧。空格播放，数字键盘 0 在摄影机和自由视角间切换。

02   Seated    默认场景。97 里有横构图、竖构图、面部和座舱镜头。
     1–90 帧，42 fps。12 帧为低风量，27–28 帧闭眼，约 35 帧可看强风。
     81 是新车身，82 是新座舱。80、87、89 保留隐藏的原始比例车、旧内装和旧人物。
     10 的集合实例共享 01、03 网格，颈根在领口处保持固定。

01   Portrait    头部、眼镜和发束。88 中保留原始设定。双眼与面部网格共用眨眼通道。
     编辑前暂停在平静帧，修改基型时切回 Basis。面部肤色由 Complexion 控制，虹膜为 Striae。
     05 发束保留从发根到发尾的方向 UV，使用 7 个形态键回放发束物理结果。

03   Driver + wheel    调整袖管、手套、裤装和鞋履。衣身和两袖用 7 个形态键回放布料。
     当前为单一手势，只在裤腰、领口和手部接触处保留固定姿态。无全身骨骼。
     方向盘为手指定位参考。材质名以 R 开头，针织和皮料使用独立的法线及粗糙度图。

04   Scale    用于看人车比例。网页中的破镜、后视镜反射和镜头运动由实时渲染器负责。
05   Cloth lab    物理解算用的低模布片和碰撞体。成片无需外部缓存。
Motion channels.json 存有三组形态键回放数据。重算与导出流程请阅 blender/README.md。
""")
    for sc in [head,seated,fitting,stage]:
        for title,frame in [('Window   /   静风',12),('Reflex   /   眨眼',27),('Wake   /   风压',34),('Ease   /   回落',69)]:
            sc.timeline_markers.new(title,frame=frame)
    for im in D.images:
        if im.name in ('00-driver.png','02-close-up.png'):im.filepath='//../art/'+im.name

if __name__=='__main__':
    bpy.context.preferences.filepaths.save_version=0
    assign()
    lenses()
    notes()
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path=BASE/'driver-live.blend'
    if args:
        path=BASE/'scratch'/args[0]/'live.blend'
        path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    print('SAVE',path,flush=True)
