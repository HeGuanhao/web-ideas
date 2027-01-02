"""Relax a posed leather glove against its original flat and bent sections.

Local-global as-rigid-as-possible (ARAP) with moving contact targets.  Work
in millimetres, preserving the material metric independently of triangle
density.  Only the garment-fitting build needs SciPy.
"""
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu

def arap(p,t,target,stiffness,project=None,cycles=9):
    p=np.asarray(p,dtype='d')
    n=len(p)
    i,j,k=t.T
    i,j,k=np.r_[i,j,k],np.r_[j,k,i],np.r_[k,i,j]
    a,b=p[i]-p[k],p[j]-p[k]
    area=np.maximum(np.linalg.norm(np.cross(a,b),axis=1),1.e-6)
    cot=np.sum(a*b,axis=1)/area
    wn=np.clip(cot*.5,.024,3.8)
    mass=np.bincount(i,area/6.,minlength=n)
    # Spokes with boundary edges counted once. Do not use a negative
    # cotangent across the acute pieces of the fingertips.
    w=coo_matrix((wn,(i,j)),shape=(n,n)).tocsr()
    w=w+w.T
    edge=w.tocoo()
    i,j,wn=edge.row,edge.col,edge.data
    e=wn[:,None]*(p[i]-p[j])
    dip=np.repeat(np.arange(len(i)),3)
    row=(3*i[:,None]+np.arange(3)).ravel()
    spokes=coo_matrix((e.ravel(),(row,dip)),shape=(n*3,len(i))).tocsr()
    anchor=np.maximum(.12,mass)[:,None]*np.asarray(stiffness)[:,None]
    lu=splu((diags(w.sum(axis=1).A1+anchor[:,0])-w).tocsc(),permc_spec='MMD_AT_PLUS_A')
    q=target.copy()
    for _ in range(cycles):
        # Polar factors R map pattern tangent frames to the new frames.
        cov=(spokes@(q[i]-q[j])).reshape(n,3,3)
        u,_,vt=np.linalg.svd(cov)
        flip=np.linalg.det(u@vt)<0.
        u[flip,:,2]*=-1
        R=u@vt
        b=np.einsum('ij,ijk->ik',.5*e,R[i]+R[j])
        rhs=anchor*target
        for j0 in range(3):rhs[:,j0]+=np.bincount(i,b[:,j0],minlength=n)
        q=lu.solve(rhs)
        if project is not None:project(q)
    return q

def fitted(v,side,base):
    from pose import palm_space,ss,clearance,unit
    p=v['p'].astype(float)
    u,w,h=palm_space(p,side)
    length=ss(h,790.,826.)*ss(h,922.,878.)
    thumb=ss(-u,7.,26.)*ss(w,7.,32.)*ss(h,807.,854.)
    stiff=.026-.0253*length
    stiff+=.04*thumb+.23*ss(h,830.,793.)
    if side<0:
        def contact(q):
            d=clearance(q)
            q+=unit(d)*np.maximum(0.,16.29-np.linalg.norm(d,axis=1))[:,None]
    else:
        # The heel is planted. Protect the inside of the thumb socket.
        stiff+=.082*ss(u,-4.,-18.)*ss(h,863.,889.)
        def contact(q):pass
    # Counter the shear across the three welts before relaxing. The pull
    # comes from the cuff on the door, from the wrapped fingers at the rim.
    back=ss(u,0.,15.)*ss(h,795.,820.)*ss(h,908.,884.)
    target=base.copy()
    if side>0:
        stiff+=.018*back
    else:
        shift=back*np.clip(-.556*(w+6.)-2.84,-13.,12.)*ss(h,816.,862.)
        shift-=back*ss(-w,9.,26.)*ss(h,859.,818.)*4.2
        target+=shift[:,None]*np.array([-.081,.966,-.207])
    stiff+=.013*back
    result=arap(p,v['tri'],target,stiff,contact,11)
    # The leather has bending stiffness. Smooth the displacement, keeping
    # the seam relief that was already in the source surface.
    tri=v['tri']
    i=tri.ravel();j=tri[:,[1,2,0]].ravel()
    mat=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(p),len(p))).tocsr()
    mat=mat+mat.T
    mat=diags(1./np.maximum(1.,mat.sum(axis=1).A1))@mat
    slide=result-base
    for _ in range(19):slide+=.67*(mat@slide-slide)
    result=base+slide
    if side>0:
        result-=slide*ss(h,862.,905.)[:,None]
        # Keep the webs continuous as the five chains separate. A light
        # fairing of this junction also protects the rolled side of the
        # little finger when the first knuckle rises.
        weight=(ss(h,876.,896.)*ss(h,927.,914.)*ss(w,-55.,-40.)*.52)[:,None]
        for _ in range(16):result+=weight*(mat@result-result)
        from phalanges import sculpt
        result=sculpt(p,tri,v['Phalanges'],dorsal_line(result))
    if side<0:
        # An incompressible lining along the rim prevents a trapped fold
        # between the ball of the thumb and the wood. Retain this patch.
        keep=(1.-ss(np.linalg.norm(clearance(base),axis=1),18.5,29.0))*ss(h,815.,837.)*ss(h,920.,895.)
        keep=np.maximum(keep,ss(np.abs(w),20.,32.)*ss(u,19.,9.)*ss(h,810.,838.)*ss(h,910.,884.))
        result+=(base-result)*keep[:,None]
        contact(result)
        result=hand_back(grip_planes(result,u,h),tri)
    return result

