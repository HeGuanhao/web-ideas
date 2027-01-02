"""Cabriolet fitting block. All sections in the local millimetre frame.
The high resolution thumb, head and garment remain in the source archive.
This solve only moves a copy. Shoulder tapes are transferred in surface space.
"""
from reference import *
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
import functools
from math import pi
from numpy import sin,cos,exp,sqrt
OUT=TMP/'posed'
OUT.mkdir(exist_ok=True,parents=True)
HEAD=np.array([7.,-1.,-34.])
SCALE=BLOCK_SCALE
PIVOT=HEAD+[0.,1.,62.]
ARM_N=112
def unit(v):return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def ss(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3-2*t)
def bell(x):return exp(-x*x)
def curve(x,rows,smooth=False,deriv=0):
    tab=np.array(rows,float)
    c=(CubicSpline if smooth else PchipInterpolator)(tab[:,0],tab[:,1:])
    return c(np.clip(x,tab[0,0],tab[-1,0]),nu=deriv)
def xyz(a,b,c):
    return np.stack(np.broadcast_arrays(a,b,c),axis=-1)
def mix(a,b,k):return a+(b-a)*np.asarray(k)[...,None]
def sign(name): return -1 if '.R' in name else 1
def torso(p):
    x,d,h=p.T
    # Upright at the collar, gently reclined against the backrest at the lumbar.
    x0,front,drop,w,l=curve(h,[
        (70,7,-1,39,1.043,1.043),(116,7,-1,87,1.043,1.043),
        (174,7,-4,144,1.02,1.014),(212,7,-10,177,.99,.993),
        (271,6,-21,227,.97,.973),(338,4,-31,279,.965,.958),
        (411,3,-39,340,.963,.95),(480,1,-48,396,.96,.935),
        (540,0,-54,434,.976,.922),(584,0,-57,454,.99,.91),
        (617,0,-61,469,1.,.905),(681,0,-61,512,1.,.90),
        (780,0,-61,591,1.,.90)]).T
    yaw=.099*ss(h,80,165)*ss(h,605,231)
    bias=ss(abs(x),100,212)*ss(h,412,248)
    nx=w*x*cos(yaw)+l*d*sin(yaw)+x0
    nd=l*d*cos(yaw)-w*x*sin(yaw)+front
    dh=drop-.097*d*ss(h,132,265)*ss(h,535,386)
    # Load the left yoke, open the other shoulder toward the wheel.
    dh-=bias*ss(x,50,214)*13.
    nd+=bias*ss(-x,85,188)*18.
    # The armscye turns with the arm. Blend back into the front flanks.
    side=ss(-x,105,175)*ss(h,182,240)*ss(h,440,355)
    nx+=side*(.25*d+6.)
    nd+=side*(.19*(h-295.)-.110*d)
    dh-=side*(.26*d+1.12)
    # Two small folds only where the belt bows into the lap.
    t=h-564.+.485*abs(x)+.105*x
    nd+=ss(d,24,79)*ss(abs(x),12,80)*ss(h,421,492)*(
        3.25*bell((t+16)/14)-4.62*bell((t-9)/12)+2.3*bell((t-30)/12))
    nd+=ss(d,15,92)*ss(h,440,552)*(.074*(h-523))
    return xyz(nx,nd,dh)

