"""Pack the source references, metadata and instructions inside the master."""
from armature import *
import json

def complete(sc,clay=False):
    sc.name='REDLINE   /   B · '+('Clay' if clay else 'Cruise')
    sc['release']='B    /    01 Standing → 49 Cruise'
    sc['units']='One Blender unit = one metre. All fit offsets in the study are in mm.'
    sc['seated landmarks mm']=json.dumps(np.round(GOAL,4).tolist())
    sc['wheel centre mm']=list(W)
    sc['elbow support mm']=float(RAIL)
    sc['heel height mm']=float(HEEL)
    sc['armature evaluation']=json.dumps(check(sc,sc.objects[RIG]),ensure_ascii=False)
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.
    sc.render.fps=24
    sc.render.fps_base=1.
    sc.render.image_settings.color_mode='BW' if clay else 'RGB'
    if clay:sc['finish']='Grayscale • fabric, leather and hair relief'
    refs=('Door-Study','Profile-Study','Pedals-Study','REDLINE-V2-Seated-Study')
    for k in refs:
        folder=ROOT/'art'/'driver-v2'
        src=(folder if k.startswith('REDLINE') else folder/'seated')/(k+'.png')
        img=bpy.data.images.load(str(src))
        img.name='REDLINE  •  '+k
        img.use_fake_user=True
        img.pack()
        img.filepath='//art/'+src.name
    for img in bpy.data.images:
        if img.source=='FILE':
            assert img.packed_file is not None,img.name
    rig=sc.objects[RIG]
    for ob in bpy.context.selected_objects:ob.select_set(False)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    for i in range(4):
        a,b,c=names(i)
        goal=sc.objects['Plant  /  '+c]
        goal['bearing']=['门沿承腕','固定握盘','左脚休息板','右脚油门'][i]
        goal['pole']='Pole  /  '+b
        goal['lengths mm']=length(np.diff(BASE[i],axis=0)).round(3).tolist()
        goal['hinge limits degrees']=LIMITS[i].tolist()
    for tab in bpy.data.screens:
        for area in tab.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.shading.type='SOLID'
                space.shading.color_type='MATERIAL'
                space.shading.show_cavity=False
                space.clip_start=.005
                space.clip_end=110.
                space.region_3d.view_location=point([37.,165.,292.])
                space.region_3d.view_distance=2.5
                space.region_3d.view_perspective='CAMERA'
                space.overlay.show_overlays=False
                space.overlay.show_extras=False
    note=bpy.data.texts.get('00   /   请先阅读.txt') or bpy.data.texts.new('00   /   请先阅读.txt')
    note.clear()
    note.write("""REDLINE    /    02    坐姿模型 B

此文件从 driver-v2-standing-b-hands.blend 的站姿灰模绑定。
保留头、身体基准比例、头发曲线和既有手套指型。新建骨架和坐姿校形。
开敞座舱台用于核对人体比例、着力与踏板，方向盘和踏板使用项目原始几何。
支架、座垫与脚位为这次试装的位置，尚未替换整车或网页资产。

检查姿态
  01    站姿，衣片处于初始形状，台架隐藏。可选 Study • rest 正视。
  49    驾驶，校形全开。默认 Study • door，按 F12 查看 Cycles 成片。
中间帧供检查插值，未编排入座动画。检查坐姿时固定第 49 帧，仅换相机。
相机在 72 集合，profile 正侧，front 正前，rear 斜后，pedals 脚位。
切换不同画幅时可将输出分辨率宽高比设为相机自定义属性 aspect。
如果暂时只看站姿，直接在时间轴输入第 1 帧。

控制
  在视图右上角打开叠加层与附加物，骨架在 00 / Standing IK。
  在物体模式移动 Plant 目标，Pole 控制肘膝方向。手脚旋转跟随目标。
  手脚目标、肘膝极向、肩胛与脊柱协同，四条 IK 均禁用拉伸。
  09 集合是默认隐藏的躯干与四肢碰撞体。在大纲里单独显示后可检查。
  驾驶形态在蒙皮之前校形，衣缝与毛线随衣片一起变形。
  检查另一种大幅坐姿时需重做对应校形。这里没有实时全身布料模拟。
  左侧指型为静态搭腕，右侧为握方向盘。此检查文件未加入手指敲击和眨眼动作。

图像编辑器可选 REDLINE • Door-Study、Profile-Study、Pedals-Study 等参考图。
外部纹理已打包，不需要安装插件或开启自动运行脚本。
""")
    sc.frame_set(SEATED)
    bpy.context.view_layer.update()