def tape(objects,side):
    """Fit the two cotton tapes at a constant gauge on the posed sleeve.

    The armpit and the elbow must take up cloth, but the applied tapes
    cannot narrow with the sleeve radius. Resample the original guide,
    project onto the finished shell and carry each row of backstitches.
    """
    from pose import load,posed,unit,OUT,ss
    from scipy.ndimage import gaussian_filter1d
    from scipy.spatial import cKDTree
    import point_cloud_utils as pc
    tag='.L' if side>0 else '.R'
    shell=next(e for e in objects if 'sewn jacket'+tag in e['name'])
    strips=[e for e in objects if 'racing line'+tag in e['name'] and e['kind']=='MESH']
    p=posed(shell)
    t=load(shell)['tri'].astype('i')
    norm=pc.estimate_mesh_vertex_normals(p,t,weighting_type='area')
    def fit(q):
        shp=q.shape
        _,f,s=pc.closest_points_on_mesh(np.ascontiguousarray(q.reshape(-1,3)),p,t)
        def sample(field):return np.sum(field[t[f]]*s[:,:,None],axis=1).reshape(shp)
        return sample(p),unit(sample(norm))
    raw=[posed(e).reshape(-1,9,3) for e in strips]
    n=len(raw[0])
    j=np.arange(n,dtype=float)
    # Straighten the centre path in the tangent plane. Retain a little
    # bias over the shoulder instead of a sharp kink at the armhole seam.
    center=(raw[0][:,4]+raw[1][:,4])*.5
    a=gaussian_filter1d(center,10.7,axis=0,mode='nearest')
    b=gaussian_filter1d(center,2.1,axis=0,mode='nearest')
    mix=ss(j,0.,22.)*ss(j,242.,165.)
    center+=(a-center)*mix[:,None]+(b-center)*(1.-mix)[:,None]*ss(j,251.,232.)[:,None]*ss(j,1.,9.)[:,None]
    # Uniformly advance along the yoke. The last rows turn under the
    # ribbing. Prevent them from folding back over the last visible row.
    original=load(strips[0])['p'].reshape(-1,9,3)[:,4]
    parameter=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(original,axis=0),axis=1))]
    centreline=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))]
    material=parameter/parameter[-1]*.76+j/j[-1]*.24
    center=np.column_stack([np.interp(material*centreline[-1],centreline,x) for x in center.T])
    center,normal=fit(center)
    direction=unit(gaussian_filter1d(np.gradient(center,axis=0),2.8,axis=0))
    sidevec=unit(np.cross(direction,normal))
    if np.median(np.sum(sidevec*(raw[0][:,4]-raw[1][:,4]),axis=1))<0:sidevec*=-1.
    field=np.linspace(-1.,1.,9)
    spread=10.57+1.1*ss(j,126.,30.)
    for i,(e,x) in enumerate(zip(strips,raw)):
        orientation=np.sign(np.median(np.sum((x[:,-1]-x[:,0])*sidevec,axis=1)))
        dx=spread[:,None]*(1-2*i)+orientation*field[None,:]*5.6
        row,nn=fit(center[:,None,:]+dx[:,:,None]*sidevec[:,None,:])
        # Smooth curvature changes across the bias without detaching the
        # trim from its support. Correct the residual change in tape width.
        for _ in range(2):
            w=np.linalg.norm(row[:,0]-row[:,-1],axis=1)
            factor=np.clip(11.17/np.maximum(w,.1),.95,1.21)
            dx=(dx-dx[:,4:5])*factor[:,None]+dx[:,4:5]
            row,nn=fit(center[:,None,:]+dx[:,:,None]*sidevec[:,None,:])
        smooth=gaussian_filter1d(row,1.5,axis=0,mode='nearest')
        planar=smooth+nn*np.sum((row-smooth)*nn,axis=2)[:,:,None]
        row,nn=fit(.85*planar+.15*row)
        # The first few centimetres disappear *under* the collar seam.
        lift=.63+.14*(1.-field**4)[None,:]-.59*ss(j,10.,0.)[:,None]
        row+=lift[:,:,None]*nn
        # Fall just inside the rib. Tight longitudinal knots at the
        # gathered edge are spread over the last material centimetre.
        # Sew to the actual rib rather than trimming at a section index.
        cuff=next(o for o in objects if 'folded rib'+tag in o['name'])
        cp=posed(cuff)
        ch=load(cuff)['p'][:,2]
        along=unit(cp[ch>782].mean(0)-cp[ch<742].mean(0))
        # Wrap around the last convex fold. A straight chord cuts the
        # crown of the sleeve, reappearing as a little white triangle.
        origin=cp[ch<742].mean(0)
        tail=row[-11]-origin
        reach=tail@along
        ray=unit(tail-reach[:,None]*along)
        v=np.linspace(0.,1.,11)[1:,None]
        z=reach[None,:]*(1.-v)+v*5.8
        r=40.-7.35*ss(v,.56,1.)
        guide=origin+along*z[:,:,None]+ray[None,:,:]*r[:,:,None]
        end,normal=fit(guide)
        nn[-10:]=normal
        row[-10:]=end+normal*(lift[-10:]-.19*ss(v,.68,1.))[:,:,None]
        np.save(OUT/(e['key']+'.npy'),row.reshape(-1,3).astype('f'))
        for k in [1,2]:
            thread=objects[int(e['key'])+k]
            assert 'Sewn' in thread['name'] and thread['kind']=='CURVES'
            q=load(thread)['p']
            edge=load(e)['p'].reshape(-1,9,3)[:,0 if k==1 else -1]
            close=cKDTree((edge[1:]+edge[:-1])*.5).query(q)[1]
            vec=edge[close+1]-edge[close]
            u=(vec*(q-edge[close])).sum(1)/np.maximum((vec*vec).sum(1),1e-7)
            u=np.clip(u,-.5,1.5)
            pick=1 if k==1 else -2
            chain=row[:,pick]+nn[:,pick]*.13
            index=np.interp(parameter[close]+(parameter[close+1]-parameter[close])*u,material*parameter[-1],j)
            out=np.column_stack([np.interp(index,j,x) for x in chain.T])
            np.save(OUT/(thread['key']+'.npy'),out.astype('f'))