def head(p,skin=False):
    # The upper neck belongs to the skull. Keep the base under the knit.
    a=p*SCALE+HEAD
    if not skin:return a
    # Release the extra corner extension from the old standing sculpt.
    # Translate both vermilion rolls together. Never scale the cupid's bow.
    x,d,h=p.T
    u=np.abs(x)
    side=np.tanh(x/5.)
    gate=ss(d,79.,96.)*ss(u,4.,16.)*bell((h-80.)/10.)
    end=gate*bell((u-22.35)/11.93)
    a[:,0]-=1.33*side*end
    a[:,2]+=(1.139+.134*side)*end
    a[:,1]+=.194*gate*bell((u-24.1)/4.48)
    # Round out the mandibular body under the cheek, without changing
    # the chin point, the bite or the ear. The broad underside rolls into
    # the neck first. The change eases out at both ends of the jawline.
    jaw=(ss(d,8.,38.)*ss(d,101.,57.)*ss(u,8.,34.)*ss(u,66.,51.)
         *bell((h-(82.9+.39*d))/20.4))
    a[:,2]+=2.58*jaw
    a[:,0]+=side*.92*jaw
    a[:,1]+=.49*jaw
    # Carry the front chin into the cheek before the mandible turns
    # towards the ear. Keep the lip corners and the tragus untouched.
    sweep=ss(d,48.,88.)*ss(d,108.,99.)*ss(u,7.,26.)*ss(u,51.,38.)
    turn=ss(d,6.,31.)*ss(d,84.,63.)*ss(u,27.,48.)*ss(u,67.,56.)
    a[:,0]+=side*(1.56*sweep*bell((h-95.5)/17.)+1.05*turn*bell((h-80.)/16.))
    a[:,1]+=.81*sweep*bell((h-94.)/15.)
    a[:,2]+=1.72*turn*bell((h-(78.+d*.36))/14.)
    # A small flatter landing under the mental eminence in three quarters.
    pad=ss(d,62.,87.)*ss(h,95.,113.)*ss(u,29.,15.)
    a[:,2]-=.57*pad*bell(u/17.)
    # The lens sees an ascending cheek, a shallow hollow over the
    # masseter and a distinct angle above the jaw. Preserve the sockets,
    # lower lids, nose saddle, moved lip corners and actual chin width.
    mid=ss(h,30.,58.)*ss(d,20.,76.)
    height=2.69*mid+1.53*ss(h,55.,77.)*ss(d,27.,87.)
    height+=2.04*ss(h,84.,112.)*ss(d,34.,79.)
    cheek=ss(u,18.,41.)*ss(d,19.,48.)*ss(d,98.,80.)*ss(h,28.,43.)
    crest=bell((h-44.-.17*(d-61.))/12.8)
    valley=bell((h-64.+.29*(d-54.))/17.62)
    angle=bell((h-79.-.38*(d-33.))/9.6)*ss(d,81.,43.)
    a[:,0]+=side*cheek*(.81*crest-1.87*valley-.15*angle)
    a[:,1]+=cheek*(.42*crest-.89*valley+.21*angle)
    a[:,0]-=side*(1.28*ss(u,13.,34.)*ss(d,27.,57.)*bell((h-91.5)/20.3))
    a[:,2]+=height+2.03*angle*cheek
    # Under the lips the chin projects as one short plane, slightly
    # forward of the sublabial crease. The point itself stays rounded.
    a[:,1]+=ss(d,83.,99.)*bell((h-106.)/11.)*(.77*bell(u/19.))
    # Drape the base of the neck over the manubrium before reclining the
    # chest. The old standing cricoid notch became a second horizontal
    # ridge after the forward rake of the seated clavicles was applied.
    # Keep the larynx, both tendons and a shallow hollow between them.
    front=ss(d,17.,40.)*ss(u,45.,25.)*ss(h,144.,164.)*ss(h,216.,200.)
    trunk=p.copy()
    target=curve(h,[(140,56.7),(148,59.2),(156,55.1),(164,55.4),
                    (177,57.8),(185,59.3),(195,61.7),(205,64.3),(219,68.)],True)[:,0]
    target-=u*u*(.0158-.0111*ss(h,160.,204.))
    target+=1.76*bell((u-(21.-.22*(h-160)))/8.4)*bell((h-178.)/20.)
    target-=1.39*bell(x/10.)*bell((h-191.)/12.)
    trunk[:,1]+=front*(target-d)
    return mix(a,torso(trunk),ss(h,117,182))

def throat(q,tri):
    """Finish the submental roll *after* the neck meets the reclined chest.

    Cut in the final neutral head frame so the pitch of the torso cannot
    shorten a slope or create a second shelf under the thyroid cartilage.
    Keep the original chin, ear, mouth and vest opening pinned.
    """
    r=(q-BLOCK_FACE)/SCALE
    x,d,h=r.T
    u=np.abs(x)
    # One long slope over the larynx. The two planes meet at a small
    # rounded keel, with a shallow hollow to either side. The relief is
    # narrower at its lower end. The lateral sternomastoids remain intact.
    front=ss(d,17.,37.)*ss(d,84.,71.)*ss(u,34.,15.)*ss(h,119.,133.)*ss(h,176.,151.)
    line=curve(h,[(116,73.),(122,61.5),(127,57.25),(133,53.1),(138,50.61),
                  (144,48.28),(152,46.54),(163,45.49),(175,45.53),(189,46.14),(200,48.)],True)[:,0]
    line-=x*x*(.0161-.0057*ss(h,133.,165.))
    line+=1.08*bell((u-21.+.187*(h-154.))/7.)*bell((h-161.)/20.)
    keel=h-145.9+.0117*x*x
    ridge=bell(x/(11.87-4.1*ss(h,135.,158.)))
    line+=4.04*ridge*bell(keel/8.13)
    line+=.78*bell(x/5.95)*bell((keel-6.)/13.)
    line-=.39*bell((u-12.)/5.7)*bell((h-151.)/11.48)
    r[:,1]+=front*(line-d)
    # A constrained fairing over the underside of the jaw, in mm. Resolve
    # high-frequency changes of slope without a global smoothing pass.
    x,d,h=r.T
    zone=ss(d,9.,32.)*ss(d,98.,76.)*ss(h,77.,101.)*ss(h,140.,122.)*ss(u,60.,43.)
    r=fair_patch(r,tri,zone,40.5,.93)
    # Blend the underside into the chin without dulling the lip crease.
    pad=ss(d,37.,71.)*ss(h,91.,108.)*ss(h,141.,126.)*ss(u,58.,41.)
    return fair_patch(r,tri,pad,17.25,.94)*SCALE+BLOCK_FACE

