"""Prepare the B standing study for inspection in Blender.

Called on an independent copy of driver-head-v2-athlete.blend.
Only the newly named output is written. The sculpt stays intact.
"""
from pathlib import Path
import bpy,sys,os
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from standing import construct
from propose import relight,shot
from fabriclight import dresslight
from proportions import head_size,Fit
from studio import pt
import numpy as np

CAMERAS=('line0','line32','line90','line180','line-90','line-32')
CLOSE=('catalog0','catalog90','catalog180','catalog25','caplight','selvedge','knee54','hem-42',
       'torso0','torso34','torso90','torso180','upright','front3','adam',
       'knit','raglan','glove67','glove6','glove124','glove-110','glove-40',
       'cuff82','cuff14','shoes','sole','leg','facing0','facing90','facing180','facing32',
       'glove64','knuckle35','jacket0','jacket90','jacket180','jersey','weft','elbow','band',
       'twill','rise0','seat154','knee0','knee180','hem0','hem22','hem90','vamp','heel')
SCALE=.946

def set_view(sc,camera):
    bpy.ops.object.select_all(action='DESELECT')
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.camera=camera
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            space.clip_start=.002
            space.clip_end=50.
            space.overlay.show_overlays=False
            v=space.region_3d
            v.view_perspective='ORTHO'
            v.view_location=pt((0,8,-816.))
            v.view_rotation=camera.matrix_world.to_quaternion()
            v.view_distance=2.53
    for ob in sc.objects:
        if ob.type in ('LIGHT','CAMERA') or ob.name.startswith('Cyclorama'):
            ob.hide_set(True)
    # Keep heavy stitches and hidden layers editable. Smooth final folds
    # and micro-bevels are still evaluated at their full level in renders.
    for col in sc.collection.children:
        if col.name[:2] not in ('08','10','11','12'):continue
        for ob in col.all_objects:
            for m in ob.modifiers:
                if m.type=='SUBSURF':m.levels=min(m.levels,1)
    bpy.context.view_layer.update()

def define(sc,c):
    keys={}
    for key in CAMERAS+CLOSE:
        ob=shot(c,key)
        ob.data.display_size=.062
        keys[key]=ob
    sc.frame_start=1
    sc.frame_end=len(CAMERAS)
    for k,key in enumerate(CAMERAS,1):
        m=sc.timeline_markers.new('%02d   /   '%k+key,frame=k)
        m.camera=keys[key]
    sc.frame_set(1)
    sc.camera=keys[CAMERAS[0]]
    sc.render.resolution_x=1200
    sc.render.resolution_y=round(1200/sc.camera['width/height'])
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_depth='8'
    sc.render.filepath='//renders/driver-v2-b/driver-'
    sc.render.use_file_extension=True
    sc.render.use_persistent_data=False
    sc.cycles.samples=64
    sc.cycles.adaptive_threshold=.009
    sc.cycles.preview_samples=20
    return keys

def notes(sc):
    head=bpy.data.objects['01   /   Visage  •  ears  •  neck']
    sc.name='REDLINE II    /    Driver B'
    sc['release']='V2 • B • standing grey-material proof'
    sc['eye line mm']=120.+(sc['neck drop mm']-120.)*SCALE
    head['scale']='Metres, face oriented toward -Y. See scene eye line mm.'
    old=bpy.data.texts.get('00   /   请先阅读.txt')
    if old is None:old=bpy.data.texts.new('00   /   请先阅读.txt')
    old.clear()
    old.write(f"""REDLINE II    /    车手 B    ·    全身比例与灰阶材质

本文件用于确认穿衣后的体型。角色处于静态站姿，尚未绑定。
头部五官及发型沿用确认稿，按比例整体放缩。下段颈部固定在衣领内。
肩宽按正面两侧三角肌位置的袖子外沿计算。发型宽度不计个别飞发。
设计目标约 1∶2.30。肘和前臂的间距不计入肩宽。

F12 渲染当前机位，小键盘 0 进入或离开相机。时间轴为六个独立静帧。
第 1 至 6 帧依次为正面、左前、左侧、背面、右侧、右前。
91 集合另存上身、材质机位及略俯视的 catalog 站姿机位。每台相机自定义属性 width/height 给出原始画幅比。
相机、灯和弧形背景在默认工作视图中隐藏，渲染可见。

01–06 包含连体头颈、双眼、眉毛、黑框眼镜、耳环和头发。
07–08 包含轻薄立领、背心、双条纹夹克、袖片、拉链和缝线。
10–12 包含长裤、皮手套和便鞋。布褶及发束均为静态造型。
夹克的前后裁片、袖片与裤脚按静态受力求解，结果已写入网格。袖口为双层翻折的纵向罗纹。
上衣沿袖窿、肘内和下摆收量，裤脚在鞋背处堆起。膝部在站姿造型上经布料松弛求解，前裆和门襟为定型造型。
肩、背和袖片以同一侧的共用网格缝合，裁片可按顶点组选取。各组内 Fine nap 只在渲染中显示。
夹克及长裤按着装后的网格展开织纹。重建方式和单位见 blender/figure/README.md。
远侧手臂和大腿会遮挡朝内的掌心机位。可在大纲视图单独隔离 08 和 11 组的 .L 部件。
衣物覆盖区域未构造整套内部人体。可调细分、缝线和纹理保留在各部件上。

正面朝向 -Y，底面 Z = -1784 mm，眼平面 Z 约为 {-sc['eye line mm']:.1f} mm。
隐藏的 96 和 97 集合保留头部参考图与初版 GLB 比例参照，均不参与渲染。
基础头部与手部来自 Blender Studio Human Base Meshes 1.4.1（CC0）。
材质及源文件信息见 blender/figure 与 art/driver-v2。
""")

def package(dest,chest=False,hands=False):
    sc=bpy.context.scene
    assert 'neck sculpt' in sc and 'Fit' not in sc,'Open the fitted head archive first'
    dest=Path(dest).resolve()
    assert dest!=Path(bpy.data.filepath).resolve()
    cams=construct(sc,'jtgsh',hands=hands)
    relight(sc)
    dresslight(sc)
    head_size(sc,SCALE)
    Fit(sc,chest=chest).set('B')
    import sew,nap
    sew.finish(sc)
    nap.dress(sc)
    views=define(sc,cams)
    bpy.context.view_layer.update()
    set_view(sc,views[CAMERAS[0]])
    notes(sc)
    if chest:
        sc['release']='V2 • B • upper chest fitting'
        sc.render.filepath='//renders/driver-v2-b-chest/driver-'
        bpy.data.texts['00   /   请先阅读.txt'].write('\n前胸调整中，内搭与门襟随前片放量，肩宽、领口与腰线保留。\n')
    if hands:
        sc['release']='V2 • B • relaxed hands'+(' and upper chest' if chest else '')
        sc.render.filepath='//renders/driver-v2-b-fitted/driver-'
        bpy.data.texts['00   /   请先阅读.txt'].write('双手的虎口、大鱼际与拇指姿态已调整，皮片和缝线随手型重新贴合。\n')
    for img in bpy.data.images:
        if img.source=='FILE' and img.users and not img.packed_file:img.pack()
    bpy.context.preferences.filepaths.save_version=0
    dest.parent.mkdir(exist_ok=True,parents=True)
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
    print('PACKAGED',dest,flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    package(args[-1],chest='--chest' in args,hands='--hands' in args)
