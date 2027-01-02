"""Package the REDLINE driver head as a standalone, editable Blender file."""
import bpy, math, sys, os, json
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from portrait import build,frame
from studio import ROOT,collection,pt,cam,shoot,DETAIL
from inspect_mesh import check

ART=ROOT/'art'/'driver-v2'
DEFAULT=HERE.parent/('driver-head-v2-silver.blend' if DETAIL else 'driver-head-v2.blend')

def put_text(name,value):
    t=bpy.data.texts.new(name)
    t.write(value)
    return t

def pack_art(sc):
    # Sheet coordinates from the accepted 2001 x 786 turnaround. The origin
    # of each image empty is on the eye line of the corresponding view.
    group=collection('96   /   V2    •    model sheets')
    group.hide_render=True
    group.hide_select=True
    refs={}
    for title in ['Head-Turnaround','Body-Turnaround','Window','AtWheel']:
        path=ART/('REDLINE-V2-'+title+'.png')
        im=bpy.data.images.load(str(path),check_existing=True)
        im.name='REDLINE II    •    '+title
        if not im.packed_file: im.pack()
        im.use_fake_user=True
        im.filepath_raw='//../art/driver-v2/'+path.name
        refs[title]=im
    image=refs['Head-Turnaround']
    W,H=image.size
    for label,cx,deg in [('Front',351,0),('Left',1034,90),('Back',1658,180)]:
        rad=math.radians(deg)
        v=Vector((math.sin(rad),-math.cos(rad),0.))
        ob=bpy.data.objects.new('Sheet   /   '+label,None)
        ob.empty_display_type='IMAGE'
        ob.data=image
        group.objects.link(ob)
        ob.empty_display_size=.001*W/2.04
        ob.empty_image_offset=(-cx/W,-(H-303)/H)
        ob.empty_image_depth='BACK'
        ob.empty_image_side='FRONT'
        ob.color=(1.,1.,1.,.58)
        ob.use_empty_image_alpha=True
        ob.show_empty_image_orthographic=True
        ob.show_empty_image_perspective=False
        ob.show_empty_image_only_axis_aligned=True
        ob.hide_render=True
        ob.location=-v*.25
        ob.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        ob['px / mm']=2.04
        ob['origin (px)']=[float(cx),303.]
    group.hide_viewport=True
    return refs

def v1_gauge(sc):
    # Retain the unscaled glTF hierarchy. Only align its eye line to V2
    # and turn the driver's forward direction to Blender's front view.
    c=collection('97   /   V1    •    GLB scale gauge')
    before=set(bpy.data.objects)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'models'/'driver-blockout.glb'))
    imported=[o for o in bpy.data.objects if o not in before]
    old=next(o for o in imported if o.name=='Head')
    M=Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(-old.matrix_world.translation)
    for o in imported:
        if o.parent is None:o.matrix_world=M@o.matrix_world
        for owner in list(o.users_collection):
            owner.objects.unlink(o)
        c.objects.link(o)
        o.display_type='WIRE'
        o.hide_render=True
        o.select_set(False)
    bpy.context.view_layer.update()
    c['source']='models/driver-blockout.glb'
    c['original scale preserved']=True
    c['object count']=len(imported)
    c.hide_render=True;c.hide_viewport=True;c.hide_select=True
    return c

def viewport_values():
    # The Workbench viewport does not read shader attributes. Separate slots
    # give it an iris and pupil. All slots use exactly the same Cycles shader.
    for ob in [o for o in bpy.data.objects if o.name.startswith('Globe  /  ')]:
        m=ob.data
        for label,grey in [('Iris',.089),('Pupil',.007),('Limbus',.026)]:
            slot=m.materials[0].copy()
            slot.name=label+'  /  viewport'
            slot.diffuse_color=(grey,grey,grey,1)
            m.materials.append(slot)
        val=np.zeros(len(m.vertices),dtype='f')
        m.attributes['Iris value'].data.foreach_get('value',val)
        shade=np.array([val[list(f.vertices)].mean() for f in m.polygons])
        idx=np.where(shade<.012,2,np.where(shade<.03,3,np.where(shade<.187,1,0))).astype('i')
        m.polygons.foreach_set('material_index',idx)
        m.update()
    for o in bpy.context.scene.objects:
        if o.name.startswith(('Corneal dome','Lens  /  clear witness')):
            o.hide_set(True) # Internal reflective surfaces. Renderable as normal.
        elif o.type in ('CAMERA','LIGHT'):o.hide_set(True)
    # Keep the photo studio out of the sculpt view. The camera/light icons
    # remain available in the Outliner and invisible in the viewport only.

