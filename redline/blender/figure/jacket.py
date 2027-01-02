"""Standing double-knit zip jacket. The sleeve is built from the actual
armhole perimeter, not from intersecting cylinders. All tapes and pocket
edges follow their host panels. Measurements in mm below the eyes.
"""
import numpy as np
from math import pi
from pattern import *
import folds

A,B,C=52,56,94
MT=92
# h, chest radius, front/back radius, centre, forward fall, zip opening
# The top curve returns 3 mm underneath the already fitted collar seam.
CHEST=[
 [161.,74.9,80.5,-11.6,23.5,28.95],[163.1,77.,82.,-11.8,23.4,29.25],
 [164.3,78.7,83.2,-12.,23.7,29.18],[166.5,85.6,87.,-12.5,24.2,28.8],
 [171.5,102.,94.,-13.3,25.6,26.96],[179.,124.,102.2,-14.,28.,25.5],
 [189.,151.9,109.7,-14.6,30.5,23.6],[198.5,177.,116.1,-15.2,31.3,22.],
 [206.,198.6,121.7,-15.65,32.,20.17],
 [216.,202.,125.4,-15.64,32.7,18.75],[236.,203.5,131.6,-14.6,29.,16.4],
 [269.,202.6,135.9,-11.,21.,13.1],[300.,196.5,137.,-6.7,11.,8.51],
 [326.,190.,136.2,-2.01,6.,5.74],[348.,184.4,134.,.1,2.,4.65],
 [377.,174.,131.5,1.5,1.,4.58],[403.,167.8,127.5,2.5,.0,4.58],
 [425.,159.2,123.9,4.,0.,4.58],[464.,149.9,119.1,6.9,0.,4.58],
 [505.,142.4,115.7,9.12,0.,4.58],[543.,141.2,113.5,11.7,0.,4.58],
 [581.,146.3,116.,13.,0.,4.58],[602.,152.6,118.9,14.,0.,4.58],
 [613.,153.9,119.5,14.38,0.,4.58],[619.,151.3,117.27,14.,0.,4.58],
 [624.,144.,112.5,14.,0.,4.58],[627.,143.,111.,14.,0.,4.58]]
# h, arm centre x and d, transverse and sagittal radii
ARM=[
 [415.,237.6,-32.5,56.2,68.8],[448.,245.4,-33.9,55.9,66.4],
 [477.,252.1,-34.6,54.6,61.6],[505.,256.,-34.7,52.6,59.7],
 [524.,257.5,-32.65,52.2,60.8],[555.,259.35,-26.9,50.94,61.5],
 [582.,260.2,-20.3,49.62,58.1],[624.,260.1,-10.3,46.1,53.1],
 [677.,258.,1.18,42.04,46.4],[703.,256.3,6.91,41.18,45.8],
 [716.,255.62,9.7,43.8,46.9],[724.,255.1,11.5,43.67,46.14],
 [731.,254.7,12.94,37.94,41.1],[734.,254.4,13.62,34.27,38.7]]
def spacing():
    neck=sample([[0,161.],[.14,164.1],[.4,173.5],[1.,206.]],form(A+1))[:,0]
    ring=206.+(417.-206.)*(.5-.5*np.cos(form(B+1)*pi))
    hip=sample([[0,417.],[.65,570.],[.89,614.],[1.,627.]],form(C+1))[:,0]
    return np.r_[neck,ring[1:],hip[1:]]
