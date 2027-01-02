"""Cruise. Fixed lengths taken from the APPROVED STANDING driver, not its seated derivatives.
The metric coordinates are (driver's left, towards the road, down), in mm.
The pose has no camera input. Basis columns are a local triad [across, along, hinge].
"""
from pathlib import Path
import sys,numpy as np
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'seat')]
from reference import entries,load,ROOT,TMP,bounds
from math import sin,cos
def ease(t,a,b):
    u=np.clip((t-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)
def bell(x):return np.exp(-x*x)
def norm(x):return np.linalg.norm(x,axis=-1,keepdims=True)
def unit(x):return x/np.maximum(1e-7,norm(x))
def mix(a,b,t):return a+(b-a)*np.asarray(t)[...,None]
def rot(axis,a):
    x,y,z=unit(np.array(axis,dtype=float))
    v=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    return np.eye(3)+sin(a)*v+(1.-cos(a))*v@v
def align(v,w):
    cross=np.cross(unit(v),unit(w))
    return rot(cross,np.arctan2(np.linalg.norm(cross),np.dot(unit(v),unit(w))))
OUT=HERE.parent/'scratch'/'cruise'
OUT.mkdir(exist_ok=True,parents=True)
BIND=entries()
def length(v):return np.linalg.norm(v,axis=-1)
def dot(v,w):return (v*w).sum(-1)
def xyz(x,d,h):return np.stack(np.broadcast_arrays(x,d,h),axis=-1)
def X(a):return rot([1.,0.,0.],np.deg2rad(a))
def Y(a):return rot([0.,1.,0.],np.deg2rad(a))
def Z(a):return rot([0.,0.,1.],np.deg2rad(a))
def frame(p):
    a,b,c=p[:3]
    n=unit(np.cross(b-a,c-b))
    return [np.column_stack((np.cross(t,n),t,n)) for t in [unit(b-a),unit(c-b)]]
def fix(v,a,R,b):return (v-a)@R.T+b
def rest(i):return load(BIND[i])['p'].astype(float)
def sym(n):return 1. if n%2==0 else -1.
def suffix(n):return '.L' if n%2==0 else '.R'
def names(n):return tuple(s+suffix(n) for s in (('Upper arm','Forearm','Hand') if n<2 else ('Thigh','Calf','Foot')))
def angle(p):
    a,b,c=p[:3]
    return np.degrees(np.arccos(np.clip(dot(unit(b-a),unit(c-b)),-1.,1.)))

# Measured on the outer panels, then moved into the deltoid, condyles,
# radiocarpal and talocrural joint centres. One bilateral set of spans.
ARM=np.array([[191.,-7.,241.],[256.,-34.,523.],[248.,23.,800.],[230.,36.,879.]])
LEG=np.array([[90.,0.,772.],[114.,10.,1221.],[131.,-38.,1699.],[137.,137.,1766.]])
BASE=np.vstack([np.stack([p,p*[-1.,1.,1.]]) for p in (ARM,LEG)])
SPINE=np.array([[0.,0.,772.],[0.,3.,608.],[0.,-7.,414.],[0.,-16.,175.],[0.,-4.,71.],[0.,-9.,-96.]])
BACK=('Pelvis','Lumbar','Chest','Neck','Head')
HIP=np.array([0.,-43.,561.])
ROT=np.array([X(-13.),Z(-3.)@Y(-1.6)@X(-24.),Z(-10.5)@Y(-2.5)@X(-14.),
              Z(-15.)@Y(3.0)@X(13.6),Z(-31.8)@Y(11.2)@X(1.28)])
AXIS=np.array([-1.,1.,-1.])
ZERO=np.array([-322.,-418.,1145.])
def stage(p):return (p*AXIS+ZERO)*.001
def local(p):return (p*1000.-ZERO)*AXIS

# Physical contacts with the original wheel and pedal pads.
W0=np.array([0.,351.,265.])
W=np.array([-5.,408.,187.5])
PITCH=.246
AXLE=np.array([0.,np.cos(PITCH),np.sin(PITCH)])
STEER=rot([1.,0.,0.],PITCH-.401)@rot([0.,np.cos(.401),np.sin(.401)],np.radians(-23.))
SILL=np.array([-86.,-107.,18.])
RAIL=351.72
PEDALS=np.array([0.,113.,0.])
HEEL=905.
def wheel(points):return fix(points,W0,STEER,W)
def hero_hand(v,i):
    # The approved sculpt at the grip, expressed relative to the hub and the door.
    if i==1:return wheel(v)
    # Relax the palm past the edge, around the wrist crease, not the knuckles.
    pivot=np.array([469.,237.,302.])
    y=fix(v,pivot,X(15.)@Y(-7.),pivot+SILL)
    return y
def pedal(v):return v+PEDALS
def footxf(i):
    left=(i==0)
    sole=rest(293+22*i)
    heel=rest(296+22*i)
    degrees=28. if left else 22.
    R=Z(-2. if left else 3.5)@X(-degrees)
    q=sole@R.T
    v=heel@R.T
    off=np.array([0.,0.,HEEL-v[:,2].max()])
    off[0]=(235. if left else -110.)-q[q[:,1]>np.percentile(q[:,1],75),0].mean()
    off[1]=(876. if left else 853.6)-q[:,1].max()
    centre=pedal(np.array([235.,876.,811.]) if left else np.array([-110.,853.6,837.]))
    off+=PEDALS
    tilt=.435 if left else .41
    n=np.array([0.,np.cos(tilt),np.sin(tilt)])
    tangent=np.array([0.,np.sin(tilt),-np.cos(tilt)])
    for _ in range(8):
        gap=q+off-centre
        valid=(abs(gap@tangent)<(70. if left else 63.))&(abs(gap[:,0])<(28. if left else 19.))
        off[1]+=(-13.85-np.max(gap[valid]@n))/n[1]
    off[1]+=4.89 if left else .81
    return R,off
FEET=[footxf(k) for k in (0,1)]
def shoe(p,i):
    R,b=FEET[i]
    return p@R.T+b
def spine():
    nodes=[HIP]
    for a,b,r in zip(SPINE,SPINE[1:],ROT):nodes.append(nodes[-1]+r@(b-a))
    return np.stack(nodes)
TREE=spine()
def trunk(p,n):return fix(p,SPINE[n],ROT[n],TREE[n])

def solve(a,c,guide,rest):
    """No stretching. Use the elbow or knee pole to select one point on the
    intersection circle of both spans. Reject goals beyond the fitted reach."""
    l,m=length(np.diff(rest[:3],axis=0))
    axis=unit(c-a)
    d=length(c-a)
    if not abs(l-m)<d<l+m: raise ValueError(('out of reach',c,d,l+m))
    run=(d*d+l*l-m*m)/2./d
    centre=a+run*axis
    direction=unit(guide-centre-dot(guide-centre,axis)*axis)
    return centre+np.sqrt(l*l-run*run)*direction,centre+(l+m)*.88*direction

@lru_cache(None)
def grip_source(i):
    key=BIND[i]['key']
    path=HERE/'sources'/'grips.npz'
    if path.is_file():
        with np.load(path,allow_pickle=False) as data:return data[key]
    return np.load(TMP/'posed'/(key+'.npy'))

@lru_cache(None)
def palm_basis(i):
    j=(208,242)[i]
    p=rest(j)
    q=hero_hand(grip_source(j),i)
    zone=(p[:,2]>802.)&(p[:,2]<888.)
    a=p[zone]-p[zone].mean(0);b=q[zone]-q[zone].mean(0)
    u,s,v=np.linalg.svd(b.T@a)
    return u@np.diag([1.,1.,np.linalg.det(u@v)])@v

def pose():
    result=[];poles=[];wrist=[]
    for i,(a,b,c,d) in enumerate(BASE):
        A=trunk(a,2 if i<2 else 0)
        if i<2:
            # Opposite scapulae: protract at the wheel, let the door bear weight.
            A+=np.array([3.,9.,12.]) if i==0 else np.array([8.,54.,8.])
            C=hero_hand(np.array([469.,237.,302.]) if i==0 else np.array([-134.,345.,147.]),i)
            guide=np.array([368.,-154.,280.]) if i==0 else np.array([-281.,146.,236.])
        else:
            C=shoe(c,i-2)
            guide=np.array([195.,394.,441.]) if i==2 else np.array([-168.,392.,465.])
        B,pole=solve(A,C,guide,BASE[i])
        poles.append(pole)
        r=palm_basis(i) if i<2 else FEET[i-2][0]
        wrist.append(r)
        result.append(np.array([A,B,C,C+r@(d-c)]))
    return np.stack(result),np.stack(poles),np.stack(wrist)
GOAL,POLE,WRIST=pose()
def give_report():
    print('Spine',TREE.round(1))
    print('Head origin',trunk(np.zeros(3),4).round(1))
    for i,b in enumerate(GOAL):
        print(names(i)[1],b.round(2),'mm',length(np.diff(b[:3],axis=0)).round(1),'bend',round(angle(b),1))
        assert np.max(abs(length(np.diff(BASE[i],axis=0))-length(np.diff(b,axis=0))))<1.e-6
if __name__=='__main__':give_report()
