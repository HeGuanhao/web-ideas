"""Seated cloth in the coordinates of the standing B pattern.

Run with the Blender Python interpreter, NumPy, SciPy and point_cloud_utils.
Everything generated here is a fitted *target*. In the .blend its inverse
skin goes in a corrective shape key. The source topology remains neutral.
"""
from bindings import *
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.ndimage import gaussian_filter1d as blur
from scipy.spatial import cKDTree
import point_cloud_utils as pc
from math import pi
from numpy import sin,cos,exp,sqrt
PANELS=OUT/'panels'
PANELS.mkdir(exist_ok=True,parents=True)
def frame_coords(a,b,c):return np.stack([a,b,c],-1)
def dump(i,q):
    assert np.isfinite(q).all(),i
    np.save(PANELS/(str(i)+'.npy'),q.astype('f'))
def get(i):return np.load(PANELS/(str(i)+'.npy')).astype(float)
def blend(p,t,q):return mix(p,q,t)
def unit2(u):return u/np.maximum(1.e-8,length(u)[...,None])
def mapcurve(x,keys,values):return PchipInterpolator(keys,values)(np.clip(x,keys[0],keys[-1]))
def fold(x,w):
    # narrow valley and a round return, tapering on both sides
    t=x/w
    return -bell(t)+.69*bell((t-1.44)/1.43)+.22*bell((t+1.59)/1.77)
def gauss(theta,width):return exp((cos(theta)-1.)*2./width**2)
class Transfer:
    def __init__(self,v,dressed):
        self.p=v['p'].astype(float)
        self.q=dressed
        self.t=v['tri'].astype('i')
    def __call__(self,p,minimum=None):
        d,face,bary=pc.closest_points_on_mesh(np.ascontiguousarray(p),self.p,self.t)
        t=self.t[face];a=self.p[t];b=self.q[t]
        def basis(f):
            x=unit(f[:,1]-f[:,0]);z=unit(np.cross(x,f[:,2]-f[:,0]));y=np.cross(z,x)
            return frame_coords(x,y,z)
        a0=(a*bary[...,None]).sum(1);b0=(b*bary[...,None]).sum(1)
        frame=basis(b)
        offset=(basis(a).swapaxes(1,2)@(p-a0)[...,None])[:,:,0]
        if minimum is not None:offset[:,2]=np.maximum(offset[:,2],minimum)
        return b0+(frame@offset[...,None])[:,:,0]

def relax(q,t,weight,steps=24,strength=.42):
    from scipy.sparse import csr_matrix
    i=t.ravel();j=np.roll(t,-1,1).ravel()
    A=csr_matrix((np.ones(len(i)),(i,j)),shape=(len(q),len(q)))
    A=A+A.T
    active=weight>1.e-6
    B=A.multiply(1./np.maximum(A.sum(1),1.)).tocsr()[active]
    w=weight[active,None]*strength
    for _ in range(steps):q[active]+=w*(B@q-q[active])
    return q

