"""Sewn panels, seated upper body and bent sleeves. All values are in millimetres."""
from meshkit import *
from math import asin

# The original two-handed study and the window-ledge pose share the same pattern.
performance=None

def t_shirt(col):
    sections=[(60.25,-11,69.2,-156.3,18.4),(61.1,-11,70.1,-155.2,18.5),
              (62.3,-11,71.8,-155.7,18.6),(65,-12,76.2,-158.9,18.9),
              (69,-13,82,-165.4,19.1),(72,-13,85.2,-168.7,19.1),
              (73,-13,85.5,-170.1,19.1),(74,-13,85.6,-171.7,19.2),
              (77,-14,87.5,-174.2,19),(86,-15,93,-179.6,18.4),
              (106,-14,103,-190.1,17),(116,-15,109,-204.1,11),
              (136,-18,120,-228,6.3),(148,-21,127,-249,3),
              (155,-27,135,-274,0),(151,-33,139,-302,0),(148,-36,136,-347,0)]
    rows=[]
    for w,d,r,z,dip in sections:
        row=[]
        for a in circle(60):
            x=w*sin(a)
            y=d+r*cos(a)
            h=z-dip*cos(a)
            ripple=gauss((z+218)/36)*(1.12*sin(x*.135+h*.1)+1.36*sin(x*.088-h*.12))
            row.append((x,y+ripple,h+.46*ripple))
        rows.append(row)
    ob=loft('Cotton  /  scoop',col,rows,'white',2)
    pipe('Crew binding',col,[V(p)+V((0,.22,0)) for p in rows[2]],1.37,'light',8,2,loop=True)
    pipe('Neckline welt',col,[V(p)+V((0,.71,0)) for p in rows[6]],.89,'light',8,2,loop=True)
    return ob

def snap(col,base,n,r,depth,label='Snap'):
    n=unit(n)
    u=n.orthogonal().normalized()
    v=n.cross(u)
    for tag,profile,mat in [
            (' seat',[(.02,-.31),(.87,-.31),(1,-.2),(1,.14),(.914,.27),(.15,.27)],'trim'),
            (' rim',[(.14,.05),(.81,.05),(.97,.21),(.97,.43),(.89,.66),(.76,.64),(.56,.51),(.1,.42)],'alloy'),
            (' crown',[(.1,.42),(.79,.43),(.8,.59),(.69,.79),(.47,.936),(.22,.985),(.1,1)],'white')]:
        rows=[[base+n*(depth*z)+(cos(a)*u+sin(a)*v)*(w*r) for a in circle(24)] for w,z in profile]
        loft(label+tag,col,rows,mat,2,caps=True)

def collar_pt(a,t,off=0):
    w=81.2-2.3*t+1.1*sin(t*pi)
    r=95-4.8*t
    warp=1.4*sin(3*a+.2)*sin(t*pi)+1.25*sin(2*a)
    z=-162.8-22.6*cos(a)+t*(42.6-3.3*cos(a))+1.7*sin(a*2.2)*sin(a)**2
    return V(((w+off+warp)*sin(a),-17.7-1.6*t+(r+off+warp)*cos(a),z))

