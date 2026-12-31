"""Eyelid, iris, pupil and reflected light for the driver's close-up.
Anatomical left is .L. Measurements in millimetres relative to the bridge.
"""
from meshkit import *
from brow import eyebrow

EYE_X=34.4

def eye_point(s,x,z,dr=0):
    a=x-EYE_X
    d=76.3-.272*a+17.25*sqrt(max(.001,1-(a/26.8)**2-((z+1.2)/17.9)**2))
    return V((s*x,d+dr,z))

def lid_coords(t,s):
    a=max(.00001,sin(pi*t))**.78
    x=13.51+41.22*t
    h=-1.96+5.04*t+.125*s
    # The peak of the upper lid is just medial to the centre.
    # Its outer third relaxes into a nearly straight, extended corner.
    upper=(1.84-.12*s)*a+.225*sin(2*pi*t)-.21*gauss((t-.81)/.13)*a
    lower=5.71*a+.27*sin(2*pi*t)-.21*gauss((t-.45)/.16)
    return x,h+upper,h-lower

def ash(name,val,rough=.6,glow=0):
    if name not in MAT:
        MAT[name]=clay(name,val,rough,glow=glow)
    return name

def iris_material():
    if 'stroma' in MAT:
        return
    mt=clay('Stroma',.092,.44)
    MAT['stroma']=mt
    nt=mt.node_tree
    base=nt.nodes['Principled BSDF']
    attr=nt.nodes.new('ShaderNodeVertexColor')
    attr.layer_name='Striae'
    attr.location=(-620,320)
    nt.links.new(attr.outputs['Color'],base.inputs['Base Color'])
    base.inputs['Specular IOR Level'].default_value=.16

def iris(col,s,xc,zc,side):
    """Dark limbus, radial flecks, lower bounce and recessed aperture."""
    iris_material()
    # Lower edge of the iris clears the wet inner edge of the lower eyelid.
    W,H=7.59,7.01
    def at(a,r,depth):
        return eye_point(s,xc+W*r*cos(a),zc+H*r*sin(a),depth)
    def disc(name,radii,mat,n,sub=1):
        c=Cage()
        for i,(r,d) in enumerate(radii):
            if r==0:
                row=[c.p(eye_point(s,xc,zc,d))]*n
            else:
                row=c.row([at(a,r,d) for a in circle(n)])
            if i:
                c.join(prev,row,True)
            prev=row
        return c.make(name+side,col,mat,sub,normal=(0,1,0))
    disc('Limbus',[(0,.025),(.35,.05),(.7,.09),(.904,.12),(.986,.103),(1.,.06)],'ink',48)
    # The ring is concave within the convex shell. Striae stay in pupil space.
    c=Cage()
    tones=[]
    for r in (.41,.485,.54,.60,.648,.673,.73,.81,.89,.914):
        row=[]
        for a in circle(120):
            fleck=.31*sin(18*a+1.33*r)+.20*sin(33*a-.7*r)+.39*cos(49*a+1.61*r)+.21*sin(55*a+2.4)
            j=.009*fleck
            d=.16+.078*smooth((r-.52)/.32)+.003*fleck
            row.append(c.p(at(a,r+j,d)))
            down=smooth((-r*sin(a)-.335)/.54)
            light=.021+(.092+.037*cos(a-.4))*down
            light+=.034*gauss((r-.664+.032*fleck)/.027)
            light*=.55+.45*smooth((.928-r)/.142)
            light*=.56+.44*smooth((r-.45)/.16)
            tones.append(light*(1.+.31*fleck))
        if len(c.v)>120:
            c.join(prev,row,True)
        prev=row
    ob=c.make('Iris'+side,col,'stroma',1,normal=(0,1,0))
    att=ob.data.color_attributes.new(name='Striae',type='FLOAT_COLOR',domain='POINT')
    att.data.foreach_set('color',np.array([(v,v,v,1.) for v in tones],dtype=np.float32).ravel())
    ob.data.color_attributes.active_color=att
    disc('Pupil',[(0,.286),(.25,.27),(.46,.26),(.532,.258),(.583,.204)],ash('Pupil core',.004,.42),40)
    # Soft rectangular key and a very small return, both travel with the eye.
    def glint(name,dx,dz,rx,rz,dr,mat,tilt):
        anchor=eye_point(s,xc+s*dx,zc+dz,dr)
        u=unit(eye_point(s,xc+s*(dx+.01),zc+dz)-eye_point(s,xc+s*dx,zc+dz))
        v=unit(eye_point(s,xc+s*dx,zc+dz+.01)-eye_point(s,xc+s*dx,zc+dz))
        q=unit(u.cross(v))
        ell(name+side,col,anchor,(rx,.071,rz),mat,14,8,axes=[u*cos(tilt)+v*sin(tilt),q,v*cos(tilt)-u*sin(tilt)])
    glint('Glint',-3.63,-2.55,1.018,.67,.354,'pin',.29)
    glint('Glint / pin',-2.08,-3.08,.27,.219,.339,'pin',.29)
    glint('Bounce / pin',3.44,-4.85,.364,.197,.305,ash('Iris bounce',.38,.43,.15),.5*s)
    # A segment of the reflected strip on the lower iris.
    points=[]
    for t in seq(11):
        a=-.5*pi+s*(.19+.67*t)
        points.append(at(a,.809-.012*sin(t*pi),.293))
    pipe('Bounce / arc'+side,col,points,[.011+.058*sin(t*pi)**.66 for t in seq(11)],
         ash('Iris strip',.33,.38,.08),6,1,hint=(0,1,0),aspect=.35)

