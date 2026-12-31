"""Hand-cut driving gloves. The four finger loops share webs with the palm.
The thumb is inset into the same cage at the thenar eminence. Its inner surface
is posed against the actual tilted hoop rather than a flat circle in an image.
"""
from meshkit import *
from math import hypot
from tailoring import NEAR, FAR

# The reference torus has radius 190 and a 15 mm section.
RADIUS=190.
GRIP={1:-.52,-1:54.5}

class Hoop:
    def __init__(self,transform,side):
        self.transform=transform
        self.side=side
        self.a=radians(GRIP[side])
    def __call__(self,q,h,f):
        # q is arc length along the grip, h points out, f points beyond the rim.
        r=RADIUS+h
        a=self.a+q/r
        return local(self.transform@V((-.001*self.side*r*cos(a),.001*f,.001*r*sin(a))))
    def coord(self,p):
        a,b,c=self.transform.inverted()@xyz(p)
        r=1000*hypot(a,c)
        return (r*(atan2(c,-a*self.side)-self.a),r-RADIUS,1000*b)

# Top of each knuckle goes from the little finger toward the thumb.
BOUND=(-40.5,-22.15,-1.89,19.84,41.25)
XSECT=[(-.865,.524),(-.557,.884),(0,1.065),(.556,.891),(.868,.551),(.991,.034),
       (.885,-.632),(.536,-.967),(0,-1.),(-.54,-.969),(-.881,-.624),(-.994,.036)]
DIGIT_NAMES=['V  little','IV  ring','III  middle','II  index']
def cuff_axes(s):
    x,d,z,h,w,b,g=(NEAR if s>0 else FAR)[-1]
    b,g=radians(b),radians(g)
    v=V((s*sin(b),0,cos(b)))
    u=V((-s*cos(b)*sin(g),cos(g),sin(b)*sin(g)))
    t=unit(v.cross(u)*s)
    if t.y<0:
        t.negate()
    return V((s*x,d,z)),u,v,t

def finger_row(s,j,row,hoop):
    lower,upper=BOUND[j:j+2]
    qc=.5*(lower+upper)
    half=(upper-lower)*.5
    # A sequence of extensor landmarks. Each finger has its own relaxed reach,
    # knuckle breadth and terminal curl. The inside of the pad flattens first.
    arc=[
        # bend, half breadth, pad thickness, radial lift, angle of pad plane
        (3,1.,10.49,1.10,2),(13,.986,10.13,.71,9),
        (26,.975,9.7,.25,20),(38,.97,9.39,.23,33),
        (49,.955,9.13,.47,47),(60,.97,9.8,1.21,61),
        (66,.93,9.15,1.57,67),(73,.952,9.68,1.03,77),
        (83,.94,9.56,.44,91),(98,.914,9.22,.21,101),
        (112,.896,8.93,.21,114),(127,.871,8.87,.48,126),
        (135,.89,9.14,.89,135),(142,.841,8.48,1.03,142),
        (149,.85,8.92,.72,150),(160,.845,8.6,.25,161),
        (173,.811,8.21,.29,174),(182,.777,8.13,.56,181),
        (189,.633,6.73,1.89,189),(194,.44,4.85,3.63,194),
        (197,.205,2.24,5.96,197),(198,.079,.97,7.25,198)]
    aa,w,h,offset,b=arc[row]
    ratio=[.78,.925,1.02,.951][j]
    start=[-7.5,-1.6,1.2,.3][j]
    a=radians(aa*ratio+start*(1-aa/198))
    b=radians(b*ratio+start*(1-aa/198))
    h*= [.887,.962,1.,.976][j]
    radius=15.16+h+offset
    qc+=(-2.11,.12,2.28,4.5)[j]*sin(.5*pi*(aa/198))**1.7
    qc+=.74*sin(radians(aa))*s
    pts=[]
    for i,(x,y) in enumerate(XSECT):
        q=qc+x*half*w
        dh=radius*cos(a)+h*y*cos(b)
        df=radius*sin(a)+h*y*sin(b)
        # Slightly off-axis seams, sharper crease on the outside of the PIP.
        if i in (0,4):
            dh+=.23*cos(b)
            df+=.23*sin(b)
        # Taut dorsal leather spans the phalanges. It rolls over the knuckle,
        # then bunches on its distal side, without changing the contact patch.
        if y>0:
            bump=(1.82,1.33,.13,-.29,.45,1.17,1.66,1.03,
                  .32,-.31,-.04,.24,.56,.77,.32,-.09,-.34,-.03,.22,.15,.06,0)[row]
            bump*=.99+.044*j
            # Angled compression each side of the proximal knuckle.
            centre=5.91+(.7,-.17,.52,-.4)[j]+.96*x
            bump+=1.38*gauss((row-centre)/1.22)-.72*gauss((row-centre-1.98)/.76)
            pad=1.92*gauss((row-.51)/1.51)*gauss(x/.8)
            bump+=pad+.62*gauss((row-12.04+1.1*x)/.86)
            bump+=.65*gauss((row-5.65-.72*x)/.69)-.43*gauss((row-6.9-.72*x)/.54)
            bump+=.37*gauss((row-13.72+.61*x)/.63)
            # Extensor tendons and side compression. Preserve inner contact.
            bump+=.77*gauss((row-10.24)/2.45)*gauss((x+.1)/.42)
            bump+=.39*gauss((row-14.92)/1.13)*gauss(x/.48)
            bump-=.91*gauss((row-11.41+.67*x)/.58)*abs(x)
            bump+=.38*gauss((row-16.-.42*x)/.59)
            if row<18:
                bump+=.26*x*(-1 if j==3 else 1)
            dh+=bump*(y**.9)*cos(b)
            df+=bump*(y**.9)*sin(b)
        pts.append(hoop(q,dh,df))
    return pts