def collar(col):
    # The two ends stay open in front. The back rises with the nape.
    a0=radians(20.3)
    aa=[a0,a0+.011,a0+.046]+[lin(a0+.14,TAU-a0-.14,t) for t in seq(46)]+[TAU-a0-.046,TAU-a0-.011,TAU-a0]
    rowshape=[(.008,-1.5),(.008,.16),(.038,1.84),(.118,2.18),(.34,2.01),(.65,1.78),
              (.89,2.2),(.967,2.23),(1,1.3),(1,-.8),(.985,-2.2),(.93,-3.37),
              (.42,-3.8),(.13,-3.77),(.033,-3.11)]
    rows=[[collar_pt(a,t,o) for t,o in rowshape] for a in aa]
    loft('Mandarin collar  /  leather turn',col,rows,'shell',2,caps=True)
    for u,offset,r,m,name in [(.918,2.23,.59,'trim','Topstitch'),(.077,2.23,1.37,'trim','Collar welt'),(.99,-.44,.97,'shell','Rolled edge')]:
        pipe(name,col,[collar_pt(a,u,offset) for a in aa],r,m,8,2)
    for s in (1,-1):
        pipe('Cut edge',col,[collar_pt(s*(a0+.049),t,2.19) for t in [.04+.9*k for k in seq(11)]],.57,'trim',8,1)
    # Curved rectangular tab on the driver's anatomical left. The mating snap is separate.
    a1,a2=radians(25.5),radians(52)
    # Grid across the arc prevents an end-cap from flattening the tab.
    rows=[]
    for f in (0,.018,.054,.22,.45,.64,.84,.954,.986,1):
        ra=lin(a1,a2,f)
        edge=.055*max(0,1-min(f,1-f)*15)
        rows.append([collar_pt(ra,lin(.257+edge,.747-edge,t),off) for t,off in [
            (0,1.56),(0,3.81),(.051,4.62),(.186,4.68),(.817,4.68),(.948,4.55),(1,3.84),(1,1.52),(.85,1.05),(.12,1.05)]])
    loft('Left tab  /  enamel placeholder',col,rows,'trim',2,caps=True)
    a=radians(33.3)
    n=V((sin(a)/81,cos(a)/95,0)).normalized()
    snap(col,collar_pt(a,.505,4.7),n,6.64,3.23,'Collar stud')

# Fitted front and back. Entries describe sewn stations from the collar to the waist.
# half width, front depth, back, centre height, collar slope, lapel opening, side drop.
COAT=[(80,78,-111,-161.3,22.6,27.5,0),(83,78.5,-115,-163.5,22.2,28.4,0),
      (92,81.8,-125,-166,22,29,0),(113,88.7,-146,-172,21,29.5,1.6),
      (141,95,-167,-180,20,29,4.5),(159,102,-179,-192,18,27,6.7),
      (174,110,-188,-208,16,25,9.5),(179,115,-196,-224,15,21,10),
      (182,118,-200,-240,12,17.3,11),(184,119,-201,-257,9.8,12,10),
      (184,118,-201,-273,6.4,7,8),(181,113,-198,-291,4.2,2.8,5),
      (180,109,-196,-303,2,2.45,3),(177,107,-193,-315,0,2.1,0),
      (171,104,-195,-330,0,2.1,0),(167,102,-196,-350,0,2.1,0),
      (165,98,-199,-369,0,2.1,0),(164,92,-201,-386,0,2.1,0),
      (163,89,-200,-400,0,2.1,0),(161,87,-199,-416,0,2.1,0),
      (158,84,-197,-432,0,2.1,0),(159,80,-195,-445,0,2.1,0),
      (161,76,-192,-457,0,2.1,0),(163,74,-190,-462,0,2.1,0),
      (160,73,-187,-465,0,2.1,0),(159,72,-185,-470,0,2.1,0),
      (156,70,-182,-476.7,0,2.1,0),(148,65,-176,-478.9,0,2.1,0)]
def leather_pt(row,a):
    w,f,b,z,slope,opening,drop=row
    if performance:
        w-=smooth((-z-185.)/123.)*smooth((z+477.)/42.)*10.5
    # Fit the back against the actual sloping bolster, preserving full reach.
    b-=13.3*gauss((z+258)/78.)+3.56*gauss((z+397)/78.)
    x=w*sin(a)
    d=(f+b)/2+(f-b)*.5*cos(a)
    h=z-slope*cos(a)-drop*sin(a)**2
    s=1 if x>=0 else -1
    x0=abs(x)
    near=max(0.,cos(a))
    front=near**.62
    # A sewn jacket under tension. Each pull is modelled as a long roll
    # on one side of a narrow valley. Shoulder and hem have different loads.
    k=gauss((h+251)/86)
    crease=0.
    for origin,curve,length,width,amount in [
        (103,-298+.65*x0+4*s-.0016*(x0-90)**2,50,11.5,5.26),
        (115,-331+.58*x0-5*s+.0028*(x0-86)**2,60,10.7,5.32),
        (87,-303-.15*x0-7*s,74,14.2,-3.95),
        (108,-391+.39*x0+9*s,74,12.3,6.6),
        (76,-409-.11*x0-7*s,71,10.2,4.1),
        (125,-471+.23*x0+4*s,48,10.7,4.2)]:
        t=(h-curve)/width
        crease+=amount*gauss((x0-origin)/length)*(gauss(t)-.9*gauss((t+1.29)/.87))
    # Long, slightly asymmetric depressions alongside the zip and collar.
    crease+=(4.6*gauss((x0-64+.46*(h+208))/13.2)-4.*gauss((x0-78+.46*(h+208))/10.2))*gauss((h+210)/40.)
    roll=1.72*sin(9*a-.12+s*z*.011)*k+1.86*sin(8*a+h*.032)*gauss((z+393)/67)
    roll+=1.66*gauss((h+309+9*cos(6*a))/18.3)*max(0,-cos(a))
    fold=(crease*front+roll)*smooth((x0-opening-4.)/34)*smooth((-z-161.3)/22.)
    d+=fold*cos(a)
    x+=fold*.63*sin(a)
    d+=front*3.4*gauss((abs(x)-70)/46)*k*smooth((x0-opening)/31.)
    zshift=1.74*sin(2*a)*sin(a)**2+1.12*sin(7*a)*k
    return V((x,d,h+zshift*smooth((z+478.)/13.)))

