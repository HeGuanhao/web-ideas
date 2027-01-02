"""Build in standing B first. Four IK goals with hinged poles, and a five-part
pelvis-to-skull chain. Key 1 records the source, key 49 the fitted design.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Matrix,Vector
from bindings import *
SEATED=49
RIG='B  /  Standing rig'
LIMITS=np.array(((2.,144.),(2.,144.),(2.,151.),(2.,151.)))
def point(p):return Vector(stage(np.asarray(p)))
def axis(p):return Vector(np.asarray(p)*AXIS)
def localmat(m):
    out=Matrix((m[:3,:3]*AXIS[:,None]*AXIS[None,:]).tolist()).to_4x4()
    out.translation=point(m[:3,3])-out.to_3x3()@point(np.zeros(3))
    return out
def readmat(m):
    out=np.eye(4);a=np.array(m)
    out[:3,:3]=a[:3,:3]*AXIS[:,None]*AXIS[None,:]
    out[:3,3]=local(a[:3,:3]@stage(np.zeros(3))+a[:3,3])
    return out
def matrix_set(rig):
    return np.array([readmat(rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n in NAMES])

def empty(col,label,point0,size,kind):
    c=bpy.data.objects.new(label,None)
    col.objects.link(c)
    c.empty_display_type=kind
    c.empty_display_size=size
    c.show_in_front=True
    c.hide_render=True
    c.location=point(point0)
    c.rotation_mode='QUATERNION'
    return c

def key(pb,frame):
    pb.keyframe_insert(data_path='location',frame=frame,group=pb.name)
    pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=pb.name)
def build(sc):
    sc.frame_start=1;sc.frame_end=SEATED;sc.frame_set(1)
    sc.timeline_markers.clear()
    col=bpy.data.collections.new('00  /  Standing IK')
    sc.collection.children.link(col)
    a=bpy.data.armatures.new(RIG)
    rig=bpy.data.objects.new(RIG,a)
    col.objects.link(rig)
    rig.hide_render=True;rig.show_in_front=True;a.display_type='STICK'
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(n,head,tail,roll,parent=None,connection=False):
        b=a.edit_bones.new(n)
        b.head=point(head);b.tail=point(tail)
        b.align_roll(axis(roll))
        b.parent=parent;b.use_connect=connection
        return b
    last=None
    for i,n in enumerate(BACK):
        last=bone(n,SPINE[i],SPINE[i+1],[0.,1.,0.],last,i>0)
    for i,base in enumerate(BASE):
        Z0=frame(base)[0][:,2]
        if i<2:
            pivot=np.array([22.*sym(i),22.,206.])
            last=bone('Clavicle'+suffix(i),pivot,base[0],[0.,0.,-1.],a.edit_bones['Chest'])
            last.use_deform=False
        else:last=a.edit_bones['Pelvis']
        for j,n in enumerate(names(i)):
            last=bone(n,base[j],base[j+1],Z0,last,j!=0 or i<2)
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in rig.pose.bones:
        b.rotation_mode='QUATERNION'
        b.ik_stretch=0.
        b.lock_scale=(True,True,True)
    for i,tab in enumerate(BASE):
        n=names(i)
        root,hinge,effector=(rig.pose.bones[label] for label in n)
        hinge.lock_ik_x=True;hinge.lock_ik_y=True
        hinge.use_ik_limit_z=True
        hinge.ik_min_z,hinge.ik_max_z=np.deg2rad(LIMITS[i]-angle(tab))
        goal=empty(col,'Plant  /  '+n[2],tab[2],.06,'CIRCLE')
        pole=empty(col,'Pole  /  '+n[1],tab[1],.022,'CUBE')
        ik=hinge.constraints.new('IK')
        ik.name='No stretch • two bone'
        ik.target=goal;ik.pole_target=pole;ik.pole_angle=0.
        ik.chain_count=2;ik.use_stretch=False
        ik.iterations=500
        rot=effector.constraints.new('COPY_ROTATION')
        rot.target=goal
        rot.target_space=rot.owner_space='WORLD'
        rot.mix_mode='REPLACE'
        for f,p in [(1,tab),(SEATED,GOAL[i])]:
            goal.location=point(p[2])
            m=effector.bone.matrix_local
            if f==SEATED:m=localmat(TRANSFORMS[5+3*i+2])@m
            goal.rotation_quaternion=m.to_quaternion()
            if f==1:old=goal.rotation_quaternion.copy()
            else:goal.rotation_quaternion.make_compatible(old)
            pen=unit(p[2]-p[0])
            e=p[1]-p[0]
            pole.location=point(p[1]+unit(e-pen*dot(e,pen))*293.)
            key(goal,f);key(pole,f)
    for n in (*BACK,'Clavicle.L','Clavicle.R'):
        key(rig.pose.bones[n],1)
    sc.frame_set(SEATED)
    for i,n in enumerate(BACK):
        b=rig.pose.bones[n]
        b.matrix=localmat(TRANSFORMS[i])@b.bone.matrix_local
        key(b,SEATED);bpy.context.view_layer.update()
    for i in range(2):
        b=rig.pose.bones['Clavicle'+suffix(i)]
        p=BASE[i,0]
        target=GOAL[i,0]
        # The sternoclavicular attachment may glide with the scapula. Place
        # the head so the shoulder socket is reached with no bone stretch.
        base=local(np.array(b.bone.head_local))
        current=target-trunk(base,2)
        rotation=align(ROT[2]@(p-base),current)@ROT[2]
        b.matrix=localmat(matrix(rotation,p,target))@b.bone.matrix_local
        key(b,SEATED);bpy.context.view_layer.update()
    rig['source']='driver-v2-standing-b-hands.blend'
    rig['pose']='01 • 站姿绑定    49 • 座舱校形。中间帧只供检查骨架插值。'
    sc.timeline_markers.new('01   /   Bind',frame=1)
    sc.timeline_markers.new('49   /   Cruise',frame=SEATED)
    sc.frame_set(SEATED)
    return rig

def check(sc,rig,strict=True,quiet=False):
    results=[]
    for frame_no,ref,trans in [(1,BASE,np.tile(np.eye(4),(len(NAMES),1,1))),(SEATED,GOAL,TRANSFORMS)]:
        sc.frame_set(frame_no)
        bpy.context.view_layer.update()
        actual=matrix_set(rig)
        data=np.stack([np.stack([local(np.array(rig.pose.bones[n].head)) for n in names(i)]+[local(np.array(rig.pose.bones[names(i)[-1]].tail))]) for i in range(4)])
        dif=np.max(length(data-ref))
        dev=np.max(abs(trans[:,:3,:3]-actual[:,:3,:3]))
        err=np.max(abs(length(np.diff(data,axis=1))-length(np.diff(BASE,axis=1))))
        bend=np.array([angle(p) for p in data])
        if not quiet:
            print('FRAME',frame_no,'MAX mm',round(dif,6),'axes',round(dev,6),'stretch',round(err,6),'hinges',bend.round(2),flush=True)
            if dif>.06 or dev>.001:
                print('delta',np.round(data-ref,3))
                print('rot',[(n,float(np.max(abs(r[:3,:3]-k[:3,:3])))) for n,r,k in zip(NAMES,trans,actual) if np.max(abs(r[:3,:3]-k[:3,:3]))>.0001],flush=True)
        results.append({'frame':frame_no,'joint_error_mm':float(dif),'length_error_mm':float(err),'angular_basis_error':float(dev),'flexion_degrees':bend.tolist()})
        if strict:
            assert dif<.06 and err<.002 and dev<.0003
            assert np.all((bend>=LIMITS[:,0])&(bend<=LIMITS[:,1]))
    return results

if __name__=='__main__':
    sc=bpy.context.scene
    rig=build(sc)
    check(sc,rig,False)
