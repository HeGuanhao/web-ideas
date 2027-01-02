"""The same turned collar and cotton crew neck are used for the standing
figure and the portrait bust. All dimensions below are millimetres.
"""
from pattern import *
from pathlib import Path
import tailor

# The full jacket has a reduced, softer side stand. The independent
# head archive retains its original collar when rebuilt separately.
FITTED=False

def materials():
    fabrics={k:bpy.data.images['Fleece  /  '+k] for k in ['Diffuse','arm','nor_gl']}
    # The actual two plies, not a stitch texture drawn along an open edge.
    PALETTE['Felt']=tailor.knit('07   /   Fine rib with a soft hand',fabrics,.042,.323,1.12,True)
    PALETTE['Grosgrain']=tailor.knit('07   /   Grosgrain tab',fabrics,.125,.22,1.34)
    PALETTE['Interlock']=tailor.knit('07   /   Folded crew rib',fabrics,.391,.267,1.36,True)
    PALETTE['Under']=tailor.knit('07   /   Cotton interlock',fabrics,.393,.295,1.32,True)
    from studio import flat
    for k,g,r,s,m in [('Top cotton',.507,.69,.21,0),('Deep rib',.028,.69,.23,0),
                    ('Contrast',.076,.66,.2,0),('Inseam',.291,.72,.18,0),
                    ('Outer rim',.202,.324,.39,.85),('Press stud',.49,.275,.43,.9)]:
        PALETTE[k]=flat('07   /   '+k,g,r,s,m)

def drape(t,y):
    """t is a distance along the stand relative to the front opening;
    y descends from the finished edge toward the yoke seam."""
    t,y=np.broadcast_arrays(t,y)
    v=y/41.7
    span=181.32
    x=np.minimum(t,2.*span-t)
    a=(t*0+1.)-2.*H(t,span-13.,span+13.)
    # Moving the seam would cut into the neck at the back. A roll and
    # a dropped corner are allowed at the free edge only.
    circle=np.minimum(x/9.,1.)
    tip=(1.-circle)**3
    gap=.398+.043*G((v-.51)/.33)+.063*(1.-v)**2
    flare=H(x,41.,0.)*(1.-v)**1.6
    gap+=flare*(.033-.009*a)
    turn=gap+(pi-gap)*(x/span)
    si,co=np.sin(turn)*a,np.cos(turn)
    # Use an uninterrupted angular derivative around the nape.
    si=np.sin(np.where(t>span,2.*pi-turn,turn))
    ANG=np.where(t>span,2*pi-turn,turn)
    u=(1.-v)
    lift=(.44+.56*H(x,3.,69.))
    radial=(2.49+.44*a)*flare+2.44*np.sin(v*pi)*H(x,55.,16.)
    radial+=u*(.91*np.sin(6.*ANG+.6)+.71*np.sin(11.*ANG+2.3))
    # Back neck collapses slightly. A long compressed channel near the
    # clavicle is interrupted at the shoulder, shorter where the tab pulls.
    diagonal=y-(27.5-.196*x+1.4*a+1.36*np.sin(.09*x))
    squeeze=G((x-19.)/28.)*(1.44-.34*a)
    radial+=squeeze*(1.53*G(diagonal/5.9)-1.25*G((diagonal-5.53)/3.8))
    lower=y-32.6+1.9*np.sin(6.46*ANG+1.1)
    radial+=(.71+.37*np.sin(6.5*ANG+.58))*(1.39*G(lower/5.31)-.74*G((lower-4.72)/2.79))
    ripple=x-50.+.51*y+.34*a*y+.86*np.sin(.21*y)
    radial+=G((v-.61)/.47)*(.83*G(ripple/9.)-.61*G((ripple-9.1)/6.9))
    radial+=H(x,97.,143.)*(1.38*G((y-19.+4.2*np.cos(ANG*7.))/8.)-.91*G((y-26.)/6.))
    radial+=.37*np.sin(18.*ANG+.1*y)*G((v-.72)/.276)
    # The double layer rolls in at the sewing line.
    radial+=.32*G((y-1.13)/2.05)-.115*G((y-3.31)/1.45)
    radial+=.43*G((x-1.4)/2.54)-.118*G((x-3.58)/1.39)
    radial-=4.3*H(x,24.,74.)*H(x,163.,81.)*(1.-v)**1.46
    radial*=H(y,42.,36.5)
    r=66.8+11.3*v+radial
    px=r*si
    px*=1.-.057*G((abs(px)-32.)/19.)*np.maximum(0.,co)**3
    d=-10.-1.8*v+(75.+7.8*v+radial)*co
    d+=H(x,41.,0.)*(1.-v)*(.74+1.04*a)
    h=124.+20.75*co+40.*v+3.12*co*v+2.8*G(turn/.49)
    # A curved radius over the two upper corners and a slight left drop.
    h+=u*(1.37*tip+G(x/18.9)*(1.62-1.57*a)+1.1*np.cos(4.34*ANG-.71))
    h+=u*(1.06*np.sin(7.*ANG+.37*v)-.46*np.cos(12.*ANG+.5*v))
    h+=.58*np.sin(9.*ANG+3.5*v)*G((v-.66)/.39)*lift
    h+=1.08*v**3
    # Turn the two tips diagonally away from the throat. The facing
    # continues around this curve. Its leading edge exposes the lining.
    lead=H(y,41.7,1.6)
    free=(1.-v)**1.27
    fold=H(x,39.,13.)*free
    px+=a*fold*((16.45-1.16*a)*np.exp(-x/9.7)+3.13)
    d+=(18.08-.85*a)*free*H(x,45.,6.)*np.exp(-x/37.)
    h+=lead*H(x,24.,0.)*(2.88+.73*a)+5.2*free*G((x-4.5)/14.)
    if FITTED:
        # A low back stand, with room for the larynx. The front corner
        # rolls out at the same height; the nape is cut closer and lower.
        shoulder=H(x,8.,52.)
        back=H(x,86.,165.)
        h+=u*(7.3*shoulder+2.3*back+1.09*shoulder*np.sin(ANG*3.9+.51))
        d+=back*(10.44*u+7.18*v)
        d-=(10.27*H(x,38.,1.)+1.74*H(x,56.,19.))*u
        px-=np.sign(px)*.87*H(x,56.,15.)*u
    return xyz(px,d,h)

