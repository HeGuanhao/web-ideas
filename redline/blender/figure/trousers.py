"""Tapered wool trousers. Common centre seam and fork, continuous legs.
All garment landmarks are sampled on the evolving panels in millimetres.
"""
from pattern import *
from folds import roll
# Hip to heel, full girths derive from the two shaped halves. Coordinates
# coincide with the belt, the shoe last, and the standing reference sheet.
JOIN=861.
M=120
SEAT=[
    [618,134.,14.,98.],[640,138.,13.,101.],[663,141.5,12.5,104.],
    [678,146.,11.,107.],[698,153.,8.9,112.5],[729,162.,5.2,118.9],
    [753,166.1,3.72,121.65],[780,169.45,3.51,121.34],[811,171.93,4.16,117.74],
    [839,174.28,5.93,113.1],[861,175.,6.49,109.71]]
# centre offset X, radius X, centre D, radius D
LEG=[[737.,80.9,80.9,4.6,120.1],[766.,83.9,83.9,3.5,121.68],
     [809.,86.,86.,4.1,117.98],[839.,87.2,87.2,5.93,113.1],[861.,87.5,87.5,6.49,109.71],
     [889.,90.7,85.2,7.61,106.32],[963.,94.7,80.8,7.38,98.88],
     [1047.,101.2,75.7,6.,90.5],[1125.,108.,68.8,6.9,84.1],
     [1181.,111.9,65.1,7.5,80.],[1221.,113.9,65.,3.9,79.2],
     [1283.,117.5,65.6,-7.1,81.6],[1348.,121.,65.2,-16.9,83.4],
     [1411.,124.,63.4,-22.8,79.6],[1501.,126.,59.8,-25.8,73.4],
     [1585.,128.1,56.8,-25.5,69.],[1631.,129.3,56.3,-25.,69.8],
     [1665.,130.,54.2,-24.8,70.4],[1694.,130.6,53.2,-24.2,72.1],
     [1717.,131.,53.,-23.,74.]]
def rows():
    return np.r_[np.linspace(618.,JOIN,87),np.linspace(JOIN,1494.,154)[1:],
                 np.linspace(1494.,1688.,73)[1:],1690.,1691.1,1691.94,1692.15]
