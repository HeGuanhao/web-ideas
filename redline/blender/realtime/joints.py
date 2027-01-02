"""Transfer all driver bones and put the tapping hand on a real joint chain.
The B2 pose is the glTF bind pose, so even a static viewer sees the driver.
"""
from common import *
from knuckles import AXES,CENTRES,FAN,PARTS,geometry,handtime,SECONDS
from gesture import PIVOTS
from scipy.spatial.transform import Rotation
REF=STILL-FIRST
RIGID=RT/'skeleton.npz'
FINGERS=('Little','Ring','Middle','Index')

def axis_matrix(O,direction,normal):
    y=unit(direction)
    z=unit(np.cross(normal,y))
    x=np.cross(y,z)
    m=np.eye(4)
    m[:3,:3]=TURN@np.column_stack((x,y,z));m[:3,3]=world(O)
    return m
def around(R,c):
    m=np.eye(4);m[:3,:3]=R;m[:3,3]=c-R@c
    return m

def export():
    data=read(SOURCE/'bones.json')
    names,parents=data['names'],data['parents']
    high=np.load(SOURCE/'rig.npy')
    B=np.eye(4);B[:3,:3]=YUP
    q=B@high[:LENGTH]
    base=q[REF]
    Z=np.eye(4);Z[:3,:3]=TURN*.001;Z[:3,3]=O*.001
    IZ=np.linalg.inv(Z)
    relative=IZ@q@np.linalg.inv(base)@Z
    score=np.load(WORK/'finger/score.npz')
    angles=score['angles'][:LENGTH]
    flex=handtime(SECONDS)[:LENGTH]
    extra=[]
    fingers=[]
    for f,points in enumerate(CENTRES):
        end=np.vstack([points[1:],points[2]+points[2]-points[1]])
        chain=relative[:,7]
        for h,(a,b) in enumerate(zip(points,end)):
            parents.append(7 if h==0 else len(names)-1)
            names.append(FINGERS[f]+('.MCP.L','.PIP.L','.DIP.L')[h])
            extra.append(axis_matrix(a,b-a,AXES[f]))
            theta=angles[:,f,min(h,1)]*(.48 if h==2 else 1.)
            rotors=[rot(AXES[f],-v) for v in theta]
            if h==0:rotors=[X(np.degrees(FAN[f]*t))@v for v,t in zip(rotors,flex)]
            chain=chain@np.stack([around(R,a) for R in rotors])
            fingers.append(chain)
    relative=np.concatenate([relative,np.stack(fingers,1)],axis=1)
    base=np.vstack([base,np.stack(extra)])
    q=Z@relative@IZ@base
    # glTF parent-local translation and normalized rotation. Never animate scale.
    local=q.copy()
    for j,k in enumerate(parents):
        if k>=0:local[:,j]=np.linalg.inv(q[:,k])@q[:,j]
    r=Rotation.from_matrix(local[:,:,:3,:3].reshape(-1,3,3)).as_quat().reshape(*local.shape[:2],4)
    for f in range(1,len(r)):
        r[f,dot(r[f],r[f-1])<0]*=-1
    # Retain even tiny translations needed by non-connected clavicles.
    assert np.max(abs(relative[REF]-np.eye(4)))<.0001
    # Inverting the Blender matrices directly would leave residual scale from
    # IK (especially at the thighs). Reconstruct the rigid hierarchy exactly
    # as a glTF client will do it, including the preceding quaternion fit.
    rest=local[REF].copy()
    rest[:,:3,:3]=Rotation.from_quat(r[REF].astype('f')).as_matrix()
    rest[:,:3,3]=rest[:,:3,3].astype('f')
    def global_bind(k):
        return global_bind(parents[k])@rest[k] if parents[k]>=0 else rest[k]
    base=np.stack([global_bind(j) for j in range(len(names))])
    np.savez(RIGID,names=names,parents=parents,offset=local[:,:,:3,3],rotation=r,relative=relative,inverse=np.linalg.inv(base))
    log(len(names),'bones',names, 'range',np.min(angles),np.max(angles))

def weights4(i,d):
    n=len(d['p']);w=np.zeros((n,31))
    if i<81 and i!=0:w[:,4]=1.
    elif i>=320:w[:,4]=1.
    else:w[:,:17]=samples(i)[d['j']]
    if i in PARTS:
        _,ids,arc,weights=geometry(i)
        j=d['j']
        finger=weights[j]*w[:,7:8]
        w[:,7]-=finger.sum(1)
        for k in range(4):
            span=arc[j]
            b,c=PIVOTS[k,1:,2]
            m=ids[j]==k
            p=ease(span,b-10.75,b+10.75)*m
            v=ease(span,c-8.7,c+8.7)*m
            a=19+3*k
            w[:,a:a+3]=finger[:,k:k+1]*np.stack([1.-p,p-v,v],1)
    # Keep four influences, quantize with a conserved total of exactly 65535.
    w=np.maximum(0,w)
    a=np.argsort(-w,axis=1,kind='stable')[:,:4]
    mass=np.take_along_axis(w,a,1)
    mass=mass/mass.sum(1,keepdims=True)
    q=np.diff(np.rint(np.cumsum(mass,axis=1)*65535.),axis=1,prepend=0)
    a[q==0]=0
    assert np.all((q>=0)&(q<=65535)) and np.all(q.sum(1)==65535.)
    return a.astype('B'),q.astype('<u2')
def dense(ind,mass):
    w=np.zeros((len(ind),31))
    for k in range(ind.shape[1]):w[np.arange(len(ind)),ind[:,k]]+=mass[:,k]/65535.
    return w
def skin_at(m,w):
    return (w@m[:,:3].reshape(len(m),12)).reshape(-1,3,4)
if __name__=='__main__':export()