def bodice(p):
    x,d,h=p.T
    u=abs(x);left=x>0.
    # Build the upper body from three successive skeletal frames.
    r=p.copy()
    front=ease(d,11.,98.)
    side=ease(u,122.,173.)
    muscle=bell(((u-85.)/76.)**2)*bell((h-.14*u-281.)/71.)
    r[:,1]+=front*(10.23*muscle+5.98*bell((h-305.)/72.)*ease(u,19.,62.))
    # Suppress a crease across the chest. Separate cloth only where arm
    # adduction pulls toward the zip and where the belt bends at the lap.
    xbar=h+.62*(u-116.)
    r[:,1]+=front*ease(u,88.,161.)*(5.91*fold(xbar-351.,11.8)+3.52*fold(xbar-387.+.29*(u-100.),8.8))
    # Compression over the ribbed waistband, dissipating at the side seams.
    bar=h-596.+.088*x-.00085*x*x
    bar+=.00046*d*d
    lip=(8.25*fold(-bar,9.7)+3.88*fold(-bar-29.+.072*x,11.25))*ease(h,477.,558.)*ease(h,633.,614.)
    slip=5.79*fold(h-475.-.64*u+.123*x,10.4)*ease(u,31.,95.)*ease(u,159.,121.)
    r[:,1]+=front*(lip+slip+7.9*bell((h-601.)/28.)+6.8*bell((h-499.)/55.))
    r[:,0]+=np.sign(x)*ease(u,66.,135.)*(4.4*bell((h-301.)/98.)+2.73*fold(h-574.+.33*d,13.5))
    # Bridge the lower ribs to the gathered hem. A front zip carries
    # longitudinal tension, so ease dies out gradually towards the tape.
    ease_rib=bell((h-426.)/99.)*ease(h,280.,365.)
    r[:,1]+=ease_rib*(14.8*ease(d,-4.,76.)+6.5*side*ease(d,-60.,8.))
    r[:,0]+=np.sign(x)*ease_rib*7.4*ease(u,57.,141.)*ease(d,-95.,-21.)
    load=ease(u,4.,86.)*ease(u,185.,147.)*ease(d,1.,66.)
    armpit=h+.42*u-.015*x
    # The reach to the wheel pulls the right chest diagonally. The left
    # flank compresses down to the top end of the welt pocket.
    r[:,1]+=load*(np.where(left,2.13,3.85)*fold(armpit-369.+.00089*u*u,14.6)*ease(u,19.,125.)
                  +np.where(left,4.95,2.76)*fold(h-458.+.46*u+.114*x,15.7)*ease(u,155.,91.)
                  +np.where(left,3.04,1.72)*fold(h-527.+.32*u-.078*x,13.1))
    r[:,1]+=front*ease(u,47.,114.)*ease(u,169.,141.)*(1.75*fold(h-304.+.34*u-.062*x,12.8))
    # The shoulder girdle follows the actual clavicle displacement from IK.
    q=mix(trunk(r,2),trunk(r,1),ease(h,324.,550.))
    q=mix(q,trunk(r,0),ease(h,504.,706.))
    q[:,2]-=ease(h,409.,566.)*ease(d,-128.,91.)*(7.84+22.94*ease(h,524.,695.))
    signal=ease(u,68.,181.)*ease(h,459.,312.)
    under=ease(h,223.,387.)*side*ease(h,471.,382.)
    # Preserve the yoke's slope. Close below the armscye, forward on
    # the steering side and slightly down on the resting side.
    q[:,1]+=np.where(left,7.,42.)*signal
    q[:,2]+=np.where(left,-4.32,-5.6)*signal
    q[:,2]+=2.36*bell((u-88.)/53.)*bell((h-181.)/48.)
    q[:,2]-=np.where(left,12.,39.)*under
    q[:,0]+=np.sign(x)*np.where(left,10.7,4.)*under
    q[:,1]+=np.where(left,4.,14.)*under
    return q

def sleeve_map(i,s):
    """Arc length s measured from the acromion along two constant length links.
    The bend is a fillet with a continuous first derivative on both sides.
    Normal transport does not twist an elbow into the contour of the biceps."""
    a,b,c=GOAL[i,:3]
    t=unit(b-a);p=unit(c-b)
    h=length(b-a)
    e=91. if i==0 else 84.
    x=s-h
    f=np.clip(.5+.5*x/e,0.,1.)
    w=np.clip(x+e,0.,2.*e)
    pos=b+x[...,None]*t+(p-t)*(w*w/(4.*e)+np.maximum(x-e,0.))[...,None]
    tang=unit((1.-f[...,None])*t+f[...,None]*p)
    axis=unit(np.cross(t,p))
    inside=np.cross(axis,tang)
    N=np.array([sym(i),0.,0.])
    u0=unit(N-dot(N,t)*t)
    u=dot(axis,u0)*axis+dot(u0,np.cross(axis,t))*inside
    v=sym(i)*np.cross(tang,u)
    return pos,tang,unit(u),unit(v),inside

def lengths(i):
    a,b,c=GOAL[i,:3];l=length(b-a);m=length(c-b)
    # Push both cuffs back to reveal the left wrist and the dark leather
    # strap on the hand at the wheel. No scaling of the wrist or hand.
    return l,m,l+m-(128. if i==0 else 109.)
def cuff(p,i):
    x,d,h=p.T;u=sym(i)
    a,b,c=GOAL[i,:3]
    l,m,end=lengths(i)
    t=unit(c-b)
    s=end+(h-732.)*(.946 if i==0 else .902)
    P,T,U,V,_=sleeve_map(i,s)
    dx=u*x-254.+3.67*ease(h,739.,800.)
    dd=d-15.-6.*ease(h,728.,796.)
    q=P+U*dx[:,None]+V*dd[:,None]
    if i==0:q[:,2]-=np.logaddexp(0.,(q[:,2]-RAIL+.36)/1.8)*1.8
    return q