def torso(h,t,s):
    a,b,c,fall,gap=np.moveaxis(sample(CHEST,h),-1,0)
    co=np.cos(t);si=np.sin(t)
    back=H(-co,.03,.89)
    front=H(co,.0,.94)
    # The rib cage is slightly wider across the face of the garment.
    box=H(h,184,267)*H(h,644.,590.)
    x=a*si*(1.+box*.093*co**2)
    d=c+b*co*(1.+box*.17*si**2)
    high=fall*(co+np.maximum(-co,0.)**1.89*H(h,163,205))
    high+=3.49*co**2*H(h,184,165)*H(h,162,190)
    high-=1.48*G((d+9.)/42.)*H(h,165,181)*H(h,206,195)
    drop=H(h,385.,592.)*(1.87*np.cos(t*2.13)+.96*np.cos(t*5.3+.52*s))
    height=h+high+drop
    # The pectorals are held by light fabric tension. Keep the centre zip flat.
    pec=4.4*G((x-82.)/61.)*G((height-307.)/54.)*front
    concave=-3.27*G((x-27.)/24.)*G((height-293.)/66.)*front
    d+=pec+concave
    # The waistband is smaller than the jacket above it. The surplus
    # falls over the band from the two side seams toward the back centre.
    # Do this on the continuous block so a fold can cross a panel join.
    rear=H(-co,-.25,.72)
    hang=H(h,428.,522.)*H(h,623.,602.)*H(-co,-.794,-.218)
    distance=135.*co
    sag=583.-.214*distance-.00319*distance**2+2.9*s*si
    # One softer, longer veil above a short, turned fold by each hip.
    lower=folds.roll((height-sag)/(13.4+4.9*rear))
    upper=folds.roll((height-541.-.0023*distance**2+6.*s*si+.134*distance)/21.7)
    balance=.55+.45*H(si,.0,.65)
    surplus=hang*balance*(4.54*lower+(2.27+.62*s*si)*upper)
    x+=surplus*si
    d+=surplus*co
    # Planes of the standing pattern stay quiet away from loaded seams.
    # Shallow compression down either edge of the concealed seam.
    tape=abs(d-(-13.+7.*H(h,183.,206.)))-13.2
    arch=(.5*G(tape/6.2)-.28*G((abs(tape)-7.)/1.99))*H(h,166.,176.)*H(h,220.,200.)*H(x,60.,94.)
    furrow=-.93*G((x-(gap+3.7))/2.13)*H(co,.56,.9)*H(h,163.,188.)
    relief=arch+furrow
    v=H(h,165.,248.)
    x+=relief*si*v
    d+=relief*co
    height-=relief*(1.-v)
    # Hold both front panels at the teeth but allow a shallow wandering line.
    sway=(2.12*np.sin((height-180.)*.018)-1.32*np.sin(.035*height))*H(height,191.,357.)
    return xyz(s*x+sway*G(x/74.)*front,d,height)