def palm_edge(j):
    if j==17:
        return 1,0
    if j==35:
        return -1,0
    back=j<=16
    k=j if back else 34-j
    a=(k-8)/8.
    q=.955*sin(a*1.18)/sin(1.18)
    h=(1.-abs(q)**2.98)**.49
    return q,h if back else -h

def root_point(j,hoop):
    if j in (17,35):
        q=BOUND[-1] if j==17 else BOUND[0]
        return hoop(q,23.06 if j==35 else 25.5,-11.6 if j==35 else -6.65)
    k=j if j<=16 else 34-j
    i=min(3,k//4)
    u=k/4-i
    q=lin(BOUND[i],BOUND[i+1],u)
    curved=sin(pi*u)
    # Fourth and fifth metacarpals drop toward the heel. Palmar web is set further back.
    f=-6.8-5.08*(k/16.-.697)**2-.75*cos(k*pi*.125)+.79*curved
    if j<=16:
        h=32.35+7.56*curved-4.15*((k-10)/10)**2
        h-=1.95*max(0,(k-14)/2)
    else:
        h=15.23-.92*(1-curved)-.48*(k/16-.6)**2
        f-=1.27
    return hoop(q,h,f)

def palm_rows(s,hoop):
    base,u,v,t=cuff_axes(s)
    top=[root_point(i,hoop) for i in range(36)]
    rings=[]
    for station in range(10):
        ring=[]
        for i in range(36):
            q,h=palm_edge(i)
            if station<3:
                k=(-17.5,-6,5.1)[station]
                taper=.93 if station==0 else 1.
                p=base+t*k+taper*(u*(q*(28.6+.71*station))+v*(h*(23.24+.67*station)))
            elif station==9:
                p=top[i]
            else:
                # The wrist broadens into the palm. Ring orientation rotates from
                # the cuff plane into the plane of the knuckle row.
                if s>0:
                    data=[(-30,14.5,-68,19.6,-22,21.5),
                          (-21.4,16.6,-60,25.5,-17.4,22.2),
                          (-12.1,18.8,-50,32.3,-13.1,22.6),
                          (-6.4,20.2,-39.8,36.7,-8.7,21.2),
                          (-2.32,22.6,-29.2,39.7,-4.7,19.4),
                          (-.5,24.6,-18.4,41,-1.1,15.7)]
                else:
                    data=[(-41.4,-17.2,-69,20.7,-22,22.5),
                          (-31.8,-8.5,-62,25.9,-17.3,22.7),
                          (-21.7,2.7,-53,31.8,-15.6,23.4),
                          (-13.4,11.5,-43.5,36.5,-10.7,22.8),
                          (-5.55,19.8,-31.0,39.4,-6.5,19.2),
                          (-.76,24.5,-19.4,41.3,-1.13,15.7)]
                mid,r,f,wide,k,deep=data[station-3]
                qq=mid+q*wide
                hh=r+h*deep
                ff=f+k*q
                # Deliberate muscular asymmetry, thenar and hypothenar pads.
                if h<0:
                    hh+=h*4.65*gauss((q-.63)/.46)*gauss((station-5.3)/1.8)
                    hh+=h*1.95*gauss((q+.53)/.36)*gauss((station-5.2)/1.56)
                else:
                    splay=.21*sin(q*2.9)
                    sine=sin(pi*(i%4)/4.)
                    hh+=h*(5.74*sine**2-1.94)*gauss((station-7.93)/1.38)
                    hh+=h*(1.03*cos(4*pi*q+splay)+.51*cos(7*pi*q))*gauss((station-6.45)/2.08)
                    hh+=h*(2.1*gauss((station-4.38-.89*q)/.51)-1.54*gauss((station-5.25-.9*q)/.48))
                p=hoop(qq,hh,ff)
                if station==8:
                    p=p.lerp(top[i],.16)
            ring.append(p)
        rings.append(ring)
    return rings

def thumb_row(s,hp,j):
    # Opposition from the heel of the thumb to the upper inside of the hoop.
    data=[
        # q, radial distance, forward distance, width, thickness
        (23.7,-7.2,-55.8,17.1,15.63),(30.6,-11.4,-48.7,15.9,14.41),
        (35.6,-14.3,-40.8,14.2,13.3),(39.4,-15.7,-33.2,13.27,12.7),
        (42.4,-16.4,-27.1,12.87,12.3),(46.45,-17.9,-24.67,12.62,12.15),
        (49.74,-19.45,-21.45,11.5,11.7),(52.25,-21.18,-18.65,11.86,11.83),
        (54.96,-23.14,-15.14,11.45,11.54),(57,-24.64,-10.5,10.97,11.03),
        (58.44,-25.49,-6.05,10.56,10.65),(59.34,-25.82,-3.04,9.61,10.13),
        (60.05,-25.78,.11,8.1,8.97),(60.7,-25.36,2.75,5.94,6.33),
        (60.9,-25.2,4.25,3.3,3.94),(60.91,-25.22,4.84,1.1,1.19)]
    if s<0:
        shift=[12,10,7,4.7,2.8,1.5,1,0,0,0,0,0,0,0,0,0]
        data=[(q-k,h-k*1.05,f-k*.19,w,d) for (q,h,f,w,d),k in zip(data,shift)]
    coords=[V(k[:3]) for k in data]
    q,h,f,w,d=data[j]
    side,up,tangent=axes_along(coords,lambda i:(0.,coords[i].y,coords[i].z))[j]
    pts=[]
    for b in circle(16):
        a1,a2=cos(b),sin(b)
        p=coords[j]+side*(a1*w*(1+.063*abs(a2)))+up*(a2*d*(1+.086*abs(a1)))
        pts.append(hp(*p))
    return pts

def insert_thumb(c,s,hp,grid,relaxed=None):
    rim=[grid[4,i] for i in range(17,23)]+[grid[i,22] for i in range(5,8)]
    rim+=[grid[7,i] for i in range(21,16,-1)]+[grid[i,17] for i in range(6,4,-1)]
    assert len(rim)==16
    first=relaxed.thumb(1) if relaxed else thumb_row(s,hp,1)
    def match(a,b):
        return sum((V(c.v[ri])-first[(a+i*b)%16]).length**2 for i,ri in enumerate(rim))
    a,b=min(((a,b) for a in range(16) for b in (-1,1)),key=lambda t:match(*t))
    # Follow the first metacarpal with an extra ring. It distributes the
    # change in plane at the web so the thumb does not fold into itself.
    transition=[]
    for i,ri in enumerate(rim):
        p=V(c.v[ri])
        dst=first[(a+i*b)%16]
        if relaxed:
            transition.append(p.lerp(dst,.50))
        else:
            q,h,f=hp.coord(p.lerp(dst,.47))
            transition.append(hp(q+1.45,h-2.1,f-.11))
    prev=c.row(transition)
    c.join(rim,prev,True)
    c.label('I  opposing thumb',prev)
    smooth_ids=set(rim+prev)
    for j in range(1,16):
        p=relaxed.thumb(j) if relaxed else thumb_row(s,hp,j)
        row=c.row([p[(a+i*b)%16] for i in range(16)])
        c.join(prev,row,True)
        c.label('I  opposing thumb',row)
        if j==1:
            smooth_ids.update(row)
        prev=row
    c.label('I  opposing thumb',c.patch(prev,offset=2))
    adjacent={i:set() for i in smooth_ids}
    for face in c.f:
        for j,k in enumerate(face):
            if k in adjacent:
                adjacent[k].update([face[j-1],face[(j+1)%len(face)]])
    for _ in range(3):
        updates={}
        for i,indices in adjacent.items():
            avg=sum((V(c.v[k]) for k in indices),V())/len(indices)
            updates[i]=V(c.v[i]).lerp(avg,.46)
        for i,p in updates.items():
            c.v[i]=tuple(p)

def seams(ob,col,s,hp,palm,fingers):
    name='.L' if s>0 else '.R'
    surface=SeamGuide(ob)
    # The three raised points on the back of a classic driving glove.
    for track in (-1,0,1):
        pts=[]
        for r in range(3,9):
            k=8+track*(2.65+.223*(r-3))
            j=int(k)
            pts.append(palm[r][j].lerp(palm[r][j+1],k-j))
        surface.stitch('Glove  /  raised point'+name,col,pts,.97,'slate',depth=.68,off=.04,res=4)
    # The fourchette runs to the turned-over seam at the nail bed.
    for j,rows in enumerate(fingers):
        def line(i,k):
            a,b=rows[i][k:k+2]
            return a.lerp(b,.24 if k==0 else .76)
        path=[line(i,0) for i in range(19)]
        path.extend([line(19,0),rows[20][1],rows[20][2],rows[20][3],line(19,3)])
        path.extend(line(i,3) for i in range(18,-1,-1))
        surface.stitch('Glove  /  fourchette '+str(5-j)+name,col,path,.54,'rubber',depth=.76,res=2)
    # The thumb panel rolls underneath the first finger at the web.
    path=[palm[2][16],palm[3][16],palm[4][16].lerp(palm[4][17],.38),palm[5][17]]
    # Follow the same edge flow as the base. Crossing directly over the
    # concavity would jump from the near wall to the far one.
    root=ob.vertex_groups['I  opposing thumb'].index
    thumb=[local(p.co) for p in ob.data.vertices if any(g.group==root for g in p.groups)]
    for k in range(15):
        u=15.-1.05*smooth(k/5.)-(.58 if s>0 else 1.58)*smooth((k-5.)/6.5)
        path.append(interp(thumb[16*k:16*k+16],u/16.,True))
    surface.stitch('Glove  /  thumb gusset'+name,col,path,.47,'rubber',depth=.69,res=3)

def glove(col,s,transform,relaxed=None):
    hp=Hoop(transform,s)
    name='.L' if s>0 else '.R'
    c=Cage()
    grid={}
    palm=relaxed.palm if relaxed else palm_rows(s,hp)
    for r,ring in enumerate(palm):
        for j,p in enumerate(ring):
            if 4<r<7 and 17<j<22:
                continue
            grid[r,j]=c.p(p)
        c.label('Palm' if r>2 else 'Wrist',[v for (k,j),v in grid.items() if k==r])
    for r in range(len(palm)-1):
        for i in range(36):
            if 4<=r<7 and 17<=i<22:
                continue
            j=(i+1)%36
            c.f.append([grid[r,i],grid[r,j],grid[r+1,j],grid[r+1,i]])
    c.label('Wrist',c.patch([grid[0,i] for i in range(36)],offset=4))
    insert_thumb(c,s,hp,grid,relaxed)
    # Midpoints at the three webs connect two digital cylinders to the broad palm.
    end=[grid[9,i] for i in range(36)]
    webs=[end[35]]+[c.p(relaxed.web(q) if relaxed else hp(q,24.5,-8.3)) for q in BOUND[1:4]]+[end[17]]
    fingers=[]
    for j in range(4):
        digit=[]
        prev=end[j*4:j*4+5]+[webs[j+1]]+[end[34-k] for k in range(j*4+4,j*4-1,-1)]+[webs[j]]
        for r in range(22):
            pts=relaxed.finger(j,r) if relaxed else finger_row(s,j,r,hp)
            digit.append(pts)
            row=c.row(pts)
            c.label(DIGIT_NAMES[j],row)
            c.join(prev,row,True)
            prev=row
        c.label(DIGIT_NAMES[j],c.patch(prev,offset=1))
        fingers.append(digit)
    ob=c.make('Glove  /  fitted leather'+name,col,'slate',2)
    if relaxed:
        ob['contact']='Door ledge'
    else:
        ob['nominal_wheel_radius_mm']=RADIUS
        ob['grip_angle_deg']=GRIP[s]
    seams(ob,col,s,hp,palm,fingers)
    from tailoring import performance
    if performance:
        performance.topstitch(ob,col,palm,fingers,s)
    return ob

def fit(col,wheel):
    for s in (1,-1):
        glove(col,s,wheel)
