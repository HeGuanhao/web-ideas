"""Stand the trouser bottom on the actual loafer.

Use a coarse periodic spring shell for the hanging, pre-pressed length of
cloth, then resample the deformation on the detailed garment. Positive H is
down. The outer shell is separate from the turned inner facing. This is a
static equilibrium study, not an animation cache.
"""
from pattern import *
from grain import sparse
from scipy.spatial import cKDTree
from scipy.optimize import minimize
from scipy.ndimage import map_coordinates
from functools import lru_cache
import driving

@lru_cache(None)
def last_surface():
    # One cloud of point/normal pairs in local foot space. The saddle is
    # made on the same shoe last. A small bevel at its ends keeps the
    # contact derivative continuous at the edge of the leather.
    a=np.linspace(-1.91,1.91,258)[None,:]
    d=np.linspace(-113.,97.,294)[:,None]
    offset,span=driving.saddle_limits(a)
    saddle=H(d,offset-2.5,offset+2.)*H(d,offset+span+2.,offset+span-1.)*H(abs(a),1.41,1.26)
    p,n=driving.point(d,a,1,saddle*2.25)
    # The shoe and the visible sock are two constraints. The sock must
    # not be allowed to pass through the underside of a soft fold.
    t=np.linspace(0.,pi*2.,227)[None,:]
    h=np.linspace(1538.,1707.,164)[:,None]
    rx,rd,c=np.moveaxis(sample(driving.ANKLE,h),-1,0)
    ankle=driving.locate(xyz(rx*np.cos(t),c+rd*np.sin(t),h),1)
    side=driving.locate(unit(xyz(np.cos(t)/rx,np.sin(t)/rd,0.)),1,True)
    def cloud(p,n):
        from mathutils.bvhtree import BVHTree
        q=p.reshape(-1,3)
        r,c=p.shape[:2]
        k=np.arange(r*c).reshape(r,c)[:-1,:-1].ravel()
        tris=(k[:,None,None]+[[0,c,c+1],[0,c+1,1]]).reshape(-1,3)
        surface=BVHTree.FromPolygons(q.tolist(),tris.tolist(),all_triangles=True)
        return cKDTree(q),surface,n.reshape(-1,3)
    return cloud(p,n),cloud(ankle,side)

def constraint(q,body):
    tree,surface,n=body
    # Vertex search rejects points far from contact. Measure the actual
    # clearance to the closest triangle, including points between samples.
    _,idx=tree.query(q,k=1,distance_upper_bound=6.2)
    near=idx<len(n)
    p=q[near]
    if not len(p):return np.zeros(0),p,near
    hit=np.asarray([surface.find_nearest(x)[0][:] for x in p.tolist()])
    v=p-hit
    side=np.where(np.sum(v*n[idx[near]],axis=1)<0.,-1.,1.)
    return length(v)*side,unit(v)*side[:,None],near

def matrix(ids,values,count):
    k=ids.shape[1]
    return sparse.csr_matrix((np.broadcast_to(values,ids.shape).ravel(),ids.ravel(),
           np.arange(len(ids)+1)*k),shape=(len(ids),count))