def dorsal_line(q):
    """Carry the convex back of each metacarpal through its proximal ray.
    Cross-fade by lane at the web. Both the palmar pad and the back follow
    the same adjustment, preserving glove thickness and the seam relief.
    """
    from pose import ss,curve
    x,d,h=q.T
    # Positive values lower the ray. The old centre paths had a dip where
    # the relaxed fingers transitioned to the four elevated sections.
    profiles=[
      [(312,0),(321,-1.9),(331,-5.2),(341,-7.6),(347,-6.24),(354,-3.05),(365,0)],
      [(326,0),(335,-1.75),(345,-3.62),(355,-5.77),(361,-5.85),(369,-2.65),
       (378,-1.28),(389,0)],
      [(332,0),(343,-2.12),(352,-4.86),(363,-6.37),(368,-5.28),(375,-1.74),
       (382,.32),(389,.49),(400,0)],
      [(332,0),(343,-1.6),(352,-3.52),(362,-4.59),(369,-4.19),(376,-1.55),
       (386,.18),(393,0)]]
    centers=np.array([482.,464.,444.7,420.7])
    dist=x[:,None]-(d[:,None]-334.)*np.array([.338,.283,.192,.193])-centers
    mix=np.exp(-.5*(dist/7.8)**2)
    mix/=np.maximum(1.e-8,mix.sum(1))[:,None]
    lift=np.column_stack([curve(d,p)[:,0] for p in profiles])
    # The opposed thumb does not follow the index.
    q[:,2]+=(mix*lift).sum(1)*ss(x,405.,414.)
    return q

