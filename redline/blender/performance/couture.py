"""Pattern cutting for the left sleeve and glove at the door.
The fitting-room basis is X towards the driver's left, D forward, H up.
The elbow clears the nickel bead and lies on the raised door bolster.
"""
from meshkit import *
import tailoring as cut
import gloves as gloves

# Shoulder, straight upper arm, two axes about the elbow and pronated wrist.
# x, d, h, vertical and transverse radii, roll, azimuth.
WINDOW=[
 (76,-23,-231,65,63,0,0),(107,-24,-237,65,65,0,0),
 (148,-29,-241,68,72,0,1),(176,-30,-245,67,73,1,2),
 (196,-30,-249,64,71,2,3),(219,-28,-251,61,68,2,5),
 (245,-26,-248,58,64,-2,5),(270,-24,-246,55,59,-3,5),
 (295,-22,-244,53,56,-2,5),(320,-19,-244,51,54,0,8),
 (345,-14,-246,49.5,52,4,14),(369,-7,-250,48,50,9,20),
 (391,3,-254,46,48,10,30),(409,17,-259,45,47,12,42),
 (423,35,-264,44,46,12,58),(433,55,-267,43,46,11,68),
 (440,76,-270,43,46,11,74),(445,94,-272,43,46,11,75),
 (450,113,-274,43,46,11,76),(454,131,-276,42,45,11,77),
 (458,148,-278,41,43,11,77),(462,164,-279,40,42,12,76),
 (466,179,-281,39,41,12,75),(470,194,-283,37,40,12,74),
 (474,207,-285,36,39,13,72),(478,218,-287,35,38,14,70),
 (481,225,-288,33,37,15,69),(483,231,-289,34,38,16,68),
 (487,240,-290,34,38,17,67),(491,249,-291,34,38,18,66)]

def section(q):
    x,d,z,h,w,b,g=map(float,interp([np.array(r,dtype=float) for r in WINDOW],q/29.))
    b,g=radians(b),radians(g)
    v=V((sin(b),0,cos(b)))
    u=V((-cos(b)*sin(g),cos(g),sin(b)*sin(g)))
    z-=(10.99*smooth((q-6.)/5.)-2.43*smooth((q-15.)/2.)-5.17*smooth((q-21.)/8.))
    return V((x,d,z)),u,v,unit(u.cross(v)),h,w

def window_ring(q):
    o,u,v,t,h,w=section(q)
    # Keep the double inlay constant in width around the bend.
    pitch=[0.,2.45,4.43,5.24,6.08,11.36,16.2,17.26,18.45,20.97]
    aa=[a/w for a in pitch]
    aa.extend([lin(aa[-1]+.094,pi,z) for z in seq(30)])
    aa=[-a for a in aa[:0:-1]]+aa[:-1]
    assert len(aa)==80
    row=[]
    for j,a in enumerate(aa):
        # Both stripes run outside the elbow. Rotate the grain gradually
        # onto the camera-facing seam without moving the contact patch.
        twist=.21*smooth((q-2.7)/4.)-.702*smooth((q-7.)/8.6)+.562*smooth((q-19.7)/9.25)
        a+=twist*smooth((cos(a)+.93)/1.42)
        # Fabric is pulled along the upper arm, then folds on the inside
        # of the bend. Short, lower folds end at the cuff binding.
        ripple=0.
        for loc,skew,amount,radius,shift in [
          (4.22,1.29,3.21,.65,-.82),(6.18,-1.62,2.9,.6,.76),
          (7.92,2.04,1.84,.73,.25),(9.4,1.98,2.26,.51,1.1),
          (10.76,-2.63,3.02,.57,-.21),(11.89,-2.47,3.55,.67,.49),
          (13.45,1.6,2.79,.47,.4),(15.53,1.78,3.56,.64,.13),
          (16.83,1.81,3.19,.5,.24),(18.17,-1.77,2.48,.72,.2),
          (19.94,-1.7,2.27,.53,.44),(22.25,1.37,2.8,.52,-.67),
          (24.42,1.58,2.33,.72,-.91),(25.98,-1.24,2.34,.51,-.24)]:
            k=(q-loc-skew*sin(a+shift)-.13*sin(a*3+shift))/radius
            ripple+=amount*(.61+.39*cos(a+loc))*(gauss(k)-.92*gauss((k+.99)*1.18))
        ripple+=1.38*sin(6*a+.53*q)+.46*cos(11*a-.72*q)
        ripple*=smooth((27.-q)/2.1)
        ripple*=.55+.45*smooth((cos(a)+1.)/.84)
        if 3<=abs(j-40)<=7 and q<26.9:
            ripple+=.65 if 4<=abs(j-40)<=6 else .08
        top=(h+ripple)*cos(a)
        transverse=(w+ripple)*sin(a)
        transverse*=1.-.225*gauss((q-13.1)/2.7)*max(0,sin(a))
        p=o+top*v+transverse*u
        row.append(p)
    return row,40