def sections(s):
    h=spacing()
    # A circular armhole on the upper rib cage, easing out at the armpit.
    phi=np.clip((np.arange(len(h))-A)/B,0,1)*pi
    hole=np.maximum(np.sin(phi),0.)
    half=pi*.5
    q0=half-.576*hole-.044*hole**2
    q1=half+.664*hole+.04*hole**2
    # The last ring follows a tight curve under the sleeve. Keeping that
    # same ring spacing across the whole chest flattens several rows
    # into one and creates a stray horizontal highlight above the pocket.
    # Keep the seam pinned and redistribute only the internal rows.
    free=H(np.arange(MT),0.,16.)[None,:]
    quarter=H(np.arange(len(h)),A+18,A+B-13)*H(np.arange(len(h)),A+B+23,A+B+8)
    def relax(u):
        v=u.copy()
        for _ in range(63):v[1:-1]+=.41*(v[2:]+v[:-2]-2.*v[1:-1])*quarter[1:-1]
        return v
    hbulk=(relax(h)-h)[:,None]
    hf=h[:,None]+hbulk*free[:,::-1]
    hb=h[:,None]+hbulk*free
    sel=sample(CHEST,hf)
    lip=np.arcsin(sel[...,-1]/sel[...,0])
    front=q0[:,None]+(relax(q0)-q0)[:,None]*free[:,::-1]
    back=q1[:,None]+(relax(q1)-q1)[:,None]*free
    f=torso(hf,lip+form(MT)[None,:]*(front-lip),s)
    b=torso(hb,back+form(MT)[None,:]*(pi-back),s)
    # Relax the bias below the shoulder slope. Joint relaxation keeps
    # the end of both pieces on the same armhole.
    for p in (f,b):
        j=np.arange(len(p))[:,None]
        l=np.arange(p.shape[1])[None,:]
        field=H(j,16.,A-8.)*H(j,A+B,A+21.)*H(l,1.,19.)
        field=field if p is f else H(j,16.,A-8.)*H(j,A+B,A+21.)*H(MT-l,1.,16.)
        # Run a local diffusion along the fabric grain with fixed end rows.
        for _ in range(177):
            p[1:-1]+=(p[:-2]+p[2:]-2.*p[1:-1])*(field[1:-1]*.398)[...,None]
    # Rejoin the two banks exactly at and above the high shoulder.
    ridgeline=(f[:A+1,-1]+b[:A+1,0])*.5
    # Hold the armhole apex on the top of the deltoid.
    ridgeline[:,0]+=s*H(h[:A+1],178.,206.)*3.2
    for p in (f,b):
        old=p[:A+1,-1 if p is f else 0].copy()
        w=H(np.arange(MT),MT-17.,MT-1)
        if p is b:w=w[::-1]
        p[:A+1]+=w[None,:,None]*(ridgeline-old)[:,None,:]
    # Keep the dorsal midpoint exactly shared.
    b[:,-1,0]=0.
    # Both banks at the spine use one height and depth even when the
    # loads at the left and right sleeves differ.
    b[:,-1,1:]=torso(hb[:,-1],np.full_like(h,pi),0.)[:,1:]
    folds.shell(f,s,True)
    folds.shell(b,s,False)
    crown(f,b)
    cap=np.vstack([f[A:A+B,-1],b[A+B:A:-1,0]])
    return f,b,cap,h

def crown(f,b):
    """Register the apex of the yoke with the adjoining sleeve.

    At the T junction the apex is shared by three charts. Match arc
    spacing to the sleeve so subdivision doesn't bridge an entire 22 mm
    chord with one face. Ease the new course spacing into the body.
    """
    span=23
    ends=(f[:,::-1],b)
    walk=np.vstack([b[A+span:A:-1,0],f[A:A+span+1,-1]])
    curve=walk.copy()
    for i in range(4):
        curve[1:-1]+=.256*(curve[:-2]+curve[2:]-2.*curve[1:-1])
    distance=lens(curve)
    chain=np.r_[np.linspace(0.,distance[span],span+1),
                np.linspace(distance[span],distance[-1],span+1)[1:]]
    edge=at(curve,chain)
    seam=(f[:A+1,-1]+b[:A+1,0])*.5
    seam+=H(np.arange(len(seam)),A-11,A)[:,None]*(edge[span]-seam[-1])
    # Hold the stitch itself. Fair the first few cm of the two panels,
    # including the two wedges on either side of the shared endpoint.
    for side,bank in zip(ends,(edge[span:],edge[span::-1])):
        side[:A+1,0]=seam
        side[A:A+span+1,0]=bank
        patch=side[A-17:A+span+1,:27]
        nr,nc=patch.shape[:2]
        top=H(np.arange(nr),0.,12.)*H(np.arange(nr),nr-1,nr-10)
        k=(top[:,None]*H(np.arange(nc),nc-1,9.)*.21)[1:-1,1:-1,None]
        for _ in range(71):
            patch[1:-1,1:-1]+=k*(patch[2:,1:-1]+patch[:-2,1:-1]+
                               patch[1:-1,2:]+patch[1:-1,:-2]-4.*patch[1:-1,1:-1])
def run_band(c,label,p,n,material='White',stitch='Silk',fat=.69,hem=True):
    # p and n are arrays of n rows x 9 points. Rolled white tape straddles
    # the top of the shoulder and hugs the twist of the outer sleeve.
    lift=np.array([-.32,.21,.56,.69,.72,.69,.56,.21,-.32])*fat/.69
    q=p+lift[None,:,None]*n
    uv=griduv(q,along=4)
    ob=grid(label,c,q,material,wrap=False,sub=1,uv=uv,normal=(24,n[3,0]),thick=.36)
    if hem:
        for a in (2,6):
            thread('Sewn   /   '+label,c,q[1:-1,a],stitch,n[1:-1,a],2.28,.103,.19)
    return ob
