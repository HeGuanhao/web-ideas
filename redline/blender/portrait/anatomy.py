"""Fine head retake. Lid topology is part of the face, never a separate strip.
All distances in millimetres. The sculpt is resampled only after the jaw pass.
"""
import bpy, os
import numpy as np
from cranium import H,G,B,spline

def mandible(q,m):
    x,d,z=q.copy().T
    a=np.abs(x)
    s=np.sign(x)
    # Refill the buccal plane between the cheekbone and the masseter. At a
    # three-quarter view the surface of the far cheek is the facial contour.
    pad=G((a-53.)/15.7)*G((z+55.)/19.)*B(d,52.,75.,17.,18.)
    q[:,0]+=s*pad*2.85
    q[:,1]+=pad*2.20
    q[:,1]+=1.46*G((a-45.)/17.8)*G((z+55.)/22.)*B(d,71.,88.,15.,18.)
    q[:,0]+=s*.75*G((a-49.)/15.)*G((z+63.)/16.)*B(d,48.,80.,13.,13.)
    modiolus=G((a-29.85)/8.85)*G((z+67.41)/10.91)*H(d,76.,95.)
    q[:,1]+=1.31*modiolus+.61*G((a-35.)/12.66)*G((z+68.)/19.)*H(d,79,95)
    q[:,1]+=.27*G((a-24.8)/4.)*G((z+67.3)/3.4)*H(d,92.,100.)
    # Soften the hard diagonal under the ear. Keep the mandibular angle
    # palpable, then turn it continuously under the chin pad.
    border=z+81.+.40*(d-22.)
    edge=H(a,18.,39.)*B(d,25.,70.,14.,17.)
    q[:,0]+=s*edge*(-1.31*G((border-2.4)/8.3)+1.13*G((border+9.)/9.9))
    q[:,2]+=edge*1.62*G(border/9.1)
    q[:,0]-=s*1.16*G((a-56.)/9.)*G((z+76.)/8.67)*B(d,27.,54.,14.,14.)
    q[:,1]+=.84*G((a-47.)/15.)*G((z+71.)/14.)*H(d,44,64)
    q[:,1]+=.75*G((a-16.)/11.6)*G((z+96.)/10.)*H(d,72,98)
    q[:,1]-=.62*G(a/10.1)*G((z+99.)/7.)*H(d,87,103)
    q[:,2]+=H(d,72.,92.)*G((z+107.)/7.)*(.79*G(a/8.26)-1.18*G((a-16.)/8.22))
    # Low-frequency smoothing across the border, limited to the face.
    mask=H(d,6.,24.)*H(z,-119.,-106.)*H(z,-34.,-59.)
    mask*=H(a,14,38)+.65*H(a,38,14)*H(z,-85,-104)
    mask*=1.-.95*G((a-22.)/14.)*G((z+66.)/12.)
    weight=np.clip(.67*mask,0.,.70)
    ed=np.empty(len(m.edges)*2,dtype='i')
    m.edges.foreach_get('vertices',ed)
    ed=ed.reshape(-1,2)
    ed=ed[(weight[ed[:,0]]>.001)|(weight[ed[:,1]]>.001)]
    i,j=np.concatenate([ed,ed[:,::-1]]).T
    ids=np.unique(i)
    count=np.bincount(i,minlength=len(q))
    tmp=np.empty_like(q)
    for k in range(11):
        tmp[ids]=0.
        np.add.at(tmp,i,q[j])
        q[ids]+=(tmp[ids]/count[ids,None]-q[ids])*weight[ids,None]
    mentalis(q)
    throat(q,m)
    return q

