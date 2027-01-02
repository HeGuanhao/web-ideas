"""A pair of low, hand-stitched driving loafers with a short saddle.
Last and upper in mm, local +X to the outside and +D toward the toe.
"""
from pattern import *
# Longitudinal section, lateral radius, rise at the centre of the last and
# the offset of the ridge over the big toe. There is no mirrored toe box
# within a single shoe.
LAST=np.array([
[-113.,.58,1751.,.05],[-112.,10.2,1717.,.2],[-110.,20.,1699.,.8],
[-105.,28.3,1688.,1.2],[-94.,36.,1681.,2.05],[-80.,39.5,1677.2,2.5],
[-62.,41.05,1675.2,2.18],[-41.,41.29,1671.,2.47],[-21.,41.2,1660.,2.89],
[1.,42.1,1652.,3.41],[18.,43.6,1658.,3.4],[34.,45.35,1674.8,2.43],
[54.,48.7,1692.,1.8],[72.,51.4,1705.9,1.23],[87.,53.2,1713.,.48],
[103.,53.65,1718.,-.81],[116.,53.12,1720.9,-2.08],
[130.,51.9,1723.2,-3.57],[144.,49.08,1725.35,-4.87],
[155.,45.61,1727.31,-5.12],[166.,39.8,1730.35,-5.07],
[172.,34.,1733.01,-4.58],[176.,25.76,1736.8,-3.52],
[178.,19.,1741.,-3.15],[179.,12.9,1744.4,-3.],[180.,.45,1751.,-2.92]])
def last(d):
    d=np.asarray(d)
    r,z,x=sample(LAST,d).reshape(d.shape+(3,)).T if d.ndim==1 else np.moveaxis(sample(LAST,d),-1,0)
    return r,z,x
def top(d):
    return 1755.9+11.88*H(d,-17.,83.)-6.72*H(d,112.,183.)
def locate(p,s,normal=False):
    x,d,h=np.moveaxis(p,-1,0)
    a=.096
    X=np.cos(a)*x+np.sin(a)*d
    D=np.cos(a)*d-np.sin(a)*x
    if not normal:X=X+132.3
    return xyz(s*X,D,h)
def shell(d,angle):
    d,angle=np.broadcast_arrays(d,angle)
    r,z,x0=last(d)
    si,co=np.sin(angle),np.cos(angle)
    height=.50+.50*e(co,.739)
    # Pull the waist and heel under the malleolus and soften the sidewall.
    width=e(si,.78)*(1.-.176*co-.13*co**2)
    width*=1.-.26*H(d,61.,-35.)*H(d,-111.,-75.)*H(co,-.4,.67)
    foot=x0+r*width
    base=top(d)+2.64
    mid=base+(z-base)*height
    # Crease behind the bend of the vamp, with one shallow secondary fold.
    u=foot+1.
    crease=wrinkle(u,d,2.,98.,-.088,40.,5.11,-.895,-2.4)
    crease+=wrinkle(u,d,12.,113.,.019,38.,6.05,-.66,3.36)
    mid-=crease*H(co,.36,.927)
    foot-=H(d,103.,77.)*H(d,25.,55.)*G((height-.57)/.24)*1.44*si
    return xyz(foot,d,mid)
def point(d,a,s,h=0.):
    # Local surface differential, including the turn of the toe.
    X=shell(d,a)
    L=shell(np.asarray(d)+.031,a)-shell(np.asarray(d)-.031,a)
    W=shell(d,np.asarray(a)+.0024)-shell(d,np.asarray(a)-.0024)
    N=unit(np.cross(L,W))
    return locate(X+N*np.asarray(h)[...,None],s),locate(N,s,True)
def saddle_limits(angle):
    return 36.5+8.*np.sin(angle)**2+7.21*G(angle/.72),32.*(1.-.122*np.sin(angle)**2)