def window_sleeve(c,rim,stripe):
    rows=[rim]
    dst=window_ring(5.6)[0]
    for m in range(1,12):
        f=m/11.
        row=[]
        for j,ix in enumerate(rim):
            a=V(c.v[ix])
            b=dst[j]
            k=abs(j-40)
            top=gauss((k/15.)**2)
            # The bottom of the raglan springs out of the armhole.
            delta=b-a
            u=f+.089*sin(f*pi)*top
            p=a.lerp(b,u)
            p.z+=6.74*sin(pi*f)*top-7.13*sin(pi*f)*gauss((k-40)/6.)
            p.y+=(1. if j>40 else -1.)*sin(pi*f)*13.5*gauss((k-23.)/9.)
            p.z+=1.57*sin(m*.64+j*.28)*sin(pi*f)
            p.x+=4.*sin(pi*f)*gauss((k-29.)/5.)
            row.append(p)
        rows.append(c.row(row))
    for q in [lin(5.6,13.25,i/14.) for i in range(1,15)]+[13.63,14.,14.38,14.76,15.13,15.46,15.78,15.96,16.06]:
        rows.append(c.row(window_ring(q)[0]))
    for a,b in zip(rows,rows[1:]):
        idx=len(c.f)
        c.join(a,b,True)
        stripe.extend(idx+j for j in [*range(33,37),*range(43,47)])
    c.label('Upper sleeve.L',[i for row in rows for i in row])
    c.label('Seat on door',[i for row in rows[-12:] for i in row[:8]+row[-8:]])
    return rows