def front_edge(row,s,inset):
    return leather_pt(row,s*asin(sat((row[5]+inset)/row[0])))

def jacket(col):
    raglan_jacket(col)
    for s in (1,-1):
        for inset,r,off,mat,name in [(1.42,2.03,.52,'trim','Leather return'),(6.7,.64,.57,'trim','Piped stitch'),(11.5,.43,.52,'soft','Topstitch')]:
            pts=[front_edge(d,s,inset)+V((0,off,0)) for d in COAT]
            pipe(name,col,pts,r,mat,8,2,hint=(0,1,0),aspect=.76)
    pipe('Zipper chain',col,[V((0,r[1]+.2,r[3]-r[4])) for r in COAT[11:]],3.17,'trim',10,2,hint=(0,1,0),aspect=.65)
    lim=asin(COAT[23][5]/COAT[23][0])
    pipe('Waist welt',col,[leather_pt(COAT[23],lin(lim,TAU-lim,t)) for t in seq(136)],1.78,'trim',8,2)
    # Slider and open pull.
    rows=[]
    for z,d,w,h in [(-287,115,3.5,2),(-288,115,6.7,3.7),(-290,114.3,6.5,4.6),
                    (-298,111.5,4.4,4),(-302,110,4.1,3.6),(-303,109,3.7,3)]:
        rows.append([(w*x,d+h*y,z) for x,y in [(-1,-1),(-1,.61),(-.82,1),(.82,1),(1,.61),(1,-1)]])
    loft('Slider',col,rows,'alloy',2,caps=True)
    pts=[(-3.7,117,-294),(-4.2,117,-296),(-4.6,115,-312),(-4.5,115,-315),
         (-3.6,115,-316),(3.6,115,-316),(4.5,115,-315),(4.6,115,-312),(4.2,117,-296),(3.7,117,-294)]
    pipe('Zipper pull',col,pts,1.21,'alloy',8,2,hint=(0,1,0),loop=True,aspect=.7)

# Shoulder and elbow landmarks: x, forward, height, half breadth, depth,
# rotation of deltoid, fold of elbow. The two arms have different flexion.
NEAR=[
 (72,-21,-226,66,62,0,0),(81,-24,-227,67,64,0,0),(92,-27,-231,70,68,1,0),
 (103,-31,-232,73,72,2,0),(127,-39,-239,73,82,5,4),(146,-40,-244,73,84,11,7),
 (162,-39,-247,73,83,22,10),(178,-31,-255,72,80,39,17),(188,-21,-266,69,77,53,24),
 (195,-8,-280,67,74,62,30),(201,8,-297,63,69,70,36),(206,23,-315,59,66,76,39),
 (212,42,-336,56,62,82,43),(214,59,-353,55,58,86,48),(217,77,-367,54,56,89,59),
 (218,96,-375,54,56,90,74),(218,113,-378,54,55,90,91),(217,132,-374,55,54,89,110),
 (216,150,-365,54,55,88,120),(214,163,-355,53,55,87,124),(211,178,-343,52,53,87,126),
 (209,192,-333,50,51,87,126),(207,203,-324,47,49,86,126),(206,214,-316,47,48,86,125),
 (204,224,-310,46,46,85,125),(203,231,-305,45,45,85,125),(202,236,-301,42,43,85,124),
 (201,240,-298,42,42,85,124),(200,249,-292,39,40,85,123),(199,258,-286,37,38,85,123)]