def fair_patch(q,tri,zone,variance,strength):
    """Implicit curvature flow inside a pinned patch, in squared mm."""
    from scipy.sparse import coo_matrix,diags
    from scipy.sparse.linalg import spsolve
    r=q.astype(float,copy=True)
    active=zone>1.e-6
    t=tri[active[tri].any(1)]
    i,j,k=t.T
    i,j,k=np.r_[i,j,k],np.r_[j,k,i],np.r_[k,i,j]
    a,b=r[i]-r[k],r[j]-r[k]
    area=np.maximum(1.e-10,np.linalg.norm(np.cross(a,b),axis=1))
    weights=.5*(a*b).sum(1)/area
    K=coo_matrix((weights,(i,j)),shape=(len(q),len(q))).tocsr()
    K=K+K.T
    L=diags(K.sum(1).A1)-K
    m=np.bincount(i,area/6.,minlength=len(q))
    A=L[active][:,active]+diags(m[active]/variance)
    # Penalise displacement, especially at the edge of this patch.
    shift=spsolve(A,-(L[active]@r))
    r[active]+=shift*(strength*zone[active,None])
    return r

# index, centre X D H, section radii, outward generator
LEFT=[
 (0,189,-24,231,70,67,.36,0,-1),(23,248,-27,224,65,67,.08,0,-1),
 (48,313,-37,230,58,60,.02,0,-1),(63,350,-42,236,55,57,.02,-.01,-1),
 (78,388,-42,245,50,52,.04,-.02,-1),(90,416,-33,251,47,49,.09,-.04,-1),
 (102,439,-15,258,45,47,.13,-.04,-1),(114,451,9,263,44,45,.19,-.04,-1),
 (126,454,33,266,43,44,.19,0,-1),(148,450,69,270,41,42,.213,0,-1),
 (166,446,100,274,39,40,.245,0,-1),(181,444,121,277,37,38,.26,0,-1),
 (200,445,139,280,35,36,.264,0,-1),(222,453,183,284,30,32,.319,0,-1),
 (228,455,193,286,30,31,.335,0,-1)]

# Keep the radius and ulna long enough to seat the wrist on the rim.
# The upper arm reaches forward. The forearm does most of the remaining
# travel. It used to stop 52 mm short and the glove had to make up the gap.
RIGHT=[
 (0,-168,-3,226,67,67,-1,-.2,-.5),(24,-202,22,247,60,62,-1,-.18,-.49),
 (50,-224,67,290,55,56,-1,.05,-.54),(71,-230,111,321,51,51,-1,.04,-.60),
 (85,-229,137,335,47,48,-1,.05,-.55),(99,-225,164,339,45,46,-1,.03,-.57),
 (112,-216,189,332,46,46,-1,-.02,-.65),(128,-200,220,306,44,44,-.98,-.07,-.76),
 (152,-180,258,255,40,40,-.90,-.21,-.84),
 (172,-164,287,211,36,37,-.83,-.33,-.87),
 (183,-157,302,194,36,35,-.80,-.39,-.86),
 (200,-148,317,180,34,34,-.778,-.48,-.84),
 (212,-141,330,165,31,32,-.72,-.54,-.77),
 (222,-135,341,153,30,31,-.675,-.59,-.736),
 (228,-131.8,347,146,29,31,-.665,-.59,-.71)]

def arm_frame(s,j):
    tab=LEFT if s==1 else RIGHT
    a=curve(j,tab,True)
    # Transport the frame smoothly around the wrist.
    virtual=j
    delta=curve(virtual+14,tab,True)[...,:3]-curve(virtual-14,tab,True)[...,:3]
    tangent=unit(delta)
    u=unit(a[...,5:8])
    v=s*unit(np.cross(tangent,u))
    u=s*unit(np.cross(v,tangent))
    if s==1:
        twist=(ss(j,42,129)*.46*ss(j,225,180))[...,None]
        u,v=cos(twist)*u-sin(twist)*v,sin(twist)*u+cos(twist)*v
    return a[...,:3],a[...,3],a[...,4],u,v,tangent

