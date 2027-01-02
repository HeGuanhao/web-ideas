"""Editable planted limbs for B. The two-bone IK has no stretch. Each moving
joint has its own pole. Only the pole and the shoulder or hip socket move in
the authored take. The car holds the four effectors in world space.
"""
from pathlib import Path
import math,sys
import bpy
from mathutils import Vector,Matrix
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import entries,TMP
import limbs
from acting import score,breathe

RIG='B   /   Seated limbs'
FIX='Seat'
AXIS=np.array([-1.,1.,-1.])
BASE=np.array([-322.,-418.,1145.])
def point(p):return Vector((AXIS*np.asarray(p)+BASE)*.001)
def delta(p):return Vector(AXIS*np.asarray(p)*.001)
def coords(p):return (np.array(p)*1000.-BASE)*AXIS
def names(i):
    suffix='.L' if i%2==0 else '.R'
    return tuple(v+suffix for v in (('Upper arm','Forearm','Palm') if i<2 else ('Thigh','Shin','Foot')))
def new_empty(c,label,p,kind,size):
    ob=bpy.data.objects.new(label,None)
    c.objects.link(ob)
    ob.location=point(p)
    ob.empty_display_type=kind
    ob.empty_display_size=size
    ob.show_in_front=True
    ob.hide_render=True
    return ob

def make(action):
    sc=bpy.context.scene
    c=bpy.data.collections.get('00   /   Performance')
    if not c:c=sc.collection
    a=bpy.data.armatures.new('B   /   Contact skeleton')
    rig=bpy.data.objects.new(RIG,a)
    c.objects.link(rig)
    a.display_type='STICK'
    rig.show_in_front=True
    rig.hide_render=True
    rig['take']='25–264  •  回眸与复位。手腕与脚踝的圆环锁定接触点，菱形标记控制肘膝朝向。'
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    anchor=a.edit_bones.new(FIX)
    anchor.head=point([0.,-52.,551.])
    anchor.tail=point([0.,-61.,440.])
    for i,links in enumerate(limbs.LINKS):
        A,B,C,D=[point(p) for p in links]
        Z=(B-A).cross(C-B).normalized()
        prev=None
        for j,n in enumerate(names(i)):
            b=a.edit_bones.new(n)
            b.head=point(links[j]);b.tail=point(links[j+1])
            b.align_roll(Z)
            b.parent=prev or anchor
            b.use_connect=j>0
            if j==2:b.use_inherit_rotation=False
            prev=b
    bpy.ops.object.mode_set(mode='OBJECT')
    poles=[]
    restangle=limbs.angle(limbs.LINKS)
    for i,label in enumerate(limbs.LABELS):
        root,hinge,tip=[rig.pose.bones[n] for n in names(i)]
        tip.lock_rotation=(True,True,True)
        for pb in (root,hinge,tip):
            pb.ik_stretch=0.
            pb.lock_scale=(True,True,True)
        hinge.lock_ik_x=True;hinge.lock_ik_y=True;hinge.use_ik_limit_z=True
        hinge.ik_min_z,hinge.ik_max_z=np.deg2rad(limbs.LIMITS[i]-restangle[i])
        target=new_empty(c,'Plant   /   '+label,limbs.LINKS[i,2],'CIRCLE',.048)
        target.rotation_euler=(delta(limbs.LINKS[i,3]-limbs.LINKS[i,2])).to_track_quat('Z','Y').to_euler()
        target.lock_location=(True,True,True)
        pole=new_empty(c,'Pole   /   '+label,limbs.solve()[1][i],'CUBE',.018)
        poles.append(pole)
        ik=hinge.constraints.new('IK')
        ik.name='Two links • fixed length'
        ik.target=target;ik.pole_target=pole;ik.pole_angle=0.
        ik.chain_count=2;ik.use_stretch=False
        ik.iterations=100
    for k in action:
        f=k[0]
        p,pole=limbs.solve(k[4],breathe(f))
        for i in range(4):
            root=rig.pose.bones[names(i)[0]]
            root.location=root.bone.matrix_local.to_3x3().inverted()@delta(p[i,0]-limbs.LINKS[i,0])
            root.keyframe_insert('location',frame=f,group=root.name)
            ob=poles[i]
            ob.location=point(pole[i])
            ob.keyframe_insert('location',frame=f,group='Elbow' if i<2 else 'Knee')
    sc.frame_set(1)
    bpy.context.view_layer.update()
    return rig

def evaluate(rig):
    xyz=[];rot=[]
    for i in range(4):
        bones=[rig.pose.bones[n] for n in names(i)]
        xyz.append([coords(pb.head) for pb in bones]+[coords(bones[-1].tail)])
        rot.append([np.array((b.matrix@b.bone.matrix_local.inverted()).to_3x3())*AXIS*AXIS[:,None] for b in bones])
    return np.array(xyz),np.array(rot)

def audit(rig,action,strict=True):
    err=[];deviation=[];hinges=[];lengths=[]
    sc=bpy.context.scene
    for k in action:
        frame=k[0]
        f=math.floor(frame)
        sc.frame_set(f,subframe=frame-f)
        p,pole=limbs.solve(k[4],breathe(frame))
        actual,R=evaluate(rig.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        r=limbs.transforms(p)[0]
        delta=np.linalg.norm(actual-p,axis=2)
        turn=np.concatenate([r,np.tile(np.eye(3),(4,1,1,1))],axis=1)
        err.append(delta)
        deviation.append(np.abs(R-turn).max(axis=(2,3)))
        lengths.append(abs(limbs.span(np.diff(actual,axis=1))-limbs.span(np.diff(limbs.LINKS,axis=1))))
        hinges.append(limbs.angle(actual))
        if not strict and len(err)==1:
            print('SAMPLE actual minus solved',np.round(actual-p,3),flush=True)
    print('Rigged keys',len(action),'peak error mm',np.max(err,axis=0).round(5),flush=True)
    print('Rotation difference',np.max(deviation,axis=0).round(6),flush=True)
    print('Stretch mm',round(np.max(lengths),6),'flexion range',np.column_stack([np.min(hinges,0),np.max(hinges,0)]).round(2),flush=True)
    if strict:
        assert np.max(err)<.08 and np.max(deviation)<.001 and np.max(lengths)<.0015
        assert np.all((hinges>=limbs.LIMITS[:,0])&(hinges<=limbs.LIMITS[:,1]))
    sc.frame_set(1)

if __name__=='__main__':
    keys=score(35.,5.3)
    rig=make(keys)
    audit(rig,keys,'--inspect' not in sys.argv)