FAR=[
 (72,-21,-225,65,62,0,0),(81,-24,-226,66,65,0,0),(92,-28,-231,70,68,1,0),
 (106,-32,-233,73,73,2,0),(126,-37,-236,72,82,5,4),(147,-37,-241,73,84,12,9),
 (162,-32,-244,74,84,22,15),(177,-25,-248,73,82,39,24),(188,-14,-255,70,79,53,35),
 (194,1,-265,67,76,62,41),(198,18,-276,64,72,72,47),(202,37,-289,60,70,78,51),
 (206,57,-301,57,63,82,55),(209,78,-311,55,61,86,60),(210,99,-319,54,58,88,70),
 (210,119,-324,55,56,89,81),(208,140,-324,55,55,88,99),(205,159,-318,54,54,86,114),
 (199,177,-306,54,55,82,127),(192,194,-288,53,55,79,134),(185,210,-271,53,54,76,136),
 (177,226,-254,52,52,75,136),(169,241,-236,49,51,74,136),(160,258,-216,47,50,73,136),
 (152,272,-201,47,47,72,136),(148,280,-192,46,46,71,136),(144,287,-185,43,44,70,136),
 (141,293,-179,42,43,70,136),(136,302,-169,40,41,70,136),(130,313,-156,37,38,70,136)]

# A single jacket cage. The two armholes open all the way into the neck
# like real raglan cuts; there is no sphere under the deltoid.
SLEEVE_ARC=40
EDGE=13
LENGTH=20
UNDER=SLEEVE_ARC-EDGE-LENGTH
TOP=[0,1,1.9,2.76,3.55,4.25,4.97,5.67,6.31,6.94,7.57,8.19,8.81,9.42,10,10.65,11.27,11.92,12.55,13.19,13.8]
BOTTOM=[14.39,14.96,15.49,16,16.5,17,17.5,18,18.5,19,19.5,20,20.5,21,21.5,22,22.5,23,23.5,24,25,26,27]

def row_profile(i):
    return interp([np.array(p,dtype=float) for p in COAT],i/(len(COAT)-1))

def neckline(k):
    length=[0,2.6,4.6,5.3,6.4,12.,16.65,17.75,18.6,21.2,26.5,31.5,36.8,42.]
    offset=length[abs(k)]
    if k<0:
        offset=-offset-19.*smooth((-k-6)/7.)
    return radians(74.)-offset/82.

def body_panels(c,s,spine):
    front=[]
    back=[]
    side=[]
    first=neckline(EDGE)
    last=neckline(-EDGE)
    for j,k in enumerate(TOP+BOTTOM):
        row=row_profile(k)
        w=row[0]
        t=min(1.,j/LENGTH)
        f=lin(first,1.048,smooth(t))+.056*sin(2*pi*t)
        b=lin(last,1.885,smooth(t))+.139*sin(pi*t)
        edge=[asin((row[5]+q)/w) for q in [0,1.3,3.9,7.7,11.5,16.3]]
        # Narrow edge loops support the folded placket.
        front_arc=edge+[lin(edge[-1],f,i/14.) for i in range(1,15)]
        rear_arc=[lin(b,pi,i/19.) for i in range(19)]
        if j>=len(spine):
            spine.append(c.p(leather_pt(row,pi)))
        front.append(c.row([leather_pt(row,s*a) for a in front_arc]))
        back.append(c.row([leather_pt(row,s*a) for a in rear_arc])+[spine[j]])
        if j:
            c.join(front[j-1],front[j])
            c.join(back[j-1],back[j])
        if j>=LENGTH:
            under=[lin(f,b,i/(2*UNDER)) for i in range(1,2*UNDER)]
            side.append([front[j][-1]]+c.row([leather_pt(row,s*a) for a in under])+[back[j][0]])
            if j>LENGTH:
                c.join(side[-2],side[-1])
    row=row_profile(0)
    rim=[None]*(2*SLEEVE_ARC)
    for k in range(-EDGE+1,EDGE):
        rim[SLEEVE_ARC+k]=c.p(leather_pt(row,s*neckline(k)))
    for j in range(LENGTH+1):
        rim[SLEEVE_ARC+EDGE+j]=front[j][-1]
        rim[SLEEVE_ARC-EDGE-j]=back[j][0]
    for j in range(1,2*UNDER):
        rim[j-UNDER]=side[0][j]
    assert all(p is not None for p in rim)
    c.label('Raglan cut'+('.L' if s>0 else '.R'),rim)
    c.label('Front panel',[i for row in front for i in row])
    c.label('Back panel',[i for row in back for i in row])
    return rim,front,back