def shell(v,s):
    p=v['p']
    mask=(v['group_Sleeve']>.5)&(v['group_Armscye']<.5)
    ids=np.nonzero(mask)[0].reshape(-1,ARM_N)
    assert ids.shape==(200,ARM_N)
    # Recover the welded first row by following the seam edges of this sleeve.
    tri=v['tri']
    cap=v['group_Armscye']>.5
    seam=[]
    for i,k in enumerate(ids[0]):
        # Nearest meridian on the original weld, independently of triangle diagonal.
        nxt=ids[0,(i+1)%ARM_N]
        old=tri[(tri==k).any(axis=1)&(tri==nxt).any(axis=1)]
        pick=old[cap[old]]
        assert len(pick)==1
        seam.append(pick[0])
    seam=np.array(seam)
    if np.linalg.norm(p[seam]-p[ids[0]])>np.linalg.norm(p[np.roll(seam,1)]-p[ids[0]]):seam=np.roll(seam,1)
    out=torso(p)
    j=np.arange(201)[:,None]
    a=(2*pi/ARM_N)*np.arange(ARM_N)[None,:]
    c,r,w,u,b,t=arm_frame(s,np.interp(j,[0,166,183,200],[0,166,191,200]))
    # Repurpose the relaxed fabric rather than embossing the whole arm.
    # Only the inner elbow and wrist carry extra compression.
    src=p[ids]
    delta=src-src.mean(axis=1,keepdims=True)
    rad=s*delta[:,:,0]*cos(a)+delta[:,:,1]*sin(a)
    ripple=rad-rad.mean(axis=0,keepdims=True)
    from scipy.ndimage import gaussian_filter1d
    ripple-=gaussian_filter1d(ripple,7,axis=0)
    aa=cos(a);bb=sin(a)
    # Read the arc as a garment under load. The hand on the door bends
    # about a different axis from the hand on the wheel. The outside of
    # each elbow is in tension. The inner part gathers along the bias.
    inside=2.19 if s>0 else 1.41
    turn=a-inside
    pressure=ss(cos(turn),-.48,.81)
    folds=np.vstack([np.zeros(ARM_N),ripple])*.37*ss(j,41.,89.)
    # A fan rooted in the armpit eases the sewn cap onto the biceps.
    attach=ss(j,3.,20.)*ss(j,74.,47.)
    fold=ss(cos(a-1.72),-.46,.96)
    rise=j-31.-14.*cos(a-.4)
    folds+=attach*fold*(3.16*bell((rise+5.2)/6.3)-4.86*bell(rise/3.3)
                      +2.64*bell((rise-6.2)/8.8)-2.15*bell((rise-13.+6.*bb)/3.9))
    # Deltoid and flexor masses interrupt the cylindrical silhouette.
    folds+=ss(j,6.,32.)*(3.6*bell((j-36.)/19.)*ss(aa,-.7,.74)
            +2.82*bell((j-58.)/19.)*ss(bb,-.62,.86)
            +3.42*bell((j-132.)/17.)*ss(cos(turn+.92),-.4,1.))
    elbow=j-(98. if s>0 else 95.)+12.4*sin(turn)+2.4*sin(2.*turn)
    fan=4.7*bb-3.5*aa
    folds+=pressure*(3.02*bell((elbow+12.+fan)/5.65)
                    -3.77*bell((elbow+7.8+fan)/3.64)
                    +4.26*bell((elbow+3.9)/4.9)
                    -5.86*bell(elbow/3.15)
                    +3.9*bell((elbow-6.)/5.45)
                    -3.95*bell((elbow-12.8+fan)/3.25)
                    +2.61*bell((elbow-17.3+fan)/6.7))
    # Oblique tensile folds taper out towards the outside of the arm.
    tangent=j-113.-15.*sin(turn+.38)
    folds+=ss(cos(turn+1.29),-.4,.75)*(2.95*bell((tangent+3.)/6.6)
                  -3.62*bell((tangent-2.1)/3.28)+1.74*bell((tangent-8.)/6.3))
    # The crease under the elbow fans across the visible sleeve head,
    # going almost flat by the stretched outside. Above the wrist the
    # thick rib traps a small bias fold and rolls the last cut edge in.
    if s>0:
        # The loaded deltoid caps the sleeve, with a longer anterior mass
        # tapering into the inside elbow. Only the underarm is compressed.
        upper=ss(j,3.,20.)*ss(j,86.,41.)
        folds*=1.-.76*upper
        line=ss(cos(a-1.01),-.47,.85)
        folds+=8.5*bell((j-61.)/25.)*line+3.29*bell((j-36.)/28.)*ss(aa,-.64,.74)
        folds-=1.97*bell((j-34.-5.*bb)/8.7)*ss(cos(a-1.22),-.03,.85)
        fall=j-91.-13.4*bb+6.3*aa
        pull=ss(cos(a-.51),-.47,.94)
        folds+=pull*(2.55*bell((fall+6.)/6.7)-3.72*bell(fall/3.65)
                      +2.23*bell((fall-4.)/6.8)-1.54*bell((fall-14.+4.4*aa)/4.))
        pull2=ss(cos(a+.49),-.21,.88)
        drift=j-44.+16.7*bb
        folds+=pull2*(.75*bell((drift+4.)/6.7)-1.06*bell(drift/4.25))
    folds+=1.37*bell((j-188.+3.6*bb)/5.5)-2.14*ss(j,191.,201.)
    # A narrow gathering at the smaller rib, kept off the door-facing side.
    sink=ss(aa,-.96,-.14) if s>0 else 1.
    dart=j-170.+7.2*bb-3.6*cos(2.*a)
    folds+=sink*(1.95*bell((dart+8.)/6.55)-2.81*bell((dart+2.9)/3.87)
                +2.17*bell((dart-3.5)/4.75)-1.98*bell((j-181.+6.*bb)/3.))
    target=c+u*((r+folds)*aa)[...,None]+b*((w+folds)*bb)[...,None]
    # Ease the cut from the original armhole into the rotated section.
    start=out[seam]
    target+=(start-target[0])[None,:,:]*(1-ss(j,0,49))[:,:,None]
    # Match the radial slope just under the piping on the outside.
    target+=u*(1.3*bell((j-15)/13)*ss(aa,0,1)*ss(j,0,15))[...,None]
    out[ids]=target[1:]
    # Blend the deltoid across the original weld, without moving the pocket,
    # neckline or front placket. This is a fabric fold, not a padded epaulet.
    from scipy.sparse import csr_matrix
    r=cKDTree(p[seam]).query(p)[0]
    active=(r<46.)
    ii,jj=tri.ravel(),np.roll(tri,-1,axis=1).ravel()
    m=csr_matrix((np.ones(len(ii)),(ii,jj)),shape=(len(out),len(out)))
    m+=m.T
    m=m.multiply(1./np.maximum(m.sum(axis=1),1.)).tocsr()[active]
    weight=ss(r[active],46,8)[:,None]*(.29+.33*ss(p[active,2],258,211)[:,None])
    for _ in range(47):
        out[active]+=weight*(m@out-out[active])
    return out

