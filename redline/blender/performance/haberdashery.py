"""Tailored seated trousers, belt and driving shoes.
Coordinates share the portrait datum. The car-space sole is 232 mm above ground.
"""
from meshkit import *
from math import copysign

def signed(v,k):
    return copysign(abs(v)**k,v)

def dressing(assembly):
    col=collection('24   Trousers • seat and footwell',assembly)
    trousers(col)
    belt(col)
    for s in (1,-1):
        shoe(col,s)

def trousers(col):
    c=Cage()
    # A single waist feeds two trouser legs. The last ten edges of both
    # thigh openings are shared and form the back-to-fly gusset.
    shared={}
    N=40
    leglines=[]
    for s in (1,-1):
        name='.L' if s>0 else '.R'
        waist=[]
        for i,(width,front,back,h,drop) in enumerate([
          (132,55,-159,-449,0),(140,55,-163,-456,0),(142,57,-165,-464,0),
          (145,62,-169,-477,1.5),(149,68,-173,-493,5.2),
          (154,76,-181,-507,13.6),(160,88,-188,-519,25),
          (166,99,-194,-532,35),(171,110,-195,-544,45)]):
            row=[]
            for k in range(31):
                a=k*pi/30
                idx=(i,k)
                if k in (0,30) and idx in shared:
                    row.append(shared[idx]);continue
                x=s*width*signed(sin(a),.884)
                d=(front+back)/2+(front-back)/2*signed(cos(a),.87)
                h1=h+drop*(cos(a)-.74)
                w=smooth((i-3)/5.)
                h1+=w*(18.*gauss((k-6.)/4.)-16.*gauss(k/2.9))
                d+=w*(11.*gauss((k-6.)/4.)-11.*gauss(k/2.1))
                fold=(gauss((i-6.28+.239*(k-6))/.81)-gauss((i-7.26+.239*(k-6))/.93))
                d+=fold*gauss((k-8)/6.)*3.2
                row.append(c.p((x,d,h1)))
                if k in (0,30):shared[idx]=row[-1]
            if waist:c.join(waist[-1],row)
            waist.append(row)
        if s==1:
            seam=c.row([(0,d,h) for d,h in [(-175,-656),(-144,-671),(-109,-675),
                   (-68,-673),(-28,-662),(13,-643),(48,-618),(77,-590),(92,-568)]])
        rim=waist[-1]+seam
        rim=rim[6:]+rim[:6]
        # The nearer leg is abducted. The other foot reaches further forward to the gas.
        lines=[rim]
        # upper leg, knee roll, heel
        profile=[
           (91,166,-601,78,85,-4),(93,195,-598,77,83,-5),
           (96,227,-594,75,81,-6),(100,254,-590,73,77,-5),
           (104,282,-587,71,75,-4),(108,313,-584,69,72,-2),
           (111,341,-582,67,69,.7),(113,365,-583,65,67,5),
           (115,388,-587,63,65,12),(117,409,-593,62,64,20),
           (119,430,-603,60,63,32),(120,449,-618,59,62,43),
           (121,465,-636,58,62,52),(122,479,-656,57,62,56),
           (123,493,-677,56,61,58),(124,507,-699,55,59,59),
           (125,521,-722,53,56,61),(126,534,-745,50,54,61),
           (127,547,-769,48,51,62),(128,557,-788,46,49,63),
           (128,566,-806,45,47,64),(128,570,-813,45,46,64),
           (128,574,-819,45,46,64),(128,575,-821,45,46,64)]
        def point(q,j,shift=0.):
            x,d,h,w,r,b=map(float,interp([np.array(p) for p in profile],q/(len(profile)-1)))
            b=radians(b)
            if s<0:
                x-=smooth(q/12.)*22
                d+=smooth(q/20.)*37
            a=TAU*j/N+shift
            ripple=0.
            for centre,slant,strength,std,phase in [
              (1.9,-1.44,2.4,.6,.5),(3.92,1.08,3.4,.53,-.4),
              (4.4,-1.53,3.2,.74,.6),(6.03,-2.08,4.65,.66,.74),
              (7.72,-1.89,3.61,.48,.5),(9.62,2.03,4.6,.74,-.25),
              (11.25,1.78,3.12,.73,-.59),(13.74,-1.77,3.08,.8,-.6),
              (16.34,1.65,3.5,.66,.66),(18.34,1.2,3.9,.58,.45),
              (19.21,-1.25,2.29,.62,-.21)]:
                t=(q-centre-slant*sin(a+phase)-s*.27)/std
                ripple+=strength*(.72+.28*sin(centre+a))*(gauss(t)-.74*gauss((t+1.28)/.84))
            ripple+=.92*sin(9*a+.64*q)+1.17*sin(5*a+q*.14)
            if abs(j-10)<1:ripple+=1.1
            ripple*=.22+.78*smooth((cos(a)+1)/.91)
            n=(r+ripple)*cos(a)
            return V((s*(x+(w+ripple)*sin(a)),d+sin(b)*n,h+cos(b)*n))
        root=[V(c.v[ix]) for ix in rim]
        rootEnd=[point(0,j) for j in range(N)]
        guides=[]
        for i in range(1,10):
            t=i/10.
            points=[]
            for j,(a,b) in enumerate(zip(root,rootEnd)):
                p=a.lerp(b,t)
                w=sin(pi*t)
                p.x+=s*w*(10*sin(j*TAU/N)+10.5*gauss(((j-30)/6)**2))
                p.z+=w*(4*cos(j*TAU/N)-15*gauss((j-20.)/6))
                points.append(p)
            lines.append(c.row(points))
        last=len(profile)-1
        for q in [i*.5 for i in range(2*last+1)]:
            row=[point(q,j) for j in range(N)]
            guides.append(row)
            lines.append(c.row(row))
        for a,b in zip(lines,lines[1:]):c.join(a,b,True)
        c.label('Knee'+name,[ix for ids in lines[24:36] for ix in ids])
        c.label('Leg'+name,[ix for ids in lines[1:] for ix in ids])
        c.label('Hip'+name,[ix for ids in waist for ix in ids])
        leglines.append((s,name,guides,lines))
    ob=c.make('Pants  /  seated twill',col,'shell',2,normal=(0,0,1))
    guide=SeamGuide(ob)
    for s,name,grid,lines in leglines:
        pipe('Pants  /  folded hem'+name,col,grid[-1],1.58,'trim',8,1,loop=True)
        guide.stitch('Pants  /  outseam'+name,col,[c.v[ids[10]] for ids in lines],.76,'trim',depth=.84,res=2)
        guide.stitch('Pants  /  rear hem'+name,col,[grid[-5][j%40] for j in range(41)],.52,'soft',depth=.66,res=2)
        pocket=[V(c.v[lines[j][k]]) for j,k in [(1,3),(2,4),(3,5),(5,6),(8,7),(10,8),(11,9),(12,9)]]
        guide.stitch('Pants  /  pocket'+name,col,pocket,1.36,'trim',depth=.73,res=4)
        guide.stitch('Pants  /  pocket thread'+name,col,[p+V((s*2.45,-2.,.6)) for p in pocket],.44,'soft',res=4)
    return ob