def upper_panel(c,s,rim,stripe):
    if performance and s>0:
        return performance.window_sleeve(c,rim,stripe)
    # Unequal seam lengths from the neck, the shoulder point and the axilla.
    # All meridians rejoin a regular grid before reaching the elbow.
    guide=[sleeve_ring(i/4.,s)[0] for i in range(66)]
    def at(q,j):
        k=max(0,min(64,int(q*4.)))
        return guide[k][j].lerp(guide[k+1][j],q*4-k)
    rows=[rim]
    for r in range(1,26):
        t=r/25.
        row=[]
        for j,id0 in enumerate(rim):
            k=j-SLEEVE_ARC
            ratio=sat((abs(k)-EDGE)/LENGTH)
            q0=.95+.39*(min(1.,abs(k)/EDGE)**1.5)+8.91*ratio
            q0+=.47*smooth((abs(k)-33)/5.)
            q0-=.76*sin(pi*ratio) if k<0 else 0.
            q=lin(q0,13.25,t)
            origin=V(c.v[id0])
            p=at(q,j)+(origin-at(q0,j))*(1.-smooth(t/.84))
            p.z-=(10.8 if s>0 else 8.7)*gauss((q-5.44)/3.64)*smooth(t/.24)*gauss(k/17.)
            # A crescent of extra cloth bridges the concave axilla. The high
            # arm needs a shorter return on the back than on the chest.
            lift=gauss((abs(k)-40)/8.4)*sin(pi*t**.72)
            p+=V((s*13.5,0,4.))*lift
            rear=gauss(((j-8. if j<40 else j-88.)/6.))
            dr=V((-20.,0,10.)) if s<0 else V((9.,0,4.))
            p+=dr*rear*sin(pi*t**.83)*smooth((1-t)/.28)
            row.append(p)
        rows.append(c.row(row))
    for q in (13.63,14.,14.38,14.76,15.13,15.46,15.78,15.96,16.06):
        rows.append(c.row(sleeve_ring(q,s)[0]))
    for a,b in zip(rows,rows[1:]):
        idx=len(c.f)
        c.join(a,b,True)
        stripe.extend(idx+j for j in [*range(SLEEVE_ARC-7,SLEEVE_ARC-3),*range(SLEEVE_ARC+3,SLEEVE_ARC+7)])
    c.label('Upper sleeve'+('.L' if s>0 else '.R'),[i for row in rows for i in row])
    return rows

def relax_raglan(c,rows,front,back):
    # Spread the change in direction over the width of a curved seam.
    weights={}
    for r,row in enumerate(rows[:17]):
        for j,id0 in enumerate(row):
            k=abs(j-SLEEVE_ARC)
            protect=.07+.93*smooth((k-8)/7.)
            weights[id0]=.52*(1.-smooth((r-4.)/13.))*protect
    for j in range(LENGTH+3):
        for n in range(1,4):
            for k in [front[j][-1-n],back[j][n]]:
                weights[k]=.46*(1.-smooth(n/4.))
    adj={k:set() for k in weights}
    for face in c.f:
        for j,k in enumerate(face):
            if k in adj:
                adj[k].update([face[j-1],face[(j+1)%len(face)]])
    for _ in range(8):
        new={}
        for k,indices in adj.items():
            if len(indices)<4:
                continue
            avg=sum((V(c.v[v]) for v in indices),V())/len(indices)
            new[k]=V(c.v[k]).lerp(avg,weights[k])
        for k,p in new.items():
            c.v[k]=tuple(p)