def onstand(x,y,offset=0.):
    def clamp(a,b):
        return drape(np.clip(a,.0,362.64),np.clip(b,.0,41.7))
    # Round the upper corners along a quarter arc, avoiding a mitred cap.
    side=np.sign(181.32-x)
    u=np.maximum(0.,9.8-np.minimum(x,362.64-x))
    v=np.maximum(0.,9.8-y)
    X=x+side*u*(1.-np.sqrt(1.-.445*(v/9.8)**2))
    Y=y+v*(1.-np.sqrt(1.-.445*(u/9.8)**2))
    p=clamp(X,Y)
    n=unit(np.cross(clamp(X,Y+.34)-clamp(X,Y-.34),clamp(X+.45,Y)-clamp(X-.45,Y)))
    return p+n*np.asarray(offset)[...,None],n

def facing(col,label,p,back,mat,uv,period=(180.,180.)):
    # Closed double cloth. Drop the lining radially from the eased pattern
    # so it cannot fold into itself at the two tightest seam gathers.
    rows,cols=p.shape[:2]
    n=rows*cols
    edge=np.arange(n).reshape(rows,cols)
    rim=np.r_[edge[0,:-1],edge[:-1,-1],edge[-1,:0:-1],edge[:0:-1,0]]
    q=np.concatenate([p,back],axis=0)
    f=np.array(grid_faces(rows,cols,False))
    side=np.stack([rim,np.roll(rim,-1),np.roll(rim,-1)+n,rim+n],axis=-1)
    faces=np.vstack([f,f[:,::-1]+n,side])
    return facepiece(label,col,q,faces,mat,2,np.concatenate([uv,uv]),period=period)

