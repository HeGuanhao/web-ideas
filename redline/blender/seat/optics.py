"""A nonuniform radial fit of the stroma. Preserve the pupil edge and limbus
samples from the standing sculpt, and leave the scleral folds at the corner.
The plain NumPy version is usable both in Blender and in the surface checks.
"""
import numpy as np

def fade(x):
    u=np.clip(x,0.,1.)
    return u*u*(3.-2.*u)

def aperture(q):
    """Open the aperture about the local lid chord, in the sculpt frame.
    The outer third opens less vertically to retain the canthal angle.
    Vertical gain is removed from the lids at full closure.
    """
    x,d,h=q.T
    u=np.abs(x)
    active=fade((d-68.)/13.)*fade((u-7.)/9.)*fade((55.-u)/9.)
    active*=fade((h-2.)/7.)*fade((29.-h)/7.)
    chord=15.78-.063*(u-30.)
    dx=np.sign(x)*(.064*(u-29.)+.24*fade((u-31.)/13.))*active
    dz=(.162*(h-chord)-.135)*active*fade((19.-abs(u-31.))/8.)
    return dx,dz

def shape(q,name):
    x,dz=aperture(q)
    # The globe retains its diameter. The lash lines, menisci and fine
    # filaments travel with the same lid margin, all the way to the tear duct.
    eye=name.startswith(('Globe ','Corneal','Fine vessels'))
    if eye:
        x*=fade((np.abs(np.abs(q[:,0])-29.3)-6.5)/5.8)
    q=q.copy()
    q[:,0]+=x
    if not eye:q[:,2]+=dz
    return q

def surface(x,z):
    a=abs(x)
    u=a+1.85*fade((a-35.)/11.5)-1.59*fade((27.-a)/9.7)-31.55
    v=z-1.18+.05
    return 97.47-.114*u-.0235*u*u-.000025*u**4-.029*v*v-.000045*v**4+.69*np.maximum(1.-(u*u+v*v)/43.,0.)**2

def optics(p,dome=False):
    x,d,h=p.T
    xx=x/.946
    zz=(15.5514-h)/.946
    a=xx-30.99*np.sign(xx)
    b=zz-1.18
    r=np.hypot(a,b)
    front=fade((d-77.)/9.)
    # Pupil radius 2.73 -> 2.15, limbus radius 6.24 -> 5.65 before scale.
    # Translate each radial pigment sample along the same meridian.
    scale=1.-(.212-.117*fade((r-2.47)/3.37))*(1.-fade((r-6.45)/3.92))*front
    if dome:scale=1.-.095*front
    u=xx+a*(scale-1.)
    v=zz+b*(scale-1.)
    neutral=np.column_stack((u-xx,surface(u,v)-surface(xx,zz),zz-v))*.946
    # A continuous falloff wide enough that the outside folds never turn
    # inside out, even during a saccade. Carry the whole corneal catchlight.
    weight=fade((15.94-r)/9.31)*fade((d-72.)/11.)
    if dome:weight=np.ones_like(weight)
    def move(du,dv):
        A=u+du*weight
        B=v+dv*weight
        return np.column_stack((A-u,surface(A,B)-surface(u,v),v-B))*.946
    return neutral,move
