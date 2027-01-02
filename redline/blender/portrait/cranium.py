"""REDLINE 02. Hand-positioned bone, orbital and lip studies in millimetres.
X = anatomical left, D = forward, Z = up. Eye line is the horizontal zero.
The four-pole layout, UVs and mucosal returns derive from the CC0 base cage.
"""
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
import numpy as np
from numpy import exp, sqrt, abs, sign, clip

BASE=Path(__file__).with_name('foundation.npz')
def S(x):
    u=clip(x,0,1)
    return u*u*(3-2*u)
def H(x,l,r):
    return S((x-l)/(r-l))
def B(x,l,h,left,right=None):
    return np.exp(-((np.minimum(0,x-l)/left)**2+(np.maximum(0,x-h)/(right or left))**2))
def G(t): return exp(-t*t)
def spline(x,points):
    """C1 Hermite table with nonuniform knot spacing."""
    u,y=np.asarray(points,float).T
    x=np.clip(x,u[0],u[-1])
    i=np.searchsorted(u,x).clip(1,len(u)-1)
    j=i-1
    slope=np.diff(y)/np.diff(u)
    tangents=np.r_[slope[0],(slope[1:]+slope[:-1])*.5,slope[-1]]
    dx=u[i]-u[j]
    t=(x-u[j])/dx
    return y[j]+S(t)*(y[i]-y[j])+t*(t-1)*dx*((t-1)*tangents[j]+t*tangents[i])
def gaussian(q,a,b,c,rx,rd,rz):
    x,d,z=q.T
    return exp(-(((abs(x)-a)/rx)**2+((d-b)/rd)**2+((z-c)/rz)**2))
def symmetric(v):
    # The original cage includes a small pose offset. Find the opposite vertex
    # via topology, not a nearest point across the nearly touching lips.
    return v.copy()