def mentalis(q):
    """Round the labiomental turn. Preserve the lip seam and the chin tip."""
    x,d,z=q.copy().T
    a=np.abs(x)
    # Landmarks on the visible surface. Blend the whole section, rather
    # than pushing one point up under the lip and making a second ledge.
    t=-z
    mid=spline(t,[(68.,110.6),(70.,112.19),(71.5,112.93),(73.5,113.26),
            (75.,112.72),(76.8,111.12),(78.3,109.81),(80.,108.91),
            (82.,108.47),(84.,108.36),(87.,108.50),(90.5,108.66),
            (93.,108.45),(96.,107.67),(99.,106.43)])
    side=spline(t,[(68.,108.82),(70.,109.79),(72.,110.1),(74.,109.76),
            (76.,108.66),(78.,107.61),(80.,106.89),(82.,106.32),
            (84.,105.97),(87.,105.78),(90.,105.79),(93.,105.29),
            (96.,104.14),(99.,102.69)])
    target=mid-(mid-side)*(a/14.)**2.12
    env=H(t,70.,75.1)*H(t,98.31,91.41)*H(a,23.6,12.54)
    env*=H(d,100-.012*a*a,105.-.012*a*a)
    q[:,1]+=(target-d)*.933*env
    q[:,1]+=.64*G((a-18.78)/6.01)*G((t-85.56)/7.72)*H(d,78,98)

def creases(q,tint):
    x,d,z=q.copy().T
    a=np.abs(x)
    use=(a>13.)&(a<55.)&(z>-23.)&(z<17.)&(d>64.)
    a=a[use];d=d[use];z=z[use];s=np.sign(x[use])
    # Measured from the lower palpebral rim before the final canthal warp.
    low=spline(a,[(15,-2.1),(17,-3.1),(18,-3.99),(20,-4.60),(22,-4.72),
           (25,-4.86),(28,-5.),(31,-5.02),(34,-4.83),(37,-4.39),(40,-3.66),
           (43,-2.55),(45,-1.56),(47,.23),(49,1.14),(52,2.14)])
    face=H(d,68,89.-.29*(a-20))
    # Lower pretarsal orbicularis. Narrow at the punctum, full at the pupil
    # and pinching out well before the temple. No dark painted underline.
    v=low-z
    w=H(a,19.32,26.46)*H(a,47.96,41.1)*face
    f=G((a-34.61)/10.88)
    y=v-(1.29+1.02*f+.06*s)
    volume=G(y/(1.53+.564*f))
    channel=G((y-2.66)/1.6)
    lift=.687+.313*f
    roll=w*H(v,.16,1.12)*lift*(.411*volume-.047*channel-.035*G((v-.83)/.55))
    roll+=.089*w*G((v-7.29)/3.6)
    q[use,1]+=roll
    tint[use]+=.046*channel*w-.063*w*volume+.081*w*G((v-.74)/.79)
    return q,tint

def refine_lids(head):
    # Retain a quad shell and the original UV set across the additional loop
    # density used for the shallow skin fold and inner lid return.
    bpy.context.view_layer.objects.active=head
    head.select_set(True)
    bpy.ops.object.modifier_apply(modifier=head.modifiers[0].name)
    head.select_set(False)
    m=head.data
    co=np.empty(len(m.vertices)*3,dtype='f')
    m.vertices.foreach_get('co',co)
    p=co.reshape(-1,3)*[1000.,-1000.,1000.]
    tint=np.empty(len(p),dtype='f')
    at=m.attributes['Clay concentration']
    at.data.foreach_get('value',tint)
    p,tint=creases(p,tint)
    p=aperture(p)
    ease_canthi(p,m)
    upper_return(p,tint)
    feather(p,m)
    caruncle(p,m)
    proportions(p)
    x,d,z=p.T
    a=np.abs(x)
    # Soft pigmentation on the living rim and the medial canthus.
    upper=spline(a,[(14,-3.07),(18,-.83),(21,.81),(25,2.23),(32,2.84),
                    (38,2.71),(42,2.2),(46,1.47),(50,1.74)])
    outer=H(a,14.4,20.1)*H(a,51.,44.)*H(d,71.,92.-.24*(a-20))
    lower=spline(a,[(15.6,-3.6),(18.8,-2.21),(24,-2.6),(31,-3.28),(36,-2.99),(41,-1.7),(45,.65)])
    tint+=.46*G((z-lower+.45)/1.239)*outer
    tint+=.11*G((z-lower+1.54)/1.86)*outer
    tint+=.432*G((z-upper-.42)/1.61)*outer
    tint+=.478*G((z-upper-1.41)/3.32)*outer
    tint+=.42*G((a-17.62)/3.57)*G((z+2.01)/1.66)*H(d,87.,94.)
    tint+=.29*G((a-44.92)/4.34)*G((z-.71)/2.44)*H(d,78.,89.)
    m.vertices.foreach_set('co',(p*[.001,-.001,.001]).astype('f').ravel())
    at.data.foreach_set('value',tint)
    m.update()
    sub=head.modifiers.new('Polish   /   Catmull-Clark','SUBSURF')
    sub.levels=1;sub.render_levels=1;sub.show_only_control_edges=True
    return head