def set_view(sc,head):
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    head.select_set(True)
    bpy.context.view_layer.objects.active=head
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            space.clip_start=.001
            space.clip_end=60.
            space.lens=55
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.light='STUDIO'
            space.shading.studio_light='paint.sl'
            space.shading.color_type='MATERIAL'
            space.shading.show_specular_highlight=True
            space.shading.show_shadows=True
            space.shading.show_cavity=True
            space.shading.cavity_type='WORLD'
            space.shading.cavity_ridge_factor=.4
            space.shading.cavity_valley_factor=.68
            space.shading.background_type='VIEWPORT'
            space.shading.background_color=(.12,.12,.12)
            area3=space.region_3d
            area3.view_perspective='ORTHO'
            area3.view_location=pt((0,12,-33))
            area3.view_rotation=bpy.data.objects['CAM   /   30'].matrix_world.to_quaternion()
            area3.view_distance=.555
    if bpy.context.window:
        bpy.context.window.workspace.name='REDLINE II'

def camera_bank(sc,cams):
    shots=['cover','0','30','60','90','135','180','-135','-90','-60','-30','tilt','lift','hero','calm','right']
    if DETAIL:shots.extend(['window','gaze'])
    sc.frame_start=1;sc.frame_end=len(shots)
    for number,label in enumerate(shots,1):
        c=frame(cams,label)
        c.data.display_size=.062
        m=sc.timeline_markers.new(f'{number:02d}   /   {label}',frame=number)
        m.camera=c
    sc.frame_set(1)
    sc.camera=bpy.data.objects['CAM   /   cover']
    sc.render.resolution_x=1600;sc.render.resolution_y=2000
    sc.render.filepath='//renders/head-v2-silver/portrait-' if DETAIL else '//renders/head-v2/portrait-'
    sc.render.use_file_extension=True
    sc.cycles.samples=72;sc.cycles.adaptive_threshold=.009
    sc.cycles.preview_samples=24
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.file_format='PNG'
    return shots

