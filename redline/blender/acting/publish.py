"""Prepare an independent, self-contained Blender take. No playback scripts."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from proof import record
from armature import *
from bind import save
from beats import *
import cyclorama as plate

def exact_wrap():
    # The tails of the breathing pulses are numerically tiny but non-zero.
    # Match all controls exactly on the unplayed boundary, without touching
    # any of the 192 performance samples or the B2 poses.
    count=0
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        pts=fc.keyframe_points
                        if len(pts)<LENGTH+1 or pts[-1].co[0]!=LAST:continue
                        anchor=pts[-1-LENGTH]
                        if anchor.co[0]!=FIRST:continue
                        pts[-1].co[1]=anchor.co[1]
                        fc.update()
                        count+=1
    print('Closed animation channels',count,flush=True)
    assert count>=48

def present(sc):
    exact_wrap()
    car=windows(sc)
    sc.frame_start=1;sc.frame_end=LAST
    sc.render.fps=FPS;sc.render.fps_base=1.
    sc.sync_mode='FRAME_DROP'
    sc.use_preview_range=True
    sc.frame_preview_start=FIRST;sc.frame_preview_end=LAST-1
    sc.frame_set(STILL)
    sc.name='REDLINE  /  03  ·  '+('Window' if car else 'Full rig')
    sc['release']='B2   /   03   ·   Performance   /   30 fps'
    sc['action range']='61..252 inclusive. 253 is a duplicate of 61. 49 and 131 share the reference.'
    sc['control notes']='Eyes and finger arcs on shared animated geometry nodes, IK without stretch, offline strain corrections.'
    sc['notes in frames']=json.dumps(notes())
    sc['parent take']='driver-v2-cruise-b2'+('-window' if car else '')+'.blend'
    sc['views']='Use Study • cab, actor, irises, ivory, index and sidelong.' if car else 'Use Study • rig, atlas, rigside, arc and lapel.'
    rig=sc.objects[RIG]
    rig['pose']='01 站姿   /   49 B2 定姿   /   61–252 回眸与敲指'
    sc.timeline_markers.clear()
    for x,f in [('B • 站姿',1),('B2 • 定姿',49),('看路',61),('视线先行',84),('合眼',89),('转肩',102),('回眸',131),
                ('落腕',149),('第二句',196),('回看前方',202),('回稳',245),('循环点',253)]:
        sc.timeline_markers.new(x,frame=f)
    for j,(f,i) in enumerate(notes()):
        sc.timeline_markers.new(f'{j+1:02}  '+('小指','无名指','中指','食指')[i],frame=f)
    sc.render.engine='CYCLES'
    sc.render.resolution_percentage=100
    sc.render.use_simplify=True
    sc.render.simplify_subdivision=0
    sc.render.simplify_subdivision_render=1
    sc.render.use_persistent_data=True
    sc.render.use_motion_blur=False
    sc.cycles.samples=32
    sc.cycles.use_denoising=True;sc.cycles.use_animated_seed=False;sc.cycles.seed=3
    sc.cycles.adaptive_threshold=.005
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.filepath='//renders/03/'+('window' if car else 'rig')+'-'
    plate.view(sc,'cab' if car else 'rig',1920 if car else 1340)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            v=area.spaces.active
            v.overlay.show_overlays=False
            v.overlay.show_bones=True
            v.overlay.show_floor=False
            v.overlay.show_axis_x=False;v.overlay.show_axis_y=False
            v.overlay.show_relationship_lines=False;v.overlay.show_cursor=False
            v.clip_start=.005;v.clip_end=200.
            v.shading.type='SOLID'
            v.shading.color_type='MATERIAL'
            v.camera=sc.camera
            v.region_3d.view_perspective='CAMERA'
            v.region_3d.view_camera_zoom=8.
    note=bpy.data.texts.get('00   /   请先阅读.txt') or bpy.data.texts.new('00   /   请先阅读.txt')
    note.clear()
    intro="""车窗镜头含车门、挡风玻璃和座椅，供检视人物与车身关系。
主镜头选 Study • cab。actor 看头颈，irises 看眼睑，ivory 和 index 看指节。
""" if car else """全身工程保留四肢 IK、座椅、方向盘、踏板、脚垫和承腕面。
74 集合从车窗工程同位置截取一块门外板，供手指敲击。可以隐藏它检查腿部。
用 Study • rig 看全身，rigside 看正侧，arc 看握盘手臂，lapel 看领口。
"""
    note.write("""REDLINE   /   B2   /   03    回眸

"""+intro+"""
预览区为第 61 到 252 帧，共 6.4 秒，每秒 30 帧。253 帧回到 61 帧。
第 1 帧是站姿。第 49 帧保留确认的 B2，第 131 帧回到这个参考姿势。
1 到 61 帧之间的过渡只供绑定检查。检查动作请播放预览区。高模实时预览可能跳帧。

第 89、202 帧闭眼。眼睛先动，随后头颈转动，肩带和胸廓略迟。
第 163、167、173、178 帧为第一组落指。第二组为 196、202、207、213 帧。
转向前方时右手保持握盘，左腕绕门沿支撑点轻转，双脚保持在踏板和歇脚板上。

打开叠加层即可查看骨架。Plant 控制手脚，Pole 控制肘膝。骨架动作保存在动作编辑器。
几何节点 03A 控制眼睑与眉，03B 控制视线，03C 控制掌弓与四指，03D 控制衣袖和颈部。
缝线与织带共享网格校形。可在几何节点中查看 Weight 节点的动画曲线。
以上为预先计算的动作和姿势校形。未加入风吹毛发、实时布料求解或网页轻量化。
仅依赖文件内的原生曲线、骨架、形态键和几何节点。打开时无需运行脚本。
""")
    assert record(sc)['pose'].startswith('2570d3b78a0a')
    assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
    assert not bpy.data.libraries
    assert not [i for i in bpy.data.texts if i.use_module]
    print('PACKED',len(sc.objects),'objects',len(bpy.data.actions),'actions',len(bpy.data.node_groups),'groups',flush=True)

if __name__=='__main__':
    sc=bpy.context.scene
    present(sc)
    save(sys.argv[-1])