def grip_planes(q,u,h):
    """Re-cut the four finger backs around the steering wheel.

    The pads follow the wood. On the opposite side of the glove the bones
    read as nearly straight chords, turning at separate PIP and DIP joints.
    Profiles are corrections in mm to the fitted shell, measured around the
    local wheel section. Carry the same displacement to the seams after fit.
    """
    from pose import WHEEL,AXLE,UP,clearance,unit,ss,curve
    delta=q-WHEEL
    axial=delta@AXLE
    flat=delta-axial[:,None]*AXLE
    normal=clearance(q)
    rho=np.linalg.norm(normal,axis=1)
    g=np.degrees(np.arctan2(axial,np.linalg.norm(flat,axis=1)-190.))
    g[g<-118.]+=360.
    lane=np.degrees(np.arctan2(delta[:,0],delta@UP))
    centers=np.array([-48.4,-42.5,-36.6,-30.5])
    mix=np.exp(-.5*((lane[:,None]-centers)/1.46)**2)
    mix/=np.maximum(mix.sum(1),1.e-10)[:,None]
    # Expose the short finger's turn first, then the longer rays. Offset
    # adjacent bends to keep their crests from reading as a single bar.
    dorsal=[
      [(-47,0),(-30,.4),(-17,-1.45),(-3,-2.83),(8,-1.82),(22,.83),(29,2.28),
       (34,2.74),(39,2.23),(51,-.46),(61,-.75),(73,.05),(82,.74),
       (87,.92),(97,-.19),(112,-2.75),(129,-4.04),(147,-3.28)],
      [(-44,0),(-26,1.65),(-14,.24),(-2,-1.5),(14,-3.09),(26,-2.16),
       (37,1.65),(44,4.38),(48,4.85),(53,3.85),(65,-.74),(79,-3.35),
       (97,-1.13),(107,1.96),(113,2.52),(120,1.82),(138,-.54),
       (154,-1.16),(166,.27),(177,.17)],
      [(-48,0),(-29,.84),(-13,-.76),(6,-1.95),(19,-2.83),(33,-1.79),
       (46,2.69),(52,4.42),(56,4.76),(64,2.46),(82,-2.02),(94,-2.58),
       (110,-.26),(121,1.58),(126,1.93),(136,.39),(151,-1.7),
       (169,-2.36),(182,-.62),(195,-.27)],
      [(-46,0),(-32,1.25),(-15,-.38),(1,-1.34),(14,-.32),(30,1.93),
       (40,4.28),(46,4.68),(52,3.64),(66,1.06),(78,-.56),(91,-.07),
       (104,1.73),(112,2.52),(119,1.85),(133,-.72),(147,-1.42),(166,-.84)]]
    pads=[
      [(-32,0),(2,-2.4),(17,-3.26),(37,-.76),(58,-4.72),(74,-3.0),
       (86,-2.75),(103,-4.01),(124,-5.71),(142,-2.7)],
      [(-30,0),(3,-2.05),(27,-6.73),(41,-4.61),(54,-2.86),(73,-4.8),
       (95,-3.73),(119,-.86),(141,0),(162,0)],
      [(-30,0),(3,-1.13),(29,-5.23),(50,-2.51),(66,-.06),(84,-1.93),
       (102,-2.26),(131,-1.57),(152,-3.07),(177,-2.65),(193,-1.2)],
      [(-25,0),(16,-.36),(48,.21),(75,-.48),(94,-1.47),
       (112,-.54),(137,-2.23),(155,-2.46),(169,-1.42)]]
    def read(rows):
        return (mix*np.column_stack([curve(g,r)[:,0] for r in rows])).sum(1)
    skin=ss(rho,20.,35.)
    delta=read(pads)*(1.-skin)+read(dorsal)*skin
    # The leather bridges each bone and makes two short compression
    # creases around its flanks. Keep the back taut across the joint.
    hinge=mix@np.array([34.,48.,56.,46.])
    joint=g-hinge
    side=(lane-mix@centers)*np.pi/180.*(190.+rho*np.cos(np.radians(g)))
    flank=ss(np.abs(side),2.,7.)*ss(rho,18.,28.)
    def gauss(z):return np.exp(-z*z)
    band=joint+.38*side
    pinch=gauss((band+14.)/3.5)+.56*gauss((band+20.)/2.82)
    pinch+=.49*gauss((band-16.)/3.3)
    bridge=gauss((band+10.)/4.)+.5*gauss((band+17.)/2.75)
    delta+=.55*flank*(.55*bridge-pinch)
    # Preserve a little squared-off fullness across the tendons while
    # narrowing each shaft on approach to its knuckle.
    delta+=.48*gauss(joint/8.6)*flank
    # Keep the thumb saddle unchanged. Pull the shorter digits in to touch
    # the wheel and let the distal pads turn under its lower edge.
    fade=ss(h,851.,876.)*ss(u,-27.,-20.)
    turn=ss(g,55.,133.)*(mix@np.array([9.3,1.5,0.,3.1]))*fade
    # The production walnut mesh has an outer radius just below
    # 15 mm. Preserve clearance for skin, stitches and mesh reduction.
    r=rho+delta*fade
    seat=1.18+.19*mix[:,0]
    r-=seat*ss(r,26.,17.2)
    radius=15.26+.5*(r-15.26+np.hypot(r-15.26,.24))
    angle=np.radians(g+turn)
    axle_dir=unit(flat)
    # A slight convergence of the distal fingers improves opposition and
    # reveals the short distal segment from across the cabin.
    roll=ss(g,35.,104.)*(mix@np.array([-.87,-.58,-.29,0.]))
    roll*=ss(g,203.,146.)
    girth=.54*gauss(joint/9.5)-1.09*gauss((joint+22.)/15.)-.37*gauss((joint-24.)/10.)
    girth-=pinch*.57
    girth+=mix[:,0]*(1.36*gauss((joint+21.)/16.)-1.07*gauss((joint-1.)/10.)+
                      .37*gauss((joint-20.)/15.))
    girth-=mix[:,1]*.49*gauss((joint+4.)/14.)
    offset=fade*(np.radians(roll)+(girth*flank*np.tanh(.21*side))/211.)
    tangent=np.cross(AXLE,axle_dir)
    bend=axle_dir*np.cos(offset)[:,None]-tangent*np.sin(offset)[:,None]
    return WHEEL+(190.+radius*np.cos(angle))[:,None]*bend+(radius*np.sin(angle))[:,None]*AXLE

