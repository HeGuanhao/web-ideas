"""Driver-space two-link solves, millimetres. +X left, +D forwards, +H down.

The same joints define the editable Blender IK, garment skin weights,
contact sweeps and browser deformation. The approved finger action is local
to the planted wrist, never a part of the two-link solve.
"""
import numpy as np
from reference import FULCRUM,NEUTRAL
from acting import turn,score,breathe
from gesture import smooth

LABELS=('arm.L','arm.R','leg.L','leg.R')
# A, hinge, support, extremity direction. These are the centres of the
# jacket cap, elbow, wrist crease, femoral head, patella and ankle sections.
LINKS=np.array([
    [[165.,-126.,188.],[421.,-31.,270.],[469.,237.,302.],[504.,307.,330.]],
    [[-156.,-84.,191.],[-243.,158.,321.],[-134.,345.,147.],[-118.,414.,102.]],
    [[ 91.,-50.,560.],[119.,349.,551.],[128.,585.,818.],[133.,734.,852.]],
    [[-82.,-19.,559.],[-108.,380.,549.],[-106.,618.,814.],[-101.,768.,850.]]
])
# Useful mechanical range in this seated performance, in degrees of flexion.
LIMITS=np.array([[8.,144.],[8.,144.],[6.,147.],[6.,147.]])
def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-9)
def dot(a,b):return (a*b).sum(axis=-1)
def span(a):return np.sqrt(dot(a,a))
def angle(p):
    a,b,c=(p[...,i,:] for i in range(3))
    return np.rad2deg(np.arccos(np.clip(dot(unit(b-a),unit(c-b)),-1.,1.)))

def solve(lean=0.,breath=0.):
    """No stretching. Each hinge lies on the intersection circle of its links.

    The driver leans into the door. Intersect its elbow circle with a
    horizontal plane near the rail instead of forcing that forearm to lift.
    The other elbow and knees use their neutral pole directions.
    """
    a,b,c=(LINKS[:,i] for i in range(3))
    L0=span(b-a);L1=span(c-b)
    A=a.copy()
    r=a[:2]-FULCRUM
    angles=lean*np.array([[.187,.012,.043]]*2)
    A[:2]+=turn(r,angles)-r+[6.65*lean,1.27*lean+2.53*breath,2.15*lean-1.82*breath]
    # Feet stay against the floor. Weight shifts are small at the hip.
    A[2:]+=np.array([1.62*lean,.41*breath,-.37*breath])
    A[2:,1]-=np.array([1.13,-1.13])*lean
    axis=unit(c-A);distance=span(c-A)
    along=(distance*distance+L0*L0-L1*L1)/(2.*distance)
    radius=np.sqrt(np.maximum(0.,L0*L0-along*along))
    center=A+along[:,None]*axis
    ray=unit(b-center-dot(b-center,axis)[:,None]*axis)
    up=np.array([0.,0.,1.])
    v=unit(up-axis[0,2]*axis[0]);u=np.cross(axis[0],v)
    h=np.clip((b[0,2]-center[0,2])/(v[2]*radius[0]),-1.,1.)
    ray[0]=h*v+np.sign(np.dot(ray[0],u))*np.sqrt(1.-h*h)*u
    B=center+radius[:,None]*ray
    pose=LINKS.copy()
    pose[:,0]=A;pose[:,1]=B
    poles=B+ray*212.
    return pose,poles

def basis(p):
    a,b,c=(p[:,i] for i in range(3))
    normal=unit(np.cross(b-a,c-b))
    y=unit(np.stack([b-a,c-b],axis=1))
    z=np.repeat(normal[:,None],2,axis=1)
    return np.stack([np.cross(y,z),y,z],axis=-1)

def transforms(current):
    rotation=basis(current)@np.swapaxes(basis(LINKS),-1,-2)
    offset=current[:,:2]-(rotation@LINKS[:,:2,:,None])[...,0]
    return rotation,offset

def bind(p,group):
    """Two local influences and a fixed remainder, shared across cut seams.
    A separate, constant extremity weight avoids dragging the glove fingers
    and the sole with the turn of the forearm or the shin.
    """
    x,d,h=p.T
    leg=group==10 or group==12
    index=((x<0.).astype(int)+(2 if leg else 0))
    a,b,c=(LINKS[index,i] for i in range(3))
    bisect=unit(unit(b-a)+unit(c-b))
    # Blend in the elbow plane, including the cloth on the inside.
    r=53. if not leg else 71.
    second=smooth(.5+.5*dot(p-b,bisect)/r)
    if leg:
        flex=smooth((d+58.)/178.)*smooth((h-467.)/55.)
        flex*=1.-smooth((h-609.)/52.)*(1.-smooth((d-81.)/185.))
        anchor=smooth((dot(p-c,unit(c-b))+109.)/83.)
    else:
        left=smooth((x-124.)/137.)*smooth((380.-h)/82.)*smooth((d+222.)/78.)
        right=smooth((-x-103.)/111.)*smooth((391.-h)/80.)*smooth((d+193.)/115.)
        right+=(1.-right)*smooth((-x-34.)/58.)*smooth((d-3.)/105.)
        flex=np.where(x>0,left,right)
        anchor=smooth((dot(p-c,unit(c-b))+99.)/79.)
        # The lower quarter of the loaded knit and the back of the cuff
        # are in static friction, but the upper side of the sleeve can roll.
        plant=smooth((x-297.)/80.)*smooth((h-254.)/55.)
        flex*=1.-plant
    if group in (11,12):
        flex=np.ones_like(x);anchor=np.ones_like(x)
    first=flex*(1.-anchor)*(1.-second)
    second=flex*(1.-anchor)*second
    rigid=flex*anchor
    return index,np.column_stack([first,second,rigid])

def acted(p,g,pose):
    idx,weights=bind(p,g)
    R,t=transforms(pose)
    out=p.copy()
    for j in range(2):
        moved=(R[idx,j]@p[...,None])[...,0]+t[idx,j]
        out+=(moved-p)*weights[:,j,None]
    return out

def trials():
    for f,_,_,_,lean,*_ in score(35.,5.3):yield f,lean,breathe(f)
    for n in (-.54,.83):
        for b in (-1.,1.):yield 0.,n,b

if __name__=='__main__':
    poses=np.stack([solve(a,b)[0] for _,a,b in trials()])
    print('Rest shoulder/elbow and thigh/knee lengths',span(np.diff(LINKS[:,:3],axis=1)).round(2))
    print('Max link error (mm)',abs(span(np.diff(poses[:,:,:3],axis=2))-span(np.diff(LINKS[:,:3],axis=1))).max())
    print('Flexion degrees',np.column_stack([angle(poses).min(0),angle(poses).max(0)]).round(2))
    print('Hinge displacement, mm',np.max(np.abs(poses[:,:,1]-LINKS[:,1]),axis=0).round(2))
    np.testing.assert_allclose(solve()[0],LINKS,atol=.00001)
    assert np.all((angle(poses)>=LIMITS[:,0])&(angle(poses)<=LIMITS[:,1]))
