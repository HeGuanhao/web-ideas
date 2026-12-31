"""The helix, concha and the folds of each ear share a single quad shell."""
from meshkit import *

# Curved ridges over the concha, in the pinna's own plane.
# q, height, radius, amplitude. Ends are blended into the ear.
FOLDS=[
    [(-8,-14,2.1,0),(-3.5,-13.3,2.8,2.98),(.4,-12,3.15,3.27),
     (4.74,-9.14,3.62,4.26),(7.2,-3.91,3.19,4.96),(6.84,1.71,3.11,4.96),
     (4.26,6.61,3.04,4.31),(.13,9.72,2.34,3.91),(-4.74,11.72,2.06,2.29),(-8,10.72,1.65,0)],
    [(6.3,3.6,2.2,.4),(6.71,7.9,2.37,2.36),(8.0,11.79,2.5,2.62),
     (6.13,16.,2.62,2.11),(3.7,19.78,2.44,1.),(.4,19.85,2.3,0)],
    [(-11.,-14.9,2.,0.),(-10.12,-9.28,3.06,2.44),(-8.78,-5.79,3.2,6.12),
     (-7.43,-3.3,3.18,6.54),(-8.37,-.85,2.56,5.21),(-11.1,2.75,2.41,1.92),(-12.,5.7,1.9,.12)],
    [(-13,3.7,2.1,0.),(-10.1,6.3,2.79,3.24),(-7.63,6.8,2.79,4.23),
     (-4.94,6.1,2.42,3.23),(-2.4,3.46,1.9,2.02),(-.03,2.56,1.42,0.)],
]

def relief(q,w):
    def blob(x,y,sx,sy):
        return np.exp(-((q-x)/sx)**2-((w-y)/sy)**2)
    d=(2.15+.051*q+1.63*blob(-3,-21,10,7)+1.63*blob(6,11,8,9)
       +2.34*blob(-12,1.5,5.3,18)+.68*blob(-6,-22,6,6)
       -3.71*blob(-.1,-3.64,5.8,7.09)-1.91*blob(-3.25,-3.95,2.79,4.1)
       -1.15*blob(-3,9.1,5.17,2.02)-1.86*blob(1.51,14.17,5.,4.36)
       -.78*blob(11.97,2.3,2.48,8.1)-2.6*blob(-7.3,-10.7,2.18,3.45))
    for i,path in enumerate(FOLDS):
        # Correct for local sample density before applying the kernel.
        x,y,r,h=np.array(spline(path,96)).T
        r*=.784 if i!=1 else .839
        h*=1.12 if i==0 else 1.07
        length=np.hypot(np.gradient(x),np.gradient(y))
        weights=np.exp(-((q[:,None]-x)**2+(w[:,None]-y)**2)/r**2)
        d+=weights @ (length*h/r/sqrt(pi))
    # Define the meatus inside the concha, the intertragal notch, and
    # the grooves separating the crura from the turned-under helix.
    d+=(-1.58*blob(-2.14,-4.21,2.21,3.38)
        -.87*blob(-6.74,-10.32,1.82,2.35)+1.22*blob(-3.23,-12.83,2.81,2.67)
        +.73*blob(5.34,-6.49,3.74,3.92)-.972*blob(10.91,3.41,1.84,6.01)
        -1.2*blob(2.24,13.88,2.71,3.82)-1.73*blob(-4.58,8.98,3.07,1.86)-.96*blob(.51,-2.6,4.21,6.2))
    return d

def ear(col,s):
    side='.L' if s>0 else '.R'
    base=V((s*74.7,-5.7,-20.8))
    n=unit((s*.845,.535,-.075))
    u=unit((s*.535,-.845,0))
    v=unit((s*.064,.04,1))
    def p(q,w,d):
        return base+u*(q*1.115)+v*(w*1.046)+n*d
    outline=[(-15.5,-11.1),(-16.86,1.53),(-14.1,12.94),(-7.46,23.02),(2.14,28.42),(10.37,28.43),
             (16.56,23.04),(20.04,14.4),(20.75,5.18),(18.23,-5.14),(12.02,-14.3),(6.64,-21.6),
             (1.66,-27.31),(-4.34,-29.71),(-10.45,-27.47),(-13.46,-22.31)]
    edge=spline(outline,164,True)
    c=Cage()
    # Each circuit turns from the rear of the pinna, over the free
    # edge, and under the rolled rim. The lobe has a rounder section.
    for i,(radius,height,earlobe,blend) in enumerate([
            (.68,-7.3,-6.6,0),(.817,-5.38,-5.21,0),(.938,-3.45,-3.7,0),
            (.988,-1.05,-1.74,0),(1.,2.06,.92,0),(.977,5.51,2.89,0),
            (.931,7.51,3.86,0),(.856,8.67,4.41,0),(.798,8.03,4.69,.09),
            (.756,6.53,4.81,.211),(.764,3.42,4.72,.39),(.731,.63,4.44,.81),
            (.672,1.,4.6,1.)]):
        ring=[]
        for j,(x,z) in enumerate(edge):
            q=-1+(x+1)*radius
            w=-1+(z+1)*radius
            soften=1.-smooth((z+21.)/19)
            earroot=smooth((-x-8)/7.)*smooth((14-z)/11.)
            blend_lobe=max(soften,earroot)
            h=lin(height+.079*x,earlobe+.02*x,blend_lobe)
            ring.append((q,w,h))
        ring=np.array(ring)
        if blend:
            ring[:,2]=lin(ring[:,2],relief(ring[:,0],ring[:,1]),blend)
        ids=c.row(ring)
        if i==0:
            rear=ids
        else:
            c.join(prev,ids,True)
        if i>=4:
            c.label('Helix + lobe',ids)
        prev=ids
    inner=c.patch(prev,offset=22)
    points=np.array(c.v)[inner,:2]
    heights=relief(*points.T)
    for idx,(q,w),h in zip(inner,points,heights):
        peak=gauss((q+7.75)/3.72)*gauss((w+3.8)/5.33)
        inner_lip=gauss((q-6.51)/3.79)*gauss((w+.15)/7.17)
        upper=gauss((q+4.31)/5.59)*gauss((w-5.94)/2.94)
        c.v[idx]=(q+2.41*peak-1.38*inner_lip+.6*upper,
                  w-.89*upper-.71*peak+.39*inner_lip,h)
    c.label('Concha + antihelix',inner)
    support=c.patch(rear,offset=22,peak=(-1.,-2.6,-10.23))
    c.label('Posterior attachment',support)
    c.v=[p(*pt) for pt in c.v]
    c.make('Pinna'+side,col,'skin',2)
    return p,u,v,n