def hand_back(q,tri):
    """Lay the hide between the wrist strap and the knuckles.

    Resolve the broad surface in the oblique frame of the metacarpals.
    It is nearly ruled along the length, with a small transverse crown.
    Fade into the existing rounded sides before the thumb and palm.
    """
    from pose import ss,unit,fair_patch,clearance
    origin=np.array([-142.221,352.632,111.396])
    up=unit(np.array([-.405,-.552,-.728]))
    across=unit(np.array([.914,-.266,-.307]))
    along=np.cross(across,up)
    across=np.cross(up,along)
    t,b,h=((q-origin)@np.column_stack([along,across,up])).T
    # The first edge is covered by the cuff. The other releases at the
    # four metacarpal heads, before the bends that wrap around the wood.
    free=ss(t,-21.,-4.3)*ss(t,44.,24.)*ss(h,-19.,-4.7)*ss(np.abs(b),40.,22.)
    y=b+.37-.075*t
    height=.57+.029*t-.00494*y*y-.00000226*y**4
    difference=np.clip(height-h,-5.65,4.25)
    panel=q+(.907*free*difference)[:,None]*up
    # Round the two edges and the transition into the wrist. Do not soften
    # the finger hinges or disturb the contact patch inside the thumb.
    zone=ss(t,-23.,-8.)*ss(t,46.,31.)*ss(h,-23.,-8.)
    zone*=ss(np.linalg.norm(clearance(q),axis=1),17.6,23.5)
    return fair_patch(panel,tri,zone,12.5,.93)