class LooseHand:
    # The back of the hand rolls from the cuff over the coachwork.
    # In the fingers, the minor crease behind each knuckle is eased on the pad.
    def __init__(self):
        o,u,v,t,h,w=section(29.)
        self.palm=[]
        for m in range(10):
            if m<3:
                center=o+(-16.,-6.6,3.5)[m]*t
                side,normal=u,v
                width,depth=(27.3,28.7,30.6)[m],(21.2,22.2,22.7)[m]
            else:
                x,y,z,width,depth,ang,roll=[
                  (497,262,-292.5,32.3,22.2,62,22),
                  (503,273,-294.3,35.2,21.6,58,26),
                  (510,283,-297.7,37.6,20.2,54,31),
                  (518,293,-303.6,40.1,19.6,51,40),
                  (526,302,-311.4,42,17.3,48,48),
                  (533,309,-321,43.2,15.1,43,56),
                  (539,315,-332,43.7,12.7,38,63)
                ][m-3]
                center=V((x-4.1*smooth((m-3)/6.),y,z-3.39))
                phi=radians(ang)
                theta=radians(roll)
                normal=V((sin(theta),0.,cos(theta)))
                side=V((-cos(theta)*sin(phi),cos(phi),sin(theta)*sin(phi)))
            ring=[]
            for i in range(36):
                q,r=gloves.palm_edge(i)
                k=i if i<=16 else 34-i
                f=sin(pi*(i%4)/4.)
                if m>=6 and i not in (17,35):
                    j=min(3,k//4)
                    q=lin(q,lin(gloves.BOUND[j],gloves.BOUND[j+1],k/4.-j)/40.9,smooth((m-6)/3.))
                    p0=(1 if i<=16 else -1)*(.68+.32*f)
                    r=lin(r,p0,smooth((m-6)/3.))
                h=r*depth
                if r>0:
                    h+=r*((5.64*f*f-2.04)*gauss((m-8.35)/1.36)
                        +1.58*cos(3.57*pi*q+.14)*gauss((m-6.34)/1.75)
                        +1.51*sin(2.24*m-.92*q)*gauss((m-3.7)/1.24))
                else:
                    h+=r*3.17*gauss((q-.53)/.4)*gauss((m-5.3)/1.8)
                p=center+q*width*side+h*normal
                ring.append(p)
            self.palm.append(ring)
        self.end_center=center
        self.u=side
        self.v=normal
        self.digits=[]
        for j in range(4):
            q=.5*(gloves.BOUND[j]+gloves.BOUND[j+1])
            a=self.web(q)
            # Compress the little finger, flex the ring and leave a longer,
            # straighter line through the middle finger resting on the sill.
            ext=[
                [(5.5,4.3,-9.2),(8.,10.1,-22.9),(3.7,12.9,-35.6),(-6.4,11.7,-44.1),(-18.4,9.3,-50.1)],
                [(6.8,6.7,-11),(11.3,15,-30.6),(7.1,21.4,-48.4),(-4.7,21.1,-62.8),(-18.,19.4,-70.1)],
                [(6.,7.6,-12),(10.9,20,-33),(9.,27.,-54),(-.95,29.,-78),(-13.1,27.7,-88.3)],
                [(6.1,10.4,-10.4),(13.,27.9,-24.2),(11.6,39.,-43.9),(4.6,46.6,-59.2),(-8.8,49.2,-68.7)]][j]
            self.digits.append([a]+[a+V(y) for y in ext])
        self.thumbpath=[V(p)+V((-5.4,.6,1.9)) for p in [
          (486,301,-300),(484,311,-303),(484,321,-304),(485,330,-304.6),
          (486.3,338,-304.8),(488,343,-305.4),(489.6,347,-305.3),
          (491,351,-305.8),(492,355,-306.3),(493,359,-307.1),
          (494,364,-308),(495,368,-309.3),(496,371,-310.6),
          (496.6,373.2,-311.5),(497,374.6,-312.1),(497.2,375,-312.28)]]
    def web(self,q):
        return self.end_center+self.u*(q*43.7/40.9)
    def finger(self,j,r):
        points=self.digits[j]
        t=(.063,.126,.19,.267,.324,.352,.379,.412,.47,.541,.593,.623,.66,
           .701,.758,.804,.857,.898,.941,.972,.99,1.)[r]
        center=V(interp(points,t))
        tangent=unit(V(interp(points,t+.03))-V(interp(points,t-.03)))
        a=self.v.lerp(V((1.,.04,-.19)),smooth(t*1.53))
        u=unit(a.cross(tangent))
        v=unit(tangent.cross(u))
        sag=(1.01,.993,.965,.958,.97,1.02,1.,.932,.913,.891,.882,.918,
             .896,.854,.852,.836,.82,.78,.641,.421,.247,.094)[r]
        radius=[8.68,9.61,10.08,9.88][j]
        ring=[]
        for x,y in gloves.XSECT:
            thickness=radius*sag
            # The back is slightly flatter over a phalanx. Small biased
            # gathers at the two interphalangeal joints interrupt the specular.
            ridge=2.02*gauss((t-.389+.031*x)/.079)+1.67*gauss((t-.654+.041*x)/.068)
            ridge+=2.14*gauss((t-.082)/.127)-.48*gauss((t-.235)/.071)
            ridge-=.63*gauss((t-.837)/.076)
            ridge*=max(0.,y)
            folds=0.
            for peak,phase,length in ((.347,.51,.97),(.437,-.39,1.22),(.624,.23,.81),(.7,-.32,.65)):
                k=(t-peak+phase*.061*x+.009*sin(3*x+j+phase))/.034
                folds+=length*(gauss(k)-.92*gauss((k-.99)*1.34))
            side=1.+.047*gauss((t-.397)/.084)+.028*gauss((t-.65)/.061)
            d=(.52+.48*abs(x))*folds
            offset=u*((radius*sag*side+d)*x)+v*((thickness+d)*y+ridge)
            ring.append(center+offset)
        return ring
    def thumb(self,j):
        side,up,t=axes_along(self.thumbpath,V((0,0,1)))[j]
        r=(15.5,14.4,13.57,12.75,12.1,12.45,11.75,11.66,11.26,11.0,
           10.65,9.94,8.63,6.57,3.66,1.37)[j]
        return [self.thumbpath[j]+side*(1.09*r*cos(a))+up*(r*sin(a)) for a in circle(16)]

def gloves_on(col,wheel):
    gloves.glove(col,-1,wheel)
    gloves.glove(col,1,wheel,relaxed=LooseHand())

def warp(obj,groups):
    """Sew metre-scaled UV charts into the pattern. Wrap the underarm once,
    keep the warp parallel to both white stripes and follow their curvature.
    """
    m=obj.data
    pts=np.array([v.co for v in m.vertices],dtype=np.float32)
    chart=m.uv_layers.new(name='Wale • metre repeat')
    layer=np.zeros((len(m.loops),2),dtype='f')
    squares={}
    for rows in groups:
        depth=np.zeros(80)
        for k,ids in enumerate(rows):
            if k:
                depth+=np.linalg.norm(pts[ids]-pts[rows[k-1]],axis=1)
            # The middle length completes the circuit and the underarm joins lie in shadow.
            distance=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts[ids+[ids[0]]],axis=0),axis=1))]
            distance-=distance[40]
            t=np.median(depth)
            current=np.column_stack((distance,np.full(len(distance),t)))
            if k:
                for i in range(80):
                    abcd=(rows[k-1][i],rows[k-1][(i+1)%80],ids[(i+1)%80],ids[i])
                    squares[tuple(sorted(abcd))]=dict(zip(abcd,[prev[i],prev[i+1],current[i+1],current[i]]))
            prev=current
    for poly in m.polygons:
        uv=squares.get(tuple(sorted(poly.vertices)))
        if uv:
            for j,vi in zip(poly.loop_indices,poly.vertices):layer[j]=uv[vi]
        else:
            # Front and back of the trunk, with the wrap hidden at the spine.
            x,y,z=pts[list(poly.vertices)].T
            polar=np.unwrap(np.arctan2(x,.047-y))
            layer[list(poly.loop_indices)]=np.column_stack([polar*.154,z])
    chart.data.foreach_set('uv',layer.ravel())
    m.update()