def shell(i):
    hidx=108+i
    v=load(BIND[hidx]);p=v['p'].astype(float);tri=v['tri'].astype('i')
    sleeve=(v['group_Sleeve']>.5)&(v['group_Armscye']<.5)
    ids=np.flatnonzero(sleeve).reshape(200,112)
    front=np.flatnonzero((v['group_Armscye']>.5)&(v['group_Front']>.5))
    back=np.flatnonzero((v['group_Armscye']>.5)&(v['group_Back']>.5))
    ring=np.r_[front,back[:1:-1]]
    assert np.max(length(p[ids[0]]-p[ring]))<6.
    q=bodice(p)
    cap=q[ring]
    s=sym(i)
    a,b,c=GOAL[i,:3]
    l,m,end=lengths(i)
    j=np.arange(201.)[:,None]
    theta=np.linspace(0.,2.*pi,112,endpoint=False)[None,:]
    ca,sa=cos(theta),sin(theta)
    chart=np.vstack([ring,ids])
    # A higher cut beneath the arm shortens the inner seam. The course
    # becomes orthogonal by the elbow. Preserve the spacing of the cuff.
    axial=mapcurve(j,[0,16,42,75,110,126,154,185,200],
                  [31.,58.,116.,205.,l,l+37.,l+88. if i==0 else l+115.,end-23.,end])
    start=((cap-a)@unit(b-a))[None,:]
    axial=axial+(start-31.)*(1.-ease(j,0.,84.))
    # The armhole has its own 3D metric. Give every row positive spacing.
    axial=np.maximum.accumulate(axial-1.01*j,axis=0)+1.01*j
    P,T,U,V,inside=sleeve_map(i,axial)
    # The crown starts on the high shoulder and turns over the deltoid,
    # then a full biceps tapers to the crease inside the elbow.
    r=mapcurve(j,[0,11,33,62,82,98,111,130,149,166,178,192,196,200],
                 [69.,73.,75.,69.,62.,57.,59.,59.,56.,50.,47.,47.,45.,37.5])
    front=mapcurve(j,[0,11,33,62,82,98,111,130,149,166,178,192,196,200],
                 [81.,83.,79.,74.,68.,62.,64.,62.,58.,53.,50.,51.,47.,42.5])
    # On the extended arm the meridian points to the lateral side. At
    # the upper sleeve, roll the outer points up towards the shoulder.
    angle=theta+(.08 if i==0 else -.06)*ease(j,1.,65.)*ease(j,196.,118.)
    direction=U*cos(angle)[...,None]+V*sin(angle)[...,None]
    radial=direction*(r+(front-r)*sin(angle)**2)[...,None]
    bend=dot(inside,direction)
    lateral=dot(np.cross(unit(b-a),unit(c-b)),direction)
    # Pressure fan. Local folds form only in compression along the inside
    # of the elbow and beneath the smaller rib edge. The opposing face
    # is stretched and the long dark lanes remain visually quiet.
    drape=ease(bend,-.49,.73)
    arm=gauss(theta-.99,1.03)
    muscle=(10.28 if i==0 else 3.88)*bell((axial-131.)/72.)*arm
    muscle+=3.1*bell((axial-74.)/56.)*gauss(theta+.23,1.16)
    muscle+=1.98*bell((axial-375.)/74.)
    muscle-=2.4*bell((axial-227.)/27.)*gauss(theta-1.,.8)
    # Carry the outer curve of the deltoid through to the bicep. The
    # flatter inner face has only enough ease for the elbow to close.
    if not i:
        muscle+=4.91*bell((axial-138.)/78.)*gauss(theta-.29,1.06)
    else:
        muscle+=4.68*bell((axial-142.)/94.)*gauss(theta-2.15,.915)
    dist=axial-l
    taper=ease(j,179.,200.)*.96
    if i==0:
        f=9.34*fold(dist+51.+34.*lateral,9.72)*ease(bend,-.18,.89)
        f+=9.84*fold(dist+15.-19.*lateral,8.74)*drape
        f+=7.5*fold(22.-dist-30.*lateral,7.47)*drape
        f+=6.24*fold(54.-dist+18.*lateral,9.)*drape
        f+=5.22*fold(dist+96.+38.*lateral,10.4)*gauss(theta-1.56,1.)
        f+=3.32*fold(dist+65.-36.*sa,8.3)*gauss(theta-.48,.97)
        f+=6.76*fold(dist+57.-22.*sa,10.4)*gauss(theta-.16,.78)
        f+=5.39*fold(-dist-18.+31.*sa,10.83)*gauss(theta-.34,.68)
        f+=4.3*fold(dist-33.+27.*sa,10.5)*gauss(theta-.09,.83)
        f+=4.44*fold(dist-93.+23.*sa,9.2)*gauss(theta-.67,.83)
        f+=4.18*fold(dist-126.-19.*sa,8.8)*gauss(theta+.33,1.13)
        # The outside of the crook tensions across the olecranon.
        muscle+=14.58*bell(dist/64.)*ease(bend,.26,-.92)
        # Sleeve compressed along the upper inside arc. A longer tuck
        # crosses under its short return and dies out before the deltoid.
        f+=6.71*fold(dist+79.-42.*sa+18.*ca,11.45)*gauss(theta-.58,.919)
        f+=5.56*fold(-dist-105.+45.*sa+9.*ca,9.53)*gauss(theta-1.17,.87)
        f+=4.37*fold(dist-84.+29.*ca-14.*sa,8.87)*gauss(theta-.15,1.22)
        f+=3.76*fold(dist-126.+27.*ca,8.5)*gauss(theta-1.03,.963)
    else:
        f=4.02*fold(dist+54.+36.*lateral,9.96)*drape
        f+=5.29*fold(dist+16.+47.*lateral,10.3)*drape
        f+=4.84*fold(27.-dist-27.*lateral,9.16)*drape
        f+=4.25*fold(dist-63.-37.*lateral,10.7)*ease(bend,-.05,.91)
        f+=4.6*fold(dist-128.+19.*sa,10.3)*gauss(theta-1.09,.91)
        muscle+=5.88*bell(dist/61.)*ease(bend,.15,-.92)
        f+=3.89*fold(dist+69.+45.*ca,8.6)*gauss(theta-1.99,.83)
        f+=3.46*fold(dist-97.+44.*sa,10.1)*gauss(theta-1.83,1.103)
        f+=3.92*fold(dist-126.-38.*ca,8.54)*gauss(theta-1.91,1.25)
        f+=2.4*fold(dist-41.-37.*sa,9.43)*gauss(theta+1.48,1.4)
        # Secondary, angled compression off the inside of the gripping
        # elbow. Leave the top of the upper arm in clean tension.
        f+=5.07*fold(dist-6.-38.*sa-31.*ca,9.3)*gauss(theta-2.58,.78)
        f+=4.84*fold(dist+42.+28.*sa-18.*ca,9.1)*gauss(theta-2.74,.79)
        f+=3.32*fold(dist-81.-27.*sa+14.*ca,11.6)*gauss(theta-2.52,1.04)
    if not i:
        # The underside flattens on the armrest. A diagonal return from
        # the crook runs out before the shoulder stripe.
        f+=5.32*fold(dist+106.-20.*sa-23.*ca,9.2)*gauss(theta-.98,.828)
        f+=4.87*fold(dist+42.+16.*sa+18.*ca,7.8)*gauss(theta-.78,.77)
        f+=3.33*fold(dist-88.-34.*sa,10.7)*gauss(theta+.35,1.04)
    # Bias binding resists longitudinal compression on the outer seam.
    f*=1.-(.3 if not i else .61)*gauss(theta,.53)
    f+=4.83*fold(end-axial-21.+14.*sin(theta+.73),7.8)*gauss(theta-1.,1.2)
    f+=2.74*fold(axial-end+36.-15.*sa,8.7)*gauss(theta+.68,1.22)
    Q=P+radial+direction*((1.-taper)*(f+muscle))[...,None]
    # Ease in the cap. The top must clear the deltoid before turning down.
    reach=42.-6.8*ca if i==0 else 58.+4.*sa
    taper=ease(j,0.,reach)
    delta=(cap-Q[0])[None,:,:]
    Q+=delta*(1.-taper)[...,None]
    if i==0:
        # Let the yoke glide out onto the deltoid. Distributed lift under
        # the scye prevents a notch at the shoulder-to-sleeve seam.
        Q[:,:,2]-=gauss(theta-.16,1.62)*ease(j,0.,20.)*(
                             5.06*bell((j-16.)/22.)-1.24*bell((j-35.)/19.))
        Q[:,:,1]+=5.7*bell((j-38.)/29.)*ease(j,0.,23.)*gauss(theta-1.67,.97)
    if i==1:
        # Keep the front cap tangent to the raised arm. Let the cloth
        # bridge to the peak of the biceps rather than sinking behind it.
        Q[:,:,2]+=gauss(theta-1.59,1.2)*ease(j,0.,13.)*(
                         -19.6*bell((j-22.)/22.6)+4.62*bell((j-59.)/30.8))
    Q[0]=cap
    q[ids]=Q[1:]
    bank=cKDTree(cap).query(q)[0]
    q=relax(q,tri,ease(bank,58.,7.)*.81,62,.39)
    if i:
        # Free the crook from the chest along the anterior underarm dart.
        u,d,h=q.T
        band=bell((h-131.)/58.)*ease(-u,91.,145.)*ease(-u,282.,210.)*ease(d,-153.,-66.)*ease(d,128.,32.)
        q[ids,0]-=24.*(band[ids]*ease(j[1:],2.,40.))
        q[ids,1]+=13.*(band[ids]*ease(j[1:],0.,24.))
        q=relax(q,tri,band,90,.48)
        patch=cKDTree(q[ring[50:68]]).query(q)[0]
        q=relax(q,tri,ease(patch,79.,10.),218,.46)
    # Do not pass through the door leather.
    if i==0:
        t=q[ids]
        t[:,:,2]-=np.logaddexp(0.,(t[:,:,2]-RAIL+.61)/3.34)*3.34
        q[ids]=t
        # Ease across the tiny fabric break at the armscye.
        for idx in range(2):
            d0=cKDTree(q[ring[:20]]).query(q)[0]
            q=relax(q,tri,ease(d0,78.,20.)*.68,66,.398)
        # Even the support under the two tapes across the clavicle. Use
        # one field on torso AND sleeve so the armhole remains watertight.
        x,d,h=q.T
        lift=bell((x-207.)/41.)*bell((d+240.)/61.)*ease(h,121.,56.)*ease(x,111.,153.)
        q[:,2]-=7.95*lift
        q[:,1]-=2.56*lift
    return q,v,chart