def rest(q):
    # Press the inside elbow against the upper bead of the door and let
    # the wrist come down with it. No change at the shoulder join.
    x,d,h=q.T
    w=ss(x,290,421)*ss(d,-40,88)
    # Lower the load line from elbow to cuff and palm heel to within
    # a millimetre of the upper door. The four free rays keep their arc.
    pressure=1.75*ss(d,103.,181.)+2.56*ss(d,203.,249.)
    pressure+=2.47*ss(d,244.,265.)+.67*ss(d,267.,290.)
    q[:,2]+=w*(9.47*ss(d,150.,31.)+pressure*ss(d,338.,299.))
    return q

def cuff(p,s):
    x,d,h=p.T
    t=ss(h,728,797)
    j=np.interp(h,[712,730,795,824],[192,197,222,228])
    c,r,w,u,v,b=arm_frame(s,j)
    # Forearm taper terminates at the actual leather gauntlet.
    gather=1.-(.124 if s>0 else 0.)*ss(h,737.,794.)
    return c+u*((x*s-(255.-5.4*t))*.937*gather)[:,None]+v*((d-(12+10*t))*.927*gather)[:,None]

def ease_grip(p,t,q):
    """Fair the bent web while preserving the opposed fingertip and knuckles."""
    from scipy.sparse import csr_matrix
    u,v,h=palm_space(p,-1)
    weights=.85*ss(-u,8,16)*ss(v,14,29)*ss(h,816,844)*ss(h,905,885)
    ii,jj=t.ravel(),np.roll(t,-1,axis=1).ravel()
    mat=csr_matrix((np.ones(len(ii)),(ii,jj)),shape=(len(q),len(q)))
    mat+=mat.T
    mat=mat.multiply(1./np.maximum(mat.sum(axis=1),1.)).tocsr()
    active=weights>0.
    mat=mat[active]
    w=weights[active,None]
    for i in range(82):
        a=q[active]
        a+=(mat@q-a)*w
        r=clearance(a)
        a+=unit(r)*np.maximum(0.,16.25-np.linalg.norm(r,axis=1))[:,None]
        q[active]=a
    return q

class SkinTransfer:
    """Anchor each piece of trim to a barycentric triangle on its pattern."""
    def __init__(self,p,t,q):
        self.p,self.t,self.q=p,t,q
        self.tree=cKDTree(p[t].mean(axis=1))
    def __call__(self,p):
        import trimesh
        chunks=[]
        for i in range(0,len(p),2048):
            pts=p[i:i+2048].astype(float)
            k=16
            ids=self.tree.query(pts,k=k)[1]
            tri=self.p[self.t[ids]].reshape(-1,3,3).astype(float)
            hit=trimesh.triangles.closest_point(tri,np.repeat(pts,k,axis=0)).reshape(-1,k,3)
            j=np.argmin(((hit-pts[:,None,:])**2).sum(axis=2),axis=1)
            row=np.arange(len(pts))
            face=self.t[ids[row,j]]
            a,b=self.p[face].astype(float),self.q[face].astype(float)
            near=hit[row,j]
            uvw=trimesh.triangles.points_to_barycentric(a,near)
            def normal(q):return unit(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]))
            lift=((pts-near)*normal(a)).sum(1)
            chunks.append(np.sum(uvw[:,:,None]*b,axis=1)+normal(b)*lift[:,None])
        return np.vstack(chunks)


# Hinge and centreline stations are shared with the cuff, never with the
# opposite hand. The original cross sections (including thumb taper) survive.
def palm_space(p,s):
    x,d,h=p.T
    h=h-.42*(1.-s)
    base,axis=curve(h,[(740,250,18),(779,251,23),(792,249,24),
                       (818,244,29),(855,245,33),(888,247,34),
                       (907,243,34),(927,238,34),(950,224,34),
                       (968,211,34),(985,206,34)]).T
    u=(x*s-base+(1.-s)*.8)*(.875+.077*ss(h,779,813))
    v=(d-axis-(1.-s)*.72)*(.791+.157*ss(h,779,819))
    return u,v,h