def band(col):
    # This grid includes the thickness through the edge. Control rows on
    # both sides of the edge let the shading flow over a soft, turned rim.
    inset=np.array([0.,.69,1.21,1.76,2.17,2.66,3.12,3.56,4.33,5.81])
    x=np.r_[inset,np.linspace(7.,355.64,291),362.64-inset[::-1]]
    y=np.r_[inset[:9],np.linspace(5.26,36.44,30),41.7-inset[:9][::-1]]
    u,v=np.meshgrid(x,y)
    gate=np.minimum(np.minimum(u,362.64-u),np.minimum(v,41.7-v))
    off=-.085*G(gate/1.5)
    p,n=onstand(u,v,off)
    # Four seam rolls around a single continuous piece of interlock.
    direction=unit((p+[0.,11.,0.])*[1.,.885,0.])
    # Narrow edge at the nape, gradually thicker only at the closure.
    thick=1.11+.24*H(np.minimum(u,362.64-u),48.,8.)+.265*H(v,30.,41.)
    lining=p-thick[...,None]*unit(.44*direction+.56*n)
    facing(col,'Stand  /  rolled double knit',p,lining,'Felt',griduv(p,along=165),(177.,193.))
    for y0 in [3.53,38.47]:
        t=np.linspace(3.8,358.84,437)
        pts,no=onstand(t,y0,.072)
        thread('Sewn  /  stand edge',col,pts,'Contrast',no,2.46,.114,.163)
    for x0 in [3.58,359.06]:
        y0=np.linspace(3.37,38.36,71)
        pts,no=onstand(x0,y0,.067)
        thread('Sewn  /  stand return',col,pts,'Contrast',no,2.48,.128,.154)
    # Slightly padded integral tab. The small hardware is oriented by
    # the deformed surface, not attached to the old position in space.
    x0=np.r_[0.,.21,.55,.88,1.48,2.,np.linspace(2.6,27.,29),27.6,28.,28.76,29.24,29.64,29.9,30.]
    y0=np.r_[.0,.22,.51,.97,1.42,1.86,np.linspace(2.5,13.1,16),13.7,14.14,14.6,15.1,15.4,15.58]
    U,V=np.meshgrid(x0,y0)
    l=np.minimum(np.minimum(U,30.-U),np.minimum(V,15.58-V))
    T=U+10.47-.046*V
    Y=V+12.03-.058*U
    depth=1.89-.97*G(l/.78)-.49*G((l-1.66)/.5)-.52*G((U-9.8)/5.1)*G((V-7.61)/5.1)
    depth+=.26*np.sin(U*.391+V*.22)
    q,no=onstand(T,Y,depth)
    backing=onstand(T,Y,.16)[0]
    facing(col,'Tab  /  left woven badge',q,backing,'Grosgrain',griduv(q))
    for j in [5,-6]:
        for pt,nn in [(q[j,5:-5],no[j,5:-5]),(q[5:-5,j],no[5:-5,j])]:
            thread('Sewn  /  snap tab',col,pt+nn*.13,'Contrast',nn,1.81,.127)
    x=19.79;y=19.44
    center,n0=onstand(x,y,1.74)
    u=unit(onstand(x+.52,y)[0]-onstand(x-.52,y)[0])
    v=unit(np.cross(n0,u))
    M=np.column_stack([u,v,n0])
    bead('Tab  /  stud base',col,center,[4.92,4.92,.89],'Outer rim',M,2)
    bead('Tab  /  coin snap',col,center+1.*n0,[4.22,4.22,1.28],'Press stud',M,2)

def jersey(x,u):
    # The shirt falls from a scoop, off the suprasternal notch and then
    # out onto the chest. Sit behind the open zipper, with ease at centre.
    x,u=np.broadcast_arrays(x,u)
    # Continue the neckline in an arc inside the collar. The front is
    # parameterised in mm across the chest. Past the placket the parameter
    # changes to arc length along the shirt, hiding its free end.
    sweep=np.maximum(abs(x)-32.,0.)
    dx=32.+39.*np.sin(sweep/43.)
    x=np.sign(x)*np.where(sweep>0.,dx,abs(x))
    d=sample([[0.,58.69],[3.,60.11],[11.,65.59],[17.,69.33],
              [22.,72.25],[33.,78.44],[49.,86.5],[75.,96.7],
              [94.,104.3],[123.,112.],[158.,119.2],[206.,118.]],
             u)[...,0]
    diff=-.00763*x*x-.18*np.sin(.114*x-.75)
    h=200.16+u+diff*H(u,124.,5.)+.24*np.sin(x*.096+.71)*H(u,77.,4.)
    # Radial folds from two small pinch points in the rib, crossing the
    # sternum. Scale is intentionally low relative to the outer jacket.
    w=wrinkle(u,x,21.,-17.1,-.20,29.,5.2,2.56,3.9)
    w+=wrinkle(u,x,34.,17.73,.34,40.,5.64,2.19,-4.65)
    w+=wrinkle(u,x,21.,9.3,.22,33.,4.5,-1.08,3.)
    w+=wrinkle(u,x,65.,-3.,.24,48.,5.87,1.08,2.6)
    w+=wrinkle(x,u,-14.,59.,.22,21.,7.6,1.31,4.8)
    w+=wrinkle(x,u,11.,87.,-.38,25.,6.3,1.72,1.8)
    w+=.19*np.sin(x*.45+.061*u)*np.sin(.13*x+.023*u)
    w+=wrinkle(u,x,23.,-4.,.16,19.,5.31,1.59,-2.7)
    w+=wrinkle(u,x,57.,3.,-.39,25.,5.8,-1.82,2.4)
    w*=H(u,3.,16.)*H(u,153.,79.)
    d=d-(.0091-.00363*H(u,5.,48.))*x*x+w
    d+=.52*np.sin(x*.151+u*.021+.44)*H(u,42.,6.)
    d+=.23*G((u-10.73-.286*np.sin(x*.29))/1.96)
    d-=.14*G((u-9.14)/.8)
    # The rounded binding turns behind the zipper and returns beneath
    # the outer stand, no exposed end to the insert at a three-quarter view.
    side=H(np.abs(x),36.,61.8)
    h+=side*3.8*H(u,61.,0.)+.093*sweep*H(u,75.,0.)
    d-=side*4.6*H(u,70.,0.)+.0099*sweep**2*H(u,54.,.0)
    h-=H(sweep,24.,52.)*3.1*H(u,43.,.0)
    d+=H(sweep,23.,47.)*H(u,8.,51.)*4.31
    d+=H(u,167.,79.)*(8.68+1.15*G((u-27.)/17.))
    d+=1.41*G((abs(x)-22.)/10.8)*H(u,61.,11.)
    if FITTED:
        # Move the inner garment with the revised chest, keeping a
        # little ease behind the two halves of the outer placket.
        d-=H(h,194.,274.)*(14.72+2.75*H(u,48.,141.))*H(d,30.,87.)
    return xyz(x,d,h)
