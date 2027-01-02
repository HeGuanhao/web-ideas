"""Map the standing glove's phalanges to the tilted hand on the door.

Coordinates are driver-local millimetres. Each angle belongs to a joint, so a
fingertip turns with its distal phalanx and never slides along a straight path.
"""
import numpy as np
from reference import TMP,entries,load
from drape import R,OFFSET,local,vehicle

# Each pivot stores forward/down coordinates and the original arc length.
# Order is little, ring, middle, index. Calibrate against the curved door top.
PIVOTS=np.array([
    [[315.7,285.9,872.],[356.1,299.2,915.],[362.5,319.0,934.]],
    [[326.3,278.8,873.],[376.2,289.6,924.],[386.6,306.6,944.]],
    [[332.6,269.4,874.],[390.0,279.3,928.],[407.0,295.5,952.]],
    [[335.2,268.2,875.],[392.0,274.0,922.],[407.0,287.5,943.]]
])
PRESS=np.array([-0.198075,-0.142309,-0.116685,-0.076201])
LIFT=np.array([.297,.268,.252,.265])
DIP=np.array([.065,.065,.076,.067])
PIP=np.array([.154,.155,.15,.126])
def smooth(u):
    t=np.clip(u,0.,1.)
    return t*t*(3.-2.*t)
# Longitudinal coordinate of each *resting* finger, measured obliquely
# to the wrist. An axis aligned to world Z shortens the two curled fingers.
SLANT=np.array([.573,.486,.371,.28])
ORIGIN=np.array([-230.08799,-186.30602,-134.09275,-93.38743])
def arcs(p,ids):
    result=p[:,2].copy()
    for i,k in enumerate(SLANT):
        mask=ids==i
        result[mask]=(p[mask,2]-k*p[mask,0])/np.hypot(1.,k)-ORIGIN[i]
    return result

def groups_for(e):
    """Anatomical id and original arc parameter from the full cage."""
    v=load(e)
    s=v['p'][:,2]
    ids=np.full(len(s),-1,'i')
    if 'Phalanges' in v:
        masks=v['Phalanges']
        for i in range(4):
            f=(masks>=64+i*4)&(masks<68+i*4)
            ids[np.unique(v['tri'][f])]=i
    else:
        for i in range(4):
            if str(64+i*4)+'.L' in e['name']:
                ids[:]=i
    return ids,arcs(v['p'],ids)

def attachment(q,ids):
    """Four overlapping weights across the back of the hand.

    The MCP joints sit a full section *behind* the visible webs. The first
    phalanges are rigid by the web, not by the middle hinge. A broad graded
    influence runs back to the knuckle crown and onto the metacarpal.
    """
    x,d,h=local(q).T
    centre=np.array([482.3,465.,444.8,420.8])
    direction=np.array([.331,.273,.19,.211])
    delta=x[:,None]-centre-(d[:,None]-334.)*direction
    spread=10.35-4.65*smooth((d[:,None]-PIVOTS[:,0,0]+7.)/38.)
    buckets=np.exp(-.5*(delta/spread)**2)
    buckets/=np.maximum(1.e-9,buckets.sum(1))[:,None]
    reach=d[:,None]-PIVOTS[:,0,0]
    blend=buckets*smooth((reach+10.)/24.)
    # Give each free proximal shaft a single parent. A broad field alone
    # would pull neighbouring fingers together as they cross in projection.
    for i in range(4):
        mask=ids==i
        # Cross the last shared triangle before assigning exclusive weights.
        # A label change inside the web would fold it when two rays diverge.
        free=(334.5,351.5,358.,357.6)[i]
        u=smooth((d[mask]-free)/15.)[:,None]
        blend[mask]*=1.-u
        blend[mask,i]+=u[:,0]
    blend*=smooth((x-402.)/12.)[:,None]
    return blend