def door_hand(p):
    u,v,h=palm_space(p,1)
    # Rest on the curved upper door rail, palm down. The index lies
    # inboard, the little finger is over the outer slope of the door.
    # The heel and the thumb share the load, leaving the digits free.
    tab=[(745,429.,212.,282.,.27),(777,429.2,237.,285.,.293),
         (799,430.2,256.,286.,.312),(822,434.,277.5,282.5,.333),
         (845,440.,299.,275.5,.363),(868,447.,320.,272.,.389),
         (885,452.,336.,274.,.411),(900,456.,349.,280.,.44),
         (925,462.,367.,296.,.46),(955,467.,379.,322.,.475),
         (985,469.,382.,347.,.51)]
    a=curve(h,tab,True)
    c=a[:,:3]
    along=unit(curve(h,tab,True,1)[:,:3])
    side=unit(np.cross(along,xyz(sin(a[:,3]),0.,-cos(a[:,3]))))
    normal=unit(np.cross(side,along))
    q=c+u[:,None]*normal+v[:,None]*side
    thumb=ss(-u,15.,34.)*ss(v,8.,30.)*ss(h,825.,880.)
    q+=xyz(-4.6*thumb,-6.4*thumb,5.*thumb)
    return q

WHEEL=np.array([0.,351.,265.])
AXLE=np.array([0.,cos(.401),sin(.401)])
UP=np.array([0.,sin(.401),-cos(.401)])
def clearance(q):
    delta=q-WHEEL
    a=delta@AXLE
    projected=delta-a[:,None]*AXLE
    return delta-190.*unit(projected)
def wheel_hand(p):
    u,v,h=palm_space(p,-1)
    # The wrist comes in below the top of the wheel. Four phalanges fold
    # over the arc and the opposed thumb passes beneath it on the near side.
    # Set the four fingers across a 39 degree station on the hoop. Before
    # the knuckles use a transported palm section. A polar sweep over the
    # whole hand would shear the back of the glove twice as far as the palm.
    theta=np.radians(-39.0)+v/209.
    # Undo the relaxed curl of the two shorter rays. Wrap in polar
    # space so that adjacent depths never collapse onto the same radius.
    correction=(15.*ss(-v,17.,31.)+6.*bell((v+11.)/12.)-2.3*bell((v-10.)/11.))
    local=u+correction*ss(h,897,946)
    local+=4.2*ss(-v,13.,34.)*ss(h,846.,876.)*ss(h,919.,946.)
    local+=2.65*ss(v,17.,31.)*ss(h,847.,876.)*ss(h,922.,944.)
    gamma=curve(h,[(788,-114),(808,-104),(835,-84),(857,-57),(872,-33),(892,1),
                   (912,38),(930,77),(947,118),(966,161),(984,196)],True)[:,0]
    radius=curve(h,[(785,91),(810,69),(835,53),(854,43),(872,36),(887,32),
                    (904,27),(919,25.6),(936,25.),(958,25.4),(984,26.4)])[:,0]
    angle=np.radians(gamma)
    radial=radius+local*.91
    radial=16.15+.5*(radial-16.15+np.sqrt((radial-16.15)**2+3.9))
    R=190+radial*cos(angle)
    N=radial*sin(angle)
    thumb=ss(-u,14.,26.)*ss(v,8.,26.)*ss(h,821,855)
    r0,n0,u0,tilt=curve(h,[(814,167,-59,-13,-35),(831,186,-41,-20,-25),
                     (847,189,-32,-26,-4),(860,183,-27,-28,12),
                     (876,170,-21,-34,23),(891,161,-11,-37,24),
                     (913,159,8,-35,4)],True).T
    r0+=.89*(u-u0)*cos(np.radians(tilt))
    n0+=.89*(u-u0)*sin(np.radians(tilt))
    R=R+(r0-R)*thumb
    N=N+(n0-N)*thumb
    theta+=thumb*.018
    q=WHEEL+xyz(R*sin(theta),0,0)+(R*cos(theta))[:,None]*UP+N[:,None]*AXLE
    path=[(740,-163,290,208),(766,-149,316,181),(790,-138,337,157),
          (800,-133.2,344.4,149.3),(815,-129.,354.,138.),
          (834,-128.2,366.8,123.2),(850,-131.,377.9,111.5),
          (868,-136.6,391.9,102.5),(882,-138.7,404.4,101.4),
          (896,-137.,418.4,106.2),(920,-131.,439.,128.)]
    center=curve(h,path,True)
    tangent=unit(curve(h,path,True,1))
    back=curve(h,[(740,-.78,-.43,-.87),(800,-.665,-.59,-.71),
                  (842,-.57,-.56,-.72),(870,-.625,-.26,-.79),
                  (890,-.63,.30,-.721),(919,-.49,.8,-.39)],True)
    up=unit(back-tangent*np.sum(back*tangent,axis=1)[:,None])
    vv=unit(np.cross(up,tangent))
    shaft=center+up*u[:,None]+vv*v[:,None]
    change=ss(h,847.,891.)
    change+=thumb*ss(h,814.,872.)*(1.-change)
    q=mix(shaft,q,change)
    d=clearance(q)
    gap=np.linalg.norm(d,axis=1)
    q+=unit(d)*np.maximum(0.,16.24-gap)[:,None]
    return q