def hand(i,p):
    n=0 if '.L' in BIND[i]['name'] else 1
    h=p[:,2]
    q=hero_hand(grip_source(i).astype(float),n)
    # Fit the full wrist circumference through the rib, in the local
    # forearm plane. The fingers keep the sculpted shape at the rim and door.
    t,u,v=sleeve_map(n,np.asarray(sum(lengths(n)[:2])))[1:4]
    w=ease(h,763.,805.)
    x=sym(n)*p[:,0]-(249.8-4.82*w)
    d=p[:,1]-(22.68+2.48*w)
    angle=-.085 if n==0 else 1.451
    X=x*cos(angle)-d*sin(angle)
    D=x*sin(angle)+d*cos(angle)
    gap=h-800.
    ray=(2.16 if not n else 1.81)*gap+.0065*gap**2
    r=.973 if n==0 else .946
    surface=GOAL[n,2]+xyz(ray,r*X,r*D+2.2*(1.-w))@np.array([t,u,v])
    q=mix(surface,q,ease(h,781.,817.) if n==0 else ease(h,779.,818.))
    # Set the thin rolled band over, rather than inside, the wrist.
    if i-n*34 in range(209,217):
        mid=GOAL[n,2]
        radius=q-mid
        plane=radius-(radius@t)[:,None]*t
        q+=plane*.027
    return q

def upper():
    for i in range(2):
        q,v,chart=shell(i)
        print('New sleeve',i,bounds(q),flush=True)
        dump(108+i,q)
        pull=Transfer(v,q)
        for j in range((123,110)[i],(136,123)[i]):
            p=rest(j)
            if j in (120,121,122,133,134,135):out=cuff(p,i)
            else:out=pull(p)
            dump(j,out)
    for i,e in enumerate(BIND):
        k=e['group']
        if k==8:
            if not 108<=i<136:dump(i,bodice(rest(i)))
        elif k==7:dump(i,bodice(rest(i)))
        elif k==11:dump(i,hand(i,rest(i)))
        elif k==1:
            p=rest(i);x,d,h=p.T;q=evaluate(i)
            # The neck flexes into the collar. Back off the point of the
            # thyroid cartilage slightly when the chin is down.
            tissue=bell(x/14.3)*ease(d,36.,53.)
            drop=2.46*bell((h-149.8)/5.72)-.67*bell((h-156.5)/9.8)
            q-=(drop*tissue)[:,None]*np.array([.43,.89,.026])
            dump(i,q)
        elif k<=6:dump(i,evaluate(i))
if __name__=='__main__':upper()