def docs(sc,head,shots):
    ncurves=lambda group:sum(len(o.data.curves) for o in group.all_objects if o.type=='CURVES')
    g=bpy.data.collections['06   /   Silver']
    hairs=ncurves(g);brows=ncurves(bpy.data.collections['03   /   Brow'])
    lashes=sum(len(x.data.curves) for x in bpy.data.collections['02   /   Gaze'].objects
               if x.name.startswith('Tapered lashes') and x.type=='CURVES')
    nap=ncurves(bpy.data.collections['07   /   Collar'])
    summary={'head control quads':len(head.data.polygons),'hair strands':hairs,'eyebrow hairs':brows,
             'eyelashes':lashes,'yarn ends':nap,'primary locks':sum(int(o.get('guide_count',0)) for o in g.all_objects)}
    head['model']='REDLINE II   /   head study'
    head['foundation']='Blender Studio • Human Base Meshes 1.4.1, Head (Animation) - Realistic, CC0'
    head['scale']='Metres. Eye-line at z = 0. Driver faces -Y.'
    sc['release']='REDLINE II / Silver • material study' if DETAIL else 'REDLINE II / Clay • head and collar'
    sc['material study']=bool(DETAIL)
    sc['brow geometry']='Curves only'
    if DETAIL:
        sc.name='REDLINE II   /   Silver'
        sc['cloth texture']='Poly Haven • knitted_fleece, CC0'
    if DETAIL:
        sc['lid bias']=head['lid bias']
        sc['palpebral scale']=head['palpebral scale']
    status='灰阶材质试渲' if DETAIL else '素模试渲'
    if DETAIL:status+='   ·   第 17 帧为车窗角度，第 18 帧为眼部特写'
    now="""本版采用灰阶材质，彩色定妆、绑定及实时资产待后续制作。
脸部从眼下至颏底加长约 3.4 mm，眼睛外侧稍长，保留细窄的双眼皮。
上睑褶、卧蚕及内眼角与面部属于同一片网格，镜片采用低反射涂层。
角膜采用独立反光层。虹膜起伏、皮肤毛孔和唇纹可在 Cycles 渲染中观察。
03 集合内的两侧眉毛由独立发丝构成，无眉片或眉色底纹。眉峰向眉尾分成疏密不等的毛束。
下睫毛从内侧向眼尾逐渐加长。左眼下方的小痣随皮肤受光，可用 Beauty mark 空物件调整。
头发处于静态迎风造型。衣领的压痕及褶皱为塑形效果。
立领、打底衫与外套共用已打包的三张 Poly Haven 针织贴图（CC0）。""" if DETAIL else (
        '当前只做灰阶明度区分，未制作正式肤色、服饰材质、绑定或网页资产。')
    for label,v in summary.items():sc[label]=v
    notes=f"""REDLINE II    /    车手头部灰模
{status}   ·   Blender {bpy.app.version_string}

打开后可直接环视。按 F12 渲染当前机位，数字小键盘 0 进入相机。
时间轴的 1 至 {len(shots)} 帧分别绑定静态机位。角色没有动作。
1 为斜前方人像，2 正面，5 左侧，7 正后，9 右侧。
在大纲视图里切换眼睛图标控制视口显示。渲染时请同时切换相机图标。
集合 04 控制眼镜，05 控制左耳环，06 控制头发，07 控制可拆的领部参照。
切换视口叠加显示可重新打开选中轮廓和网格。
隐藏在视口的角膜、镜片与灯阵在 F12 渲染时生效。

造型
头、唇、耳与颈为连续四边面网格，保留基础 UV，最后一级细分可调。
保留上睑褶皱、下眼睑边缘、虹膜起伏、眉毛、睫毛和角色左眼下的小痣。
头发由较大的发束体块和可以梳理的 Blender Curves 组成。
07 为头部校对提供肩颈参照，衣身在肩部以下截断。
{now}

几何数据
头部 {len(head.data.polygons):,} 四边面，最终一级细分后 {len(head.data.polygons)*4:,} 四边面。
头发 {hairs:,} 根，眉毛 {brows:,} 根，睫毛 {lashes:,} 根。
毫米制显示，眼平线为 Z = 0。原点位于中线，脸朝向 -Y。

素材与对位
96 内含已打包的三视图正交参考。在大纲视图筛选中启用显示器图标，
打开集合并开启视口叠加，按小键盘 1、3、Ctrl+1 切换到相应视图。
四张 V2 原图均可通过图像编辑器查看。
97 导入原版 driver-blockout.glb 供比较，已保持原始尺寸对齐头部原点。
这些参考不参与渲染。重建代码位于 blender/portrait。
基础拓扑来自 Blender Studio Human Base Meshes 1.4.1 中的 CC0 写实动画头像。
本角色的头型、五官、头发、眼镜和配饰按 REDLINE V2 参考重塑。
"""
    put_text('00   /   请先阅读.txt',notes)
    print('STAT',json.dumps(summary),flush=True)
    return summary

def save(target):
    sc,cams,head=build()
    if check(head):raise RuntimeError('The sculpture has an intersection')
    pack_art(sc)
    v1_gauge(sc)
    shots=camera_bank(sc,cams)
    docs(sc,head,shots)
    viewport_values()
    set_view(sc,head)
    target=Path(target).resolve()
    target.parent.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version=0
    result=bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    if 'FINISHED' not in result:raise RuntimeError('Cannot save file')
    print('ARCHIVE',str(target),target.stat().st_size,flush=True)
    return sc

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    save(args[0] if args else DEFAULT)
