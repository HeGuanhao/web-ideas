"""Small removable bust support. Only the upper shoulder and collar are shown."""
import numpy as np
from math import pi,cos,sin
from forms import (mesh,grid_faces,uvball,ribbon,PALETTE,flat,norm,hermite)
from cranium import G,H,S,clip
from studio import DETAIL
def collar_point(t,u,offset=0.):
    # t=0 at zipper. u=0 at top edge, u=1 at binding seam.
    c=cos(t)
    r=sin(t)
    dz=0.
    if DETAIL:
        from tailor import stand
        bump,dz=stand(t,u)
        offset+=bump
    x=(66.8+11.3*u+offset)*r
    d=-10.-1.8*u+(75.+7.8*u+offset)*c
    z=-124.-20.75*c-40.*u-3.12*c*u+dz
    # Narrower forward wings over the clavicles.
    z-=2.8*G(t/.49)+2.8*G((t-2*pi)/.49)
    x*=1-.057*G((abs(x)-32)/19)*max(0,c)**3
    return np.array([x,d,z])
def neckband(c):
    # Thick turned-over stand, round welt at the edge.
    rows=[(.048,-2.68),(.012,-2.41),(-.005,-1.9),(-.010,-1.1),(-.005,-.41),(.008,-.11),(.025,0),
        (.072,0),(.27,.07),(.6,-.26),(.82,.03),(.917,.36),(.952,.46),(.974,.36),(.997,.14),
        (1.007,-.5),(1.017,-1.66),(1.,-3.24),(.86,-3.2),(.44,-3.17),(.08,-2.98)]
    P=[]
    ts=np.r_[0,.0008,.0028,.0057,np.linspace(.009,.991,126),.9943,.9972,.9992,1]
    for k in ts:
        for u,offset in rows:
            gap=.478-.072*u+.055*G(u/.084)
            a=gap+k*(2*pi-2*gap)
            p=collar_point(a,u,offset)
            P.append(p)
    mesh('Stand  /  rolled edge',c,P,grid_faces(len(ts),len(rows),True,True),'Collar',2)
    for h in [.074,.925]:
        gap=(.546 if DETAIL and h<.5 else .495)-.072*h
        t=np.linspace(gap,2*pi-gap,208)
        v=np.array([collar_point(a,h,.085 if h<.5 else .37) for a in t])
        ribbon('Stand  /  single needle stitch',c,v,.166 if DETAIL else .26,.086 if DETAIL else .17,'Binding',orient=(0,0,1),m=6,sub=1)
    # Curved throat tab. The single snap is worn on his own left collar.
    P=[];k=16
    for t in [.536,.537,.542,.568,.607,.776,.867,.904,.928,.933,.934]:
        for g in np.arange(k)*2*pi/k:
            q=np.cos(g);h=np.sin(g)
            u=.458+.189*np.sign(q)*abs(q)**.33
            off=1.07+1.09*np.sign(h)*abs(h)**.42
            P.append(collar_point(t,u,off))
    mesh('Tab  /  left stand',c,P,grid_faces(len(P)//k,k,True,True),'Tab',2)
    a=.668;p=collar_point(a,.449,2.70)
    u=np.array([np.cos(a),-np.sin(a),.0])
    v=np.array([np.sin(a),np.cos(a),.13])
    w=norm(np.cross(u,v))
    mat=np.column_stack([u,norm(v),w])
    uvball('Tab  /  stud back',c,p,(4.89,1.04,4.89),'Binding',mat,nu=42,nv=18)
    uvball('Tab  /  stud',c,p+v*.91,(4.16,1.17,4.16),'Silver',mat,nu=42,nv=18)

# The crop is a separate object so the maquette can be viewed bare.
# Shoulder half-width, depth, centre, height, front dip, zipper half gap.
YOKE=np.array([
 [74.45,80.35,-11.5,-159.5,24,29.1],
 [79.8,84.6,-11.7,-162.5,24,29.4],
 [89.,89.,-11.9,-165.2,24.4,29],
 [104,95,-12.8,-170.5,26,27],
 [121,101.1,-13.5,-176.4,27.6,25],
 [144,107.8,-14.1,-184.6,29.2,23],
 [167,113.6,-14.9,-192.5,31.,21],
 [189,118.1,-15.4,-200.7,33,19],
 [209,122,-16,-209.4,34.,17.2],
 [228,126.6,-16.,-221,34,16.5],
 [241,131.5,-15.2,-238,27,16.3],
 [248,134,-13,-256,15,16.1],
 [250,135,-12,-276,6,16.0],
 [250,135,-12,-289,0,16.0],
 [248,133,-12,-294,0,16.0],
],float)
def yoke_point(row,t,off=0):
    A,B,C,Z,T,gap=row
    x=A*sin(t)
    d=C+B*cos(t)
    z=Z-T*cos(t)-4.4*cos(t)**2*H(A,201,150)
    # Round the shoulder on its front AND back. The tape straddles the
    # high line so it remains legible from either elevation.
    z-=.99*T*max(0.,-cos(t))**1.86*H(A,78,165)
    z+=2.35*H(A,76,98)*H(A,178,114)*G((d+18)/44.)
    z+=2*G((d+15)/47.)*H(A,85,162)*H(A,237,195)
    front=max(0,cos(t))
    z-=2.8*G((abs(x)-57)/25)*front**3*H(A,83,123)*H(A,241,192)
    d+=.64*cos(x/13)*front*H(A,95,151)
    p=np.array([x,d,z])
    if DETAIL:
        from tailor import shoulder
        p=shoulder(p,t,row)
    # Offset normal on the shallow seam.
    if off:
        ab=H(A,203,246)
        theta=norm(np.array([sin(t)*(.37+.62*ab),cos(t)*(.91+ab),.93-.84*ab]))
        p+=theta*off
    return p
def zipper(row,s):
    return yoke_point(row,s*np.arcsin(row[5]/row[0]))
def pullover(c):
    # Crew-neck support visible only through the opening.
    pts=[]; m=64
    for rx,rd,center,base,angle in [
            (68.6,75,-10,-180.25,10.85),(69.23,76.86,-9,-175.75,11.76),
            (70,77,-8,-175.95,12),(71,77.55,-8,-177.5,13),(85,83,-8,-193,15),(116,97,-9,-217,13),
            (147,112,-10,-238,12),(167,125,-11,-265,6),
            (170,132,-12,-284,0),(167,131.22,-12,-294.3,0),(158,126,-12,-296,0)]:
        for t in np.linspace(-.811,.811,m):
            pts.append([rx*sin(t),center+rd*cos(t),base-angle*cos(t)])
    faces=grid_faces(len(pts)//m,m)
    panel=mesh('Insert  /  crew neck',c,pts,faces,'Tape',2)
    mod=panel.modifiers.new('Fold return','SOLIDIFY')
    mod.thickness=.0014;mod.offset=-.31
    t=np.linspace(-.772,.772,67)
    v=np.array([69.18*np.sin(t),-8+76.52*np.cos(t),-176.38-12.17*np.cos(t)]).T
    ribbon('Insert  /  rolled edge',c,v,1.19,1.07,'Tape',(0,0,1),10,1)
def yoke(c):
    # Shallow shoulder plane, with a narrow double tape over the seam.
    pts=[]; m=292 if DETAIL else 140;n=121 if DETAIL else 57
    rows=hermite(YOKE,np.linspace(0,1,n))
    for row in rows:
        gap=np.arcsin(row[5]/row[0])
        for t in np.linspace(gap,2*pi-gap,m):
            pts.append(yoke_point(row,t))
    o=mesh('Cut  /  raglan shoulder',c,pts,grid_faces(n,m),'Collar',1)
    mod=o.modifiers.new('Facing','SOLIDIFY')
    mod.thickness=.0027;mod.offset=-1.
    for s in [-1,1]:
        for bias in [1,-1]:
            v=[]
            for row in rows:
                A,B,C,Z,T,gap=row
                center=C-2.42+H(A,92,207)*12.84
                for h,off in [(-6.22,-.3),(-6.02,.34),(-5.43,.61),(-3.52,.71),(0,.84),
                               (3.59,.71),(5.45,.61),(5.98,.36),(6.2,-.29),(5.22,-.71),(-5.18,-.71)]:
                    d=center+bias*13.52+h
                    t=s*np.arccos((d-C)/B)
                    v.append(yoke_point(row,t,off))
            mesh('Cut  /  twin tape',c,v,grid_faces(n,11,True,True),'Tape',1)
        p=np.array([zipper(r,s) for r in rows])
        ribbon('Placket  /  edge',c,p,1.42,1.31,'Binding',(1,0,0),12,2)
        # Joined mesh for the exposed teeth of each rail.
        pts=[]; f=[]
        dist=np.r_[.0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        for distance in np.arange(2.,dist[-1]-4,2.64):
            x,y,z=[np.interp(distance,dist,k) for k in p.T]
            j=len(pts)
            for delta,r in [(-.82,.75),(-.72,1.),(0.,1.),(.68,1),(.79,.75)]:
                for a in np.arange(8)*pi/4:
                    pts.append((x-s*(1.76+1.69*r*cos(a)),y+.42*delta+1.15*r*sin(a),z+delta))
            f.extend([[j+i for i in face] for face in grid_faces(5,8,True,True)])
        mesh('Placket  /  teeth',c,pts,f,'Silver',1)
def support(c):
    for key,value in [('Collar',.047),('Binding',.023),('Tab',.139),('Tape',.46)]:
        PALETTE[key]=flat('Study  /  '+key,value,.63,.18)
    neckband(c)
    pullover(c)
    yoke(c)
    if DETAIL:
        import tailor
        tailor.dress(c)
        tailor.nap(c)
    # A thin bevel closes the underside of the display bust.
    v=[];m=128
    for r,d,z in [(239,127,-289.7),(246.5,132,-292.8),(247.7,132.9,-293.7),
                  (247.7,132.94,-295.4),(247.,132.71,-296.4),(246,131.8,-297.1),
                  (235,126,-297.15)]:
        for t in np.arange(m)*2*pi/m:
            v.append([r*sin(t),-12.+d*cos(t),z])
    mesh('Plinth  /  chamfer',c,v,grid_faces(len(v)//m,m,True,True),'Binding',1)