def form(v):
    x,d,z=v.T
    s=sign(x)
    a=abs(x)
    D=d.copy()
    Z=z.copy()
    A=a.copy()
    # Height. Preserve the length of the bridge while bringing the mouth and
    # mental prominence closer to the nose. Compress the lower vault obliquely.
    low=spline(z,[(-260,28),(-175,22),(-139,17),(-124,14.1),(-116,9.65),(-99,8.5),(-80,6.1),(-71,5.2),(-60,2.5),(-49,-.5),(-39,-1.55),(-30,-1.95),(-15,-.75),(-5,0),(6,0),(30,-.7),(68,-1.6),(115,-1.)])
    Z+=low*(.86+.14*H(d,-15,50))
    Z+=5.1*G((d-31)/32)*G((z+102)/25)*H(a,16,54)
    # Chin shelf. A subtle hollow below the lip, forward chin, under-plane,
    # distinct change of direction between jaw and throat with a broad radius.
    w=G(a/40)*H(d,58,99)
    D+=w*spline(z,[(-160,0),(-118,1),(-109,1.8),(-99,2.32),(-94,1.86),(-89,.95),(-85,-1.35),(-80,-2.45),(-75,-2.25),(-72,-1.55),(-65,-1.55),(-60,-.65),(-54,-.15),(-47,-.85),(-40,0)])
    D+=1.2*G((a-15)/11)*G((z+104)/14)*H(d,50,91)
    Z+=.65*G((a-24)/15)*G((z+111)/12)*H(d,40,65)
    Z+=1.97*G((d-69)/15)*G((z+118)/10)*G(a/26)
    Z-=1.55*G((d-92)/10)*G((z+114)/9)*G(a/19)
    D+=.57*G((d-105)/9)*G((z+100)/8)*G(a/16)
    D-=.25*G((z+89)/6)*G(a/18)*H(d,91,101)
    # Narrow and tip the jaw, keep a tangible mandibular angle below the ear.
    A-=H(a,27,65)*B(d,35,84,21,22)*(3.4*G((z+65)/34)+1.72*G((z+31)/20))
    A-=H(a,11,38)*1.25*G((z+102)/17)*B(d,62,87,25,30)
    A+=H(a,18,55)*.76*G((z+84)/10)*G((d-41)/24)
    # Mandibular border fades into the underside, with muscle mass above it.
    ridge=z+81.0+.40*(d-22)
    arc=H(a,11,29)*B(d,26,72,13,16)*H(a+z*.15,4,24)
    A+=arc*(2.04*G((ridge-2)/9)-1.86*G((ridge+9)/9))
    Z-=arc*(1.82*G(ridge/8))
    A+=1.04*G((a-24)/9)*G((z+102)/10)*H(d,71,90)
    D+=1.3*G((a-22)/10)*G((z+92)/10)*H(d,79,91)
    # Neck reclines less, sternomastoids taper into the clavicles. Contour
    # of the larynx with no transverse fold or separate neck primitive.
    throat=H(d,-4,46)*H(z,-104,-127)
    D+=throat*(9.+13.6*G((z+173)/35)+4.9*G((z+196)/36))*G(a/56)
    D+=3.3*G((d-40)/19)*G((z+125)/18)*G(a/30)
    D+=2.75*G(a/10)*G((z+144)/10)*H(d,2,27)
    D-=.95*G(a/13)*G((z+155)/8)*H(d,2,28)
    # A mastoid and a clavicular head. Soft relief that crosses the
    # sternomastoid diagonally, not a hard ridge under the mandible.
    sc=H(z,-66,-100)*H(z,-196,-161)*H(d,-10,7)
    p=G((a-(51+.45*(z+115)))/8.5)
    D+=sc*(2.15*p-1.85*G((a-(41+.435*(z+115)))/8.))
    A+=sc*(2.35*p-1.9*G((a-(62+.435*(z+115)))/9.))
    A-=H(z,-84,-114)*H(a,20,52)*1.85*G((z+119)/34)
    # Smooth occipital flare and neck base to fit the stand collar.
    D+=H(d,-30,-70)*(4.8*G((z+142)/35)+10*G((z+184)/40))
    # Malar plane, temple, outer cheek, nasal root and brow torus.
    def bump(xx,dd,zz,sx,sd,sz):
        return gaussian(v,xx,dd,zz,sx,sd,sz)
    D+=1.3*bump(45,87,-23,18,27,14)+.6*bump(27,97,-21,18,21,19)
    D-=2.5*bump(52,79,-56,15,28,20)
    A-=1.25*bump(61,60,-54,12,23,18)
    D+=2.12*bump(25,103,13,19,18,8.6)+1.2*bump(40,99,16,15,14,9)
    D-=.85*bump(48,77,9,12,22,14)
    D+=1.85*bump(0,107,7,13,20,14)
    D+=1.36*bump(4,109,31,28,22,29)
    # Alar width and dome, long narrow bridge.
    nose=H(d,94,108)*B(z,-46,-16,6.8,9.)
    A-=nose*(.123*a*B(a,0,17,9,9)+.8*G((a-9)/7)*G((z+29)/13))
    D+=nose*(1.28*G(a/7)*G((z+37)/8)-1.6*G((a-14)/7))
    D+=G(a/7.2)*H(d,100,111)*(1.37*G((z+17)/13)+.75*G((z+28)/9))
    Z+=.95*G((a-13)/5)*G((z+42)/5)*H(d,103,111)
    D-=1.15*G((a-14)/8)*G((z+51)/10)*H(d,97,107)
    # Sculpt philtrum, cupid's bow and lip taper. Keep corners mostly level.
    A+=.012*a*B(a,0,23,10,15)*B(z,-75,-67,16,9)*H(d,76,100)
    D+=(-.42*G(a/2.7)+.55*G((a-5)/2.65))*G((z+56.5)/7.5)*H(d,105,111)
    Z+=(-.34*G(a/3)+.52*G((a-6)/4))*G((z+61)/6)*H(d,108,115)
    Z-=.57*G((a-9)/6)*G((z+72)/4)*H(d,90,104)
    Z+=.54*G((a-4)/4)*G((z+72)/3.6)*H(d,94,106)
    Z+=.93*G((a-23)/6)*G((z+73)/6)*H(d,83,99)
    Z+=.27*s*G((a-24)/8)*G((z+72)/8)*H(d,84,101)
    Z+=1.02*G(a/18)*G((z+82)/5.5)*H(d,95,106)
    D+=.7*G((a-22)/6)*G((z+77)/7)*H(d,94,101)
    D+=.7*G((a-20)/10)*G((z+67)/11)*H(d,95,103)
    D-=1.08*G((a-29)/10)*G((z+66)/17)*H(d,81,97)
    D+=.91*G((a-6)/7)*G((z+61)/3)*H(d,107,115)
    D+=.81*G((a-2)/11)*G((z+80)/3.6)*H(d,100,111)
    # Slide the soft triangle forward over the alar opening.
    Z+=G((a-9.4)/7.7)*G((z+42)/6.2)*(-2.72*G((d-121)/5.6)+1.46*G((d-111)/3.8))
    Z-=1.31*G(a/7.6)*G((z+35)/8)*H(d,116,128)
    D+=1.88*G((a-12)/5.5)*G((z+39)/6)*H(d,110,117)
    D+=.93*G((a-14)/6)*G((z+43)/6)*H(d,103,110)
    Z-=1.00*G((a-9)/5)*G((z+42)/5)*G((d-118.5)/3.9)
    D-=.96*G(a/6)*G((z+28)/9)*H(d,114,120)
    D+=.27*G(a/10)*G((z+41)/4)*H(d,120,125)
    Z+=.68*G(a/9)*G((z+44)/5)*H(d,119,124)
    # A taut mentalis, rounded chin edges.
    D+=.54*G((a-24)/9)*G((z+89)/12)*H(d,79,94)
    Z-=.66*G(a/13)*G((z+114)/7)*G((d-98)/7)
    A+=.65*G((a-28)/7)*G((z+98)/13)*H(d,56,74)
    A-=1.85*G((a-61)/12)*G((z+66)/23)*H(d,-1,22)
    Z+=1.97*G((a-20)/9)*G((z+111)/10)*H(d,60,81)
    Z+=.52*G((a-24)/9)*G((z+72)/10)*H(d,86,103)
    Z+=.19*s*G((a-19)/9)*G((z+68)/10)*H(d,89,103)
    D+=1.00*G(a/19)*G((z+86)/4.8)*H(d,92,105)
    # Preserve the ear's attachment, broaden and lean back the rim.
    ea=H(a,61,78)*H(d,34,9)*B(z,-54,5,8,10)
    A-=ea*(2.26-1.*G((z+37)/11))
    D+=ea*(-2.38-.145*(z+24))
    D-=4.84*H(a,53,72)*B(d,-20,13,20,20)*B(z,-58,11,15,21)
    Z+=ea*(.113*z+7.05)
    # Keep the insert continuous at the throat, extending the trapezius
    # beneath the stand and easing its return down into the bust.
    below=H(Z,-99,-156)
    Z-=below*(29.7*H(D,60,2)+4.3)
    A*=1.-.047*H(Z,-118,-158)
    D+=H(Z,-115,-180)*(11.6*H(D,-1,-58)+16.5*H(D,-3,28))
    radius=np.hypot(A,(D+10.)*.89)
    limit=59.5+8.9*H(Z,-121,-161)+80.1*H(Z,-155,-206)
    delta=np.maximum(0.,radius-limit+6.4)
    coeff=1-(delta-6.4*np.tanh(delta/6.4))/np.maximum(1e-8,radius)*H(Z,-111,-131)
    A*=coeff
    D=(D+10.)*coeff-10.
    return np.column_stack((s*A,D,Z))