def panel(s):
    t=rows()
    theta=np.linspace(0.,pi,M+1)[None,:]
    si,co=np.sin(theta),np.cos(theta)
    # A continuous transition from half a seat to a full leg. The two
    # turns share a point at the fork. All rows below it close at inseam.
    hh=t[:,None]
    a,c,b=sample(SEAT,t).T[:,:,None]
    xx,rr,c2,b2=sample(LEG,t).T[:,:,None]
    a0=a*si*(1.+.071*co**2)
    d0=c+b*co*(1.+.141*si**2)
    lateral=-np.cos(2.*theta)
    fore=np.sin(2.*theta)
    # Prevent the Hermite tangent of the first leg-only interval
    # from pulling either bank across the median as the inseam closes.
    xx=np.where(hh<=JOIN,rr,np.maximum(xx,rr))
    a1=xx+rr*lateral*(1.+fore**2*.061)
    d1=c2+b2*fore*(1.+lateral**2*.103)
    # Register the apices before moving from one half of a pelvis to
    # a closed trouser leg. Linear interpolation of depth used to create
    # a horizontal ledge where the two cross sections disagreed.
    k=H(hh,733.,JOIN)
    x=a0+(a1-a0)*k
    v=np.minimum(theta,pi-theta)
    m=H(hh,739.+14.*H(co,-1.,1.),JOIN)
    # The cloth bridges the centre of the seat before dividing at the
    # inseam. Keep the high point moving gradually to the centre of each leg.
    spread=m*(1.-.48*(1.-m)*H(v,.54,.05))
    omega=v+(v-.5*pi)*spread
    dir=np.where(theta<pi/2,1.,-1.)
    contour=np.cos(omega)*(1.+(.141-.038*m)*np.sin(omega)**2)
    d=c+(c2-c)*m+dir*(b+(b2-b)*m)*contour
    bridge=G(x/26.)*H(hh,739.,792.)*H(hh,848.,801.)
    d-=bridge*(1.67+.59*G((hh-782.)/19.))*H(co,-.3,-1.)
    # Ease under the front fly, keep the centre of the cloth supported.
    d+=2.03*G(x/33.)*H(hh,690.,788.)*H(hh,836.,804.)*H(co,.25,.78)
    h=hh+13.8*G((hh-826.)/39.)*co**8*H(hh,JOIN,822.)
    # Leg creases and diagonal strain lines. Distinct front, inside and
    # back patterns, while both legs have the same pressed break.
    phi=theta*2.
    u=(phi-.5*pi)*75.
    v=(1.5*pi-phi)*75.
    T=s*2.7
    outside=H(x,1.,27.)
    rise=H(hh,755.,884.)
    nose=H(co,.03,.44)
    rear=H(co,-.12,-.5)
    # The fly stays flat until its last bartack. Here the fabric loses the
    # support of the facing. Extra length shared between the thigh and
    # crotch forms an oblique fork running *down* toward the outside.
    left=H(x,1.,21.)*H(x,114.,59.)
    notch=807.-.023*x+.00051*x*x+T
    lead=815.+(.492+.036*s)*x-.00048*x*x+.49*T
    seat=left*(1.51*roll((h-notch)/(9.16+x*.049))+
               4.79*roll((h-lead)/(9.84+x*.065)))
    seat+=H(x,6.,25.)*H(x,99.,40.)*2.48*roll((h-835.-.91*x+.21*T)/12.51)
    seat+=H(x,8.,42.)*H(x,153.,81.)*1.82*roll((h-804.+.412*x-.34*T)/15.68)
    # Tension dies at the outside seam and the weight drops vertically.
    seat-=.83*G((x-86.)/4.7)*G((hh-686.)/38.)
    seat+=1.11*G((x-126.+.39*(hh-705.))/15.)*G((h-704.)/46.)
    # Soft hollow under the seat with the weight over both feet.
    rear_seat=wrinkle(x,hh,58.,859.+2.5*T,-.291+.087*s,57.,18.,4.26+.33*s,6.9)
    rear_seat-=.94*G((x-104.+.13*(hh-669.))/3.7)*G((hh-675.)/61.)
    d+=(seat*nose-rear_seat*rear)*outside
    # Knee is straight in front and bent slightly behind. Follow the two
    # side seams into the hollow, leaving the space over the patella taut.
    joint=hh-1198.+3.7*s
    cap=G((u-4.*s)/56.)*G((joint+14.)/61.)*5.73
    folds=cap.copy()
    folds+=5.97*roll((joint+16.+v*.37+.0012*v*v)/17.8)*G((v-14.)/88.)
    folds+=5.17*roll((joint-19.-v*.47)/16.6)*G((v+24.)/69.)
    # The long, near-vertical bias at the outer knee dies before the
    # front crease. The inner face carries much less compression.
    folds+=1.61*roll((joint-32.+1.27*(u+55.)-2.93*s)/23.6)*G((u+72.)/54.)
    # A rounded shoulder at the side of the kneecap, softening into
    # the side seam. Let it slip a little with the weight on each foot.
    wing=u-62.-(.419+.061*s)*joint+.0027*joint**2-4.33*s
    pull=G((joint+6.2*s)/62.)
    folds+=(3.72-.25*s)*(G(wing/21.63)-.64*G((wing-23.)/14.78))*pull
    folds+=1.96*roll((joint+21.-.61*(u-107.)+T)/23.4)*G((u-129.)/61.)
    folds+=1.73*roll((u+58.+.257*(joint-65.))/23.75)*G((joint-57.)/68.)
    # The wider panel below the knee falls from the press and narrows
    # into the shoe. Keep the small unsupported hollow beside it.
    folds-=G((u-33.+.099*joint-2.77*s)/18.4)*G((joint-118.)/86.)*1.71
    lift=hh-1614.
    # Inseam and side seam under the pressed edge.
    folds-=1.08*G((lateral-1.)/.0041)+.81*G((lateral+1.)/.0053)
    press=u-1.23*np.sin((hh-819.)*.014)-3.42*G(joint/54.)+1.61*G(lift/33.)
    ridge=2.09*G(press/6.11)+1.88*G(press/22.)
    folds+=ridge*(.96-.41*G(joint/72.)-.49*G(lift/79.))
    folds+=1.21*G((v+2.7)/6.9)*H(hh,1010.,1172.)
    folds*=rise*H(hh,1691.,1668.)*(1.-H(lateral,-.72,-1.)*H(hh,985.,862.))
    # Seal inner edge of the circular section.
    folds[:,-1]=folds[:,0]
    folds*=1.-H(lateral,-.794,-.996)*H(hh,973.,885.)
    direction=unit(xyz(lateral,fore*.861,0.))
    p=xyz(x,d,h)+folds[...,None]*direction
    p[hh[:,0]>=JOIN,-1]=p[hh[:,0]>=JOIN,0]
    p[hh[:,0]<=JOIN,0,0]=0.
    p[hh[:,0]<=JOIN,-1,0]=0.
    from drape import stand,knee
    base=cap+ridge-.96*G((lateral-1.)/.0041)-.74*G((lateral+1.)/.0053)
    foundation=xyz(x,d,h)+base[...,None]*direction
    knee(p,foundation,t,s)
    stand(p,t,s)
    p[-2,:,0]-=lateral[0]*.42;p[-2,:,1]-=fore[0]*.42
    p[-1,:,0]-=lateral[0]*1.39;p[-1,:,1]-=fore[0]*1.39
    # Carry the inner facing along the shape of the folded trouser
    # opening. A straight return cuts the front of the shoe break.
    direction=xyz(lateral,fore,0.)[0]
    inner=p[-1]+direction*-.92
    turns=[inner-[0.,0.,.72]]
    for drop in [4.7,13.8]:
        row=np.interp(hh[-1,0]-drop,hh[:,0],np.arange(len(hh)))
        q=xy_sample(p,row,np.arange(M+1),False)
        turns.append(q-3.08*direction)
    p=np.concatenate([p,np.array(turns)],axis=0)
    return mirror(p,s)