def stripes(c,f,b,s,h):
    a=np.array([-6.34,-6.12,-5.48,-3.73,0.,3.73,5.48,6.12,6.34])
    plate=np.concatenate([f[:A+1],b[:A+1,1:]],axis=1)
    y=plate[:,:,1]
    n=normals(plate,False)
    if n[A//2,MT-1,2]>0:n=-n
    tracks=[]
    for bias in (1,-1):
        depth=-13.-2.4*H(h[:A+1],165.,206.)+bias*13.2
        u=depth[:,None]+a
        ix=np.array([np.interp(t,v[::-1],np.arange(len(v))[::-1]) for t,v in zip(u,y)])
        rr=np.broadcast_to(np.arange(A+1)[:,None],ix.shape)
        surf=xy_sample(plate,rr,ix,False)
        z=unit(xy_sample(n,rr,ix,False))
        x,d,_=np.moveaxis(surf,-1,0)
        dist=abs(x)-78.18*np.sqrt(np.maximum(.015,1.-((d+11.8)/82.5)**2))
        # Turn the raw end beneath the stand, terminating at its sewn edge.
        surf[:,:,2]+=2.03*H(dist,-.06,-2.17)
        tracks.append((surf,z))
    return tracks

def sleeve(c,cap,s,tracks):
    v=np.arange(2*B)*pi/B
    a=np.cos(v)
    b=np.sin(v)
    outer=(.5+.5*a)
    upper=sample(ARM,448.)
    x,d,r,w=upper
    goal=xyz(s*(x+a*r),d+w*b,448.)
    # Cubic sections travel from the shoulder join to a bicep section.
    # The strip along the outer arm is longer than its armpit counterpart.
    h=cap[:,2]
    amt=np.maximum(18.,448.-h)
    p1=cap+xyz(s*(.38*outer+26.6*outer**1.39+6.6*np.abs(b)+1.1),-6.41*b,
               (1.-outer)*.34*amt+12.4*outer)
    p2=goal+xyz(s*(-.202+.029*a)*.45*amt,(.109*b+.035)*.45*amt,-.45*amt)
    # Full deltoid, tight at the underarm.
    p2[:,0]+=s*(1.27*G((1.-a)/.43)+5.85*G((a+1.)/.4))
    dr=np.r_[form(85)[:-1]]
    panel=curve(cap,p1,p2,goal,dr[:,None])
    low=np.r_[np.linspace(448.,702.,99,endpoint=False),np.linspace(702.,734.,18)]
    x,d,r,w=sample(ARM,low).T
    shift=1.43*s*np.sin((low-440.)/70.)
    body=xyz(s*(x[:,None]+r[:,None]*a),d[:,None]+w[:,None]*b+shift[:,None],
             low[:,None]+(b[None,:]*3.24+a[None,:]*1.94)*H(low[:,None],491.,726.))
    p=np.concatenate((panel,body))
    # Blend the upper sleeve into the lower pattern without an elbow ring.
    for _ in range(28):
        p[68:99]+=(p[67:98]+p[69:100]-2*p[68:99])*.273
    folds.sleeve(p,s)
    n=normals(p)
    if s*n[104,0,0]<0:n=-n
    coat=grid('Sleeve   /   set-in'+side(s),c,p,'Jersey',True,False,1,normal=(102*2*B,[s,0,0]),thick=1.8)
    tube_uv(coat,p,B,scale=(178.,185.),vertical=lens(p[:,0]))
    # Stripes follow constant arc distances around each sleeve section,
    # excluding the rolled cuff. Continue exactly at the shoulder join.
    dists=np.array([-6.34,-6.12,-5.48,-3.73,0.,3.73,5.48,6.12,6.34])
    j=B//2
    order=np.arange(-j,j+1)
    band=np.cumsum(np.column_stack([np.zeros(len(p)),length(np.diff(p[:,order],axis=1))]),axis=1)
    band-=band[:,j:j+1]
    for bias,(yoke,yn) in zip([1,-1],tracks):
        start,sn=yoke[-1],yn[-1]
        d=dists[None,:]+13.2*bias
        arc0=p[:,0,2]
        d=d*(1.-.127*H(arc0[:,None],472.,722.))
        d+=(-3.06*np.sin(H(arc0[:,None],260.,676.)*pi)+2.48*H(arc0[:,None],529.,720.))
        # Turn the outer seam forward with the deltoid and relax through
        # the forearm. From the front the first stripe follows the sleeve.
        d+=H(arc0[:,None],201.,376.)*(11.7-3.82*H(arc0[:,None],453.,728.))
        rows=np.array([np.interp(goal,bline,order) for goal,bline in zip(d,band)])
        if bias<0:
            # An outer grain seam under the back tape, in addition to
            # the inseam. Track the tape's actual turn down the sleeve.
            coat['grain_seam']=np.rint(.5*(rows[1:,4]+rows[:-1,4])).astype(int).tolist()
        row=np.arange(len(p))[:,None]+np.zeros_like(rows)
        path=xy_sample(p,row,rows)
        # The first loop follows the same geometry as the chest shoulder.
        path+=H(row,16.,0.)[...,None]*(start-path[0])
        vn=unit(xy_sample(n,row,rows))
        vn=unit(lerp(vn,sn,H(row,6.,0.)))
        # Fold one continuous twill tape from the yoke down to the wrist.
        path=np.vstack([yoke[:-1],path])
        vn=np.vstack([yn[:-1],vn])
        mid=len(yoke)-1
        # Regularise arc-length station spacing either side of the sew line.
        r=slice(mid-3,mid+4)
        for _ in range(3):
            path[r]+=(path[mid-4:mid+3]+path[mid-2:mid+5]-2*path[r])*.126
            vn[r]=unit(vn[r]*.63+vn[mid-4:mid+3]*.185+vn[mid-2:mid+5]*.185)
        # The continuous twill crosses the pressed seam. Lift the backing
        # by its actual stitch thickness at the join only.
        path+=vn*(.54*G((np.arange(len(path))-mid)/3.55))[:,None,None]
        # Turn the ends under the sleeve at the stitch line where the tape
        # would otherwise leave a free white corner over the knitted band.
        inside=H(np.arange(len(path)),len(path)-3.4,len(path)-.96)
        path-=vn*(1.54*inside)[:,None,None]
        run_band(c,'Sleeve   /   racing line'+side(s),path,vn)
    lines=np.r_[np.arange(len(cap)),0]
    edge=cap[lines]
    nn=unit(n[0,lines])
    buried=H(abs(edge[:,1]+15.5),25.,17.)
    welting('Armscye   /   join'+side(s),c,edge+(.11-.57*buried)[:,None]*nn,
            'Piping',.48,.32,nn)
    thread('Sewn   /   armhole'+side(s),c,p[2,lines]+n[2,lines]*.16,'Thread',n[2,lines],2.71,.116)
    for j in [B]:
        welting('Sleeve   /   underarm'+side(s),c,p[2:,j],'Piping',.71,.42,n[2:,j])
        thread('Sewn   /   sleeve'+side(s),c,p[3:,j-1],'Thread',n[3:,j-1],2.8,.118)
    cuff(c,s)

def cuff(c,s):
    """Double thickness, folded around the wrist. Grain locked to the wales.
    A fixed stitch count keeps each rib straight as the opening contracts.
    """
    import weave
    rings=weave.CUFF_RIBS
    m=rings*7
    t=2*pi*np.arange(m)[None,:]/m
    # From the sleeve seam down the outside, roll inward and return under it.
    template=[
        [727.2,32.9,37.3,.00],[729.3,34.5,39.1,.02],
        [730.15,36.3,40.3,.04],[731.55,37.4,40.98,.09],
        [733.37,37.66,41.24,.137],[735.42,37.25,40.73,.149],
        [736.62,36.86,40.32,.163],[738.4,36.9,40.31,.166],
        [741.9,36.62,40.24,.175],[748.,35.65,39.31,.188],
        [755.,34.33,38.41,.186],[764.,33.01,37.55,.193],
        [774.,32.27,36.94,.196],[781.,32.21,36.84,.191],
        [786.,32.21,37.03,.197],[790.1,32.66,37.42,.183],
        [792.4,32.87,37.61,.179],[794.22,32.66,37.51,.156],
        [795.51,32.0,36.77,.116],[796.03,31.03,35.8,.069],
        [796.04,30.27,35.02,.05],[795.69,29.51,34.31,.029],
        [794.89,28.96,33.78,.017],[793.1,28.81,33.55,.0],
        [788.,29.05,33.33,0.],[775.,29.,33.27,0.],[753.,31.,35.,0.],
        [731.,32.27,36.53,0.],[727.2,32.38,36.91,0.]]
    h,r,b,a=np.array(template).T[:,:,None]
    u=H(h,728.,795.)
    co,si=np.cos(t),np.sin(t)
    # Elliptical, lightly flattened by the ulna and radius. A slight
    # diagonal where the doubled rib is joined on the inside of the arm.
    turn=H(h,745.,796.)
    radial=.54*np.cos(t*3.-.11*s)*turn-.48*G((np.cos(t)+1.)/.17)*u
    under=np.arctan2(-si,-co)
    seam=.71*G(under/.031)-.47*G((abs(under)-.055)/.041)
    phase=rings*t
    bias=.85+.13*co+.05*si
    radial+=a*bias*(np.cos(phase)-.24*np.cos(phase*2.))+seam
    d=(13.51+10.79*u)+(b+radial)*si
    x=(254.55-4.13*u)+(r+radial)*co
    y=h+si*(3.76-.54*u)+co*(.94+.61*u)+turn*.44*np.sin(3.*t+.7*s)
    p=xyz(x*s,d,y)
    ob=grid('Cuff   /   folded rib'+side(s),c,p,'Wrist knit',sub=1,
            normal=(5*m,[s,0,0]))
    ob['wales']=rings
    # The same yarn follows the full turn. Keep the UV seam on the inner arm.
    tube_uv(ob,p,m//2,scale=(rings*1.9,180.),constant=True)
    n=unit(xyz(co*s,si,0.))
    # A buried sleeve seam and a single line of tiny stretch stitches.
    q=p[4]+n[0]*.013
    thread('Sewn   /   cuff join'+side(s),c,np.vstack((q,q[0])),
           'Thread',np.vstack((n[0],n[0,0])),1.88,.096,.128)
    inside=m//2
    welting('Cuff   /   linked seam'+side(s),c,p[3:20,inside]+n[0,inside]*.02,
            'Ribseam',.53,.217,n[0,inside])

def pocket(c,p,s):
    # Recessed welt seen in the inclined front panel, approximately 14 cm.
    n=normals(p,False)
    if n[-10,2,1]<0:n=-n
    edge=np.linspace(0.,1.,68)
    target=449.+124*edge
    row=np.interp(target,p[:,39,2],np.arange(len(p)))
    cx=106.75+21.75*edge
    width=np.array([-11.,-10.3,-9.5,-8.1,-6.54,-5.3,2.5,4.23,5.35,6.98,8.2,9.,9.7])
    thick=np.array([-.69,.43,.75,.15,1.31,1.74,1.29,.79,-.47,-.74,.32,.62,-.77])
    uv=xy_sample(p,row[:,None],np.arange(p.shape[1])[None,:],False)
    track=np.array([np.interp(a+width,v[:,0]*s,np.arange(len(v))) for a,v in zip(cx,uv)])
    shape=xy_sample(p,row[:,None],track,False)
    local=unit(xy_sample(n,row[:,None],track,False))
    lift=H(edge,.0,.035)*H(edge,1.,.965)
    path=shape+local*((thick[None,:]+1.)*lift[:,None]-1.)[...,None]
    grid('Slash pocket   /   knitted welt'+side(s),c,path,'Jersey',False,False,1,griduv(path),normal=(122,[s,1.,0.]),thick=.61)
    for k in [1,11]:
        thread('Sewn   /   pocket'+side(s),c,path[1:-1,k]+local[1:-1,k]*.11,'Thread',local[1:-1,k],2.4,.14)
    welting('Slash pocket   /   recess'+side(s),c,shape[2:-2,8]+local[2:-2,8]*.21,'Shade',1.59,.27,local[2:-2,8],sub=1)
    for i in [2,-3]:
        welting('Slash pocket   /   bar tack'+side(s),c,path[i]+local[i]*.31,'Ribseam',.68,.47,local[i])
def waistband(c,s,f,b):
    t=np.linspace(.0294,pi,144)
    cos=np.cos(t);sin=np.sin(t)
    p=[]
    for h,a,z in [(618,146.,112.),(622.,148.,113.),(624.,148.1,113.4),(626.,147.1,112.9),
                  (632.,146.8,112.7),(649.,148.,113.9),(668.,150.4,114.5),(674.,152.17,116.),
                  (678.,152.45,116.08),(679.,151.4,115.52),(680.,149.32,114.),
                  (679.,147.11,112.32),(677.,146.,110.),(661.,141.,107.)]:
        x=a*sin*(1.+.06*cos**2)
        center=14.12
        d=center+z*cos*(1.+.092*sin**2)
        zz=h+1.2*np.cos(3*t)+.71*np.sin(t*8)*np.sin(pi*t/pi)
        sway=1.22*np.sin(.067*h)*G(x/32.)*H(cos,.48,.98)
        p.append(xyz(s*x+sway,d,zz))
    p=np.array(p)
    grid('Hem   /   knit facing'+side(s),c,p,'Rib',False,False,2,
         griduv(p,along=0),normal=(4*143+2,[0,1,0]),period=(188.,198.))
    n=normals(p,False)
    if n[4,3,1]<0:n=-n
    for index in (2,8):
        line=p[index]
        welting('Hem   /   binding'+side(s),c,line,'Piping',.57,.38,n[index])
        thread('Sewn   /   waistband'+side(s),c,line+[0.,0.,2.38 if index==2 else -2.53],
               'Thread',n[index],pitch=2.47)
    return p[:10,0]
def placket(c,p,s):
    # Zip stays fully interlocked below the slider. A fine tape runs under
    # the teeth to keep the dark cloth visible between individual teeth.
    layer=np.array([-1.7,-.3,.83,.65,.48,-.15])
    path=np.array([-5.91,-4.5,-2.5,1.04,3.35,5.22])
    pl=p[:,None,:]+xyz(s*path,layer,0.)[None,:,:]
    # Turn the leading ends of the tape down into the binding and round
    # the stop so the two rails emerge from underneath the collar.
    u=H(lens(p),8.,0.)[:,None]
    pl[:,:,0]+=s*u*H(path,1.,-5.9)*4.73
    pl[:,:,1]-=u*(.73+H(path,-.4,-5.9)*1.42)
    pl[:,:,2]+=u*H(path,2.,-5.94)*1.63
    grid('Zip   /   tape'+side(s),c,pl,'Tape',False,False,1,griduv(pl),normal=(30,[0,1,0]),thick=.67)
    line=p+[.29*s,1.05,0]
    welting('Zip   /   piping'+side(s),c,line,'Piping',1.08,.94,(0,1,0))
    thread('Sewn   /   placket'+side(s),c,p+[s*2.66,1.01,0],'Blackstitch',pitch=2.19)
    pitch=2.74
    dist=lens(p);pos=at(p,np.arange(5.4+.66*s,dist[-1]-1.5,pitch))
    pos0=at(p,3.49)
    box('Zip   /   crown stop'+side(s),c,pos0+[-1.21*s,1.12,-.21],[3.6,1.71,2.5],'Nickel2',.79)
    # Interlocking compact die-cast teeth with a rounded nose.
    v=np.array([[-.72,-.24],[-.48,-.9],[.85,-.91],[1.54,-.66],[1.95,-.54],[2.9,-.94],
                [3.93,-.79],[4.2,-.41],[4.18,.46],[3.95,.8],[2.93,.8],[1.96,.56],[1.08,.91],[-.49,.99]])
    row=[]
    for z,k in [(.1,.93),(.24,1.),(1.66,1.),(2.08,.943),(2.16,.81)]:
        row.append(xyz(-s*((v[:,0]-1.3)*k+1.83),z,v[:,1]*k*.81))
    q=pos[:,None,None,:]+np.array(row)[None,:,:,:]
    f=np.asarray(grid_faces(5,len(v),True,False))
    faces=(f[None,:,:]+np.arange(len(pos))[:,None,None]*5*len(v)).reshape(-1,4).tolist()
    for j in range(len(pos)):
        for k in [0,4]:faces.append([j*5*len(v)+k*len(v)+i for i in range(len(v))])
    facepiece('Zip   /   chain'+side(s),c,q,faces,'Wire',1)
    box('Zip   /   stop'+side(s),c,p[-2]+[-2.02*s,1.5,-3.1],[4.,3.91,8.9],'Nickel2',1.0)
    if s>0:
        a=np.array([np.interp(341.,p[:,2],v) for v in p.T])
        a[0]-=4.75;a[1]+=2.74
        box('Zip   /   slider',c,a,[10.83,4.73,13.74],'Wire',1.77)
        box('Zip   /   slider crown',c,a+[0.,2.17,.41],[4.,4.,7.64],'Nickel2',1.21)
        t=np.linspace(0.,2*pi,52,endpoint=False)
        b=a+np.array([-.26,4.,12.7])
        knot=b+xyz(3.01*e(np.sin(t),.56),.16*np.cos(t)-np.sin(t)*.24,10.14*e(np.cos(t),.61))
        welting('Zip   /   loop pull',c,knot,'Nickel2',1.31,.88,(0,1,0),loop=True)
        box('Zip   /   pull foot',c,b+[0,.22,6.31],[7.7,1.81,8.39],'Wire',1.19)
        for x in [-1.54,0.,1.54]:
            box('Zip   /   milled channel',c,b+[x,1.08,6.31],[.61,.19,4.18],'Bakelite',.061)
def construct(col):
    center=collection('08.1   /   Knit panels',col)
    arms=collection('08.2   /   Set-in sleeves',col)
    closures=collection('08.3   /   Zip and welt pockets',col)
    import soft
    soft.remodel(bpy.data.collections['07   /   Collar'])
    for s in (-1,1):
        f,b,cap,h=sections(s)
        for i,(p,k) in enumerate([(f,'Front'),(b,'Back')]):
            uv=griduv(p,along=(-1 if i else 0))
            grid(k+'   /   jersey'+side(s),center,p,'Jersey',False,False,1,
                 uv,normal=((A+B)*(MT-1)+MT//2,[s,-1 if i else 1,0]),thick=2.38)
        welt=f[A+B:,-1]
        welting('Bodice   /   side seam'+side(s),center,welt,'Piping',.91,.46,(s,0,0))
        tracks=stripes(center,f,b,s,h)
        sleeve(arms,cap,s,tracks)
        end=waistband(center,s,f,b)
        path=np.vstack([f[:-3,0],end[3:]])
        path[:,0]=s*np.maximum(4.48,s*path[:,0]*H(path[:,2],372.,315.)+
                (4.55+s*(.45*np.sin(path[:,2]*.052)))*H(path[:,2],315.,372.))
        pocket(closures,f,s)
        placket(closures,path,s)