def raglan_jacket(col):
    c=Cage()
    stripe=[]
    spine=[]
    lines=[]
    for s in (1,-1):
        rim,front,back=body_panels(c,s,spine)
        rows=upper_panel(c,s,rim,stripe)
        relax_raglan(c,rows,front,back)
        lines.append((s,rim,rows,front))
    ob=c.make('Jacket  /  continuous raglan',col,'shell',2,normal=(0,0,1))
    ob.data.materials.append(MAT['light'])
    for i in stripe:
        ob.data.polygons[i].material_index=1
    if performance:
        performance.warp(ob,[rows for s,rim,rows,front in lines])
    guide=SeamGuide(ob)
    for s,rim,rows,front in lines:
        name='.L' if s>0 else '.R'
        path=rim[SLEEVE_ARC+EDGE:]+rim[:SLEEVE_ARC-EDGE+1]
        guide.stitch('Raglan welt'+name,col,[c.v[i] for i in path],1.05,'trim',depth=.79,tip=.84,res=2)
        pipe('Elbow seam'+name,col,sleeve_ring(16,s)[0],1.37,'trim',8,2,loop=True)
    md=ob.modifiers.new('Folded edges','SOLIDIFY')
    md.thickness=.00094 if performance else .00160
    md.thickness_clamp=3.35
    md.offset=-1
    return ob

def sleeve_ring(q,s):
    if performance and s>0:
        return performance.window_ring(q)
    points=NEAR if s==1 else FAR
    hrow=interp([np.array(t,dtype=float) for t in points],q/(len(points)-1))
    x,d,z,h,w,b,g=map(float,hrow)
    if performance:
        # Take in the arm but maintain the fitted cuff and the wrist datum.
        cut=smooth((q-3.5)/4.)*smooth((27-q)/4.)
        h-=6.5*cut
        w-=6.2*cut
    b,g=radians(b),radians(g)
    v=V((s*sin(b),0,cos(b)))
    u=V((-s*cos(b)*sin(g),cos(g),sin(b)*sin(g)))
    center=V((s*x,d,z))
    # Concentrate support loops on stripe boundaries. The stripe is sewn into
    # the same surface, so it follows the compression of the sleeve exactly.
    aa=[0,2.6/w,4.6/w,5.3/w,6.4/w,12/w,16.65/w,17.75/w,18.6/w,21.2/w]
    aa+=[lin(aa[-1]+.09,pi,t) for t in seq(SLEEVE_ARC-10)]
    aa=[-a for a in aa[:0:-1]]+aa[:-1]
    mid=len(aa)//2
    row=[]
    for j,a in enumerate(aa):
        a+=radians(22.5)*smooth((15.2-q)/6.4)*(.5+.5*cos(a))
        # Shoulder tension and the asymmetric chevrons of a compressed elbow.
        wave=.68*sin(3*a+.46*q)+.32*sin(5*a-.11*q)
        fold=0.
        for station,slope,amt,wide,phase in [
            (3.57,.78,2.4,.71,.21),(5.25,-.88,-2.32,.62,.1),
            (7.77,-1.54,3.89,.78,.37),(9.23,1.59,-4.27,.53,-.07),
            (10.28,1.6,3.4,.72,-.07),(11.61,-1.98,-4.83,.48,.31),
            (12.41,-1.96,4.78,.58,.31),(13.54,1.71,-6.62,.39,.34),
            (14.38,1.7,4.8,.59,.34),(15.3,-1.32,-4.93,.49,.04),
            (16.08,-1.32,3.2,.55,.04),(16.9,.78,-4.51,.46,.08),
            (18.2,-1.26,5.1,.68,-.09),(19.07,-1.25,-5.99,.46,-.09),
            (20.08,.81,3.93,.55,.26),(21.02,.81,-4.2,.44,.26),
            (23.53,-1.11,2.93,.61,.21),(24.31,-1.11,-3.24,.54,.21),
            (25.1,.44,3.33,.45,.18),(26.11,.46,-3.47,.41,.18)]:
            centre=station+slope*sin(a+phase*s)+(.22 if s<0 else -.21)*cos(2*a+station)
            fold+=amt*gauss((q-centre)/wide)*(.73+.29*cos(a+.86*station))
        fold+=(1.44*wave+1.13*sin(6*a-q*.45))*smooth(q/6)*smooth((27.2-q)/2)
        k=abs(j-mid)
        if 3<=k<=7:
            fold+=.68 if 4<=k<=6 else .19
        if 26.7<q<27.4:
            fold-=.73
        base=cos(a)
        along=sin(a)
        # A compressed inner elbow and the underarm avoid the swept self-intersection of a round hose.
        hh=(h+fold-4.08*smooth((q-26)/3))*(1.-.61*gauss((q-7.15)/3.72)*max(0,-base)**1.2)
        ww=(w+fold)*(1.-.39*gauss((q-16)/2.7)*max(0,along)**1.29)
        point=center+v*(base*hh)+u*(along*ww)
        row.append(point)
    return row,mid