def belt(col):
    def entry(q,h):
        return V(((154.-h*.18)*signed(sin(q),.9),-53+(121.-.22*h)*signed(cos(q),.89),-494.+h))
    row=[]
    for n in [-14.,-13.,-11.,10.,12.,13.]:
        row.append([entry(a,n) for a in circle(68)])
    loft('Belt  /  bound calfskin',col,row,'slate',2)
    for h in (-12.,10.):
        pipe('Belt  /  turned edge',col,[entry(a,h) for a in circle(68)],.85,'trim',8,1,loop=True)
    pts=[(-22,72,-508),(-8,72,-508),(20,72,-508),(22,72,-506),
         (22,72,-483),(21,72,-482),(-21,72,-482),(-22,72,-483)]
    pipe('Belt  /  brushed buckle',col,pts,2.5,'alloy',8,2,loop=True)
    pipe('Belt  /  tongue',col,[(-22,73,-495),(-7,74,-494),(18,75,-494)],1.21,'alloy',8,1)

def shoe(col,s):
    name='.L' if s>0 else '.R'
    # Slim driving moccasins under the dash. Both heels rest on the mat.
    shift=37. if s<0 else 0.
    center=V((s*(129. if s>0 else 106.),594.+shift,-903.51 if s==1 else -900.25))
    tilt=.118 if s==1 else .164
    def pt(x,d,h):
        return center+V((x*s,cos(tilt)*d-sin(tilt)*h,sin(tilt)*d+cos(tilt)*h))
    stations=[(-69,19,45),(-66,32,79),(-58,38,98),(-39,41,108),
       (-8,45,111),(24,42,101),(58,45,82),(83,49,65),(117,51,55),
       (148,51,52),(174,48,48),(190,39,43),(202,23,41),(207,11,36),(208,2,32)]
    rows=[]
    for d,w,h in stations:
        row=[]
        for a in circle(24):
            x=w*signed(sin(a),.8)-6*smooth(d/112.)
            height=15.+(h-15.)*(.5+.5*signed(cos(a),.83))
            row.append(pt(x,d,height))
        rows.append(row)
    loft('Shoe  /  upper'+name,col,rows,'slate',2,caps=True)
    footprint=[(s0*w-6*smooth(d/112.),d) for s0 in [1,-1] for d,w,h in (stations if s0==1 else stations[::-1])]
    def sole(h,f):
        return [pt(x*f,69.+(y-69.)*f,h+max(0.,y-141.)**2*.0039) for x,y in footprint]
    loft('Shoe  /  rubber sole'+name,col,[sole(h,f) for h,f in [(9,1.01),(10,1.052),(15,1.064),(22,1.051),(25,.967)]],'rubber',2,caps=True)
    pipe('Shoe  /  welt'+name,col,sole(22,1.05),1.62,'trim',7,1,loop=True)
    for side in (-1,1):
        pts=[pt(side*w*.776-5.,d,14.+(h-14.)*.835) for d,w,h in stations[6:]]
        pipe('Shoe  /  vamp'+name,col,pts,.77,'trim',6,1)
    # Ankle gaiter disappears underneath the trouser cuff.
    loft('Shoe  /  gaiter'+name,col,[[pt(sin(a)*r,-26.+cos(a)*r-sh,h) for a in circle(24)]
               for h,r,sh in [(53,38,2),(68,40,4),(91,41,6),(119,39,12),(146,36,24)]],'rubber',2)