def topstitch(ob,col,palm,fingers,s):
    name='.L' if s>0 else '.R'
    guide=SeamGuide(ob)
    # Recessed vent eyelets lie on the individual dorsal knuckles.
    piping=Cage();holes=Cage();thread=Cage()
    def circle_at(p,n,t,r,c):
        u=unit(n.cross(t));w=unit(u.cross(n))
        old=None
        for scale,offset in r:
            ring=c.row([p+n*offset+scale*(u*cos(a)+w*1.29*sin(a)) for a in circle(14)])
            if old:c.join(old,ring,True)
            old=ring
        return old
    def project(p):
        a,n,_,d=guide.tree.find_nearest(xyz(p))
        return local(a),unit(local(n))
    for j in range(4):
        key=4*j+2
        p,n=project(palm[7][key].lerp(palm[6][key],.36))
        direction=unit(palm[8][key]-palm[5][key])
        circle_at(p,n,direction,[(2.8,-.57),(2.12,.38),(1.85,.45),(1.56,.19),(1.31,-.31)],piping)
        inner=circle_at(p,n,direction,[(1.9,.03),(.88,.097),(.14,.07)],holes)
        holes.f.append(inner)
        # A line of five small pricks on either side of the finger gusset.
        for r in (2,5,8,12,15):
            a,n=project(fingers[j][r][1])
            inner=circle_at(a,n,direction,[(.69,-.12),(.49,.086),(.21,.11)],holes)
            holes.f.append(inner)
    # Double row of running stitches beside the three leather points.
    for track in (-1,0,1):
        pts=[]
        for r in range(3,9):
            k=8+track*(2.65+.223*(r-3))
            j=int(k)
            pts.append(palm[r][j].lerp(palm[r][j+1],k-j))
        line,ns=guide.trace(pts,res=5)
        for i in range(1,len(line)-2,2):
            p,n=line[i],ns[i]
            d=unit(line[i+1]-p)
            side=unit(n.cross(d))
            for s0 in (-1.,1.):
                v=p+1.25*s0*side+.08*n
                w=1.5*d
                a=thread.row([v+.163*(n*cos(t)+side*sin(t)) for t in circle(5)])
                b=thread.row([v+w+.163*(n*cos(t)+side*sin(t)) for t in circle(5)])
                thread.join(a,b,True)
    piping.make('Glove  /  rolled eyelets'+name,col,'soft',1)
    holes.make('Glove  /  perforations'+name,col,'ink',0)
    thread.make('Glove  /  saddle stitching'+name,col,'soft',0)