# Retarget the entire palpebral return, with the inside of the globe as a
# depth reference. The external canthus is distinct from the end of the lashes.
PUPIL_Z=1.18
def ocular(x,z):
    from cranium import globe
    a=np.abs(x)
    h=np.sign(x)*(a+1.85*H(a,35.,46.5)-1.59*H(a,27.,17.3))
    return globe(h,z-PUPIL_Z-.48)

def aperture(q):
    from cranium import globe
    x,d,z=q.copy().T
    a=np.abs(x)
    use=(a>3.)&(a<64.)&(z>-25.)&(z<19.)&(d>57.)
    u=a[use];v=z[use];depth=d[use];s=np.sign(x[use])
    # The lower margin is lifted most at the inner corner. The upper one
    # flattens above the pupil and returns to a narrower outer commissure.
    nom=spline(u,[(6,-4.2),(12,-4.36),(15,-3.34),(17,-2.64),(19,-2.24),
                  (22,-1.92),(25,-1.6),(31,-1.23),(37,-.77),(42,-.18),
                  (45,.41),(47,.98),(49,1.28),(56,1.54)])
    span=spline(u,[(6,1.7),(13,1.42),(16,1.49),(18,1.55),(21,2.72),(24,3.22),
                   (27,3.63),(31,3.79),(35,3.72),(40,3.39),(43,2.65),
                   (45,2.),(47,.86),(49,1.04),(55,1.73)])
    shift=spline(u,[(3,0),(7,.58),(12,2.41),(16,2.13),(19,1.61),(22,1.14),
                    (26,.58),(31,.18),(35,-.23),(41,-.94),(45,-1.62),
                    (48,-2.29),(51,-2.14),(57,-.43),(63,0.)])
    upper=spline(u,[(6,0.),(12,1.35),(15,1.18),(18,1.08),(21,.79),(25,.484),
                    (28,.33),(31,.21),(34,.088),(37,-.235),(40,-.483),(43,-.55),
                    (45,-.68),(46.7,-.36),(48.16,.137),(53,.13),(60,0.)])
    lower=spline(u,[(6,0.),(13,1.36),(15,1.73),(18,1.87),(20,2.34),(22,2.29),
                    (25,2.01),(28,1.83),(31,1.70),(34,1.57),(37,1.49),(40,1.49),
                    (43,1.42),(45,1.25),(46.7,.63),(48.16,.137),(53,.13),(60,0.)])
    upper+=s*.044*G((u-39.)/7.2)
    # A monotone ramp preserves the edge loop order at the shallow tips.
    t=np.clip(.5+.5*(v-nom)/span,0.,1.)
    t=.72*t+.28*t*t*(3.-2.*t)
    depthmask=H(depth,59.,81.)
    region=depthmask*H(u,3.,9.)*H(u,62.,52.)*H(v,17.,5.7)*H(v,-24.,-7.5)
    xn=u+region*shift
    zn=v+region*(upper*t+lower*(1.-t))
    dist=np.maximum(0.,np.abs(v-nom)-span)
    fit=H(dist,9.,1.1)*H(u,8.1,14.6)*H(u,56.,47.1)
    # Seat the thin rims on the sclera without shearing the brow or cheek.
    dn=depth+np.clip(ocular(xn,zn)-globe(u,v),-4.,4.)*region*fit
    # The superior temporal fat pad and zygomatic plane join the eyelid
    # smoothly. Do not carry the canthal extension up into the brow arch.
    dn+=.54*G((xn-48.1)/6.6)*G((zn+2.8)/5.9)*depthmask
    dn+=.438*G((xn-18.86)/3.68)*G((zn+7.90)/3.52)*depthmask
    q[use]=np.stack([s*xn,dn,zn],1)
    return q

