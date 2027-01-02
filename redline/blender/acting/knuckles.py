"""Retarget the approved four-finger rhythm to measured B2 knuckles and paint.
The hinge chain is evaluated in the car before the supported wrist roll.
No seam, stitch or palm overlay gets a separate trajectory.
"""
from beats import *
from gesture import groups_for,attachment,PIVOTS,PRESS

# Local joint centres from sections cut normal to each digit. +Y runs along
# the sill. The knuckle line slopes down from the index towards the little.
AXES=np.array([[.036,1.,.012],[.022,1.,-.04],[-.024,1.,-.035],[-.061,1.,-.01]])
CENTRES=np.array([
 [[435.6,141.2,367.3],[445.5,154.7,406.3],[437.6,152.4,424.5]],
 [[441.3,166.2,361.2],[451.3,183.5,407.6],[443.7,183.6,426.9]],
 [[440.3,188.5,353.6],[448.4,211.1,402.4],[442.3,215.9,424.8]],
 [[425.7,209.2,347.2],[434.5,230.7,391.],[429.9,235.9,410.7]]])
# Fan the metacarpals slightly as the palm rolls in. Without this
# opposition the lifted index pinches the middle finger at the web.
FAN=np.radians([1.98,1.28,.69,-3.14])
PARTS=(208,*range(217,242))

def geometry(i):
    q=b2(i)
    ids,s=groups_for(BIND[i])
    weights=attachment(grip_source(i),ids)
    return q,ids,s,weights

def roll(p,a,j,ax):
    return (p-j)@rot(ax,-a).T+j

def digit(data,i,a,b,spread=0.):
    # One channel for the main flexion, one for the passive curl.
    # Share the first 10 mm of every shaft across the moving web.
    q,ids,s,w=data
    v=q.copy()
    mask=(ids==i)&(s>PIVOTS[i,1,2]-11.)
    ids=np.flatnonzero(mask)
    for k,angle in ((2,.48*b),(1,b)):
        j=CENTRES[i,k]
        r=PIVOTS[i,k,2]
        span=8.7 if k==2 else 10.75
        t=ease(s[ids],r-span,r+span)
        v[ids]+=t[:,None]*(roll(v[ids],angle,j,AXES[i])-v[ids])
    u=roll(v,a,CENTRES[i,0],AXES[i])
    if spread:
        u=(u-CENTRES[i,0])@X(np.degrees(FAN[i]*spread)).T+CENTRES[i,0]
    return v-q+w[:,i,None]*(u-v)

def pressure_angles():
    import point_cloud_utils as pc
    from scipy.optimize import brentq
    body=np.load(next(CACHE.glob('car_*Obs*.npz')))
    q,ids,s,w=geometry(208); out=[]
    m,off=wrist(3.5)
    for i in range(4):
        mask=(ids==i)&(s>PIVOTS[i,1,2]+1.)
        data=q[mask],ids[mask],s[mask],w[mask]
        def gap(a,show=False):
            p=(data[0]+digit(data,i,a,a*.145,1.))@m.T+off
            d,f,bc=pc.closest_points_on_mesh(p,body['v'],body['t'])
            near=(body['v'][body['t'][f]]*bc[:,:,None]).sum(axis=1)
            d*=np.sign(p[:,0]-near[:,0])
            if show: print(FINGERS[i],np.rad2deg(a).round(2),p[d.argmin()].round(2),'arc',s[mask][d.argmin()],round(float(d.min()),3))
            return d.min()-.157
        a=brentq(gap,.005,.84)
        gap(a,True)
        out.append(float(a))
    return np.array(out)
def angles(strokes):
    src=played()
    m=src[:,:,0]
    hit=np.clip(np.maximum(-m,0.)/abs(PRESS),0.,1.)
    ready=np.array([.39,.35,.375,.37])*strokes
    a=handtime(SECONDS)[:,None]*(ready+(strokes-ready)*hit)-np.maximum(m,0.)*.89
    b=a*.145+np.maximum(0.,-src[:,:,1]-.158*abs(PRESS)*hit)+np.maximum(m,0.)*.128
    return np.stack((a,b),axis=-1)
def fields(strokes):
    """Reproduce the rigid arcs with five real-valued offsets per digit.
    The first two are the exact sine and cosine terms for the MCP. The
    remaining terms capture delayed curl, rotation and compression.
    """
    ab=angles(strokes)
    tags=['Palm fan'];keys=[handtime(SECONDS)]
    def spec(i,a,b):
        return [np.sin(a),1.-np.cos(a),b*np.cos(a),b*np.sin(a),b*b]
    for i,name in enumerate(FINGERS):
        tags.extend(name+' '+v for v in ('stroke','arc','curl','follow','compression'))
        keys+=spec(i,*ab[:,i].T)
    channels=np.stack(keys,axis=1)
    def evaluate(j):
        data=geometry(j)
        fans=[digit(data,i,0.,0.,1.) for i in range(4)]
        yield sum(fans)
        for i in range(4):
            p=np.pi*.5
            u=digit(data,i,p,0.,1.)-fans[i]
            v=digit(data,i,-p,0.,1.)-fans[i]
            # Sample the total derivative of the two distal hinges *in flexion*.
            t=.022
            d=(digit(data,i,0.,t,1.)-digit(data,i,0.,-t,1.))/(2*t)
            e=(digit(data,i,p,t,1.)-digit(data,i,p,-t,1.))/(2*t)
            at=strokes[i]
            slope=(digit(data,i,at,t,1.)+digit(data,i,at,-t,1.)-2.*digit(data,i,at,0.,1.))/(2*t*t)
            yield from ((u-v)*.5,(u+v)*.5,d,e,slope)
    return tags,channels,evaluate

def calibrate():
    strokes=pressure_angles()
    tags,channels,evaluate=fields(strokes)
    out=WORK/'finger';out.mkdir(exist_ok=True,parents=True)
    np.savez(out/'score.npz',names=np.array(tags),values=channels,angles=angles(strokes),notes=notes(),press=strokes)
    mesh=geometry(208)
    q,ids,s,w=mesh
    for j in PARTS:
        phi=np.array(list(evaluate(j)),dtype='f')
        active=length(phi).max(1)>.0001
        if active.any():np.savez(out/f'{j}.npz',fields=phi[active],active=active)
        if j==208:
            for f,i in notes():
                ii=f-FIRST
                actual=sum(digit(mesh,k,*a,1.) for k,a in enumerate(angles(strokes)[ii]))
                fitted=np.tensordot(channels[ii],phi,axes=1)
                m,off=wrist(SECONDS[ii])
                p=(q+fitted)@m.T+off
                print(f,FINGERS[i],'fit µm',round(1000*length(actual-fitted).max(),2),'tip',p[ids==i,0].min().round(2))
if __name__=='__main__':calibrate()
