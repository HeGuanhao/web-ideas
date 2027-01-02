"""Cut B jacket on the two different bearing arms, before final UV relaxation.

Distances in mm. The sleeve pattern has 200 circumferential rows, 112
meridians. Folds are cut across that pattern, so the elbow darts follow the
wearer regardless of observation angle. The trim inherits the surface field.
"""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d as soften
from reference import TMP,load,entries
from support import pad

def ease(t,a,b):
    u=np.clip((t-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)

def bell(x):return np.exp(-x*x)
def unit(x):return x/np.maximum(1.e-8,np.linalg.norm(x,axis=-1,keepdims=True))

def pec(q):
    x,d,h=q.T
    # The sternum follows the closure, while the shoulder reaching forward
    # rotates the rib cage away from the door. A low, broad shelf beneath
    # the clavicles supports the cloth, falling away below the axillary line.
    u=x-19.+.054*(h-208.)
    t=np.abs(u)
    z=h-.056*u
    activation=ease(d,-90.,-20.)*ease(d,93.,23.)*ease(h,115.,162.)*ease(h,350.,272.)
    relief=ease(t,4.,50.)*ease(t,185.,120.)
    cup=bell(((t-81.)/101.)**2)*bell((z-210.+.032*t)/77.)
    plane=bell((z-225.+.12*t)/52.)
    volume=(10.35+1.38*np.tanh(u/68.))*cup+3.61*plane
    low=253.-.16*t+3.3*bell((t-68.)/35.)
    volume-=1.27*bell((z-low)/23.)*ease(t,22.,95.)
    # Tension from the armhole down along the anterior axillary line.
    pull=z-269.+.52*(t-115.)
    side=ease(t,112.,157.)*ease(t,221.,182.)
    fan=3.52*bell((pull+12.)/16.2)-4.76*bell((pull-2.)/8.7)+2.72*bell((pull-16.)/12.)
    fan+=1.74*bell((pull-37.+.21*t)/18.)-2.43*bell((pull-48.+.24*t)/9.)
    v=activation*(volume*relief+.57*fan*side)
    out=q.copy()
    out[:,1]+=v
    out[:,0]+=.21*np.sign(u)*v*ease(t,72.,158.)
    return out

def wrinkle(u,w,returning=.63):
    """Compression groove with a fuller return and a long counter-slope."""
    t=u/w
    return -bell(t)+returning*bell((t-1.45)/1.54)+.33*bell((t+1.39)/1.73)

def cut(q,pattern,left):
    ids=np.flatnonzero((pattern['group_Sleeve']>.5)&(pattern['group_Armscye']<.5)).reshape(200,-1)
    Q=q[ids]
    j=np.arange(1.,201.)[:,None]
    a=2.*np.pi*np.arange(Q.shape[1])[None,:]/Q.shape[1]
    r=Q-Q.mean(1,keepdims=True)
    T=unit(np.gradient(soften(Q,5.,axis=0),axis=0))
    U=soften(Q,1.85,axis=1,mode='wrap')
    N=unit(np.cross(T,np.roll(U,-1,axis=1)-np.roll(U,1,axis=1)))
    if np.median(np.sum(N*r,axis=2))<0.:N*=-1.
    # The biceps draws toward the shoulder on flexion, leaving a shallower,
    # firmer region adjacent to the tendon. Rotate the radial mass along
    # the radius instead of putting a circular bulge around the entire arm.
    def lobe(theta,width):
        return np.exp((np.cos(a-theta)-1.)*2./width**2)
    def mass(j0,length,theta,width):
        return bell((j-j0)/length)*lobe(theta,width)
    sin=np.sin
    if left:
        f=5.93*mass(26.,22.,.15,1.14)+6.73*mass(50.,23.,.97,.94)
        f+=3.7*mass(40.,34.,-1.75,1.20)
        f-=2.6*mass(68.,14.,.12,.67)+3.5*mass(80.,13.,1.09,.96)
        f-=2.75*bell((j-89.)/21.)
        f+=4.48*mass(102.,9.,-1.45,.83)+4.14*mass(123.,14.,-.21,.87)
        f-=2.85*mass(143.,23.,-.9,1.)+1.14*bell((j-150.)/24.)
        # Transfer the pressure fan in the crook towards the radial
        # edge. One diagonal continues under the two tapes, the other dies
        # just above the first. Leave the triceps side under tension.
        f+=3.7*wrinkle(j-28.+11.*sin(a-.52),4.3)*lobe(1.46,.59)
        f+=3.2*wrinkle(j-58.+16.5*sin(a-.71),3.65)*lobe(1.36,.79)
        f+=4.46*wrinkle(j-72.-14.7*sin(a+.06),3.62)*lobe(.73,.94)
        f+=5.36*wrinkle(j-89.-10.5*sin(a-.16),3.26)*lobe(.67,.96)
        f+=4.76*wrinkle(111.-j-11.33*sin(a+.29),3.79)*lobe(.24,1.07)
        f+=3.6*wrinkle(j-126.+15.86*sin(a+.34),4.2)*lobe(-.21,.94)
        f+=3.2*wrinkle(j-156.-12.5*sin(a-.45),3.28)*lobe(-.38,.87)
        f+=1.87*wrinkle(165.-j+10.9*sin(a+.17),3.89)*lobe(.78,1.15)
        # Broad, flatter facets along the outside of the ulna, between
        # the extensor head and the cuff. Keep the weight-bearing underside.
        f+=2.17*mass(127.,34.,-.35,.43)-1.49*mass(142.,31.,-.85,.43)
    else:
        f=5.76*mass(25.,19.,.27,1.03)+9.31*mass(51.,18.,1.12,1.08)
        f+=5.61*mass(42.,26.,-1.12,.88)
        f-=3.39*mass(73.,10.,.79,.68)+2.75*bell((j-85.)/23.)
        f+=4.33*mass(103.,10.,-1.64,.82)+4.73*mass(123.,18.,.12,1.08)
        f-=2.15*mass(151.,17.,-.83,.91)
        f+=4.36*wrinkle(35.-j+14.7*sin(a-.42),3.88)*lobe(1.24,.69)
        f+=4.88*wrinkle(j-61.-11.86*sin(a-.25),3.28)*lobe(.83,.84)
        f+=5.65*wrinkle(j-77.-15.3*sin(a+.37),3.76)*lobe(.43,1.01)
        f+=5.12*wrinkle(100.-j-10.7*sin(a-.42),3.4)*lobe(.56,1.13)
        f+=5.29*wrinkle(j-117.+13.5*sin(a+.38),3.34)*lobe(.29,.89)
        f+=3.44*wrinkle(134.-j-18.2*sin(a+.13),4.2)*lobe(.08,1.)
        f+=3.05*wrinkle(j-157.-9.33*sin(a-.32),3.79)*lobe(-.26,1.17)
        f+=1.89*wrinkle(166.-j+11.48*sin(a+.42),4.14)*lobe(.51,.9)
        # Define the tip and the flat medial face of the steering elbow.
        f+=2.85*mass(95.,14.,-1.09,.48)-1.17*mass(90.,23.,-.49,.4)
    # Bias tapes and topstitching stiffen the grain on the outside.
    tape=lobe(.201,.62)
    f+=.87*tape*(soften(f,5.5,axis=0)-f)
    # A small secondary pull at the lower edge, where the narrower rib
    # holds the fabric over the forearm. No matching fold on the upper arm.
    if left:
        f+=3.83*wrinkle(152.-j-16.8*sin(a+.43),4.1)*lobe(-1.02,.69)
        f+=3.2*wrinkle(j-172.-8.2*sin(a-.12),3.65)*lobe(-.62,.63)
    else:
        f+=3.07*wrinkle(j-161.+11.3*sin(a-.62),4.2)*lobe(-.9,.68)
    # On the side of the ulna, a short stress line runs out across
    # the long direction of the sleeve, ending below the sewn tape.
    if left:
        f-=3.77*mass(86.,18.,-.91,.85)+4.2*mass(116.,14.,-1.16,.83)
        f+=3.8*mass(100.,9.8,-.92,.65)
        f+=3.42*wrinkle(j-123.-18.7*sin(a-.38),4.2)*lobe(-1.24,.57)
        f+=4.26*wrinkle(141.-j+16.9*sin(a+.17),3.86)*lobe(-1.36,.69)
        f+=3.81*wrinkle(161.-j+12.6*sin(a+.52),3.46)*lobe(-1.34,.85)
        f+=3.59*wrinkle(j-65.-9.75*sin(a-.1),3.42)*lobe(1.04,.51)
        f-=2.6*mass(66.,14.,.72,.89)
    else:
        f-=4.63*mass(75.,18.,-1.38,1.21)+4.3*mass(121.,16.,-1.7,.89)
        f+=5.93*mass(96.,10.5,-1.51,1.05)
        f+=3.48*wrinkle(81.-j+17.6*sin(a+.08),3.84)*lobe(-.79,.75)
        f+=4.08*wrinkle(j-113.+15.57*sin(a+.38),3.8)*lobe(-.82,.64)
        f+=3.46*wrinkle(j-149.-10.35*sin(a+.77),3.4)*lobe(-.94,.69)
        f+=3.23*wrinkle(j-68.+16.*sin(a-.71),3.4)*lobe(1.37,.73)
        f+=3.21*mass(46.,20.,1.17,.9)-3.25*mass(70.,11.,1.23,.8)
    f*=ease(j,2.,21.)*ease(j,184.,166.)
    # A smooth change of fibre direction protects the welded rows on each
    # side of the elbow. The crest is free to move, never the contact line.
    f=soften(soften(f,.93,axis=0),.99,axis=1,mode='wrap')
    if left:
        f*=ease(Q[:,:,2],324.,300.)
    q[ids]=Q+(.74*N+.26*unit(r))*f[:,:,None]
    if left:
        fixed=ease(Q[:,:,2],323.,294.)
        ext=bell((j-104.)/18.)*fixed
        q[ids,0]+=3.71*ext-3.42*bell((j-138.)/21.)*fixed
        q[ids,1]-=4.76*ext
    else:
        q[ids,2]+=4.76*bell((j-95.)/18.)-1.92*bell((j-66.)/15.)-1.46*bell((j-133.)/17.)
    return q

def shape(objects,source=None):
    import point_cloud_utils as pc
    def start(e):return np.load((source or TMP/'posed')/(e['key']+'.npy')).astype(float)
    for tag in ('.L','.R'):
        shell=next(e for e in objects if 'sewn jacket'+tag in e['name'])
        v=load(shell)
        raw=start(shell)
        result=cut(pec(raw),v,tag=='.L')
        x,d,h=raw.T
        if tag=='.L':
            pad(result,'rail',ease(x,282.,345.)*ease(d,179.,138.)*ease(h,289.,327.),.84,1.2)
        t=v['tri'].astype('i')
        # Use a shared differential to carry seams and trim, even across
        # armholes with quite different surface normals on either side.
        for e in objects:
            if e['group']!=8:continue
            name=e['name']
            if e is shell:q=result
            elif tag in name and any(k in name for k in ('armhole','Armscye','Sleeve','sleeve.','side seam')):
                p=start(e)
                dist,face,bary=pc.closest_points_on_mesh(np.ascontiguousarray(p),raw,t)
                q=p+np.sum((result-raw)[t[face]]*bary[:,:,None],axis=1)
            else:continue
            np.save(TMP/'posed'/(e['key']+'.npy'),q.astype('f'))

if __name__=='__main__':
    import sys
    shape(entries(),Path(sys.argv[1]) if len(sys.argv)>1 else None)
    from weft import bake
    bake(entries())
