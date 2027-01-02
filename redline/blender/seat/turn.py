"""Two influences for the high-resolution study. Glasses, pigment, ears and
hair use the same skull space as the rigid part of the skinned head."""
import math
import bpy
import numpy as np
from mathutils import Matrix,Vector
from reference import *
from acting import score,pose_shift

PIVOT=tuple(to_car(FULCRUM)[[0,2,1]]*[.001,-.001,.001])

def rig():
    sc=bpy.context.scene
    c=bpy.data.collections.new('00   /   Performance')
    sc.collection.children.link(c)
    driver=bpy.data.objects.new('Look  /  pitch X • roll Y • turn Z',None)
    driver.empty_display_type='CIRCLE'
    driver.empty_display_size=.12
    driver.location=PIVOT
    driver.show_in_front=True
    c.objects.link(driver)
    driver['note']='绕 Z 转头，X 俯仰，Y 侧倾。25–264 帧检查从前方到车窗的动作。'
    arm=bpy.data.armatures.new('B   /   Cervical joint')
    body=bpy.data.objects.new('B   /   Shoulder and head',arm)
    c.objects.link(body)
    body.location=PIVOT
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=body
    body.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n in ('Collar','Skull'):
        b=arm.edit_bones.new(n)
        b.head=(0.,0.,-.141 if n=='Collar' else 0.)
        b.tail=(0.,0.,0. if n=='Collar' else .075)
    bpy.ops.object.mode_set(mode='OBJECT')
    rot=body.pose.bones['Skull'].constraints.new('COPY_ROTATION')
    rot.target=driver
    rot.mix_mode='BEFORE'
    rot.owner_space='WORLD'
    rot.target_space='WORLD'
    travel=body.pose.bones['Skull'].constraints.new('COPY_LOCATION')
    travel.target=driver
    travel.owner_space=travel.target_space='WORLD'
    body.display_type='WIRE'
    arm.display_type='STICK'
    body.select_set(False)
    bpy.context.view_layer.update()
    return driver,body

def attach(ob,ctrl):
    old=ob.matrix_world.copy()
    ob.parent=ctrl
    ob.matrix_parent_inverse=Matrix.Translation(-Vector(PIVOT))
    ob.matrix_basis=old

def mark(ctrl):
    pin=bpy.data.objects['Beauty mark  /  left']
    p=pin.matrix_world.copy()
    pin.matrix_world=(Matrix.Translation(tuple(to_car(NEUTRAL)[[0,2,1]]*[.001,-.001,.001]))@
                      Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(HEAD_SCALE,4)@p)
    attach(pin,ctrl)
    print('PIGMENT',pin.matrix_basis.translation)

def skin(ob,arm,q):
    # Use restored vertex positions for pore and grain sampling in the moving
    # skin shader. Otherwise procedural detail slides across the cheek.
    mesh=ob.data
    rest=np.empty(len(q)*3,'f')
    mesh.vertices.foreach_get('co',rest)
    bind=mesh.attributes.new('Portrait space','FLOAT_VECTOR','POINT')
    bind.data.foreach_set('vector',rest)
    nt=mesh.materials[0].node_tree
    coord=nt.nodes.get('Rest space')
    if coord:
        repl=nt.nodes.new('ShaderNodeAttribute')
        repl.attribute_name='Portrait space'
        repl.location=(coord.location.x,coord.location.y-210)
        for link in list(coord.outputs['Object'].links):
            nt.links.new(repl.outputs['Vector'],link.to_socket)
    w=neck_weight(q)
    k=np.rint(768*w).astype(int)
    for name,weight in [('Skull',k),('Collar',768-k)]:
        group=ob.vertex_groups.new(name=name)
        sort=np.argsort(weight)
        for chunk in np.split(sort,np.flatnonzero(np.diff(weight[sort]))+1):
            if weight[chunk[0]]:group.add(chunk.tolist(),float(weight[chunk[0]])/768.,'REPLACE')
    a=ob.modifiers.new('Head turn   /   preserve volume','ARMATURE')
    a.use_deform_preserve_volume=True
    a.object=arm
    ob.modifiers.move(len(ob.modifiers)-1,0)

def fade(a):
    k=np.clip(a,0.,1.)
    return k*k*(3-2*k)

def animate(ctrl,yaw,pitch):
    for frame,angle,nod,bank,lean,eye,smile in score(yaw,pitch):
        ctrl.rotation_euler=(-nod,bank,angle)
        shift=pose_shift(frame,angle,nod,bank,lean)
        ctrl.location=np.array(PIVOT)+shift*[-.001,.001,-.001]
        ctrl.keyframe_insert(data_path='rotation_euler',frame=frame)
        ctrl.keyframe_insert(data_path='location',frame=frame)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