def shell(rest,initial,guide,memory,margin,gravity,iterations=420,*,knit=None,opened=False,woven=False):
    """Minimise warp, weft and diagonal spring energies, a bending term
    and one-sided contact under the weight of the cloth. The last 24 mm
    are double thickness. No springs span the leg cavity.
    """
    n,m=rest.shape[:2]
    count=n*m
    ix=np.arange(count).reshape(n,m)
    nxt=np.roll(ix,-1,axis=1)
    def block(*v):
        return np.stack([p.ravel() for p in v],axis=1)
    stretch=[block(ix[:-1],ix[1:]), block(ix,nxt),
             block(ix[:-1],nxt[1:]), block(ix[1:],nxt[:-1])]
    if opened:
        # For a front or back piece the two selvedges are independent.
        for k in (1,2,3):stretch[k]=stretch[k][stretch[k][:,0]%m!=m-1]
    edge=matrix(np.vstack(stretch),[-1.,1.],count)
    spring=np.concatenate([np.full(len(c),k) for c,k in zip(stretch,[1.12,.914,.159,.159])])
    free=length(edge@rest.reshape(-1,3))
    bend=[block(ix[:-2],ix[1:-1],ix[2:]),block(np.roll(ix,1,axis=1),ix,nxt)]
    if opened:bend[1]=bend[1][(bend[1][:,1]%m>0)&(bend[1][:,1]%m<m-1)]
    if knit is not None:
        # Warp and course allowance estimated separately at each point.
        # Integrate over edges before releasing the pattern on the form.
        warp,weft=[x.reshape(-1) for x in knit]
        diag=.5*(warp+weft)
        free*=1.+np.concatenate([c[pair].mean(axis=1)
                                for c,pair in zip((warp,weft,diag,diag),stretch)])
    lap=matrix(np.vstack(bend),[1.,-2.,1.],count)
    stiffness=np.concatenate([(v[:,1]//m>=n-6)*.307+d for v,d in zip(bend,[.121,.097])])
    if knit is not None:
        coeff=(.168,.128) if woven else (.133,.097)
        stiffness=np.concatenate([np.full(len(b),k) for b,k in zip(bend,coeff)])
    elastic=(lap.T.multiply(stiffness)@lap).tocsr()
    weight=gravity.reshape(-1,1)
    loads=memory.reshape(count,3)
    near=guide.reshape(count,3)
    # Subtract the bending bias of the round pattern, avoiding excessive
    # collapse of the empty sides around the ankle.
    crease=.648 if woven else .51 if knit is not None else .11
    reference=lerp(rest,initial,crease).reshape(count,3)
    curve=elastic@reference
    active=[]
    if margin is not None:
        body=last_surface()
        active=[(ix[-18:].ravel(),body[0]),(ix[-29:].ravel(),body[1])]
    start=initial.reshape(count,3).copy()
    moving=ix[2:]
    if knit is not None:moving=moving[:-2]
    if opened:moving=moving[:,2:-2]
    free_ids=moving.ravel()
    def cost(freevars):
        q=start.copy()
        q[free_ids]=freevars.reshape(-1,3)
        ds=edge@q
        magn=length(ds)
        stretch=magn-free
        stress=stretch*spring
        bend=elastic@q-curve
        diff=q-near
        bias=diff*loads
        force=edge.T@(ds*(stress/np.maximum(magn,1.e-7))[:,None])+bend+bias
        value=np.sum(stress*stretch)*.5+np.sum(bias*diff)*.5
        value+=np.sum((q-reference)*bend)*.5
        value-=np.sum((q[:,2:]-near[:,2:])*weight)
        force[:,2:]-=weight
        for sel,cloud in active:
            depth,normal,nearby=constraint(q[sel],cloud)
            sel=sel[nearby]
            compression=np.minimum(0.,depth-margin[sel])
            value+=.5*.93*np.sum(compression**2)
            force[sel]+=.93*compression[:,None]*normal
        return value, force[free_ids].ravel()
    res=minimize(cost,start[free_ids].ravel(),method='L-BFGS-B',jac=True,
                 options={'maxiter':iterations,'ftol':1.e-9,'gtol':1.e-5,'maxcor':9})
    start[free_ids]=res.x.reshape(-1,3)
    strain=abs(length(edge@start)/free-1.)
    if not np.isfinite(start).all():raise ValueError('unbounded drape')
    print('DRAPE',res.nit,'steps, 95th percentile strain %.2f%%'%(np.quantile(strain,.95)*100.),
          'max residual %.5g'%abs(res.jac).max(),'lowest H %.1f'%start[:,2].max(),flush=True)
    return start.reshape(n,m,3)

def stand(p,h,s):
    """Pin the top two courses to the shin. Give the front a little
    material to fall onto the instep, then let the last carry its weight.
    """
    n,m=53,72
    length=255.23+.76*s
    a=2.*pi*np.arange(m)[None,:]/m
    lat=-np.cos(a)
    fore=np.sin(a)
    v=np.linspace(0.,1.,n)[:,None]
    start,end=1454.,1691.1
    y=start+v*length
    toe=H(fore,.16,1.)
    arc=(a-pi/2.)*63.
    # Taper into the narrowest part of the ankle. The shin is a hard
    # datum. The lower part is allowed to settle under its own weight.
    taper=H(v,.09,1.)
    roll=H(v,.61,.97)
    flat=xy_sample(p,np.interp(start+v*(end-start),h,np.arange(len(h))),
                   np.arange(m)[None,:]*(p.shape[1]-1)/m,False)
    rest=flat.copy()
    rest[...,0]-=2.98*lat*taper
    rest[...,1]+=1.19*fore*taper
    rest[...,2]=y-4.26*toe*v+(1.42+1.21*s)*lat*v
    # More length on the toe side than at the heel. Holding the subject's
    # left and right press at different angles avoids a mirrored zigzag.
    rest[...,2]+=H(v,.3,.94)*1.86*fore*lat*s
    lift=H(v,.46,1.)
    # Form the foot opening over the quarters. The shoe turns outwards
    # very slightly, hence the offset at the centre of the pressed crease.
    hem=driving.locate(xyz((48.81+3.5*(1.-roll))*lat*(1.+.04*fore**2)+.96*s*fore,
                            -37.17+fore*(78.5+1.2*s)*(1.+lat**2*.085),
                            y-5.17-19.3*H(fore,.055,.996)+1.89*lat*s),1.)
    guide=lerp(rest,hem,lift)
    # Break the symmetry of the buckling mode where the top of the
    # vamp arrests the press. The two legs can settle independently.
    at=y-(1616.+5.8*s)-(.341-.112*s)*arc+.0023*arc**2
    bias=G((arc+9.4+11.7*s)/60.8)*((8.97-.81*s)*G((at+6.6)/18.2)-10.8*G((at-12.46)/14.9))
    after=y-1654.+(.281+.082*s)*arc+3.74*s+.0021*arc*arc
    bias+=G((arc-8.7+8.1*s)/(53.6+2.3*s))*((8.63+.53*s)*G(after/13.6)-6.3*G((after-15.8)/12.1))
    # The unsupported outside edge slips down as the vamp lifts the
    # middle. Carry this torsion up into the existing outseam.
    bias+=G((arc-84.)/46.)*3.7*G((y-1631.+.36*(arc-83.)-2.93*s)/27.)
    # Bias in the cut meets the vertical press above the shoe. Opposing
    # edges of the leg slip different amounts as the ankle turns.
    mode=unit(xyz(lat,fore,0.))*bias[...,None]
    guide[...,0]+=2.39*H(v,.42,.63)*H(v,.99,.7)*fore*s
    initial=guide+mode
    guide+=mode*.813
    initial[...,2]+=G((arc-8.)/63.)*4.52*G((at-4.)/20.)
    # A low restoring force on either side of the press keeps the leg
    # aligned with the knee. The top is supported by the calf. The last
    # row retains the tangential contact with the upper under friction.
    side=.00183+.029*H(v,.38,.0)+.0051*H(v,.74,1.)
    low=H(v,.909,.997)
    memory=xyz(side+.004*low,side+.022*low*toe+.0094*G((at-18.)/51.)*toe,.00061+.00321*low+v*0.+lat*0.)
    memory=memory+np.zeros_like(rest)
    allowance=(2.09+1.04*H(v,.90,.974)+fore*0.).ravel()
    weight=.00071*(1.+.81*H(v,.894,.97))+np.zeros_like(guide[...,2])
    sim=shell(rest,initial,guide,memory,allowance,weight)
    # Transfer the displacement, not the tessellation. Periodic sampling
    # at the inseam retains the continuous high-density edge and stitching.
    h0=np.clip((h-start)/(end-start),0.,1.)
    i,j=np.broadcast_arrays(2.+(n-1)*h0[:,None],3.+np.linspace(0.,m,p.shape[1])[None,:])
    val=np.pad(sim-flat,((0,0),(3,3),(0,0)),mode='wrap')
    val=np.pad(val,((2,2),(0,0),(0,0)),mode='edge')
    field=np.stack([map_coordinates(val[...,k],[i,j],order=3) for k in range(3)],axis=-1)
    p+=field*H(h0,0.,.097)[:,None,None]
    p[h>=start,-1]=p[h>=start,0]
    return p

def knee(p,foundation,h,s):
    """Let the bias settle between the lower thigh and upper calf.
    Measure allowance against a pressed panel, not against the wrinkles.
    The patella supports the front. Length is absorbed in the hollow
    behind the joint. Preserve the side seams, fly and shoe solve.
    """
    start=np.searchsorted(h,991.)
    end=np.searchsorted(h,1431.)
    sample=np.ix_(np.arange(start,end,2),np.arange(0,p.shape[1]-1,2))
    base=foundation[sample]
    posed=p[sample]
    th=np.arange(base.shape[1])[None,:]*(2.*pi/base.shape[1])
    flex=H(-np.sin(th),-.67,.96)
    y=base[...,2]-1199.+3.7*s
    hollow=G((y-1.31*s)/66.)
    tuck=.61+.39*H(-np.cos(th),.71,-.49)
    warp=.0011+.079*hollow*flex*tuck
    weft=(.0058+.011*hollow)*tuck
    # Pin the grain to the centre press just across the front of the
    # knee, with a wider release toward the calf on the hollow side.
    anchor=.0161+.017*H(np.sin(th),.18,1.)+.018*G(y/65.)
    memory=xyz(anchor,anchor,.0037+0.*y)
    gravity=.00077*np.ones_like(y)
    fall=posed+(posed-base)*(.117+.134*flex[...,None])*hollow[...,None]
    sim=shell(base,posed,fall,memory,None,gravity,knit=(warp,weft),woven=True,iterations=216)
    shift=np.pad(sim-posed,((0,0),(3,3),(0,0)),mode='wrap')
    i,j=np.broadcast_arrays(np.arange(end-start)[:,None]/2.,np.arange(p.shape[1])[None,:]/2.+3.)
    delta=np.stack([map_coordinates(shift[...,k],[i,j],order=3) for k in range(3)],axis=-1)
    p[start:end]+=delta*H(i,0.,4.)[...,None]*H(i,len(base)-1.,len(base)-4.)[...,None]
    p[start:end,-1]=p[start:end,0]

def settle_knit(p,pattern,warp,weft,first=0,open_piece=False):
    """Relax a millimetre-scale knitted panel between sewn edges.
    Keep the authored direction of the folds but let warp and weft
    exchange length under tension. The tape and thread follow later.
    """
    nr,nc=p.shape[:2]
    # Sample a lightweight regular grid and return displacement only.
    step=3 if open_piece else 2
    rows=np.r_[np.arange(first,nr-2,step),nr-1]
    cols=np.r_[np.arange(0,nc-2,step),nc-1] if open_piece else np.arange(0,nc,step)
    grab=np.ix_(rows,cols)
    base=pattern[grab]
    posed=p[grab]
    um,vm=warp[grab],weft[grab]
    inside=np.broadcast_to((um+vm)*0.+1.,um.shape)
    guide=posed+(posed-base)*(.162 if open_piece else .107)
    load=.0184 if open_piece else .0139
    memory=xyz(load*inside,load*inside,.0033*inside)
    # A double welt or a zip cannot shear as far as a free panel.
    if open_piece:
        x,d,h=np.moveaxis(posed,-1,0)
        facing=G((abs(x)-107.-.174*(h-449.))/13.)*H(h,443.,457.)*H(h,583.,563.)*H(d,5.,38.)
        memory+=facing[...,None]*.101
    q=shell(base,posed,guide,memory,None,inside*.00082,knit=(um,vm),opened=open_piece,iterations=186)
    # Indexed displacement, with periodic interpolation under the arm.
    vec=q-posed
    if not open_piece:
        vec=np.pad(vec,((0,0),(3,3),(0,0)),mode='wrap')
        u=np.arange(nc,dtype=float)/step+3.
    else:u=np.interp(np.arange(nc),cols,np.arange(len(cols)))
    v=np.interp(np.arange(nr),rows,np.arange(len(rows)))
    ij=np.broadcast_arrays(v[:,None],u[None,:])
    shift=np.stack([map_coordinates(vec[...,k],ij,order=3) for k in range(3)],axis=-1)
    p+=shift*H(v,.0,2.)[:,None,None]*H(v,len(rows)-1.,len(rows)-3.)[:,None,None]