def trouser(p):
    x,d,h=p.T
    s=np.sign(x)
    # Cup the pelvis at the back, carry the inseams forwards under the
    # seat and turn the knee before letting the cloth fall onto the shoes.
    fx,back,drop,ang,scale=curve(h,[
        (600,0,-63,437,0,.86),(670,0,-60,485,5,.86),
        (728,0,-48,530,23,.9),(794,0,-4,571,58,.916),
        (856,0,50,591,80,.91),(943,0,129,593,91,.945),
        (1080,2,248,582,96,.978),(1162,6,311,576,93,.98),
        (1235,9,367,574,88,.993),(1280,8,405,583,70,.998),
        (1332,8,439,602,50,.993),(1384,7,462,637,33,.981),
        (1510,4,515,723,27,.933),(1645,1,561,802,26,.903),
        (1730,0,583,845,24,.855)],True).T
    # Left heel on the clutch, right on the forward throttle.
    far=ss(-x,1,72)*ss(h,805,1340)
    back+=far*36.
    drop-=far*3
    dx=fx-17*far
    depth=d-curve(h,[(600,0),(740,1),(820,7),(980,8),(1190,5),
                     (1270,-2),(1350,-9),(1440,-16),(1580,-23),(1725,-29)])[:,0]
    a=np.radians(ang)
    rad=depth*scale
    rad-=ss(depth,15,110)*bell((h-778)/157)*25.
    rad-=ss(-depth,20,112)*bell((h-760)/128)*6.
    # Knee and inner hip gathers sit across the line of compression.
    rad+=ss(depth,-44,-62)*(3.7*bell((h-1323+8*sin(x*.07))/12)-
                             2.9*bell((h-1310+6*cos(x*.06))/10))
    q=xyz(x*.976+s*dx,back+rad*cos(a),drop-rad*sin(a))
    # Compression across the upholstered cushion and at its rolled front lip.
    q[:,2]-=ss(q[:,2],581,674)*(21.2+5.8*bell((q[:,1]-27.)/78.)+10.*ss(q[:,1],143,315))*ss(q[:,1],440,350)
    return q

def shoe(p):
    x,d,h=p.T
    s=np.sign(x)
    shift=ss(-x,0.,1.)
    alpha=.118+.046*shift
    u=(.930-.0035*shift)*(d+40.)
    v=.924*(1784.-h)
    return xyz((x-s*133.)*.952+s*(129.-23*shift),
               594+37*shift+u*cos(alpha)-v*sin(alpha),
               892.8-3.*shift-u*sin(alpha)-v*cos(alpha))

def lounge(q,k):
    """Load hip and elbow. Maintain the wheel, door and footwell contacts."""
    if k in (11,12):return q
    if k in (2,3,4,5,6):return q+BLOCK_REST
    x,d,h=q.T
    # Reach the seat squab along its rake and transfer weight to the left hip.
    r=ss(h,81,491)
    dx=(1-r)*BLOCK_REST[0]+r*6.
    dy=curve(h,[(44,BLOCK_REST[1]),(125,-91.),(205,-86.),(260,-76.),
                (353,-58.),(436,-38.),(489,-31.),(581,-25.),(644,-10.),(710,0.)])[:,0]
    dh=BLOCK_REST[2]*ss(h,464.,218.)
    lean=ss(h,55,149)*ss(h,445,206)
    dh+=lean*(.078*x-.131*d)
    dy-=lean*.061*x
    dx+=lean*.058*d
    # Ease against the two outer rolls at the upper left of the seat.
    dy+=ss(-d,37,104)*ss(h,148,236)*ss(h,361,280)*(3.2+24.*ss(x,115,187))
    # Cross-fade the shoulder turn into the forward reach. Outside the
    # jacket, the rigid parts already sit in the head/wrist reference spaces.
    w=ss(x,398,182)*(1.-ss(-x,88,180)*ss(d,-19.,200.))
    w*=ss(d,235,110)
    if k==1:w[:]=1.
    if k==10:w=ss(d,280,88)
    v=xyz(dx,dy,dh)
    if k==1:
        v=mix(BLOCK_REST,v,ss(h,87.,163.))
    result=q+v*w[:,None]
    if k==8:
        # The sleeve should run continuously over the loaded deltoid.
        result[:,2]+=ss(h,247,153)*(-14.7*bell((x-219)/73)+5.45*bell((x-333)/66))
        X,D,H=result.T
        # The raised arm carries the deltoid forwards underneath the tape.
        # Flatten the inverted trough in the old pattern at the sleeve head.
        wing=ss(X,144.,221.)*ss(X,414.,307.)*ss(H,313.,211.)*ss(D,76.,-14.)
        result[:,1]+=wing*(24.4*bell((X-259.)/86.)+6.82*bell((X-325.)/68.))
        result[:,2]+=wing*(-13.9*bell((X-252.)/66.)+6.3*bell((X-339.)/55.))
        result[:,2]+=6.6*bell((X+114.)/44.)*bell((D+5.)/49.)*ss(H,245,152)
        # Share the shoulder load between the yoke and sleeve head. Fill
        # the trough under the first tape and let the outside deltoid slope
        # into the arm, even when the sternum follows the glance.
        lid=ss(H,241.,191.)*ss(X,134.,169.)*ss(D,20.,-73.)
        result[:,2]+=lid*(-5.75*bell((X-181.)/39.)-7.02*bell((X-264.)/30.)
                        +6.85*bell((X-335.)/43.))
        # One rolling plane across the acromion. A second crest used to
        # occlude a length of the white tape at tangential camera angles.
        crest=curve(X,[(145,-116,167,65),(207,-116,171,62),(244,-110,173,62),
            (284,-94,178,66),(311,-70,182,76),(347,-47,188,68),
            (380,-39,194,64),(414,-31,205,60)],True)
        back=D-crest[:,0]
        top=crest[:,1]+back*back/(2.*crest[:,2])
        ease=ss(X,168.,231.)*ss(X,411.,346.)*ss(abs(back),61.,23.)*ss(H-top,37.,12.)*ss(H,235.,191.)
        result[:,2]+=.91*ease*np.clip(top-H,-10.,11.)
    return result