def ease_canthi(q,mesh):
    """End the crease in a soft turn before the temple, retaining the lid rim."""
    x,d,z=q.T
    a=np.abs(x)
    extent=H(d,71.,87.)
    o=G((a-45.8)/4.49)*G((z-5.63)/3.3)*H(z,2.,3.9)
    i=G((a-19.)/4.)*G((z-3.51)/2.3)*H(z,.9,2.69)
    w=extent*(.73*o+.39*i)
    e=np.empty(len(mesh.edges)*2,dtype='i')
    mesh.edges.foreach_get('vertices',e)
    f=e.reshape(-1,2)
    f=f[(w[f[:,0]]>.003)|(w[f[:,1]]>.003)]
    a,b=np.concatenate([f,f[:,::-1]]).T
    ids=np.unique(a)
    n=np.bincount(a)
    tmp=np.empty(len(x))
    for _ in range(15):
        tmp[ids]=0.
        np.add.at(tmp,a,d[b])
        d[ids]+=(tmp[ids]/n[ids]-d[ids])*w[ids]

def caruncle(p,mesh):
    """Raise the medial lacrimal pad directly from the inner eyelid return.

    A single continuous shell keeps its edges soft in a grazing view. The
    surface attribute controls wetness only, and follows the same UV loops.
    """
    x,d,z=p.T
    a=np.abs(x)
    mask=H(d,89.,93.6)*H(a,15.36,17.14)*H(a,20.28,18.43)
    delta=z-spline(a,[(15.,-3.2),(16.,-2.86),(17.3,-2.41),(18.1,-2.21),
                      (18.9,-1.93),(19.45,-1.64),(20.4,-1.37)])
    w=.455+.285*G((a-17.67)/.72)+.338*G((a-18.94)/.36)
    body=mask*G(delta/w)
    d+=body*(.58+.31*G((a-17.49)/.61)+.30*G((a-18.92)/.44))
    d-=mask*.11*G((delta-.84)/.315)
    fluid=mask*G(delta/(w+.34))
    attr=mesh.attributes.new('Lacrimal recess','FLOAT','POINT')
    attr.data.foreach_set('value',fluid.astype('f'))