def joins(c,parts):
    # The material follows the front/rear grain. Keep both UV seams even
    # where the two pieces share vertices around the fork and seat.
    J=int(np.searchsorted(rows(),JOIN))
    P=[];F=[];UV=[]
    seam=None
    for s,p in parts.items():
        n,m=p.shape[:2]
        ids=np.arange(n*m).reshape(n,m)+len(P)
        ids[J:,-1]=ids[J:,0]
        if seam is None:seam=ids[:J+1,[0,-1]].copy()
        else:
            ids[:J+1,0]=seam[:,0]
            ids[:J+1,-1]=seam[:,1]
        # Establish continuous fabric space around each knee.
        ends=length(np.diff(p,axis=1))
        u=np.c_[np.zeros(n),np.cumsum(ends,axis=1)]
        mid=u[:,M//2:M//2+1]
        x=H(p[:,:,2],788.,937.)
        u=(u-mid)*(1.+.06*x)
        from grain import flat
        old=np.stack([u,p[:,:,2]],axis=-1)
        g=np.asarray(grid_faces(n,m,False))
        i,j=g//m,g%m
        tex=np.empty(g.shape+(2,))
        right=j.min(axis=1)>=M//2
        for mask,offset,label in [(~right,0,'fore'),(right,M//2,'seat')]:
            band=slice(offset,offset+M//2+1)
            value=flat(p[:,band],'Twill / '+label+side(s),old[:,band])
            tex[mask]=value[i[mask],j[mask]-offset]*[s,-1.]
        P.extend(p.reshape(-1,3))
        F.extend(ids.ravel()[g])
        UV.extend(tex)
    # Compact the shared seam indices; a single connected shell remains.
    vertices,fmap=np.unique(np.asarray(F).ravel(),return_inverse=True)
    f=fmap.reshape(-1,4)
    F=len(f)//2
    f[:F]=f[:F,::-1]
    uv=np.asarray(UV)
    uv[:F]=uv[:F,::-1]
    ob=facepiece('Trousers   /   continuous fork',c,np.asarray(P)[vertices],f,
                 'Twill',1,orient=False)
    m=ob.data
    layer=m.uv_layers.new(name='Straight grain')
    layer.data.foreach_set('uv',(uv/180.).astype('f').ravel())
    m.update()
    if m.polygons[5].normal.y>0:m.flip_normals()
    m.update()
    return ob
def seams(col,p,s):
    label=side(s)
    t=rows()
    J=int(np.searchsorted(t,JOIN))
    n=normals(p,False)
    if n[J,M//4,1]<0:n=-n
    # Pull n just below the cloth where a welt must turn back under.
    for desc,colid,base in [('Outseam',M//2,0),('Inseam',0,J+3)]:
        top=p[base:-5,colid]
        N=n[base:-5,colid]
        welting(desc+'   /   turn'+label,col,top-N*.32,'Ribseam',.77,.40,N)
        thread('Sewn   /   '+desc+label,col,top-N*.05,'Blackstitch',N,2.94,.099)
    a=p[-8,:-1]
    N=n[-8,:-1]
    welting('Leg opening   /   turned'+label,col,a-N*.13,'Ribseam',.53,.34,N,loop=True)
    q=np.r_[p[-12,:],p[-12,1:2]]
    N=np.r_[n[-12,:],n[-12,1:2]]
    thread('Sewn   /   blind hem'+label,col,q,'Blackstitch',N,3.2,.087)
    def track(h,theta):return xy_sample(p,np.interp(h,t,np.arange(len(t))),theta,False)
    def direc(h,theta):return unit(xy_sample(n,np.interp(h,t,np.arange(len(t))),theta,False))
    # Inset side pockets.
    l=np.linspace(0.,1.,73)
    y=(666.+149.*l)[:,None]
    x0=(31.+20.3*l-1.32*np.sin(pi*l))[:,None]
    off=np.array([-2.53,-2.07,-1.67,-1.03,-.42,.18,.61,.85,1.,1.18,1.56,1.91,2.26,2.68])
    thick=np.array([-.32,.62,1.08,1.76,2.12,2.1,1.9,1.04,.05,-.74,-.73,.71,.47,-.54])
    w=x0+off
    a=track(y,w)
    no=direc(y,w)
    lift=H(l,1.,.932)
    dst=a+no*((thick[None,:]+1.)*lift[:,None]-1.)[...,None]
    grid('Pocket   /   slant'+label,col,dst,'Twill',False,False,1,griduv(dst),
        normal=(200,[s,.55,0.]),thick=.48)
    welting('Pocket   /   opening'+label,col,a[:-3,9]+no[:-3,9]*.26,'Shade',2.07,.31,no[:-3,9])
    for ix in [2,5,11]:
        thread('Sewn   /   front pocket'+label,col,dst[:-3,ix],'Blackstitch',no[:-3,ix],2.4,.101)
    welting('Tack   /   pocket'+label,col,dst[-4]+no[-4]*.15,'Blackstitch',.83,.44,no[-4])
    # Narrow paired back welts, oriented along the rear hip line.
    g=np.linspace(.0,1.,73)
    height=np.array([-8.6,-8.,-6.9,-6.1,-5.7,-4.6,-2.,-.92,-.75,-.63,-.44,.56,
                    .87,1.07,1.47,2.29,5.13,5.66,6.42,7.4,8.78])
    lift=np.array([-.44,.51,.64,.11,.55,1.18,1.55,1.43,.45,-.28,-.74,-.74,-.35,.51,
                   1.36,1.59,1.23,.35,.23,.51,-.53])
    theta=np.broadcast_to((111.7-24.9*g)[:,None],(len(g),len(height)))
    y=729.-4.35*g[:,None]+height
    a=track(y,theta)
    no=direc(y,theta)
    body=H(g,0.,.04)*H(g,1.,.96)
    dst=a+no*((1.+lift[None,:])*body[:,None]-1.)[...,None]
    grid('Pocket   /   twin jet'+label,col,dst,'Twill',False,False,2,griduv(dst)[...,::-1],
         normal=(271,[s*.43,-1.,0.]),thick=.33)
    welting('Pocket   /   slit'+label,col,a[2:-2,10]+no[2:-2,10]*.39,'Shade',1.83,.37,no[2:-2,10])
    for i in [2,5,-5,-2]:
        thread('Sewn   /   back welt'+label,col,dst[2:-2,i]+no[2:-2,i]*.077,
                'Blackstitch',no[2:-2,i],2.72,.10)
    for i in [2,-3]:
        welting('Tack   /   back welt'+label,col,dst[i]+no[i]*.18,'Blackstitch',.67,.51,no[i])
    if s<0:return
    # The central overlap and curved fly topstitch.
    line=p[:J,0]
    welting('Fly   /   edge',col,line+[0.,.07,0.],'Ribseam',1.23,.46)
    welting('Seat   /   joint',col,p[:J,-1]+[0.,-.036,0.],'Ribseam',.87,.31,[0,-1,0])
    edge=np.linspace(0.,1.,89)
    h=654.+154.*edge-9.2*H(edge,.891,1.)
    x=30.*(1.-H(edge,.828,1.))
    band=track(h[:,None],np.arange(M//2+1)[None,:])
    trackpos=np.array([np.interp(a,v[:,0],np.arange(len(v))) for a,v in zip(x,band)])
    q=track(h,trackpos)
    nn=direc(h,trackpos)
    welting('Fly   /   curved facing',col,q-nn*.16,'Ribseam',.78,.34,nn)
    thread('Sewn   /   fly',col,q+nn*.13,'Blackstitch',nn,2.56,.111)
def construct(col):
    parts={s:panel(s) for s in [1,-1]}
    joins(col,parts)
    for s,p in parts.items():seams(col,p,s)