def crew(col,bust=False):
    x=np.linspace(-78.,78.,197)
    u=np.r_[np.linspace(.85,22.,34,endpoint=False),np.linspace(22.,67.,38,endpoint=False),
            np.linspace(67.,91. if bust else 174.,34)]
    q=jersey(x[None,:],u[:,None])
    grid('Insert  /  crew vest',col,q,'Under',False,False,1,griduv(q,along=98),
        normal=(81,[0,1.,0.]),thick=.94,period=(161.,178.))
    # Genuine double ply collar with rounded return, rib shadow & two
    # rows of fine coverstitching, on its own UV direction.
    cross=np.array([[13.91,-.97],[11.83,-1.68],[7.7,-1.78],[4.,-1.77],[1.,-1.55],
                [.38,-1.31],[-.03,-.73],[-.13,-.03],[.09,.6],[.61,1.05],
                [1.21,1.22],[2.,1.39],[3.3,1.48],[5.5,1.57],[7.1,1.64],[8.5,1.48],
                [9.3,1.21],[9.8,1.13],[10.52,1.32],[11.1,1.29],[11.41,1.03],
                [11.78,1.06],[12.0,.94],[12.28,.61],[12.51,.15],[12.48,-.71]])
    t=cross[:,0,None]*.62
    v=x[None,:]
    y=t+.086*np.sin(v*.21-.32)*H(t,1.,10.)+.063*np.sin(v*.43+2.1)
    pr=jersey(v,y)
    height=.61*cross[:,1,None]+.056*np.cos(v*.543-.037*t)+.029*np.sin(v*.89+.14*t)
    pr[:,:,1]+=height
    pr[:,:,2]-=height*.28
    # Wrap the plies around the long axis and close the hidden side.
    p=pr.transpose(1,0,2)
    ob=grid('Insert  /  crew rib',col,p,'Interlock',True,True,1,
        griduv(p,along=12)[...,::-1],period=(185.,191.))
    for j in [17]:
        thread('Sewn  /  crew neck',col,pr[j]+[0.,.12,-.073],'Top cotton',[0.,.88,-.35],1.73,.079,.094)
    for j in [15,18]:
        thread('Sewn  /  interlock seam',col,q[j]+[0.,.068,-.027],'Top cotton',[0.,.88,-.35],1.88,.077,.103)
def remodel(col,portrait=False):
    global FITTED
    FITTED=not portrait
    materials()
    for ob in list(col.objects):
        if ob.name.startswith(('Stand  /','Sewn  /  stand','Tab  /','Sewn  /  snap',
                               'Insert  /','Sewn  /  crew','Surface  /  raised')):
            bpy.data.objects.remove(ob,do_unlink=True)
    band(col)
    crew(col,portrait)
    if FINE:tailor.nap(col)
    bpy.context.view_layer.update()