def shoe(col,s):
    group=side(s)
    t=np.r_[np.linspace(-113,-105,19,endpoint=False),np.linspace(-105,166,137,endpoint=False),
            np.linspace(166,180,37)]
    a=2*pi*form(120,1)
    upper=locate(shell(t[:,None],a),s)
    ob=grid('Loafer   /   sculpted last'+group,col,upper,'Hide',True,True,2)
    # The stitched U over the toe has a flattened, raised lip. The
    # corner sweeps around the last without a hard miter or poles.
    def apron(t,dilation=0.):
        # One uninterrupted curve from the medial seam around to the outside.
        tilt=np.sin(t)
        D=69.+(91.7+dilation)*e(np.cos(t),.61)
        A=(.885+dilation*.023)*e(tilt,.868)
        A+=.097*tilt*H(D,115.,70.)
        return D,A
    T=np.linspace(-pi/2,pi/2,103)
    relief=np.array([-.47,.0,.57,1.26,1.54,1.63,1.21,.81,.26,-.11,-.35])
    loc=np.array([-3.4,-2.74,-2.3,-1.6,-.91,-.39,.35,1.2,1.96,2.46,2.82])
    post,ne=point(*apron(T[:,None],loc),s,relief)
    grid('Loafer   /   rolled apron'+group,col,post,'Burnish',False,False,2,normal=(522,ne[52,2]))
    for w in [-2.84,2.41]:
        q,n=point(*apron(T,w),s,.23)
        thread('Sewn   /   vamp'+group,col,q,'Blackstitch',n,2.79,.164,.198)
    q,n=point(*apron(T,.27),s,1.38)
    welting('Loafer   /   hand roll'+group,col,q,'Welt2',.65,.47,n)
    # Run the heel counter seam over the whole quarter.
    for sign in [1,-1]:
        for typ in [0,1]:
            if not typ:
                t=np.linspace(0.,1.,85)
                D=-26.-77.2*t+8.*np.sin(pi*t)
                A=sign*(2.359-1.11*t-.75*t*t)
            else:
                t=np.linspace(0.,1.,94)
                D=66.-102.55*t+9.1*np.sin(pi*t)
                A=sign*(.96+1.4*t-.391*np.sin(pi*t))
            dst,n=point(D,A,s,.13)
            welting('Loafer   /   counter seam'+group,col,dst,'Cord',1.0,.42,n)
            dst,n=point(D-.22,A+sign*.053,s,.038)
            thread('Sewn   /   side counter'+group,col,dst,'Stitch',n,2.7,.111,.129)
    # Saddle. Roll its thin ends into the quarter seam. The top is
    # deliberately unbranded, with two rows of smaller matching stitches.
    ang=np.linspace(-1.384,1.384,91)[:,None]
    delta=np.r_[0.,.19,.57,1.,1.69,2.5,3.,4.,5.,9.,13.,20.,26.,27.5,28.,29.,30.,30.7,31.3,31.73,32.]
    z0,span=saddle_limits(ang)
    f=z0+delta[None,:]*(span/32.)
    up=2.05*H(np.abs(ang),1.384,1.07)*H(delta,0.,.87)*H(delta,32.,31.26)
    up+=.28*G((delta-2.)/1.1)+.18*G((delta-29.7)/1.)
    q,n=point(f,ang,s,up-.086)
    grid('Loafer   /   saddle'+group,col,q,'Burnish',False,False,2,normal=(850,[0,1,-1]),thick=.74)
    for a in [4,-5]:
        thread('Sewn   /   saddle'+group,col,q[:,a]+.081*n[:,a],'Blackstitch',n[:,a],2.45,.124,.172)
    # Small loop where the quarters come together along the centre back.
    A=np.linspace(.09,2.37,56)
    D=-113.+.41*np.sin(A)
    q,n=point(D,A,s,.16)
    welting('Loafer   /   heel stitch'+group,col,q,'Cord',.87,.51,n)

def outline(heel=False):
    # Cosine spacing increases the number of vertices at the toe and
    # heel where curvature changes rapidly.
    if not heel:
        v=pi*form(136)
        d=-113.+293.*(.5-.5*np.cos(v))
        r,_,x=last(d)
        r[[0,-1]]=0.
        p=np.r_[xyz(x+r,d,0.),xyz((x-r)[-2:0:-1],d[-2:0:-1],0.)]
    else:
        d=-113.+88.*(.5-.5*np.cos(pi*form(85)))
        r,_,x=last(d)
        r[0]=0.
        r*=1.-.115*H(d,-33.,-25.)
        chord=np.linspace(1.,-1.,65)[1:-1]
        p=np.r_[xyz(x+r,d,0.),xyz(x[-1]+r[-1]*chord,-25.-2.9*(1.-chord**2),0.),
                xyz((x-r)[:0:-1],d[:0:-1],0.)]
    for _ in range(8):
        p=.56*p+.22*(np.roll(p,-1,axis=0)+np.roll(p,1,axis=0))
    if heel:
        # Even perimeter spacing stops the tiny intervals at the corners
        # from crossing over after the undercut is offset inwards.
        closed=np.vstack([p,p[0]])
        p=at(closed,np.linspace(0.,lens(closed)[-1],len(p),endpoint=False))
        for _ in range(21):
            p=.56*p+.22*(np.roll(p,-1,axis=0)+np.roll(p,1,axis=0))
    return p