def upper_return(q,tint):
    """Sculpt the upper pretarsal plate and its single crease as one profile.

    Both are measured from the *retargeted* aperture. The medial tip turns
    down into the lash root instead of meeting another fold on the bridge.
    Blend only the exterior envelope. Leave the hidden return untouched.
    """
    x,d,z=q.T
    a=np.abs(x)
    use=(a>15)&(a<50)&(z>-3.)&(z<13.)&(d>82.)
    a=a[use];s=np.sign(x[use]);d=d[use];z=z[use]
    rim=spline(a,[(16,-2.35),(18.7,-1.21),(19.5,-.18),(20.,.17),(21.,.7),
                   (22.,1.13),(24.,1.77),(26.,2.23),(28.,2.51),(31.,2.72),
                   (34.,2.8),(37.,2.65),(40.,2.33),(42.,2.05),(44.,1.61),
                   (45.,1.21),(46.,1.09),(49.,1.27)])
    r=z-rim
    # Exterior envelopes at 1 and 6 mm above the living edge.
    margin=spline(a,[(17.,96.85),(19.,96.96),(19.5,97.77),(20.,98.07),
        (21.,98.61),(22.,99.10),(23.,99.5),(25.,100.1),(27.,100.61),(29.,101.),
        (31.,101.18),(33.,101.08),(35.,100.69),(37.,100.03),(39.,99.14),
        (41.,97.95),(43.,96.35),(44.,95.41),(45.,94.03),(46.,92.87),(49.,90.01)])
    upper=spline(a,[(17.,101.04),(19.,101.96),(20.,102.41),(22.,103.16),
        (24.,103.51),(26.,103.35),(28.,103.28),(30.,103.10),(32.,102.98),
        (34.,102.64),(36.,102.19),(38.,101.59),(40.,100.70),(42.,99.49),
        (44.,98.03),(45.,96.94),(46.,96.00),(49.,93.31)])
    height=spline(a,[(17.,.5),(19.,1.29),(21.,1.48),(23.,1.55),(25.,1.68),
              (28.,1.92),(32.,2.14),(36.,2.22),(41.,2.15),(44.,2.04),
              (46.,2.17),(49.,2.37)])
    height+=s*.045*G((a-35.)/8.)
    h=r-height
    mask=H(a,17.35,20.45)*H(a,49.,44.25)*H(r,.27,1.12)*H(r,7.93,4.63)
    mask*=H(d,margin-2.05,margin-.67)
    # Two smooth tangents meet under the overhanging fold. The visual width
    # of the lid tapers to almost nothing inside and above the inner corner.
    slope=.165+.201*H(a,28.,19.6)+.169*H(a,37.,46.)
    broad=H(r,height-.24,5.93)*(upper-margin-5.*slope)
    intensity=H(a,17.94,23.74)*H(a,46.5,40.53)
    cup=G((h+.025)/.531)
    target=margin+slope*(r-1.)+broad
    target+=intensity*(.042*G((h+.80)/.74)-.271*cup+.188*G((h-1.34)/1.23))
    q[use,1]+=(target-d)*mask*.985
    tint[use]+=intensity*.463*cup*mask

def feather(q,me):
    """Relax the two ends where the tarsal plate merges into the orbital fat."""
    x,d,z=q.T
    a=np.abs(x)
    m=G((a-18.91)/4.72)*G((z-3.02)/3.02)*H(z,-.12,1.67)
    t=G((a-45.41)/4.06)*G((z-5.2)/2.99)*H(z,1.94,3.46)
    weights=.676*(m+.74*t)*H(d,83.,95.-.27*(a-20))
    ed=np.empty(len(me.edges)*2,dtype='i')
    me.edges.foreach_get('vertices',ed)
    ed=ed.reshape(-1,2)
    ed=ed[(weights[ed[:,0]]>.001)|(weights[ed[:,1]]>.001)]
    i,j=np.concatenate([ed,ed[:,::-1]]).T
    ids=np.unique(i)
    count=np.bincount(i)
    tmp=np.empty(len(q))
    for _ in range(21):
        tmp[ids]=0.
        np.add.at(tmp,i,d[j])
        d[ids]+=(tmp[ids]/count[ids]-d[ids])*weights[ids]

def throat(q,mesh):
    """Ease the submental corner without rounding off the jaw angle."""
    x,d,z=q.T
    focus=64.-.025*x*x
    w=.77*G(x/24.5)*G((d-focus)/12.7)*G((z+108.)/11.09)
    ed=np.empty(len(mesh.edges)*2,dtype='i')
    mesh.edges.foreach_get('vertices',ed)
    ed=ed.reshape(-1,2)
    ed=ed[(w[ed[:,0]]>.002)|(w[ed[:,1]]>.002)]
    i,j=np.concatenate([ed,ed[:,::-1]]).T
    ids=np.unique(i)
    count=np.bincount(i)
    buf=np.empty_like(q[:,1:])
    for k in range(16):
        buf[ids]=0.
        np.add.at(buf,i,q[j,1:])
        q[ids,1:]+=(buf[ids]/count[ids,None]-q[ids,1:])*w[ids,None]