def eye(col,s,hit):
    side='.L' if s>0 else '.R'
    ell('Scleral shell'+side,col,(s*EYE_X,76.3,-1.2),(26.8,17.25,17.9),'bright',52,36,
        axes=[(s,-.272,0),(0,1,0),(0,0,1)])
    xc=33.28+s*4.35
    zc=2.994+.19*s
    iris(col,s,xc,zc,side)

    def rim(x,z,off):
        outer=hit(s*x,z)
        q=eye_point(s,x,z,.91)
        return V((s*x,max(outer.y,q.y)+off,z))
    # The lid roll has a satin return toward the globe, a thickened outer
    # third, and a short wing. It does not have a constant black outline.
    for upper in (True,False):
        rows=[]
        wet=[]
        for i in range(39):
            t=.5-.5*cos(pi*i/38)
            x,hi,lo=lid_coords(t,s)
            f=sin(t*pi)**.56
            if upper:
                z=hi-.173*f-.057
                h=.23+(1.13+1.91*t)*f+1.21*t**3+.32*gauss((t-.318)/.149)
                profile=[(0,-.45),(0,.09),(.13,.42),(.67,.56),(1.,.24),(1.,-.41),(.48,-.55)]
            else:
                z=lo+.094*f+.054*gauss((t-.006)/.052)+.14*gauss((t-.99)/.056)
                h=-(.069+(.13+.35*t)*f+.309*t**6)
                profile=[(0,-.22),(0,.25),(.55,.315),(1.,.14),(1.,-.24)]
                # Inner waterline under the white of the eye, visible at low angles.
                wet.append([eye_point(s,x,z+e*f,off) for e,off in
                            [(-.22,.93),(.04,1.08),(.304,.81),(.302,.44),(.12,.21),(-.14,.41)]])
            rows.append([rim(x,z+h*u,dep) for u,dep in profile])
        if upper:
            for x,z,w in [(55.25,3.13,1.27),(56.43,3.53,.854),(57.91,4.16,.378),(58.8,4.55,.045)]:
                rows.append([rim(x,z+w*u,dep) for u,dep in [(0,-.23),(0,.19),(.14,.49),(.6,.49),(1,.18),(1.,-.3),(.49,-.28)]])
        else:
            loft('Tear shelf'+side,col,wet[2:-2],ash('Wet rim',.639,.17),1,caps=True)
        loft(('Upper lash' if upper else 'Lower rim')+side,col,rows,'ink' if upper else ash('Lid margin',.092),1,caps=True)
    # A short tapered break grows out of the lash rather than sitting over it.
    contour('Lash tip'+side,col,hit,[(s*x,z,w) for x,z,w in
        [(50.73,4.405,.055),(52.3,4.39,.48),(54.16,4.64,.498),(55.6,4.91,.26),(56.72,5.48,.021)]],'ink',.112,.476,3)
    # Plica and caruncle at the medial canthus.
    # A tapered crescent encloses the white at the medial corner.
    # The low, round part is continuous with the wet inner lid.
    bridge=[]
    for t,u in [(0,.91),(.005,1.14),(.021,1.09),(.039,.85),(.057,.47),(.075,.17),(.092,.013)]:
        x,hi,lo=lid_coords(t,s)
        z=lo+.013
        h=max(.037,(hi-lo-.12)*u)
        bridge.append([eye_point(s,x,z+h*k,dep) for k,dep in
                      [(-.26,.45),(-.022,.94),(.26,1.),(.79,.903),(1.,.75),(.73,-.17),(.05,-.22)]])
    loft('Tear duct'+side,col,bridge,ash('Canthus',.30,.33),1,caps=True)
    for label,knots,mat,dep in [
        ('Lid break',[(12.92,-.94,.015),(15.6,2.09,.37),(22.4,5.08,.49),(30,6.47,.384),(39.5,7.55,.307),(47.6,7.81,.225),(54.6,7.45,.018)],ash('Lid shade',.139),.17),
        ('Lid tail',[(48.86,6.42,.02),(52.43,6.68,.203),(55.9,6.81,.028)],'line',.12),
        ('Orbital dash',[(16.9,-8.22,.029),(19.3,-9.32,.218),(24.1,-10.205,.305),(29.5,-10.49,.194),(33.8,-10.04,.014)],'line',.097),
        ('Canthus',[(11.43,-5.03,.031),(12.74,-6.71,.265),(16.02,-8.45,.02)],'line',.12),
        ('Lower nick',[(40.71,-4.45,.012),(43.34,-3.7,.155),(46.43,-2.58,.016)],'line',.059)]:
        contour(label+side,col,hit,[(x*s,z,w) for x,z,w in knots],mat,dep,.48,3)
    eyebrow(col,hit,s)