def steering_sleeve(q):
    # Swing the steering elbow about the shoulder-to-wrist line. Apply
    # this to the fitted tapes as well so the ribbed cuff cannot make a
    # second, reversed fold during a nearest-surface projection.
    X,D,H=q.T
    a=np.array([-151.,-52.,239.])
    axis=unit(np.array([-134.,343.,146.])-a)
    dist=q-a
    rad=dist-np.outer(dist@axis,axis)
    angle=-.135*ss(-X,57.,175.)*ss(D,-91.,108.)*ss(D,342.,227.)
    return q+np.cross(axis,dist)*sin(angle)[:,None]+rad*(cos(angle)-1.)[:,None]

def allowance(q):
 x,d,h=q.T
 # Ease the inside of the stand at the two pressure points under the ears.
 rise=ss(h,162.,135.)
 right=bell((x+5.)/25.)*bell((d+103.)/46.)
 left=bell((x-123.)/27.)*bell((d+115.)/42.)
 return q+xyz((-5.76*right+4.33*left)*rise,-(.85*right+.65*left)*rise,0.)

def store(e,v,q):
    if e['group'] in (8,11):q=rest(q.copy())
    q=lounge(q,e['group'])
    if e['group']==1:q=throat(q,v['tri'])
    if e['group']==7:q=allowance(q)
    if e['group']==11 and '.L' in e['name']:
        from drape import hang
        q=hang(q,v['p'])
    from posture import fit
    if e['group']!=8:q=fit(q,e['group'],e['name'])
    if not np.isfinite(q).all():raise ValueError(e['name'])
    np.save(OUT/(e['key']+'.npy'),q.astype('f'))

def solve(only=None):
    all=entries()
    bind={}
    for e in all:
        if e['name'].startswith('Shell   /   sewn'):
            s=sign(e['name'])
            v=load(e)
            bind[s]=SkinTransfer(v['p'],v['tri'],shell(v,s))
    if not only or 11 in only:
        from tailor import fitted
        gloves={}
        for item in all:
            if 'continuous glove' not in item['name']:continue
            s=sign(item['name'])
            glove=load(item)
            pts=glove['p'].astype(float)
            shape=door_hand(pts) if s>0 else ease_grip(pts,glove['tri'],wheel_hand(pts))
            gloves[s]=SkinTransfer(pts,glove['tri'],fitted(glove,s,shape))
    counts={}
    for e in all:
        name,k=e['name'],e['group']
        if only and k not in only:continue
        v=load(e);p=v['p'].astype('d')
        s=sign(name)
        if k==6:
            from feather import cut
            q=head(cut(e,v))
        elif k<7:q=head(p,k==1)
        elif k==7:q=torso(p)
        elif k==8:
            if 'sewn jacket.' in name:q=bind[s].q
            elif 'Cuff' in name or 'cuff' in name:q=cuff(p,s)
            elif any(m in name for m in ('Sleeve','armhole','Armscye','sleeve.')):
                q=bind[s](p)
                if 'racing line' in name and e['kind']=='MESH':
                    from scipy.ndimage import gaussian_filter1d
                    rows=q.reshape(-1,9,3)
                    smooth=gaussian_filter1d(rows,1.33,axis=0)
                    rows[:]=mix(rows,smooth,ss(np.arange(len(rows)),4,15)[:,None]*.86)
            else:q=torso(p)
        elif k==10:q=trouser(p)
        elif k==11:
            if 'continuous glove' in name:q=gloves[s].q
            elif any(t in name for t in ('strap','fastener','rolled edge','saddle stitch')):
                q=door_hand(p) if s>0 else wheel_hand(p)
            else:q=gloves[s](p)
        elif k==12:q=shoe(p)
        else:raise ValueError(name)
        counts[k]=counts.get(k,0)+len(q)
        store(e,v,q)
    if not only or 8 in only:
        from tailor import tape
        tape(all,1)
        tape(all,-1)
        from posture import fit
        for item in all:
            if item['group']!=8:continue
            q=posed(item)
            if '.R' in item['name']:q=steering_sleeve(q)
            np.save(OUT/(item['key']+'.npy'),fit(q,8).astype('f'))
        from sleeve import shape
        shape(all)
        from yoke import finish
        finish(all)
        from weft import bake
        bake(all)
    print('FITTED',counts,flush=True)
def posed(e):
    return np.load(OUT/(e['key']+'.npy')).astype('d')
if __name__=='__main__':
    import sys
    solve(set(map(int,sys.argv[1:])))