def proportions(q):
    """Length edit below the orbit, in mm. Carry the chin into the throat.

    Preserve all transverse measurements and the lid, optical and hair fits.
    The alae and both lips move as units to avoid stretching their profiles.
    """
    x,d,z=q.T
    rise=1.22*H(z,-13.5,-39.5)+.59*H(z,-48.,-60.)
    rise+=1.58*H(z,-76.,-102.)
    forward=H(d,7.,67.)*H(z,-153.,-111.)
    q[:,2]-=rise*forward

# 0 reproduces the longer eye before the four-plane adjustment. 0.25 is the
# current subtle option. Rerun archive.py to refit all dependent surfaces.
LID_BIAS = float(os.getenv('REDLINE_LID_BIAS', '.25'))
if not 0. <= LID_BIAS <= 1.:
    raise ValueError('REDLINE_LID_BIAS should be between 0 and 1')

def widen(p):
    """Resize both eyes about their visual axes. Coordinates in millimetres.

    Keep the circular iris, the tilt and the cant of the outer lid. The
    temporal side opens appreciably more than the nasal side. Ease the
    offset back to zero in advance of the brow, temple and cheek mark.
    """
    a,d,z=p[:,0].copy(),p[:,1],p[:,2].copy()
    x=np.abs(a)
    domain=H(x,7.,14.)*H(x,58.,47.)*H(z,11.,6.41)*H(z,-10.4,-5.45)*H(d,62.,82.)
    u=x-30.99
    # In the centre the x and z scales are identical, so the iris stays round.
    lateral=.048*u+.047*np.maximum(u-6.,0.)*H(u,5.,11.)
    lateral+=.041*np.maximum(-u-7.,0.)*H(u,-6.,-11.)
    p[:,0]+=np.sign(a)*domain*lateral
    center=spline(x,[(14.,-2.63),(18.,-1.81),(22.,-.68),(26.,-.26),
                     (32.,-.26),(38.,-.26),(42.,.72),(46.,1.12),(55.,1.36)])
    p[:,2]+=domain*((z-center)*.048-.058+.083*H(x,34.,44.))
    return p

def fit_gaze(head,eyes):
    """Move the socket, cornea, vessels and hairs in one space, once."""
    for ob in [head,*eyes.all_objects]:
        m=ob.data
        if ob.type=='MESH':
            buf,prop=m.vertices,'co'
        elif ob.type=='CURVES':
            buf,prop=m.attributes['position'].data,'vector'
        else:
            continue
        co=np.empty(len(buf)*3,dtype='f')
        buf.foreach_get(prop,co)
        p=co.reshape(-1,3)*[1000.,-1000.,1000.]
        widen(p)
        if ob==head or ob.name.startswith(('Lash line','Meniscus','Tear film','Tapered lashes')):
            aperture_planes(p)
        if ob==head:
            pretarsal(p)
            brow_ridge(p)
        buf.foreach_set(prop,(p*[.001,-.001,.001]).astype('f').ravel())
        if ob.type=='MESH':m.update()
        else:m.update_tag()
    head['palpebral scale']=1.048
    head['lid bias']=LID_BIAS

