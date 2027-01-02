"""Hand on the door. Use a continuous taper and three straight phalanges.

Rays are expressed in the articulated frame of the glove. The standing
surface supplies material coordinates, not the section's changing width.
All angles and twists are transferred to the welts by the garment fitter.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from gesture import SLANT,arcs

# Entry, proximal hinge, distal hinge, padded tip. Each row holds the
# material coordinate, XYZ of the joint and the two full diameters in mm.
RAYS=[
 [(885,480.8,328.8,288.8,18.4,17.),(915,492.5,356.1,298.6,16.16,15.58),
  (934,495.1,362.5,318.4,14.34,14.06),(952,495.6,361.6,334.3,12.89,12.61)],
 [(892,467.8,348.7,279.7,20.68,19.8),(924,476.45,376.2,289.0,18.92,18.30),
  (944,478.85,386.6,306.0,16.97,16.65),(972,479.3,387.2,329.5,14.98,14.65)],
 [(894,449.,355.6,269.7,22.47,21.3),(928,454.,390.,278.8,20.86,20.08),
  (952,456.2,407.,295.,18.60,18.23),(981,456.92,412.7,318.8,16.35,16.06)],
 [(892,425.,356.,268.,22.0,21.18),(922,429.8,392.,273.5,20.15,19.51),
  (943,430.2,407.,287.,18.18,17.64),(965,431.,411.,305.,15.91,15.64)]
]

def fillet(x,r):
    # Convolve the intersection of two straight segments with a small
    # box kernel. All curvature is confined to the lining around the bone.
    d=np.clip(x,-r,r)
    return .5*(d+r)**2/(2.*r)+np.maximum(0.,x-r)

def meridian(i,t):
    row=np.array(RAYS[i])
    m=row[:,0]
    step=np.diff(row[:,1:4],axis=0)/np.diff(m)[:,None]
    def path(x):
        r=row[0,1:4]+(x-m[0])[:,None]*step[0]
        for j in [1,2]:
            r+=fillet(x-m[j],6.73 if j==1 else 5.77)[:,None]*(step[j]-step[j-1])
        return r
    def unit(v):return v/np.linalg.norm(v,axis=1)[:,None]
    along=unit(path(t+5.42)-path(t-5.42))
    # Parallel lateral rail. The dorsal normal turns over the PIP and
    # becomes anterior at the hanging tip. Do not yaw it sideways again.
    rail=np.array([-1.,.11,-.275])
    side=unit(rail-(along@rail)[:,None]*along)
    normal=unit(np.cross(side,along))
    diam=PchipInterpolator(m,row[:,4:])(np.clip(t,m[0],m[-1]))
    return path(t),side,normal,diam

def sculpt(p,tri,labels,q):
    from pose import ss
    ids=np.full(len(p),-1,'i')
    for i in range(4):ids[tri[(labels>=64+4*i)&(labels<68+4*i)]]=i
    arc=arcs(p,ids)
    source=q.copy()
    bridge=np.zeros(len(p))
    for i,k in enumerate(SLANT):
        mask=ids==i
        a=arc[mask]
        entry,pip,dip,_=np.array(RAYS[i])[:,0]
        x,y,z=p[mask].T
        section=np.column_stack(((x+k*z)/np.hypot(1.,k),y))
        # Fit the centres only. Do not inherit rings of varying diameter
        # from the relaxed bind glove or distort them as the fingers fan.
        end=a.max()
        samples=np.arange(entry+5.,end-1.,1.2)
        middle=[]
        for t in samples:
            pts=section[abs(a-t)<2.3]
            if len(pts)<18:pts=section[np.argsort(abs(a-t))[:37]]
            middle.append(np.percentile(pts,[1.,99.],axis=0).mean(0))
        middle=gaussian_filter1d(middle,1.98,axis=0)
        mid=PchipInterpolator(samples,middle)(np.clip(a,*samples[[0,-1]]))
        mid+=np.minimum(0.,a-samples[0])[:,None]*(middle[6]-middle[0])/7.2
        local=section-mid
        r=np.linalg.norm(local,axis=1)
        center,side,back,diam=meridian(i,a)
        # A lightly flattened dorsal side with soft, uninterrupted edges.
        c,b=(local/np.maximum(1.e-6,r)[:,None]).T
        power=2.17+(.36+.49*np.exp(-((a-pip)/7.1)**2)+.2*np.exp(-((a-dip)/5.65)**2))*ss(c,0.,.77)
        norm=(abs(c)**power+abs(b)**power)**(-1./power)
        across=.5*diam[:,0]*b*norm
        depth=.5*diam[:,1]*c*norm
        # Round over the very last pad. Preserve the pole of the original
        # topology so that no set of triangles collapses onto the same point.
        cap=.51*diam[:,0]
        w=np.maximum(0.,a-end+cap)/cap
        toe=np.sqrt(np.maximum(.0001,1.-w*w))
        radius=np.minimum(1.,r/np.maximum(1.,cap*.90))
        toe+=(radius-toe)*ss(w,.65,.91)
        def bell(d):return np.exp(-d*d)
        knuckle=a-pip+.10*across
        nail=a-dip-.082*across
        # Only the back gets an extensor ridge and the short pair of
        # compression folds. The side silhouette always tapers.
        pad=1.33*bell(knuckle/5.51)+.78*bell(nail/4.35)
        # The hide is drawn taut over the head of the bone. Two displaced
        # pressure lines fade in from opposite sides, stopping short of
        # encircling the finger. A shorter crease sits at the distal joint.
        n=.15*(i-1.3)
        fold=-.74*bell((knuckle-2.21+.11*across-n)/1.48)*ss(b,.92,-.31)
        fold-=.65*bell((knuckle+2.79-.2*across)/1.39)*ss(b,-.74,.21)
        fold-=.47*bell((knuckle+5.86+.11*across)/1.34)*ss(b,.81,-.14)
        fold-=.445*bell((nail-.88+.074*across)/1.31)*ss(b,-.92,.11)
        fold-=.326*bell((nail+2.23-.09*across)/1.19)*ss(b,.71,-.24)
        depth+=ss(c,.15,.79)*(pad+fold)
        shape=center+back*(depth*toe)[:,None]+side*(across*toe)[:,None]
        # Let the dorsal skin meet the hand first. The palm side has
        # webbing between adjacent rays, so pick up the lining later.
        front=ss(c,.04,.84)
        f=ss(a,entry-4.5-front*13.,entry+10.5-front*9.)
        bridge[mask]=ss(a,entry-15.,entry-2.)*ss(a,entry+19.,entry+9.)
        relief=[.52,1.5,1.84,.64][i]*bell((a-entry+7.)/12.7)
        q[mask]+=back*(front*relief*ss(a,entry-20.,entry-9.))[:,None]
        q[mask]+=(shape-q[mask])*f[:,None]
    # Diffuse the displacement through the webs. Using the difference
    # field preserves the web arch and avoids shrinking the section.
    from scipy.sparse import coo_matrix
    i=tri.ravel()
    j=tri[:,[1,2,0]].ravel()
    adj=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(q),len(q))).tocsr()
    adj=adj.multiply(1./np.maximum(1,adj.sum(1))).tocsr()
    delta=q-source
    for _ in range(20):
        delta+=.66*bridge[:,None]*(adj@delta-delta)
    return source+delta