def lower_sleeve(col,s):
    name='.L' if s==1 else '.R'
    stations=[15.91,15.99,16.16]+[16+.5*i for i in range(1,21)]+[26.5,26.85,27,27.18,27.68,28,28.77,29]
    c=Cage()
    rows=[]
    stripe=[]
    cuff=[]
    old=None
    for q in stations:
        pts,mid=sleeve_ring(q,s)
        row=c.row(pts)
        if old is not None:
            idx=len(c.f)
            c.join(old,row,True)
            if q<=26.85:
                stripe.extend(idx+j for j in [*range(mid-7,mid-3),*range(mid+3,mid+7)])
            elif q>=27:
                cuff.extend(range(idx,len(c.f)))
        if q>26.85 or q<1.2:
            c.label('Edge',row)
        if abs(16-q)<2:
            c.label('Elbow',row)
        old=row
        rows.append(row)
    # Turn the cuff back on itself. A solid cap at the wrist would read
    # as a severed sleeve and produce material boundaries on the cap.
    x,d,z,h,w,b,g=(performance.WINDOW if performance and s>0 else NEAR if s>0 else FAR)[-1]
    v=V((s*sin(radians(b)),0,cos(radians(b))))
    u=V((-s*cos(radians(b))*sin(radians(g)),cos(radians(g)),sin(radians(b))*sin(radians(g))))
    t=unit(v.cross(u)*s)
    if t.y<0:
        t.negate()
    o=V((s*x,d,z))
    pts=[V(c.v[i])-o for i in rows[-1]]
    for dep,scale in [(.6,.996),(1.44,.957),(1.21,.888),(.39,.85),
                      (-1.47,.834),(-5.1,.844),(-14,.86),(-23.8,.76),(-29,.53),(-31,.21)]:
        inner=c.row([o+t*dep+delta*scale for delta in pts])
        idx=len(c.f)
        c.join(rows[-1],inner,True)
        rows.append(inner)
        cuff.extend(range(idx,len(c.f)))
        c.label('Lining',inner)
    start=len(c.f)
    c.label('Lining',c.patch(rows[-1],offset=10))
    cuff.extend(range(start,len(c.f)))
    sleeve=c.make('Forearm + cuff'+name,col,'shell',2)
    sleeve.data.materials.append(MAT['light'])
    sleeve.data.materials.append(MAT['trim'])
    for i in stripe:
        sleeve.data.polygons[i].material_index=1
    for i in cuff:
        sleeve.data.polygons[i].material_index=2
    if performance:
        performance.warp(sleeve,[rows[:len(stations)]])
    # Rolled leather edging and wrist restraint.
    for station,w,mat in [(26.87,1.26,'trim'),(27.16,.68,'shell'),(28.76,.66,'shell'),(28.98,1.24,'trim')]:
        pipe('Cuff binding'+name,col,sleeve_ring(station,s)[0],w,mat,8,2,loop=True)
    ring,mid=sleeve_ring(28.07,s)
    o=ring[mid+3]
    n=unit(o-ring[3])
    snap(col,o+.12*n,n,5.65,2.4,'Sleeve stud'+name)
    return sleeve

def torso(garment):
    cut=collection('21   Cotton tee',garment)
    leather=collection('22   Jacket body + fastening',garment)
    band=collection('23   Collar + stud',garment)
    t_shirt(cut)
    jacket(leather)
    collar(band)

def arms(col,wheel):
    from gloves import fit
    fore=collection('31   Sleeves  /  lower',col)
    for s in (1,-1):
        lower_sleeve(fore,s)
    handwear=collection('32   Riding gloves',col)
    if performance:
        performance.gloves_on(handwear,wheel)
    else:
        fit(handwear,wheel)