def guide():
    sc=bpy.context.scene
    txt=bpy.data.texts.get('00   /   请先阅读.txt')
    if txt is None:txt=bpy.data.texts.new('00   /   请先阅读.txt')
    txt.clear()
    txt.write("""REDLINE   /   V2 B    ·    坐姿与颈部转向测试

在站姿 B 的副本里试装到现有敞篷车。模型单位为米。
01–16 和 22–24 帧可选机位。01 为侧前窗，02 肖像，03 侧面，05 搭门手，09 握盘手。
手动输入 265–267 帧查看握盘指节、指背和掌心接触，268–270 帧查看下颌、喉结和侧前肖像。机位在播放范围外。
25–264 帧为 24 fps 动作测试。视口很重时可隐藏 06 发丝和 80 车辆集合。
00 / Performance 中的 Look 控制器带动颈部、镜架、发丝、痣和面部。
56 帧起视线先行，随后头、肩、胸依次回转。88 帧为近景眨眼，78–140 帧可查看敲击。
在几何节点中可编辑 Blink、Ribs 和 Glove on door 的关键帧。站姿母版保留原始衣片和手型。
按 Alt+A 取消选择，用数字小键盘 0 出入相机，F12 试渲。
""")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.clip_start=.004
            space.clip_end=65.
            view=space.region_3d
            view.view_location=(-.38,-.191,.944)
            view.view_distance=1.42
            view.view_rotation=sc.camera.matrix_world.to_quaternion()
            view.view_perspective='CAMERA'
            view.view_camera_zoom=13.
            view.view_camera_offset=(0.,0.)
    sc.frame_end=264
    sc.render.fps=24
    sc.timeline_markers.new('Performance / Look',frame=25).camera=sc.camera
    sc.frame_set(1)
    sc.render.resolution_x=1908
    sc.render.resolution_y=1200
    sc.cycles.samples=55
    sc.render.use_simplify=False


def expression(ob,e,q,inv):
    if e['group']!=1 and not e['name'].startswith(('Globe ','Corneal dome')):return
    raw=load(e)['p'].astype(float)
    x,d,h=raw.T
    if e['group']==1:
        label='Expression   /   cheek only'
        # The approved mouth is at rest throughout the entire performance.
        c=np.exp(-((abs(x)-33.)/13.)**2-((h-43.)/15.)**2)
        c*=(1.-fade((h-54.)/11.))*fade((d-67.)/24.)
        delta=np.column_stack((np.zeros_like(c),.42*c,-.39*c))
        keys=[(row[0],row[6]) for row in score()]
    else:
        label='Eyes   /   window'
        from optics import optics
        neutral,move=optics(raw,e['name'].startswith('Corneal'))
        q=q+HEAD_SCALE*neutral
        def place(vertices,m):
            local=(m*np.array([-1,1,-1])+[-322,-418,1145])*.001@inv[:3,:3].T+inv[:3,3]
            vertices.foreach_set('co',local.astype('f').ravel())
        place(ob.data.vertices,q)
        # The window cameras have different distances and bearings. Aim
        # slightly farther out for the wide, near-profile driving view.
        eye_keys={1:1.04,2:.55,3:1.04,4:.3,5:.9,6:.0,7:-.4,8:.2,9:.1,10:.2,
                  11:.1,12:0.,13:.77,14:1.06,15:1.09,16:0.,
                  17:.901,18:.433,19:.868,20:.911,21:.883,22:1.,23:.8,24:.65,
                  265:.1,266:0.,267:0.,268:.65,269:1.,270:.43,
                  271:1.113,272:1.057,273:.93}
        keys=list(eye_keys.items())+[(row[0],row[5]) for row in score() if row[0]>=25]
        delta=move(4.08,-.269)
    ob.shape_key_add(name='Basis')
    key=ob.shape_key_add(name=label)
    key.slider_min=-.7
    key.slider_max=1.6
    m=q+delta*HEAD_SCALE
    p=((m*np.array([-1,1,-1])+[-322,-418,1145])*.001@inv[:3,:3].T+inv[:3,3]).astype('f')
    key.data.foreach_set('co',p.ravel())
    for f,v in keys:key.value=v;key.keyframe_insert(data_path='value',frame=f)
    ob.active_shape_key_index=0