def globe(x,z):
    """Front surface of the sclera, including the shallow corneal bulge."""
    h=abs(x)-31.55
    v=z+.53
    r2=h*h+v*v
    return 97.47-.114*h-.0235*h*h-.000025*h**4-.029*v*v-.000045*v**4+.69*np.maximum(1-r2/43.,0)**2
def orbit(v,q):
    x,d,z=v.T
    a=abs(x)
    A,D,Z=abs(q[:,0]),q[:,1],q[:,2]
    w=B(a,21.5,44.5,10.1,10.8)*B(z,-7.,4,12.5,9.6)*H(d,62,81)
    u=(a-33)/11.6
    A+=w*(.327*(a-33)-1.02)
    Z+=w*(-.181*(z+1.2)+.42+.94*u-.18*G((u-.10)/.39)+.26*G((u-.94)/.24))
    # Displacement of the bare lids and tear line.
    D+=w*(1.10+1.35*G((a-22)/4)+.58*G((a-42)/6))
    Q=np.stack([A*sign(x),D,Z],axis=1)
    return Q
def head_geo():
    raw=np.load(BASE)
    v=raw['v'].astype(float)
    q=adjust_socket(v,orbit(v,form(v)))
    q=labial_separation(q,raw['f'])
    return v,q,raw['f'],raw['groups'],raw['uv']

def adjust_socket(v,q):
    # Anatomical left. The two commissures are the limits of the 40-edge
    # palpebral loop. Distribute the depth change over the orbital bowl.
    ids=[1827,5536,1828,6337,1829,5841,2744,9376,1831,9519,3019,4367,1825,
         3448,3009,3318,1824,3393,2409,8327,1823,9562,1822,9400,2407,9344,
         1804,6662,1805,6804,3058,4161,1833,4011,1826,6369,2405,8019,1830,7915]
    mirror=[np.argmin(np.sum((v-v[i]*[-1,1,1])**2,axis=1)) for i in ids]
    for s,idx in ((1,ids),(-1,mirror)):
        center=q[idx].copy()
        cx,cd,cz=center.T
        error=globe(cx,cz)+.18+1.2*H(abs(cx),20,16)-cd
        sel=(s*q[:,0]>3)&(s*q[:,0]<65)&(q[:,1]>58)&(abs(q[:,2])<25)
        p=q[sel]
        def influence(a):
            delta=(a[:,None,:]-center[None,:,:])
            return exp(-np.sum((delta/[5.5,5,4.8])**2,axis=-1))
        weights=np.linalg.solve(influence(center)+np.eye(len(idx))*.105,error)
        p[:,1]+=influence(p)@weights
        q[sel]=p
    return q

def labial_separation(q,f):
    """Part inner mucosal surfaces ~0.4 mm. Maintain the external lip seal."""
    x,d,z=q.T
    a=abs(x)
    normal=np.cross(q[f[:,2]]-q[f[:,0]],q[f[:,1]]-q[f[:,0]])
    normal/=np.linalg.norm(normal,axis=1)[:,None]+1e-12
    n=np.zeros_like(q)
    for j in range(4):np.add.at(n,f[:,j],normal)
    n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
    w=H(a,9,17)*H(a,24.8,22.1)*B(z,-67.15,-66.3,2.3,1.85)*B(d,95,104,3.5,5.3)
    q[:,2]-=.43*n[:,2]*w
    return q