def sole(col,s):
    for isheel in [False,True]:
        p=outline(isheel)
        d=p[:,1]
        out=unit(np.cross(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0),[0.,0.,1.]))
        if isheel:
            hi=1764.6+d*0.;lo=1784.+d*0.
            profile=[(hi-1.,-.3),(hi-.38,2.31),(hi+.7,2.69),
                (hi+1.67,2.76),(hi+3.7,2.67),(hi+4.1,2.49),
                (hi+4.39,2.49),(hi+4.79,2.6),(hi+5.3,2.67),
                (lo-6.22,2.29),(lo-5.72,2.28),(lo-5.31,1.86),
                (lo-5.05,1.86),(lo-4.73,2.25),(lo-4.29,2.28),
                (lo-1.6,2.21),(lo-.42,1.58),(lo,.59),(lo,-1.)]
        else:
            hi=top(d)
            lo=1766.7+17.3*H(d,-25.,84.)-9.3*H(d,119.,181.)
            assert np.min(lo-hi)>9.2,'Sole layers overlap'
            profile=[(hi-3.3,-2.6),(hi-3.26,1.4),(hi-2.8,3.7),(hi-2.41,4.4),
                (hi-2.05,4.76),(hi-.9,4.87),(hi-.22,4.61),(hi+.23,4.23),
                (hi+.62,4.19),(hi+.84,4.51),(hi+1.31,4.72),(hi+2.6,4.61),
                (hi+2.96,4.32),(hi+3.28,4.29),(hi+3.54,4.53),(hi+4.5,4.59),
                (lo-4.46,4.51),(lo-3.93,4.18),(lo-3.7,4.25),(lo-3.39,4.51),
                (lo-2.92,4.52),(lo-.99,4.44),(lo-.14,3.47),(lo,1.3),(lo,-2.4)]
        q=np.array([p+out*offset+xyz(0.,0.,z) for z,offset in profile])
        b=locate(q,s)
        # Span the sole using pairs across the instep. An n-gon spanning
        # a curved shank would poke through the arch as a flat triangle.
        N,K=b.shape[:2]
        faces=grid_faces(N,K,True)
        # Close the heel using a four-sided patch. Its front lip curves
        # back towards the heel: a single polygon through the cutout left
        # unstable diagonals under subdivision. Keep the sculpted boundary.
        work=[b.reshape(-1,3)]
        for i in [0,N-1]:
            j=i*K
            if isheel:
                # Boundary runs from back through +X, front, -X then back.
                v=3*K//8
                width=K-2*v
                half=width//2
                end=np.arange(v,K-v+1)
                root=np.arange(half,-half-1,-1)%K
                a=np.arange(half,v+1)
                bands=np.zeros((len(a),len(end)),dtype=int)
                bands[0]=j+root;bands[-1]=j+end
                bands[:,0]=j+a;bands[:,-1]=j+K-a
                off=sum(map(len,work))
                steps=len(a)-2
                bands[1:-1,1:-1]=off+np.arange(steps*(width-1)).reshape(steps,width-1)
                u=form(width+1)[None,:]
                t=form(len(a))[:,None]
                start=b[i,root];finish=b[i,end]
                back=lerp(b[i,a,None,:],b[i,K-a,None,:],u)
                corner=lerp(back[0],back[-1],t)
                patch=back+lerp(start,finish,t)-corner
                work.append(patch[1:-1,1:-1].reshape(-1,3))
                quads=grid_faces(len(a),width+1,False)
                faces.extend(bands.ravel()[np.asarray(quads)].tolist())
            else:
                faces.append([j,j+1,j+K-1])
                for k in range(1,K//2-1):
                    faces.append([j+k,j+k+1,j+K-1-k,j+K-k])
                faces.append([j+K//2-1,j+K//2,j+K//2+1])
        b=np.vstack(work)
        tag='stacked heel' if isheel else 'flexible outsole'
        ob=facepiece('Loafer   /   '+tag+side(s),col,b,faces,'Heel' if isheel else 'Rubber',1)
        ob.data.materials.append(PALETTE['Rubber' if isheel else 'Welt2'])
        for k in range((N-1)*K):
            ob.data.polygons[k].material_index=int(k//K>=12 if isheel else k//K<9)
        if isheel:continue
        n=locate(out,s,True)
        rim=locate(p+out*1.32+xyz(0.,0.,hi-3.59),s)
        welting('Loafer   /   welt'+side(s),col,rim,'Welt2',1.32,1.18,n,loop=True)
        q=locate(p+out*3.076+xyz(0.,0.,hi-2.91),s)
        thread('Sewn   /   outsole'+side(s),col,np.vstack([q,q[0]]),'Blackstitch',[0,0,-1],3.55,.193,.219)
ANKLE=np.array([[1544.,38.,43.,-21.],[1590.,36.,39.,-28.],
                [1631.,36.,42.,-28.],[1664.,38.48,50.,-27.],
                [1686.,38.2,52.,-24.],[1723.,34.,52.,-21.]])
def ankle(col,s):
    u=2*pi*form(80,1)
    h,rx,rd,c=ANKLE.T
    p=xyz(rx[:,None]*np.cos(u),c[:,None]+rd[:,None]*np.sin(u),h[:,None])
    p=locate(p,s)
    ob=grid('Ankle   /   ribbed sock'+side(s),col,p,'Rib',True,True,2)
    tube_uv(ob,p,len(u)//2,(134.,167.))
def construct(col):
    for s in [1,-1]:
        shoe(col,s)
        sole(col,s)
        ankle(col,s)