def aperture_planes(p):
    """Soften the arc into four flowing segments, after the size edit.

    Bring the upper medial turn forward and delay the lower lateral turn
    until the far side of the iris. Keep the globe itself perfectly still.
    The supporting tissue and margins slide along the ocular envelope.
    """
    x,d,z=p.T
    a=np.abs(x)
    use=(a>14.3)&(a<50.)&(d>70.)&(z>-13.)&(z<10.4)
    a=a[use];d=d[use];z=z[use]
    # Depth samples at the open rim of the previously fitted eye.
    mid=spline(a,[(15,-2.78),(18.8,-1.26),(21,-.74),(26,-.40),(32,-.33),
                  (37,-.14),(40,.12),(43,.56),(45,.82),(46,1.22)])
    r=spline(a,[(15,.39),(19,.84),(21,1.61),(25,2.54),(29,3.05),
                (33,3.17),(36,3.),(40,2.32),(43,1.5),(45,.84),(46,.25)])
    top=spline(a,[(14.,0.),(17.,-.092),(19.4,-.125),(21.,-.112),
                  (22.4,-.012),(24.,.152),(25.42,.238),(27.,.177),
                  (29.6,.058),(32.,-.018),(35.,.015),(38.,.147),
                  (41.4,.233),(44.,.139),(45.73,.012),(48.,0.)])
    bottom=spline(a,[(14.,0.),(17.,-.084),(19.,-.151),(20.8,-.20),
                  (23.,-.092),(25.7,.073),(28.,.142),(31.,.072),
                  (33.,-.055),(35.,-.305),(36.7,-.510),(37.9,-.546),
                  (39.7,-.382),(42.,-.233),(44.,-.128),(45.7,.0),(48.,0.)])
    t=H((z-mid)/r,-.79,.81)
    spread=H(np.abs(z-mid)-r,8.04,2.12)
    w=H(a,14.5,17.8)*H(a,47.6,45.)*H(d,70.,84.)*spread
    # Only a quarter of the contour study survives the review. Hold the
    # crease and the lower roll in place, easing out at the edge of the lid.
    w*=H(np.abs(z-mid)-r,1.68,.31)
    dz=LID_BIAS*w*(t*top+(1.-t)*bottom)
    p[use,2]+=dz
    # Compensate for the depth change as the lid moves around the sclera.
    base=30.99+(a-30.99)/1.048
    p[use,1]+=(ocular(base,z+dz)-ocular(base,z))*H(d,70.,84.)

def pretarsal(p):
    """Feather at the punctum, then widen out under the temporal limbus.

    This passes along the actual lower margin after the aperture fit, keeps
    the wet edge still, and turns in before the cheek mark. No painted line.
    """
    x,d,z=p.T
    a=np.abs(x)
    use=(a>17.)&(a<48.)&(z>-16.)&(z<.5)&(d>74.)
    a=a[use];d=d[use];z=z[use]
    lower=spline(a,[(18.8,-1.81),(20.,-2.47),(21.,-2.42),(23.,-2.66),
        (25.,-2.96),(27.,-3.23),(29.,-3.38),(31.,-3.50),(33.,-3.53),
        (35.,-3.44),(37.,-3.14),(39.,-2.63),(41.,-1.91),(43.,-1.01),
        (44.,-.50),(45.,-.05),(46.,1.16)])
    r=lower-z
    mask=H(d,74.,94.-.315*(a-22))*H(r,.47,1.18)
    # The muscle rolls up earlier medially and retains its volume longer
    # toward the outside of the eye. End with a soft lift into the canthus.
    medial=spline(a,[(17.,0.),(20.,.062),(23.,.393),(25.,.574),
            (27.,.486),(29.,.239),(31.,.025),(33.,0.)])
    temporal=spline(a,[(26.,0.),(29.,.021),(31.,.11),(33.,.277),
            (35.,.458),(37.,.603),(39.,.648),(41.,.589),
            (43.,.332),(44.5,.11),(46.4,0.)])
    peak=spline(a,[(20.,2.84),(25.,3.36),(29.,3.68),(34.,3.82),
             (38.,3.93),(41.,3.73),(43.,3.11),(45.,2.15),(47.,1.44)])
    short=G((r-peak)/1.64)
    wide=G((r-peak)/(1.72+.21*G((a-37.)/5.41)))
    p[use,1]+=mask*(temporal*wide-medial*short)

def brow_ridge(p):
    """Small change of plane above the orbit, continuous with the forehead."""
    from brow import course
    x,d,z=p.T
    a=np.abs(x)
    use=(a>1.)&(a<62.)&(z>7.1)&(z<35.)&(d>62.)
    a=a[use];d=d[use];z=z[use]
    offset=z-course(a,np.sign(x[use]))-.43
    span=H(a,2.1,14.8)*H(a,61.,39.)*H(d,67.,94.-.23*(a-20.))
    rise=.38+.22*G((a-15.)/7.)+.26*G((a-38.)/9.)
    p[use,1]+=span*H(z,7.1,11.49)*rise*G(offset/5.71)