def landmarks(groups,log):
    from scipy.spatial import cKDTree
    e=next(x for x in entries() if 'continuous glove.L' in x['name'])
    q=np.load(TMP/'posed'/(e['key']+'.npy'))
    ids,t=groups_for(e)
    tree=cKDTree(q)
    for k in ('thread','leather'):
        g=groups[k]
        points=g['p']
        chosen=np.where((points[:,0]>340.)&(points[:,0]<608.)&(points[:,1]>176.)&(points[:,2]>190.)&(points[:,2]<470.))[0]
        dist,nearest=tree.query(points[chosen])
        finger=ids[nearest]
        ok=(finger>=0)&(dist<3.5)
        a=chosen[ok]
        anchors=np.zeros((len(points),4),np.uint8)
        weights=attachment(points[chosen],np.where(dist<3.5,finger,-1))
        anchors[chosen]=np.rint(255.*weights).astype(np.uint8)
        g['anchors']=anchors
        # Two spare pigment channels. Preserve the width of every seam.
        g['data'][:,2:]=0.
        g['data'][a,2]=(finger[ok]+1.)*.25
        g['data'][a,3]=np.clip((t[nearest[ok]]-876.)/106.,0.,1.)
        log('articulated',k,len(a),np.bincount(finger[ok]))
def flex(q,ids,s,angles,roll=0.,weights=None):
    """Mirror of seat.js articulation for collision tests and the Cycles rig."""
    if weights is None:weights=attachment(q,ids)
    q=local(q)
    dst=q.copy().astype(float)
    if np.ndim(angles)==1:
        angles=np.column_stack([angles,angles*PIP,angles*DIP])
    for i in range(4):
        sel=ids==i
        if not np.any(sel):continue
        p=dst[sel].copy()
        for j in (2,1):
            a,b,arc=PIVOTS[i,j]
            start,end=((-3.,13.),(-10.,11.),(-8.,8.))[j]
            theta=angles[i,j]*smooth((s[sel]-arc-start)/(end-start))
            c=np.cos(theta);u=np.sin(theta)
            x,z=p[:,1]-a,p[:,2]-b
            p[:,1]=c*x+u*z+a
            p[:,2]=c*z-u*x+b
        dst[sel]=p
    # Linear blend at the metacarpal heads, rigid rotations beyond the web.
    src=dst.copy()
    for i in range(4):
        a,b,_=PIVOTS[i,0]
        y,z=src[:,1]-a,src[:,2]-b
        c=np.cos(angles[i,0])-1.;u=np.sin(angles[i,0])
        dst[:,1]+=weights[:,i]*(c*y+u*z)
        dst[:,2]+=weights[:,i]*(c*z-u*y)
    if roll:
        x,d,z=q.T
        w=smooth((x-392.)/43.)*smooth((d-256.)/94.)*roll
        dst[:,1]+=w*.029*(dst[:,2]-286.)
        dst[:,2]-=w*(.77+.024*(dst[:,1]-252.))
    return vehicle(dst)

def reflectors():
    # Four cross-sections for the soft reflection in the paint. Bind their
    # centres to the same bones as the leather rather than animating decals.
    e=next(x for x in entries() if 'continuous glove.L' in x['name'])
    q=np.load(TMP/'posed'/(e['key']+'.npy'))
    ids,s=groups_for(e)
    q=local(q)
    probes=[]
    for i in range(4):
        mask=ids==i
        for j,arc in enumerate([PIVOTS[i,0,2]+16,PIVOTS[i,1,2]+1,
                                PIVOTS[i,2,2],float(max(s[mask]))-6.3]):
            v=q[mask&(np.abs(s-arc)<1.7)]
            center=(v.min(0)+v.max(0))*.5
            radius=min(6.3 if j==3 else 9.2,np.ptp(v[:,0])*.475)
            probes.append([round(float(x),3) for x in (*center,arc,radius)])
    return probes
def constants():
    return dict(frame=R.tolist(),offset=OFFSET.tolist(),probes=reflectors(),pivots=PIVOTS.reshape(12,3).tolist(),press=PRESS.tolist(),lift=LIFT.tolist(),pip=PIP.tolist(),dip=DIP.tolist())
