"""Flow groom. Controls in millimetres, each guide is a spatial sweep.
Control sections are (x, forward, z, half breadth, half depth).
The finished fibres are native, directly sculptable Blender hair curves.
"""
import bpy, math
import numpy as np
from math import pi,cos,sin
from forms import mesh,hair_curves,hermite,PALETTE,flat,norm,collection
from cranium import G,B,H,S,spline
from studio import pt,DETAIL
def value_material():
    # One grey family. Variation is along the flow rather than on a flat cap.
    m=flat('Silver clay  /  fibres',.62,.49,.32)
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    bs=n['Principled BSDF']
    info=n.new('ShaderNodeHairInfo');info.location=(-1040,330)
    dep=n.new('ShaderNodeAttribute');dep.attribute_name='Reflectance';dep.location=(-1040,100)
    ramp=n.new('ShaderNodeValToRGB');ramp.location=(-812,340)
    a=ramp.color_ramp.elements
    a[0].position=0.;a[0].color=(.131,.131,.131,1)
    a[1].position=.97;a[1].color=(.61,.61,.61,1)
    a.new(.40).color=(.49,.49,.49,1)
    a.new(.77).color=(.39,.39,.39,1)
    link(info.outputs['Intercept'],ramp.inputs[0])
    mix=n.new('ShaderNodeMath');mix.operation='MULTIPLY';mix.location=(-465,300)
    link(ramp.outputs[0],mix.inputs[0]);link(dep.outputs['Fac'],mix.inputs[1])
    link(mix.outputs[0],bs.inputs['Base Color'])
    link(mix.outputs[0],bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value=.037
    if DETAIL:
        from wind import silk
        silk(m,mix)
    PALETTE['Fibres']=m
    PALETTE['Mantle']=flat('Silver clay  /  mass',.284,.52,.24)
    PALETTE['Roots']=flat('Silver clay  /  roots',.204,.65,.23)

def frame(points,twist):
    tangent=norm(np.gradient(points,axis=0))
    N=norm((points-[0.,3.,9.])/[.68,1.,1.22])
    N[:,2]*=H(points[:,2],-100,-23)
    L=norm(np.cross(tangent,N))
    # Parallel transport damps orientation reversals near the cowlick.
    start=len(points)//2
    for step in [1,-1]:
        for k in range(start+step,len(points) if step==1 else -1,step):
            p=L[k-step];t=tangent[k]
            a=p-t*np.dot(t,p)
            if np.dot(a,L[k])<0:L[k]*=-1
            L[k]=norm(.68*norm(a)+.32*L[k])
    V=norm(np.cross(L,tangent))
    turn=np.linspace(0,twist,len(points))[:,None]
    return L*np.cos(turn)+V*np.sin(turn),V*np.cos(turn)-L*np.sin(turn)

def back_radius(z):
    # Occiput curves down into the flatter nuchal plane.
    return float(spline(z,[(-107,63),(-87,60.6),(-66,59),(-51,62),(-35,70),(-15,79),(0,84),(25,87),(50,83),(75,70),(94,54),(108,29),(112,0)]))
def half_width(z):
    return float(spline(z,[(-107,54),(-87,55),(-60,59),(-40,65.8),(-15,71),(2,73),(30,76),(50,75),(70,69),(85,59),(100,43.4),(110,19),(112,0)]))
def side_point(alpha,z,raise_by=0):
    # Direction measured from the back seam. 90 degrees is the ear.
    t=math.radians(alpha)
    A=half_width(z);D=back_radius(z) if abs(alpha)<90 else float(spline(z,[(-20,92),(35,106),(60,96),(85,80),(106,40),(112,4)]))
    return np.array([(A+raise_by)*sin(t),-(D+raise_by)*cos(t),z])
def hem(a):
    # Low point of the crop at each meridian, left and right.
    return float(spline(abs(a),[(0,-91),(17,-88),(32,-86),(51,-78),(63,-60),(68,-41),(71,-20),(77,7),(82,16),(88,17),(95,19),(100,3),(108,-16),(115,-21),(119,-3),(126,19),(136,37),(149,46),(160,52),(172,55),(180,56)]))

class Groom:
    def __init__(self,c,detail=1.0,volumes=True):
        self.c=c
        self.detail=detail
        self.volumes=volumes
        self.count=0
        self.guides=[]
        self.surfaces=collection('06.1  /  Blocked masses',c)
        self.fibers=collection('06.2  /  Clumps and wisps',c)
        value_material()
        self.start('Roots')
    def start(self,name):
        self.name=name
        self.pts=[];self.faces=[]
        self.hairs=[];self.rads=[];self.tints=[]
    def finish(self):
        if self.pts:mesh(self.name+'  /  relief',self.surfaces,np.vstack(self.pts),self.faces,'Mantle',1)
        if self.hairs:
            ob=hair_curves(self.name+'  /  strands',self.fibers,self.hairs,self.rads,'Fibres',self.tints)
            ob['guide_count']=sum(1 for k,*_ in self.guides if k==self.name)
        self.hairs=[];self.rads=[];self.tints=[];self.pts=[];self.faces=[]
    def lock(self,keys,twist=0,density=1.,width=.108,volume=.72,light=1.,wisp=1.,seg=24):
        self.count+=1
        # Keep guide order stable across draft/final passes.
        self.guides.append((self.name,keys,twist))
        rng=np.random.default_rng(3027+41*self.count)
        k=np.array(keys,float)
        total=np.linalg.norm(np.diff(k[:,:3],axis=0),axis=1).sum()
        ss=max(13,min(36,round(seg*(total/133)**.42)))
        u=np.linspace(0,1,ss)
        cv=hermite(k,u)
        center=cv[:,:3].copy()
        # Let the helix show through. Broad locks ride above the ear,
        # finer temple hairs fall in front of it.
        X,D,Z=center.T
        if self.name.startswith(('Part','Temple','Arc','Forelock','Air')):
            edge=H(np.abs(X),72,84)*G((D+8.9)/32.5)*G((Z-8)/22.35)
            center[:,2]+=8.52*edge
            center[:,0]*=(1-.032*G((D+8.)/55)*G((Z-23)/33))
        if self.name.startswith(('Part  /  left','Arc')):
            # Make the turn at the rear of the temple more gradual.
            spread=H(X,74,94)*G((D+41)/30.5)*G((Z-41.)/26.)
            center[:,0]+=2.96*spread
            center[:,1]-=4.75*spread
            center[:,2]-=1.75*spread
        W=np.maximum(.085,cv[:,3])
        V=np.maximum(.080,cv[:,4])
        if DETAIL:
            from wind import shift
            if self.name.startswith(('Forelock','Part','Hairline')):
                # Lift the broad strands just behind the rooted hairline.
                root=H(center[:,1],80.,100.)*G((center[:,0]-10.)/21.4)*G((center[:,2]-57.)/12.)
                center[:,2]+=3.14*root*H(u,.353,0.)
            taper,opening=shift(self.name,self.count,u,center)
            W*=1.-(1.-taper)*H(u,.29,.78)
            V*=1.-(1.-taper)*H(u,.38,.74)
            volume*=taper
            width*=.885
            wisp*=opening
        a,b=frame(center,twist)
        wave=(.3+.7*S(u/.29))*np.sin(2*pi*u+rng.uniform(-pi,pi))
        # A closed fluted sculpt under the overlapping fibres. Small tapered
        # locks are fibre-only, so their tips split and soften the silhouette.
        if self.volumes and volume>0:
            m=24
            t=np.linspace(0,2*pi,m,endpoint=False)
            phi=t[None,:]+.14*wave[:,None]
            rib=1+.068*np.cos(phi*7)+.041*np.cos(phi*4+1.4)
            f=S((u-.01)/.10)*H(u,.94,.67)
            if DETAIL:f*=H(u,.897,.565)
            envelope=(.008+.89*volume*f)[:,None,None]
            c=(center-.09*V[:,None]*b)[:,None,:]+envelope*(np.cos(t)[None,:,None]*W[:,None,None]*a[:,None,:]
                 +np.sin(t)[None,:,None]*V[:,None,None]*b[:,None,:])*rib[:,:,None]
            i0=sum(len(p) for p in self.pts)
            self.pts.append(c.reshape(-1,3))
            f=self.faces
            for j in range(ss-1):
                i=i0+j*m
                f.extend([[i+h,i+(h+1)%m,i+(h+1)%m+m,i+h+m] for h in range(m)])
            f.extend([list(range(i0,i0+m)),list(range(i0+(ss-1)*m,i0+ss*m))])
        if self.detail<=0:return
        # Each family has one coherent S bend and a few narrower subfamilies.
        # Root spread, crown lift and tip separation are independent.
        N=max(23,round((W.max()*25+V.max()*9)*density*self.detail))
        groups=int(max(4,W.max()*.71))
        ix=rng.integers(0,groups,N)
        def rand(magnitude):
            return rng.uniform(-magnitude,magnitude,(groups,1))[ix]
        def own(magnitude):
            return rng.uniform(-magnitude,magnitude,(N,1))
        t=u[None,:]
        feed=np.linspace(-1,1,groups,endpoint=False)[ix,None]+1./groups
        side=np.clip(feed+own(1.7/groups),-1.,1.)
        outside=np.sqrt(np.maximum(.008,1-side**2))
        # Distribute in depth, usually near the surface facing out.
        ne=rng.random((N,1))
        lift=outside*(.99-.36*np.power(ne,.74)+own(.15)+rand(.10))
        lift=np.where(ne>.84,lift-rng.uniform(.25,1.52,(N,1)),lift)
        drift=rand(.165)*np.sin(pi*t+rand(1.4))+rand(.089)*np.sin(2.7*pi*t+rand(1.1))
        s0=side+drift+own(.052)*np.sin(2.3*pi*t+own(1.8))
        l0=lift+.066*np.cos(s0*14+wave*.68)+rand(.066)*np.sin(2.62*pi*t+rand(pi))
        # Allow a proportion of finer, slightly lifted hairs to break free.
        fly=(rng.random((N,1))<.148)
        expansion=np.sin(np.pi*t)**1.18
        wind=(.23+.47*t+1.32*fly)*wisp
        # Stranded fringes retract independently. Different tips can end
        # on opposite sides of a shared lock, instead of a blunt wedge.
        loose=(rng.random((groups,1))<.28)[ix]
        split=(rand(3.)+own(1.16))*H(t,.34,.94)*wisp*(.62+loose)
        split=split*min(1.,total/75.)
        fringe=(.38+loose*.83)*wisp
        x=s0*W+split+wind*(own(.83)*np.sin(3.1*pi*t+own(pi))+.46*own(1.)*np.sin(6.3*pi*t))
        y=l0*V+fringe*rand(2.63)*np.sin(4.7*t+rand(2.8))*H(t,0,.51)+wind*(own(.79)*np.sin(2.6*pi*t+own(pi))+.33*own(1.)*np.sin(7*pi*t+own(pi)))
        y+=fly*expansion*(rng.uniform(-2.,8.1,(N,1)))*wisp
        x+=fly*expansion*own(4.45)*wisp
        end=H(t,.61,1.)
        x+=(rand(1.5)+own(.94))*end*wisp
        y+=(rand(1.1)+own(.84))*end*wisp
        if DETAIL:
            # Secondary bunches follow the main curl, then split into wisps.
            x+=rand(2.58)*H(t,.51,.964)*np.sin(4.3*t+rand(pi))*wisp
            y+=rand(2.07)*H(t,.41,.9)*np.sin(5.1*t+rand(pi))*wisp
        if DETAIL and self.name.startswith('Breeze'):
            # Separate and gently taper adjacent wisps over the final third.
            # Several bundles can remain airborne under one primary lock.
            fan=H(t,.38,1.)
            x+=fan*(rand(3.9)+own(1.98))
            y+=fan*(rand(2.5)+own(1.75))
        pos=center[None,:,:]+x[:,:,None]*a[None,:,:]+y[:,:,None]*b[None,:,:]
        # Stagger tips several millimetres down each guide. Advect along the
        # local tangent to avoid fibres terminating on a plane.
        tangent=norm(np.gradient(center,axis=0))
        offset=(rand(5.6)+own(6.5)+fly*own(9.1))*min(1.,total/70.)*end*wisp
        if DETAIL and self.name.startswith('Breeze'):
            offset+=(rand(4.9)+own(6.52)-1.21)*end
        offset+=own(2.9)*(1-t)**8
        pos+=tangent[None,:,:]*offset[:,:,None]
        if self.name.startswith(('Nape','Crown')):
            # Varied little tips and an open margin over the stand collar.
            cap=H(-pos[:,:,2],69.,101.)
            pos[:,:,2]+=cap*(3.06+rand(3.3)+own(2.1))
        rad=.645*width*(1+own(.36)-.44*fly)*(.57+.43*H(t,0,.13))*(.017+.983*H(t,1.00,.57+own(.19))**.62)
        if DETAIL and self.name.startswith('Breeze'):
            rad*=1.-.57*H(t,.53,1.)
        if DETAIL and self.name.startswith(('Part  /  crescent','Forelock')) and center[-1,1]>93.:
            # Keep the central brow and the temple visible between the fine
            # extremities. Individual tips thin out several mm before the rim.
            rad*=1.-.51*H(t,.57,.975)
            if abs(center[-1,0])<28.:
                pos[:,:,0]+=H(t,.64,.98)*own(1.2)
                pos[:,:,2]+=H(t,.51,.97)*(1.34+own(2.6))
        val=light*(.925+.25*(l0[:,ss//2:ss//2+1]-.5)+rand(.24)+own(.22))
        if DETAIL:
            val*=1.+rand(.172)+own(.126)
        self.hairs.append(pos.astype('f'))
        self.rads.append(rad.astype('f'))
        self.tints.append(np.clip(val.ravel(),.29,1.46).astype('f'))

    def cap(self,sf):
        # Fitted root mesh. The final two rows turn under the skin.
        pts=[];faces=[]
        count=128;rows=33
        for j in range(rows):
            k=j/(rows-1)
            for i in range(count):
                a=i*360/count-180.
                zmin=hem(a)+1.9
                if DETAIL:zmin+=6.37*H(abs(a),145,169)
                z=112.-(112.-zmin)*k**1.6
                p=side_point(a,z,0)
                if k>0.025:
                    n=norm(p*np.array([1,1,0.]))
                    target=sf.cast(p+n*80.,-n,151.)
                    if target is not None and (not 61<abs(a)<101 or z>19):p=target
                    inflate=(1.+6.1*G((z-34)/64))*H(k,.015,.58)
                    inflate+=2.0*G((z+30)/36)
                    p=p+n*((inflate+1.95)*H(k,1.,.883)-1.95)
                else:
                    p[2]=113.21
                pts.append(p)
        # Top pole is a tiny closed ring.
        for i in range(count):
            t=2*pi*i/count-pi
            pts[i]=np.array([.48*sin(t),4.5-.52*cos(t),113.2])
        for j in range(rows-1):
            for i in range(count):
                a=j*count+i;b=j*count+(i+1)%count
                faces.append([a,b,b+count,a+count])
        faces.append(list(range(count)))
        mesh('Root foundation  /  fitted hairline',self.surfaces,pts,faces,'Roots',1)
    def cascade(self):
        # Nested flows share one moving frame. The whorl offsets towards his
        # left, the hair fans around the occiput and converges at the nape.
        F=self.lock
        rng=np.random.default_rng(1104)
        surface=[
            (9.,-13.,4,6,105),(12.,-11.,30,45,119),(10.,-6.,58,76,108.6),
            (5.,-4.,78,91.5,90),(1.5,-3,90.4,99,67),(0.,-3,94.5,103,42),
            (0.,-2,90.8,102,16),(0.,-2,81.3,96,-9),(0.,-1,73.5,83.5,-34),
            (0.,0,65.3,74.6,-57),(0.,0,56.6,69.5,-79),(0.,0,52,66.8,-95.)]
        # A bunched layer runs all the way under the shorter contour layers.
        for tier,(name,count,lift,r,den,glow) in enumerate([
              ('Nape  /  soft undercoat',29,-3,11.,.86,.81),
              ('Nape  /  falling layers',23,1.2,12.28,.93,.91),
              ('Crown  /  sweeping layers',19,6.,13.25,.95,.98),
              ('Crown  /  airy layers',13,10.25,10.55,.89,1.02)]):
            self.start(name)
            for i,a in enumerate(np.linspace(-93+tier*1.8,93-tier*1.8,count)):
                a+=rng.uniform(-1.95,1.95)
                az=a*pi/180
                k=rng.uniform(.85,1.12)
                top=[.235,.085,.024,.035][tier]+rng.uniform(0.,.04)
                if tier==3:top+=.12*(.5+.5*cos(i*2.76))
                tip=[1.,.934,.684,.517][tier]+rng.uniform(-.042,.038)
                if tier==1:tip+=.042*sin(i*1.93)
                if tier>1:tip+=.109*sin(i*2.47+.44*tier)
                limit=1.009-.196*(abs(a)/91)**3.4+rng.uniform(-.028,.022)
                end=min(tip,limit)
                shift=1.13*i+1.9*tier
                keys=[]
                for u in np.linspace(0,1,11):
                    y=top+u*(end-top)
                    x0,d0,A,D,z=hermite(surface,y)
                    z+=1.76*sin(8*y+shift)
                    phi=az*(.94-.19*H(y,.42,.92))+.56*G((y-.105)/.182)
                    phi+=.12*np.cos(az*1.72+8.1*y-.3)
                    phi+=np.tanh(az*3.55)*(.093*G((y-.48)/.21)-.154*G((y-.75)/.19))
                    phi+=.092*sin(6.96*y+.52*i+.43*tier)+.045*np.sin(12*y+.93*i)
                    phi+=.067*sin(6.27*y+shift)
                    phi+=(.066*tier)*np.sin(u*4.21+.29*i+.73*tier)
                    # The lower side rows must sit behind the pinna.
                    ma=np.deg2rad(85-17*H(y,.275,.66)-9*H(y,.65,1.))
                    phi=phi/((1+(abs(phi)/ma)**10)**.1)
                    height=lift*(1-.51*H(y,.67,1.))-5.2*H(abs(phi),.65,1.57) - (11.+lift)*H(u,.39,0.)
                    if tier>=2:
                        height-=12.4*H(abs(phi),.75,1.28)*H(z,15.,54.)
                    height+=1.3*sin(8*y+shift)
                    if tier>1: height+=2.7*H(u,.64,.95)
                    x=x0+(A+height)*np.sin(phi)
                    d=d0-(D+height)*np.cos(phi)
                    d-=6.13*H(abs(phi),.78,1.51)*H(z,24.,66.)
                    # Alternate long and short tips. The clumps follow the
                    # same tangent rather than pushing through each other.
                    width=(.062+.94*H(u,0.,.261)*H(u,1.,.51)**.57)*r*k
                    width*=.85+.17*G((y-.43)/.21)
                    dep=width*(.48 if tier<2 else .45)
                    keys.append([x,d,z,width,dep])
                F(keys,.23*np.sin(i),density=den,width=.104,light=glow+.085*cos(shift),
                  wisp=.92+.19*sin(i),volume=.62 if tier<3 else .41,seg=26)
            self.finish()

    def brush(self):
        # Crown relief. Smoothly overlapping swirls run over the junction of
        # front and back, and carry the same oblique rhythm into the nape.
        F=self.lock
        self.start('Crest')
        F([(7,49,89,5,4),(12,44,117,13,8),(5,25,133,17,9),
           (-9,-6,133,15,9),(-30,-34,124,14,8),(-56,-57,101,10,7),
           (-73,-60,76,6,4),(-83,-62,59,.45,.31)],-.6,wisp=1.25)
        F([(11,19,93,4,3),(25,25,116,13,9),(27,9,128,13,10),
           (20,-21,132,16.8,9.24),(7,-53,123,13.2,7.34),(-10,-78,103,11,6.56),
           (-33,-92,78,5.1,3.),(-47,-99,54,.62,.55)],-.96,wisp=1.23,light=1.04)
        F([(-5,-12,97,5,3),(10,-26,124,15,9.62),(26,-41,126,14,9.82),
           (45,-55,111,14,7.81),(53,-75,90,12.4,7.9),(41,-99,67,10,6.2),
           (21,-113,43,6.8,4.3),(15,-115,17,.73,.44)],.56,wisp=1.19,light=.91)
        F([(37,-9,98,9,5),(44,-19,116,14,9.6),(50,-44,115,15,9.66),
           (61,-63,99,14.4,6.64),(77,-74,75,9.15,5.84),(82,-78,47,.42,.41)],.49,wisp=1.07)
        F([(-16,14,90,6,5),(-11,-7,122,9,7.5),(-18,-31,131,12.8,8.5),
           (-36,-53,118,13.67,8.5),(-53,-71,96,12.,7.96),(-69,-80,76,8.5,5.33),
           (-68,-90,57,.5,.4)],.39,wisp=1.21,light=.98)
        F([(-6,24,99,4,3),(-21,25,126,13,8),(-37,12,128,11.5,7.3),
           (-56,-4,118,14.7,9.55),(-68,-30,102,10.45,6.65),(-74,-55,86,.56,.22)],.53,wisp=1.12,light=1.10)
        self.finish()

        self.start('Arc')
        for s in [-1,1]:
            def arc(t,w=0.,l=1.,n=1.):
                F([(s*x,d,z,r,b) for x,d,z,r,b in t],w*s,wisp=1.35,density=n,light=l,volume=.48,width=.094)
            ad=(s+1)/2
            arc([(14,62,78,4,2),(36,70,109,9,6),(60,65,108,11,7),(79,49,92,12,8),
                 (89,25,86-9*ad,12,7.24),(92,-8,73-10*ad,11.7,8.1),(94,-36,45,9,6.1),
                 (90,-50,27,5.4,3.4),(89,-58,13,.4,.2)],-.36,.96)
            arc([(13,63,89,3,2),(31,55,116,9,6.1),(56,40,117,10,7.33),(76,24,102,13,8.3),
                 (82,-2,92,13.8,9),(89,-27,75,12,7.8),(94,-42,52+7*ad,7.7,4.3),
                 (94,-62,32+8*ad,.48,.33)],.86)
            arc([(24,20,92,7,4),(43,18,117,10,7.63),(69,-1,111,11.5,7.4),
                 (84,-24,92,11,8.1),(87,-56,68,11,6.8),(80,-76,45,10,6.2),
                 (65,-89,23,6.33,3.46),(62,-95,12,.41,.27)],-.25,.89)
            arc([(44,75,52,5,3),(66,75,68,9,6.3),(85,59,68-5*ad,11,6.7),
                 (100,30,57-3*ad,10.7,6.8),(104,0,41+5*ad,10,6.12),
                 (97,-32,33,8,4.45),(85,-56,12,5,3.6),(78,-63,-4,.61,.32)],-.42,1.10)
            arc([(55,62,43,3,2),(74,54,50,8,5.7),(94,31,38,9.4,7.3),(99,4,27,10.6,6.35),
                 (96,-23,23,11,7.3),(88,-43,15,8.1,4.9),(78,-61,-10,4.73,3.5),
                 (69,-64,-30,.47,.36)],.62,1.02)
            arc([(58,49,23,4,2),(75,47,32,10,6),(91,24,25,7.1,5.65),
                 (94,2,19,7.2,4.3),(89,-22,14,6.9,4.36),(90,-49,4,4.,2.6),
                 (78,-64,-19,.27,.23)],.46,.91)
            arc([(52,-8,64,5,2),(73,-24,71,9,6),(84,-51,64,13,7.6),(85,-69,44,14,8.21),
                 (73,-88,15+7*ad,12,7.6),(54,-98,-9,10,5.3),(50,-93,-38,.5,.4)],.47,.98)
            arc([(72,-21,54,4,2),(83,-50,38,9.1,5.37),(83,-61,13,9.24,6.73),
                 (78,-65,-9,10.,6.2),(64,-67,-36,6.93,4.74),(60,-63,-55,.42,.38)],.11,.97)
        self.finish()

    def fringe(self):
        # Feathering between the pinna and the nape. Shorter dark roots
        # push forward and longer ones ride above them into the silhouette.
        F=self.lock
        rng=np.random.default_rng(478)
        self.start('Nape  /  perimeter')
        for s in [-1,1]:
            for i in range(18):
                u=i/17
                h=rng.uniform(-2,1.7)
                a=G((u-.68)/.30)
                x=(56.-42.*u**1.85)
                d=-21.-47.1*u**.76
                z=-56-33*H(u,0,.51)-6*u+rng.uniform(-5.,6.)
                tip=x+2.57*sin(i*2.56)+h
                g=H(u,.11,.78)
                top=[(59-23*u,-34-44*u,36,5,3),
                      (69-20*u,-33.-53*u,9,8,5),
                      (68-19*u,-29-56*u,-9-7*g,7.1,4.28),
                      (63.6-19*u,-23-55*u,-29-4*g,7.18,4.1),
                      (57.+2.5*a-27*u,-17-51*u,-43-6*g,6.86,3.42),
                      (x+5.24*u+1.28*h,d+.63-2.11*a,z+11+9*g,3.74,2.15),
                      (tip,d+h,z,.36,.14)]
                F([(s*x1,d1,z1,w,r) for x1,d1,z1,w,r in top],.3*sin(i),light=.84+.11*sin(i*1.25),
                  density=.95,volume=.33,wisp=.97,width=.084)
            for i in range(10):
                t=i/9
                j=rng.uniform(-4.,3.)
                k=rng.uniform(-5.,5.)
                L=[(62-15*t,-38-31*t,27,3,2),(76-13*t,-39-37*t,7,9.1,5),
                   (74-16*t,-33-50*t,-18,9,5.7),(63-12*t,-30-45*t,-42,8.2,5),
                   (57-15*t*t,-29-34*t+j,-62-7*t+k,5.36,2.41),
                   (54-14*t*t+k,-27-35*t+j,-76-16*t+k,.27,.15)]
                F([(s*x,d,z,w,r) for x,d,z,w,r in L],.33*cos(i*.45),density=.81,light=.91+.1*sin(i),volume=.46,wisp=1.28,width=.094)
        self.finish()

    def fall(self):
        F=self.lock
        self.start('Part  /  right')
        # Flatter under-layers leading from the opposite temple toward the ear.
        F([(-62,14,42,5,4),(-81,28,49,11,9),(-91,17,34,12,8),(-94,-3,25,11,7.2),
           (-91,-26,15,7,5.2),(-86,-45,-2,.51,.3)],-.21)
        F([(-40,78,53,4,3),(-55,83,50,11.5,7.4),(-74,72,31,12,7),
           (-81,49,19,6.4,4.2),(-81,22,8,.7,.4)],.13,light=.9)
        F([(-36,83,53,7,3),(-58,81,56,13.2,8.2),(-76,67,39,14,9.2),(-89,52,21,10,6.1),
           (-89,31,11,7,4.6),(-84,11,1,.5,.27)],-.45)
        F([(-29,75,60,6,4),(-55,75,74,11.5,9.51),(-72,65,62,14.3,10.2),(-88,46,42,14,9),
           (-93,23,30,12.1,8.6),(-92,-4,21,9.1,6.34),(-93,-37,15,.83,.21)],.54)
        F([(-40,58,63,4,3),(-55,58,83,12,8),(-71,41,79,16,12),(-84,24,64,15.5,10.4),
           (-93,4,43,13,9.3),(-101,-18,28,7.5,4.),(-98,-42,12,.56,.24)],-.36)
        F([(-28,26,94,6,5),(-44,36,112,17,11),(-64,23,99,17.8,11.3),(-79,6,77,16.,11.07),
           (-88,-21,55,13,8.1),(-96,-41,37,7.4,4.6),(-97,-57,21,.55,.41)],.33)
        F([(-3,-3,101,6,3),(-22,4,121,17.,12),(-45,4,116,21,12),(-66,-9,99,16,10),
           (-76,-29,77,16,10),(-83,-49,48,11,8.2),(-88,-67,34,.86,.27)],-.16)
        F([(3,31,102,8,3),(-16,39,124,17,12),(-35,41,120,17.4,11.4),(-55,40,110,16,9),
           (-80,29,87,15,8.61),(-90,6,69,9.5,5.3),(-95,-18,53,.5,.4)],.47)
        # The ridge appears above the part with a soft backward roll.
        F([(10,62,80,8,3),(-2,72,111,17,11),(-24,62,121,18.2,11.6),(-42,49,114,16.65,9.1),
           (-64,41,99,13,8),(-83,19,88,7.6,5.46),(-99,3,72,.42,.41)],.32)
        F([(17,45,87,4,3),(5,47,114,10,7.7),(-12,34,129,17.,9.3),(-30,14,125,13,8.4),
           (-49,1,116,12,7.64),(-65,-23,98,8.16,6.77),(-79,-40,80,.54,.31)],-.83,wisp=1.23,light=1.06)
        F([(-12,11,102,5,2),(3,5,119,14,10),(18,-17,119,15,9.13),(35,-39,111,13,9.21),
           (57,-52,92,12,7.5),(60,-76,68,.42,.51)],.35)
        F([(32,16,94,7,4),(29,4,118,11.3,9.5),(5,-5,125,14,9.3),(-17,-20,120,12,7.91),
           (-38,-34,115,10.7,6.12),(-58,-58,101,.34,.38)],.26,light=1.07)
        F([(-12,-8,102,6,3),(-29,-29,114,15,9.6),(-42,-43,111,13.7,9.6),
           (-53,-57,94,12,7.55),(-62,-77,77,.35,.24)],-.22)
        self.finish()
        self.start('Forelock')
        # Main forelock. Deep asymmetrical S curves arch over the eye.
        F([(9,92,54,5,3),(-4,111,69,13.85,7.8),(-24,118,66,13.5,9.5),(-43,119,47.8,12,8.1),
           (-51,120,36,8.4,5.3),(-51,122,24,3.88,2.11),(-50,122,12,.51,.26)],.51,light=.87)
        F([(6,91,64,5,2),(-8,113,77,12,9),(-32,122,74,15,10.3),(-52,115,60,16,8.2),
           (-71,103,49,12,7.47),(-81,90,27,9.15,6.3),(-85,70,6,4.,3.1),(-81,60,-4,.42,.2)],.53,light=.94,wisp=1.06)
        F([(4,89,68,4,2),(-9,106,93,14.6,8.67),(-37,116,88,16,10.2),(-66,109,66,16.3,9.4),
           (-84,92,43,13.1,8.1),(-96,72,25,8.9,6.4),(-98,54,8,4.11,2.55),(-91,34,-2,.42,.18)],-.71)
        F([(-12,81,72,5,3),(-36,98,96,14,9.5),(-60,94,87,16.21,9.8),(-80,82,65,14,9.51),
           (-93,64,37,14.5,8.1),(-102,44,25,7.26,4.79),(-105,22,18,.59,.23)],.56,wisp=1.19)
        F([(8,68,87,4,3),(-10,92,104,14,9.6),(-37,96,105,18.7,10.4),(-61,83,92,17,10.21),
           (-82,65,78,13.2,8.1),(-96,46,63,8.21,6.56),(-108,27,43,.7,.29)],-.43,wisp=1.28)
        F([(-9,65,86,5,3),(-24,74,110,14,10),(-45,70,110,14.1,9.3),(-69,63,91,12,8.31),
           (-85,44,74,12,7.3),(-95,24,47,8.37,5.4),(-101,11,26,.54,.38)],.43)
        F([(11,86,62,4,2.9),(2,108,90,12,8.3),(-18,123,94,14.8,9.86),(-40,128,78,14,9.7),
           (-54,122,57,12,7.5),(-67,112,37,10.55,7.16),(-74,95,21,5.2,3.3),(-78,86,5,.5,.3)],.28,light=1.08)
        F([(12,89,65,3,2),(9,103,84,9.35,7.),(-6,120,90,13,8.2),(-22,136,78,14.3,9.91),
           (-36,135,58,11.2,8.02),(-43,129,43,8.4,5.37),(-48,129,27,3.47,2.05),(-45,124,4,.31,.20)],-.49,light=1.05,wisp=1.26)
        # One fine crescent crossing the brow, separated from its neighbors.
        F([(15,89,58,3,2),(10,105,76,8,5.76),(-2,124,78,10.5,7.5),(-11,129,62,8.47,5.3),
           (-17,132,44,6.75,4.36),(-16,130,25,4.54,2.96),(-12,126,10,2.41,1.49),(-7,123,-3,.26,.25)],
           -.66,light=1.04,wisp=.87,width=.098)
        self.finish()

    def sides(self):
        F=self.lock
        rng=np.random.default_rng(6488)
        for s in (1,-1):
            self.start('Temple' + ('.L' if s==1 else '.R'))
            def L(guide,t=0,**args):
                F([[x*s,d,z,w,r] for x,d,z,w,r in guide],t*s,**args)
            # The sideburns are planted in front of the ear. Stagger length
            # towards the cheekbone allowing part of the temple to show.
            for i in range(9):
                y=17+i*4.18
                tx=72.6-.19*(y-21)
                zt=-32+abs(4.5-i)*4.81+rng.uniform(-4.8,3.5)+1.05*s
                L([(70,26,56,5,2),(76,31,36,7,3.8),(75.2-.11*(y-28),y-6,10.3,5.7,3.85),
                   (tx+1.28,y+1,min(-5.,zt+8.55),3.86,1.75),(tx-.53,y+6.28,zt,.24,.16)],.14*sin(i),density=.88,width=.089,volume=.32,light=.76,wisp=.69)
            # Dark pitched strands hide the rise of the ear-piece.
            L([(42,81,53,6,2),(62,71,42,11,4.4),(73,54,26,11,5.7),(78,34,18,8,3.6),
               (78,15,11,4.1,2.1),(77,6,6,.73,.36)],.51,light=.80,wisp=.74)
            L([(60,55,54,6,3),(74,49,39,11,7),(79,24,26,10.3,5.2),(81,6,20,7.7,5.7),
               (83,-9,14.8,4.1,1.9),(84,-20,11,.84,.42)],.19,light=.83,wisp=.84)
            L([(49,63,61,4,2),(69,64,42,12,4),(78,54,29,10,5.5),(81,37,14,7,3.4),
               (78.5,26,.75,3,2),(77,21,-7.5,.32,.38)],-.31,light=.87,wisp=.88)
            L([(45,78,53,4,2),(64,68,36,7,4),(70.72,54,19,6,3.82),(73.1,43,2,4.1,2.6),
               (72.5,32,-20,.4,.25)],.22,density=.81,volume=.44,light=.87,wisp=.54)
            self.finish()

    def sweep(self):
        F=self.lock
        self.start('Hairline')
        # Recessed hairline under the part. Small strands turn at the hairline
        # before they follow the larger mass towards the temples.
        rng=np.random.default_rng(3082)
        for s in [-1,1]:
            for j in range(13):
                u=j/12
                x=(10+(55*u if s==1 else -69*u))
                z=58.-27*u**2+1.35*sin(j*2)
                if DETAIL:z+=3.47*H(u,.69,.28)
                d=103.5-.0074*x*x-.088*max(z-36,0)
                keys=[[x,d-5,z+.3,3.1,1.9],[x+s*(4+4*u),d+1,z+8.4,4.32,3.5],
                   [x+s*(14-u),d-5.61,z+10.7,6.,3.8],[x+s*(24-5*u),d-14,z+10.5-11*u,5.,2.17],
                   [x+s*(30-9*u),d-30,z+10-17*u,.81,.4]]
                F(keys,s*.21,density=.74,width=.086,volume=0.,light=.73,wisp=.56)
        self.finish()
        self.start('Part  /  left')
        # Small side of the part. Below the broad wave are thinner, separate
        # pieces which clear the rim of the spectacle and curve behind the ear.
        F([(8,95,57,7,3),(20,103,68,13,7),(40,101,62,14,7),(59,85,44,12.4,8.1),
           (75,66,27,9,6.5),(82,44,18.5,5,3.8),(83,28,9,.7,.3)],.66,light=.85)
        F([(26,86,58,5,3),(44,94,60,9,5),(62,86,44,9.6,6.2),(76,66,30,8.85,5.6),
           (81,45,21,6.9,4.1),(84,23,15,2.8,1.7),(84,8,17,.48,.22)],.25,light=.9)
        F([(14,88,53,6,3),(22,108,71,12,7.1),(40,109,72,14,9.1),(62,96,59,15.5,9.3),
           (81,71,42,14,8.4),(91,41,28,10.4,6.8),(94,15,19,7.1,4.25),(92,-13,12,.63,.38)],-.46)
        F([(19,83,69,7,4),(38,97,76,15,9.1),(63,88,63,15,8.7),(83,61,45,15,8.2),
           (91,29,33,11.5,7.35),(91,-4,26.8,7.4,5.7),(90,-30,12.3,.74,.62)],.26,wisp=1.15)
        F([(33,76,63,4,3),(56,78,71,12.2,7.6),(72,62,62,14,9.34),(84,38,54,16.3,9.6),
           (94,13,39,14,9.1),(97,-9,23,7,4.8),(98,-26,7,.6,.52)],.74,wisp=1.13)
        F([(47,64,67,8,3),(65,61,73,12,8),(85,48,60,11.8,9.4),(94,24,42,15,8.2),
           (98,-1,30,11,6.8),(98,-25,19,5.3,3.6),(93,-51,16,.71,.31)],.17,wisp=1.07)
        F([(21,88,57,4,2),(24,112,75,10,7),(39,116,81,14,8.5),(58,109,76,14,7.1),
           (78,91,65,12,7),(90,69,55,9,5.3),(102,45,50,4.4,2.9),(106,28,46,.54,.32)],.37,light=1.08,wisp=1.12)
        F([(10,92,58,4,3),(15,109,74,9.4,7.9),(32,114,88,13.2,8.53),(53,102,88,15,9.4),
           (74,82,79,14.4,8.4),(87,59,69,10.7,6.9),(98,33,52,6.6,4.5),(99,12,35,.58,.2)],-.21,light=1.1)
        F([(10,85,74,6,4),(19,96,91,14,10),(39,93,100,15,11),(62,81,94,17.2,10.4),
           (81,60,79,15.6,8.9),(94,36,62,11.9,7.61),(101,7,54,6.3,3.7),(103,-16,46,.54,.25)],.56)
        F([(4,66,76,5,3),(16,85,101,14,9.6),(36,82,111,18,11),(55,67,109,15.4,10.2),
           (71,48,98,14.2,9.7),(83,25,77,12,8.9),(89,-1,62,7.7,5.4),(100,-29,50,.52,.22)],-.42,light=.98)
        F([(7,50,86,7,3),(22,62,108,16.2,11),(38,56,119,17,11.5),(57,47,111,14,11.3),
           (72,24,96,15.4,10.2),(81,-3,81,14,8.6),(88,-29,61,8.6,6.36),(94,-49,36,.6,.27)],.12)
        F([(19,14,99,7,4),(36,25,119,19,10.1),(52,21,119,18,10.8),(66,5,103,19.4,12),
           (77,-22,79,14.51,8.4),(87,-43,54,9.1,5.7),(86,-60,33,.5,.28)],.43)
        F([(-2,-9,99,7,4),(22,0,119,20,12),(42,-2,118,18,11),(61,-14,107,17,9.6),
           (71,-31,91,15,11.),(81,-54,72,10,6),(82,-69,52,.5,.25)],.56)
        F([(40,51,87,8,6),(62,56,93,11,8),(81,29,78,14.,9.61),(96,2,56,10.5,7.12),
           (98,-29,39,6.5,4.55),(95,-50,24,.56,.25)],-.28)
        self.finish()

    def accents(self):
        F=self.lock
        self.start('Part  /  crescent')
        # Sweep towards the left temple. The free edge curls in over the brow.
        F([(11,96,60,4,2),(23,108,64.4,9.9,5.6),(37,108.4,56,8.35,4.2),
           (45,106,43,5.1,3.17),(47,105,37,2.76,1.52),(45,104,30,1.17,.84),
           (41,103,24,.18,.14)],-.66,width=.083,volume=.19,light=.91,density=.72,wisp=.69)
        F([(16,94,59,3,2),(25,104,63,6.4,4.1),(42,109,54,5.64,3.72),
           (54,97,39,4.6,2.2),(57,93,25,2.4,1.31),(59,92,23,.17,.16)],
           .37,width=.081,light=.97,density=.46,wisp=.68,volume=0.)
        F([(13,96,58,1,1),(25,104,62,4.7,2.6),(38,108,55,4.1,2.5),
           (43,109,39,2.3,1.5),(42,108,30,1.2,.67),(38,106,21,.24,.13)],
           .35,width=.068,light=1.10,density=.42,wisp=.65,volume=0.)
        # Thin broken locks over the larger fan. Keep one loose, sunlit edge.
        F([(15,97,56,3,2),(29,117,70,7.6,4.85),(52,115,64,9.45,4.8),(68,104,48,7,4.5),
           (79,85,34,5.16,2.5),(88,66,25,3.16,1.68),(92,46,18,.32,.17)],
           -.38,width=.094,volume=.23,light=1.1,wisp=1.16)
        F([(15,96,57,3.1,2),(34,116,74,8.63,4.3),(54,116,72,8.88,5.14),
           (79,98,58,7.7,3.9),(94,64,51,5.12,2.88),(101,30,50,.46,.32)],
           .36,width=.089,volume=0.,wisp=1.22)
        F([(16,95,58,3.1,2),(33,121,79,6.7,3.8),(53,117,82,6.87,4.11),
           (71,109,76,6.55,3.86),(89,89,69,6.2,3.69),(98,56,66,3.65,1.46),(105,29,62,.21,.12)],
           -.22,width=.083,light=1.12,density=.72,volume=0.,wisp=1.31)
        F([(12,92,62,3.1,2),(26,111,89,5.93,3.49),(44,103,98,7.65,4.33),
           (70,86,93,6.84,3.51),(89,62,79,5.2,2.78),(98,31,68,4.31,2.12),
           (106,-6,64,.36,.18)],.51,width=.084,light=1.03,density=.73,wisp=1.19,volume=0.)
        self.finish()

        self.start('Forelock  /  separated ends')
        def fine(keys,q=.86,w=.081,val=1.08,tw=0.,size=1.15):
            F(keys,tw,density=q,width=w,volume=0.,light=val,wisp=size,seg=27)
        # The arch over the right lens. A few tapering locks cross the
        # silhouette close to the brow but remain in front of the acetate.
        fine([(11,87,60,4,2),(4,112,82,6.23,4.03),(-11,133,80,7.17,4.08),
              (-23,138,58,6.75,4.19),(-26,137,38,4.2,2.7),(-21,135,21,2.8,1.73),
              (-13,129,7,1.67,1.16),(-5,126,-5,.16,.11)],.97,.084,1.15,.24,.85)
        fine([(11,98,58,2,1),(5,111,76,5.6,3.1),(-8,125,70,5.2,3.2),(-14,129,51,3.8,2),
              (-12,129,34,2.61,1.27),(-7,125,22,1.21,.86),(1,123,12,.14,.11)],.46,.073,1.12,-.23,.67)
        fine([(8,113,74,3,2),(-6,128,85,5,3.2),(-19,141,75,6.9,3.15),
              (-35,142,53,5.7,2.58),(-40,139,35,3.,1.62),(-40,131,19,1.98,1.3),(-37,127,5,.28,.24)],.61,.073,.99,.26,.73)
        fine([(-6,108,77,3,2),(-23,132,84,7.6,4.25),(-41,140,72,7.45,3.9),
              (-51,135,55,5.1,3.11),(-55,131,40,4.2,2.9),(-54,129,22,2.73,1.25),(-46,124,-1,.24,.15)],.83,.082,1.18,-.49,.91)
        fine([(-5,112,72,2,1.61),(-23,129,83,7.63,4.1),(-46,131,68,9.31,5.12),
              (-61,126,45,7.26,4.14),(-74,119,20,4.19,2.01),(-77,105,-3,.29,.13)],.92,.087,1.14,-.16,.91)
        # Raised swept accent over the forelock, fading into the temporal mass.
        fine([(18,90,60,5,2),(16,107,84,7.3,4.6),(-4,122,100,9.5,5),
              (-26,131,96,9.8,4.93),(-52,129,77,8.26,4.62),(-78,109,54,6.9,2.81),
              (-95,72,40,3.79,1.98),(-107,39,32,.26,.16)],.90,.089,1.,-.27,1.18)
        fine([(18,91,61,3,1),(10,111,87,7,3.34),(-5,130,92,7,4.6),(-29,139,80,9.1,5.24),
              (-55,131,58,9,5),(-74,114,42,6,3.86),(-89,91,36,3.1,1.88),(-100,57,27,.31,.16)],.84,.081,1.08,.49,1.29)
        fine([(-22,95,93,5,3),(-45,112,93,8,4.),(-69,111,77,7.6,3.94),(-87,103,51,8,3.7),
              (-97,87,28,5.5,2.75),(-108,56,13,.35,.14)],.89,.083,1.14,-.11,1.05)
        fine([(-14,98,90,3,2),(-41,115,94,6,3.7),(-70,107,80,9,4.99),
              (-89,89,60,7.92,4.39),(-103,62,52,5.04,2.67),(-112,43,44,.36,.23)],.63,.078,1.04,.5,1.29)
        self.finish()
        self.start('Air  /  lifted tips')
        # A small set of thin curls not tied to the large locks.
        curls=[
          [(5,73,90),(-15,82,119),(-41,87,122),(-62,80,112),(-81,69,106),(-96,56,107)],
          [(14,91,70),(5,112,99),(-18,114,111),(-41,111,106),(-64,107,97),(-88,85,94)],
          [(-20,86,95),(-47,101,103),(-66,98,94),(-80,97,78),(-95,91,68),(-110,74,68)],
          [(-53,73,66),(-76,84,78),(-93,81,67),(-103,74,48),(-111,71,31),(-120,67,26)],
          [(-65,44,42),(-83,75,39),(-95,80,29),(-101,76,12),(-108,70,4)],
          [(10,52,89),(12,64,122),(-4,65,137),(-34,51,140),(-54,32,136),(-68,5,130)],
          [(10,14,114),(13,28,131),(1,31,145),(-22,30,149),(-42,29,145)],
          [(15,43,107),(37,26,128),(39,-5,133),(22,-30,132),(6,-47,125)],
          [(29,65,77),(46,87,103),(70,75,110),(90,58,105),(105,40,105)],
          [(29,81,80),(50,100,88),(73,98,87),(89,94,91),(97,81,98)],
          [(49,81,76),(69,95,80),(90,74,72),(103,58,58),(110,28,38)],
          [(67,61,37),(84,77,50),(100,72,40),(108,47,32),(114,27,20)],
          [(58,-36,64),(81,-46,81),(92,-63,70),(93,-79,52),(88,-94,30)],
          [(-30,-6,99),(-60,-8,110),(-81,-31,100),(-93,-48,86),(-100,-63,64)],
          [(-62,-34,53),(-94,-40,71),(-107,-60,51),(-110,-74,29)],
          [(48,-54,82),(63,-79,84),(62,-101,69),(50,-114,42),(47,-119,24)],
          [(16,-12,105),(39,-26,122),(57,-54,109),(73,-69,87),(79,-85,70)],
          [(-20,-64,100),(-45,-73,99),(-64,-83,76),(-70,-92,60),(-69,-101,42)]]
        for i,ctrl in enumerate(curls):
            u=np.linspace(0,1,len(ctrl))
            r=(.135+1.43*np.sin(pi*u))*(1+.21*sin(i))
            fine([(*p,a,a*.53) for p,a in zip(ctrl,r)],.39,.060,1.13,.3*sin(i),1.75)
        self.finish()

    def whispers(self):
        # Narrow independent families. Ends trail into the next mass instead
        # of cutting an isolated line across the underlying wave.
        self.start('Nape  /  edge wisps')
        rng=np.random.default_rng(190022)
        for s in (-1,1):
            for i in range(18):
                u=(i+.6)/18.
                a=2.7*np.sin(13*u+1.41*s)
                b=3.11*np.sin(28*u+.69*s)
                lift=rng.uniform(-1.1,2.86)
                root=(67-31*u,-54-42*u,43-36*u)
                x=58-51*u**1.51
                y=-28-42*u**.75
                p=[root,(82-30*u,-55-48*u,12+7*u),
                   (79-47*u,-54-43*u,-13+9*u),
                   (68-51*u,-45-43*u,-36+7*u),
                   (x+4+a,y-8+lift,-59+3*u),
                   (x+a+b,y-3+lift,-79-14*u+rng.uniform(-6,6))]
                e=rng.uniform(2.4,5.4)
                k=np.asarray([.31,.94,1.0,.83,.56,.04])*e
                path=[(s*xx,yy,zz,r,r*.46) for (xx,yy,zz),r in zip(p,k)]
                self.lock(path,.3*sin(i+s),density=.47,width=.066,volume=0.,light=1+.12*sin(41*u),wisp=1.47,seg=26)
        self.finish()
        self.start('Contour  /  side sweep')
        for s in [-1,1]:
            def stroke(p,strength,rise,tw,glow):
                v=np.linspace(0,1,len(p))
                size=strength*(.065+np.sin(pi*v)**.81)
                q=[(s*x,d,z+rise,w,.45*w) for (x,d,z),w in zip(p,size)]
                self.lock(q,tw*s,density=.79,width=.078,volume=0.,light=glow,wisp=1.37,seg=26)
            stroke([(53,57,56),(78,75,46),(90,60,33),(93,42,29),(93,20,26),
                    (96,-3,21),(99,-28,14)],6.1,2.2*s,.62,.93)
            stroke([(43,56,60),(78,72,56),(93,55,43),(99,29,34),(104,1,34),
                    (99,-31,27),(92,-48,18)],6.2,1.53*s,.34,1.10)
            stroke([(46,59,58),(75,77,70),(91,61,64),(99,33,58),
                    (101,2,54),(97,-25,46),(92,-47,31)],4.98,5.22*s,-.59,1.01)
            stroke([(25,67,69),(59,74,90),(75,62,87),(91,39,77),(98,10,70),
                    (100,-24,59),(94,-51,30)],5.03,2.1*s,.62,.94)
            stroke([(47,-4,70),(69,-11,92),(85,-28,88),(94,-54,71),(92,-77,50),
                    (77,-90,26),(62,-100,12)],6.47,-4.57*s,-.29,1.04)
            stroke([(40,-8,73),(68,-39,92),(77,-64,81),(76,-87,64),
                    (62,-106,42),(43,-113,20),(24,-113,1)],6.2,6.23*s,.26,.98)
            stroke([(39,-16,82),(71,-44,96),(84,-67,78),(78,-85,62),
                    (56,-104,40),(39,-109,24),(30,-105,1)],5.33,5.9*s,-.44,1.05)
        self.finish()

        # On the central nape the shorter raised locks taper into longer
        # ones. The lower edge scatters but stops a little above the collar.
        self.start('Nape  /  broken silhouette')
        for i in range(15):
            t=(i-7.)/7.
            s=np.sin(1.59*i);a=np.sin(.64*i)
            q=[(49*t,-68+12*t*t,20),(52*t+6,-94+11*t*t,3),
               (46*t+6*a,-99+11*t*t,-12),(42*t+3*a,-92+12*t*t,-30),
               (41*t+6*s,-82+11*t*t,-47),(40*t+3*s,-75+13*t*t,-62+a*4),
               (42*t+4*s,-74+15*t*t,-78+3*s),(43*t+6*s,-73+15*t*t,-91+6.7*a)]
            h=np.array([1.,4.91,6.15,6.4,6.7,5.2,2.43,.21])
            self.lock([(*p,w,w*.44) for p,w in zip(q,h)],.40*np.sin(i*2.91),
                      density=.68,width=.073,volume=0.,wisp=1.24,light=.92+.07*s,seg=26)
        self.finish()

    def cowlick(self):
        self.start('Crown  /  transition')
        F=self.lock
        # Top side of the whorl. A family rolls out toward the part while the
        # next curls back towards the crown. Short tips obscure the parting.
        for i in range(7):
            t=(i-3)/3
            k=2.85*np.cos(2.46*i)
            F([(-2,-9,104,3.,1.2),(-18,5+14*t,122+3.4*t,8.,5.),
               (-34,4+22*t,130+3.*t,10.41,5.93),(-51,-5+29*t,124+2*t+k,11.21,6.),
               (-65,-21+37*t,108-5.8*t+k,9.4,5.37),(-80+5*t,-33+34*t,90-5*t+k,7.1,4.11),
               (-90+5.2*t,-41+33*t,71+7*t+k,.3,.15)],
                .31*sin(1.45*i),density=.77,width=.087,light=.98+.12*cos(i),
                volume=.42,wisp=1.25,seg=28)
        F([(23,-4,103,4,2),(23,-18,128,10.53,6.32),(19,-45,132,12.8,6.5),
           (22,-70,117,11.3,6.71),(30,-90,95,10.8,5.87),
           (28,-108,69,8.1,4.88),(12,-117,46,.58,.27)],.49,width=.098,wisp=1.23)
        F([(31,-25,94,3,2),(39,-42,123,10.42,6.33),(29,-66,122,12.8,7.11),
           (25,-91,104,11.3,6.84),(34,-103,86,8.41,5.26),
           (40,-113,67,7.51,4.37),(36,-116,41,.58,.27)],-.35,width=.092,wisp=1.14,light=.93)
        F([(7,-15,103,3,2),(3,-45,124,9.,5.88),(0,-77,119,10.64,6.74),
           (-15,-95,99,12.4,5.95),(-30,-109,73,8.75,5.45),
           (-37,-112,51,6.9,4.13),(-41,-111,33,.43,.23)],.17,width=.09,wisp=1.26,light=1.01)
        F([(-2,-23,102,4,3),(-12,-48,125,9.,5.2),(-20,-71,122.,11.77,6.62),
           (-23,-88,108,10.9,6.28),(-35,-99,84,8.52,5.17),
           (-45,-102,65,6.43,4.31),(-49,-100,44,.42,.25)],-.26,width=.089,light=1.,wisp=1.08)
        self.finish()
