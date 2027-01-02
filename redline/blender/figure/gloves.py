"""Glacé leather gloves, fitted to a relaxed hand.
The palm, phalanges, gussets and finger tips remain a single quad surface.
"""
from pattern import *
from pathlib import Path
import bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector

def relax(p,f,weights,repeat=1):
    src=f.ravel()
    dst=np.roll(f,-1,axis=1).ravel()
    counts=np.bincount(np.r_[src,dst],minlength=len(p))
    for _ in range(repeat):
        acc=np.zeros_like(p)
        np.add.at(acc,src,p[dst])
        np.add.at(acc,dst,p[src])
        p=lerp(p,acc/np.maximum(counts,1)[:,None],weights)
    return p

def source():
    a=np.load(Path(__file__).with_name('hand.npz'))
    p=a['p'].astype(float)
    f=a['loops'].reshape(-1,4)
    group=a['labels']
    uv=a['uv'].reshape(-1,4,2)
    U=unit([.912,-.088,.4])
    V=np.array([-.017,.96,.292]);V=unit(V-np.dot(U,V)*U)
    down=np.cross(V,U)
    basis=np.array([U,V,down])
    q=(p-[375.,68.,877.])@basis.T
    # Subdue the hard nail beds underneath the softened leather.
    n=np.zeros(len(p))
    n[f[np.logical_and(group>=64,group%4==3)]]=.46
    q=relax(q,f,n,3)
    return q,f,group,uv

def position(q,f,group,s):
    result=q.copy()
    # Adduct the spread hand into a resting pose. The thumb is opposed,
    # not simply shortened. The back of the hand flows from the radius.
    for k,origin,turn,flex,splay in [
        (64,(0.,-29.,92.),-.318,.397,4.93),
        (68,(4.,-9.,96.),.093,.261,2.96),
        (72,(3.,14.,97.),.192,.205,-.88),
        (76,(-3.,38.,91.),.304,.076,-2.51),
        (80,(-22.,31.,32.),.237,.058,-.24)]:
        sel=(group>=k)&(group<k+4)
        L=np.unique(f[sel])
        R=np.unique(f[~sel])
        x,d,h=(q[L]-origin).T
        # Gradual joint weights, preventing discontinuities at the webs.
        weights=np.zeros(len(q))
        weights[L]=1.
        weights[R]*=.39 if k!=80 else .62
        w=relax(weights[:,None],f,.72,3 if k!=80 else 14)[:,0]
        U,D,T=(q-origin).T
        angle=turn*w
        v=D*np.cos(angle)-T*np.sin(angle)
        z=T*np.cos(angle)+D*np.sin(angle)
        j=28. if k!=80 else 19.
        tip=H(z,j-11.,j+17.)
        bend=flex*w*tip*(1.+s*.029)
        u=U*np.cos(bend)-(z-j)*np.sin(bend)
        y=(z-j)*np.cos(bend)+U*np.sin(bend)+j
        # Keep the glove rounded over the tip of each finger.
        v+=splay*H(y,22.,61.)*w
        if k!=80:
            # Independent resting cascades. The little and ring fingers
            # are flexed a little further than the middle and index.
            amount={64:-3.35,68:-.82,72:2.18,76:7.28}[k]
            u+=amount*H(y,4.,59.)*w*(1.+.074*s)
        if k==80:
            # Oppose at the saddle joint, then let the IP joint roll the
            # terminal pad back towards the index. Keep the web broad.
            v-=w*(3.28*H(y,-4.,33.)+6.37*H(y,43.,77.))
            y+=w*3.73*H(y,12.,69.)
            u-=w*(1.61*H(y,3.,35.)-3.36*H(y,46.,72.))
        result+=xyz(u,v,y)+origin-q
    # Ease the hand under the cuff. Let the relaxed finger tips turn
    # inwards and slightly towards the thigh.
    u,v,z=result.T
    palm=H(z,-4.,28.)*H(z,106.,69.)
    u=u+2.65*palm-.091*np.maximum(z,0.)-10.87*H(z,98.,173.)
    v=v-4.5*H(z,20.,101.)+3.1
    # A hint of pronation.
    a=.092+.026*s
    x=u*np.cos(a)-v*np.sin(a)
    d=u*np.sin(a)+v*np.cos(a)
    h=790.+z*1.027
    x=x*1.019
    d=d*1.018
    cap=H(z,19.,-8.)
    x=x*(1.-.18*cap*H(abs(x),18.,31.))
    d=d*(1.-.15*cap*H(abs(d),24.,41.))
    x=x*(1.-.19*H(z,-8.,-52.))-.08*np.maximum(-z,0.)
    d=d*(1.-.33*H(z,-13.,-69.))
    h=np.where(z<0.,790.+z*.67,h)
    # Let the hand hang loosely from the wrist. Reduce the four-finger
    # curl in this standing pose without changing any phalanx length.
    x+=276.;d+=10.8
    thumb=np.zeros(len(q))
    sel=(group>=80)&(group<84)
    thumb[f[sel]]=1.
    thumb[f[~sel]]*=.5
    w=relax(thumb[:,None],f,.67,8)[:,0]
    flex=(1.-w)*(.146+.008*s)*H(h,852.,893.)
    dx,dh=x-267.,h-877.
    x=267.+dx*np.cos(flex)+dh*np.sin(flex)
    h=877.+dh*np.cos(flex)-dx*np.sin(flex)
    # Pivot the thumb separately from the basal saddle near the wrist.
    turn=.068*w*H(h,807.,857.)
    dx,dh=x-254.,h-828.
    x=254.+dx*np.cos(turn)+dh*np.sin(turn)
    h=828.+dh*np.cos(turn)-dx*np.sin(turn)+w*H(h,831.,898.)*11.65
    return mirror(xyz(x,d,h),s)

def glove(col,s):
    q,f,group,uv=source()
    p=position(q,f,group,s)
    # Remove the far cut at the forearm, inside the jacket cuff only.
    sel=np.min(p[f,2],axis=1)>750.
    indices,ids=np.unique(f[sel].ravel(),return_inverse=True)
    ff=ids.reshape(-1,4)
    ob=facepiece('Glove   /   continuous glove'+side(s),col,p[indices],ff,'Nappa',0,orient=True)
    data=ob.data
    data.update()
    normals=np.empty(len(data.vertices)*3,'f')
    data.vertices.foreach_get('normal',normals)
    nn=normals.reshape(-1,3)*[1.,-1.,-1.]
    top=p[indices]
    flag=(top[:,2]>820.)&(top[:,2]<870.)
    if np.sum((top[flag,0]-267.*s)*nn[flag,0])<0:
        data.flip_normals()
        nn=-nn
    radius=1.62+.58*H(top[:,2],884.,819.)-.16*H(top[:,2],918.,947.)
    thick=top+nn*radius[:,None]
    # Ease seams through the web of the thumb rather than allowing the
    # doubled hides to contend at the union of the fourchettes.
    quiet=.46*G((top[:,0]*s-249.)/14.8)*G((top[:,1]-45.)/16.3)*G((top[:,2]-854.)/15.4)
    quiet+=.46*G((top[:,0]*s-238.)/21.7)*G((top[:,1]-55.)/17.4)*G((top[:,2]-842.)/17.5)
    thick=hide(relax(thick,ff,quiet,5),s)
    data.vertices.foreach_set('co',(thick*TO).astype('f').ravel())
    data.update()
    attr=data.attributes.new('Phalanges','INT','FACE')
    attr.data.foreach_set('value',group[sel].astype('i'))
    data.materials.append(PALETTE['Grip'])
    centers=thick[ff].mean(1)
    palm=centers[:,0]*s<264.-.086*(centers[:,2]-884.)
    n=np.empty(len(ff)*3,'f')
    data.polygons.foreach_get('normal',n)
    faceN=n.reshape(-1,3)
    graphite=(faceN[:,0]*s<-.26)&(centers[:,2]>808.)
    data.polygons.foreach_set('material_index',graphite.astype('i'))
    # Medium density control mesh in the file with a final polish pass.
    polish=ob.modifiers.new('Inner hand   /   soft leather','SUBSURF')
    polish.levels=3;polish.render_levels=3
    ob['base mesh']='Blender Studio Human Base Meshes 1.4.1 / realistic male body / hand subset (CC0)'
    return ob,p
def construct(col,rest=False):
    for s in [1,-1]:
        old=set(col.objects)
        ob,p=glove(col,s)
        crease(ob,s,rest)
        surf=Cast(ob,s)
        buckle(col,s,surf)
        staves(col,s,surf)
        fingers(col,s,surf,rest)
        thumb_panel(col,s,surf)
        palm_seams(col,s,surf)
        settle([obj for obj in col.objects if obj not in old],s)


def hide(p,s):
    # Make the wrists cylindrical where they are held by a strap and
    # soften the palm gradually into the uncompressed back of the hand.
    x,d,h=(p.copy()*[s,1.,1.]).T
    band=H(h,750.,774.)*H(h,831.,803.)
    cx=274.2-5.3*H(h,777.,825.)
    cd=10.9+1.2*H(h,793.,824.)
    a=25.6+3.5*H(h,789.,817.)
    b=32.67+6.88*H(h,791.,821.)
    r=np.sqrt(((x-cx)/a)**2+((d-cd)/b)**2)
    factor=1.+(.88/np.maximum(.27,r)-.88)*band
    x=cx+(x-cx)*factor
    d=cd+(d-cd)*factor
    # The folded cuff compresses the leather until its inner lip ends.
    # Use the cuff's own oval and sloping lower edge, leaving room for
    # leather spring-back behind the snap.
    q=(x-275.46)/26.43
    r=(d-10.34)/32.18
    inside=H(h,756.,782.)*H(h-3.22*r-1.56*q,804.9,795.5)
    depth=np.sqrt(q*q+r*r)
    weight=inside*H(depth,.883,1.)*(1.-.978/np.maximum(.978,depth))
    x-=(x-275.46)*weight
    d-=(d-10.34)*weight
    return xyz(s*x,d,h)

class Cast:
    """Sample the finished surface under a leather seam without welding it."""
    def __init__(self,ob,s):
        self.s=s
        bpy.context.view_layer.update()
        d=bpy.context.evaluated_depsgraph_get()
        o=ob.evaluated_get(d)
        p=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',p.ravel())
        p=p*[s*1.e3,-1.e3,-1.e3]
        f=np.empty(len(o.data.loops),'i')
        o.data.loops.foreach_get('vertex_index',f)
        f=f.reshape(-1,4)
        if s<0:f=f[:,::-1]
        self.tree=BVHTree.FromPolygons(p.tolist(),f.tolist())
        self.p=p
        self.f=f
        a=o.data.attributes['Phalanges']
        self.labels=np.empty(len(o.data.polygons),'i')
        a.data.foreach_get('value',self.labels)
    def walk(self,origin,dir,depth=0.):
        shape=origin.shape
        directions=np.broadcast_to(dir,shape).reshape(-1,3)
        hit=[self.tree.ray_cast(Vector(p),Vector(n)) for p,n in zip(origin.reshape(-1,3),directions)]
        if any(q[0] is None for q in hit):
            raise ValueError(('Off glove surface',next(x for x,q in zip(origin.reshape(-1,3),hit) if q[0] is None)))
        p=np.array([q[0] for q in hit]).reshape(shape)
        n=np.array([q[1] for q in hit]).reshape(shape)
        n=unit(n)
        return mirror(p+n*np.asarray(depth)[...,None],self.s),mirror(n,self.s)

def taper(m,q,s):
    """Fit the thickness of each fourchette normal to the finger axis.

    Work in sections measured on the subdivided leather. A projected line
    from a single view would slim the tip while cutting the knuckle short.
    Keep the two webs of each digit anchored as the leather narrows.
    """
    labels=np.empty(len(m.polygons),'i')
    m.attributes['Phalanges'].data.foreach_get('value',labels)
    ids=np.empty(len(m.loops),'i')
    m.loops.foreach_get('vertex_index',ids)
    ids=ids.reshape(-1,4)
    fields=[
        # digit, relaxed slope, girth at base / PIP / waist / DIP / pad
        (64,.573,[.905,.862,.842,.837,.864]),
        (68,.486,[.968,.93,.892,.88,.891]),
        (72,.371,[1.034,1.048,.998,.994,.965]),
        (76,.28,[.972,.966,.915,.91,.885]),
        (80,.286,[1.,1.,1.,1.,1.])]
    for key,k,radii in fields:
        mask=(labels>=key)&(labels<key+4)
        ii=np.unique(ids[mask])
        # A coordinate system aligned to the resting digit.
        n=unit([1.,0.,k])
        local=np.array([n,[0.,1.,0.],unit([-k,0.,1.])])
        uvw=q[ii]@local.T
        t=uvw[:,2]
        ts=(t-t.min())/np.ptp(t)
        rings=np.linspace(t.min()+2.,t.max()-2.,45)
        centers=[]
        for off in rings:
            r=uvw[np.abs(t-off)<=2.15,:2]
            if len(r)<5:r=uvw[np.argsort(abs(t-off))[:20],:2]
            centers.append(np.percentile(r,[1.,99.],axis=0).mean(0))
        c=fair(np.array(centers),5)
        center=np.column_stack([np.interp(t,rings,k) for k in c.T])
        # Move only laterally. Pad thickness is retained under the tip.
        scale=sample(list(zip([0.,.28,.46,.62,.767,.90,1.],
                      [1.]+radii+[radii[-1]])),ts)[:,0]
        gain=(scale-1.)*H(ts,.1 if key!=80 else .32,.32 if key!=80 else .65)
        d=uvw[:,:2]-center
        d[:,0]*=.82
        if key==80:
            # Relate changes in breadth and thickness to the thenar pad,
            # proximal joint, distal joint and soft pad of the thumb.
            # Bellies of the flexor muscles taper into one long first ray.
            r=sample([(0.,1.,1.,0.,0.),(.32,1.,1.,0.,0.),
                    (.47,1.068,1.00,-.13,.0),(.556,1.144,1.154,-.05,.0),
                    (.62,1.055,1.071,.08,-.21),(.69,.986,.988,.09,-.66),
                    (.77,.938,.951,.73,-1.54),(.859,.931,.941,1.24,-2.98),
                    (.953,.942,.935,1.97,-4.15),(1.,.953,.925,2.33,-4.87)],ts)
            # Regularise abrupt changes in the rotated section of the
            # thumb underneath the saddle seam without pinching its web.
            q[ii]+=((uvw[:,:2]-center)*(r[:,:2]-1.)+r[:,2:])@local[:2]
        else:
            q[ii]+=(gain[:,None]*d)@local[:2]
    x,d,h=q.T
    mound=H(d,44.,65.)*H(x,274.,237.)*G((h-838.8)/19.)
    q[:,1]-=4.44*mound
    # Turn the web gently forwards from the heel. Smooth the saddle
    # between the two sides, without flattening the pad of the thumb.
    w=.61*G((x-244.)/18.)*G((d-55.)/18.)*G((h-851.)/21.)
    q[:]=relax(q,ids,w,8)
    # Form a continuous web from the thenar eminence to the first
    # knuckle. Round the two changing tangents of its dorsal outline.
    x,d,h=q.T
    up=H(x,262.,243.)*H(d,43.,64.)
    q[:,1]+=up*(3.2*G((h-849.)/12.6)-1.06*G((h-865.)/7.67)+.71*G((h-881.)/15.))
    q[:,0]-=H(d,29.,48.)*H(x,248.,227.)*(2.63*G((h-850.5)/12.48)+.91*G((h-838.)/15.9))
    q[:,0]-=H(d,39.,51.)*H(x,253.,238.)*1.5*H(h,847.,885.)
    upper=G((h-858.)/15.2)*H(x,264.,243.)*H(d,45.,59.)
    q[:]=relax(q,ids,.37*upper,7)
    m.vertices.foreach_set('co',(q*[s*.001,-.001,-.001]).astype('f').ravel())
    m.update()
    return ids,labels

def thumb_sections(q,ids,labels,s):
    """Fit the opposed thumb across the nail and from nail to pad.

    These are two independent half-axis scales along the already posed
    ray. The underside of the last phalanx carries more of the volume
    than its nail. Seat the hinge on an oblique plane before piping.
    """
    thumb=(labels>=80)&(labels<84)
    ii=np.unique(ids[thumb])
    ii=ii[q[ii,2]>844.]
    x,d,h=q[ii].T
    other=(1.-s)*.5
    # Centre line of the phalanx, including the slight change in
    # pronation on the opposite hand, in the unmirrored glove space.
    cx,cd=sample([(844,243.,56.),(856,237.8,58.7),(866,234.1,58.6),
                  (874,232.3,58.),(882,229.9,58.8),(890,229.2,57.7),
                  (898,228.6,56.4),(906,228.2,56.4),(912,228.4,55.6)],h).T
    cx+=2.52*other
    cd+=other*(2.1+.56*H(h,874.,903.))
    # Wide at the metacarpal, narrower over the proximal shaft, with
    # a modest hinge and a rounded pad before the final fingertip.
    t=h-.17*(x-cx)*H(h,859.,882.)*H(h,908.,893.)
    across,deep,shift=sample([
        (844.,1.,1.,0.),(854.,1.031,1.061,.68),(861.,1.032,1.06,.61),
        (867.,1.004,1.017,.42),(874.,.958,.919,.295),(880.,.91,.931,.08),
        (885.7,.936,.968,-.06),(890.,.904,.917,-.20),
        (894.5,.858,.856,-.46),(900.,.867,.865,-.72),
        (905.,.894,.874,-.88),(910.,.945,.963,-.93)],t).T
    # Keep the web margin continuous where it flows into the index.
    edge=H(h,865.5,869.)+(1.-H(h,865.5,869.))*H(d-cd,-9.,3.)
    u,v=x-cx,d-cd
    a=.96*u+.28*v
    b=.96*v-.28*u
    da=(across-1.)*a
    db=(deep-1.)*b+shift-.37*G((t-899.)/6.2)*H(b,1.,-6.)
    db+=.52*G((h-874.4)/4.3)*H(b,-1.,-8.)
    q[ii,0]+=edge*(.96*da-.28*db)
    q[ii,1]+=edge*(.28*da+.96*db)
    # The turned cap flattens the very end of the leather slightly.
    q[ii,2]-=1.36*H(h,901.,911.5)
    # Fair just the transition off the metacarpal, away from the IP fold.
    w=np.zeros(len(q))
    w[ii]=.72*G((h-865.1)/9.6)*edge
    q[:]=relax(q,ids,w,9)


def relaxed_thumb(q,ids,labels):
    """Oppose the first ray and carry the intervening leather with it.

    The input is the dense, continuous skin before seam projection. The
    radial edge of the wrist, index MCP and the four fingers stay planted.
    All coordinates here are in the local, unmirrored hand in millimetres.
    """
    x,d,h=q.T.copy()
    # Carry the web further towards the index knuckle. The displacement
    # falls off on both the dorsal and palmar faces, across the old seam.
    saddle=G((x-244.5)/17.5)*G((d-45.)/16.4)*G((h-851.)/22.)
    saddle*=H(h,811.,834.)*H(h,889.,871.)
    radial=H(d,21.,48.)*H(x,268.,238.)*H(h,807.,827.)*H(h,887.,860.)
    # The palm-side reinforcement rests on the pad, which reaches from
    # the wrist into the thumb. The lateral edge has a shallower slope.
    pad=H(x,255.,236.)*G((d-29.-.32*(h-834.))/15.)*G((h-840.)/21.)
    pad*=H(h,808.,833.)*H(h,874.,856.)
    # Only the thumb can follow the interphalangeal turn. The tip of
    # the index also crosses this area in projection in a resting hand.
    ray=np.zeros_like(h)
    ray[np.unique(ids[(labels>=80)&(labels<84)])]=1.
    ray*=H(h,858.,869.)
    roll=H(h,874.,915.)*ray
    q[:,2]+=10.2*saddle+2.2*radial*G((h-841.)/23.)-2.75*roll
    q[:,0]+=radial*(1.7*G((h-841.)/26.)+1.65*H(h,842.,865.))-2.6*pad
    q[:,1]-=radial*H(d,40.,59.)*2.44*G((h-834.)/23.)
    q[:,0]+=ray*(2.62*H(h,861.,888.)-.048*(x-227.))+3.18*roll
    q[:,1]-=ray*(1.18*G((h-872.)/11.)+.081*(d-58.))+1.94*roll
    w=.56*G((x-246.)/16.)*G((d-50.)/15.)*G((h-853.)/13.)
    q[:]=relax(q,ids,w,12)


def crease(ob,s,rest=False):
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_apply(modifier=ob.modifiers[0].name)
    m=ob.data
    q=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',q.ravel())
    q=q*[s*1.e3,-1.e3,-1.e3]
    ids,labels=taper(m,q,s)
    nn=np.empty_like(q,dtype='f')
    m.vertices.foreach_get('normal',nn.ravel())
    nn=nn*[s,-1,-1]
    x,d,h=q.T
    dorsal=H(nn[:,0],-.1,.88)
    # Shallow contraction folds around the wrist binding and thumb web.
    gather=wrinkle(d,h,-3.,821.,.33,37.,4.82,1.56,-3.27)
    gather+=wrinkle(d,h,17.,818.,-.47,29.,4.14,1.13,2.7)
    gather+=wrinkle(d,h,42.,832.,-.65,29.,4.72,.93,1.1)
    gather+=wrinkle(d,h,-1.,837.,.71,19.,4.87,-.91,1.27)
    gather+=.58*np.cos(d*.36+.194*h+.65*s)*G((h-814.)/16.)
    tension=wrinkle(d,h,33.,857.,-.68,18.,4.3,1.2,2.6)
    tension+=wrinkle(d,h,11.,875.,.13,35.,3.2,1.22,-7.)
    tension+=wrinkle(d,h,31.,879.,-.31,26.,3.9,.68,-2.4)
    thumb=wrinkle(x,h,239.,840.,-.52,22.,5.6,1.79,4.7)
    thumb+=wrinkle(x,h,228.,857.,.17,19.,3.2,-1.04,.37)
    # Dorsal darts and the slender ridge over each metacarpal.
    w=np.zeros_like(h)
    for item,(dp,ph1,ph2,y) in enumerate([(-22.,915.,936.,874.),(.58,930.,951.,881.),
                                       (20.6,934.,960.,879.),(42.,916.,940.,871.)]):
        u=(d-(dp+2.93*(h-856.)/70.))
        muscle=G(u/7.34)*G((h-y)/8.15)
        w+=dorsal*(1.41*muscle-.67*G(u/7.95)*G((h-y-7.15)/4.3))
        w+=dorsal*.74*G((u+.48)/3.8)*G((h-y+20.)/16.5)
        # A short fan on the loaded side of each finger. Keep the
        # differences in fingertip lengths, joint heights and lateral splay.
        for base,depth in [(ph1,1.01),(ph2,.66)]:
            t=h+.24*(x-245.)-.24*u+.027*u**2
            depth=depth*G(u/9.6)
            w+=depth*(.66*G((t-base)/2.81)-.61*G((t-base+2.71)/2.02)+
                    .34*G((t-base+5.92)/1.84))
    # The grain over the knuckles is pulled taut, the palm is gathered.
    # The planes of the two hinges follow the tangent of each finger;
    # that keeps the folds normal to the phalanx even on a bent finger.
    palm=H(-nn[:,0],-.12,.73)
    heel=G((d+11.)/13.9)*G((h-840.)/26.)
    thenar=G((d-26.-(h-834.)*.394)/14.8)*G((h-835.)/21.8)
    middle=G((d-7.85)/13.1)*G((h-852.)/18.)
    w+=palm*(2.41*heel+2.12*thenar-1.65*middle)
    w+=.84*palm*G((h-879.+.11*d+.002*d*d)/7.6)*(1.45+.72*np.cos((d-2.)*.266))
    w+=dorsal*(.88*G((d-8.)/29.)*G((h-844.)/18.))
    w+=.69*gather*(.28+.72*dorsal)+.65*tension*(.24+.76*dorsal)
    w+=.26*thumb*H(d,19.,47.)
    # Broken folds where the lower palm presses against the thumb panel.
    fan=wrinkle(d,h,4.,868.,-.147,34.,3.28,1.4,-2.45)
    fan+=wrinkle(d,h,-6.,857.,.22,24.,3.57,.92,-2.58)
    fan+=wrinkle(d,h,21.,855.,-.58,17.1,3.25,-1.16,1.99)
    fan+=wrinkle(d,h,3.,832.,.79,19.,3.01,1.19,-2.41)
    fan+=wrinkle(h,d,844.,15.,.5,21.,3.38,1.41,2.3)
    w+=.74*fan*palm
    w+=G((h-868.-.29*(d-43.))/16.)*G((x-231.)/10.)*G((d-58.)/14.)*.59
    w*=1.-.62*H(h,892.,910.)
    for digit,joints in [
          (64,[(266.,-23.,917.,.57),(250.,-23.,936.,.81)]),
          (68,[(268.,-2.,927.,.44),(247.,-5.,952.,.92)]),
          (72,[(270.,22.,927.,.34),(251.,16.,958.,.66)]),
          (76,[(265.,46.,918.,.22),(253.,41.,947.,.59)]),
          (80,[(242.,56.,845.,.39),(226.,59.,888.,.28)])]:
        ii=np.unique(ids[(labels>=digit)&(labels<digit+4)])
        link=np.zeros(len(ii))
        for j,(a,b,c,slant) in enumerate(joints):
            # The local axes are evaluated against the undeformed surface.
            r=np.sqrt(1.+slant**2)
            height=((h[ii]-c)-slant*(x[ii]-a))/r
            forward=(nn[ii,0]+slant*nn[ii,2])/r
            along=d[ii]-b+.041*(h[ii]-c)
            if digit==80:
                along=((x[ii]-a)+slant*(h[ii]-c))/r
                forward=nn[ii,1]
            upper=H(forward,.01,.76)
            lower=H(-forward,.07,.64)
            bias=.226*np.sin(digit+j*3.7)+.024*s
            lane=height+bias*along-(.016+.012*np.cos(digit))*(along*along)+.36*np.sin(.44*along+j+.13*digit)
            intensity=(.706 if j else .917)*(1.+.11*np.sin(digit*1.4+j))
            pad=G(lane/5.25)
            grip=G((lane-1.62)/1.22)-.45*G((lane-.16)/1.28)
            links=(.71*G((lane+2.95)/1.57)-.63*G((lane+1.48)/1.17)
                    +.88*G((lane-1.21-.09*along)/1.68)-.71*G((lane-3.07-.08*along)/1.35)
                    +.41*G((lane-5.32-.13*along)/1.36))
            split=.23+.77*G((along-2.91*np.cos(.756*digit+s+j))/6.46)
            link+=intensity*(.49*pad+links*upper*split*.88
                            -lower*(.77*grip+.47*G(lane/1.17)))
            link+=.286*G((lane+5.6)/2.)*np.sin(.43*along+s)*upper
            link-=.387*G((height+(10.7 if j else 13.6))/5.82)*(1.-.23*upper)
        w[ii]+=link
    # Irregular light pressure where the grip has to close over the
    # three metacarpals. These small wrinkles run into the finger webs.
    w+=dorsal*(wrinkle(d,h,-17.,873.,.34,14.,2.11,.48,2.22)+
               wrinkle(d,h,26.,883.,.47,22.,2.78,.538,3.41)+
               wrinkle(d,h,-1.,890.,-.26,28.,2.59,-.51,2.67))
    w+=.53*dorsal*wrinkle(d,h,8.,865.,-.28,21.,2.82,.52,3.2)
    w+=.17*np.sin(.46*d+.18*h)*G((h-876.)/18.)*dorsal
    w*=1.-.83*G((x-243.)/16.)*G((h-858.)/11.)
    q+=nn*w[:,None]
    if rest:
        relaxed_thumb(q,ids,labels)
        thumb_sections(q,ids,labels,s)
    m.vertices.foreach_set('co',(q*[s*.001,-.001,-.001]).astype('f').ravel())
    m.update()
    polish=ob.modifiers.new('Finish   /   leather','SUBSURF')
    polish.levels=1;polish.render_levels=1

def fair(v,m=3,closed=False):
    x=v.copy()
    for _ in range(m):
        if closed:x=.56*x+.22*(np.roll(x,1,axis=0)+np.roll(x,-1,axis=0))
        else:x[1:-1]+=.205*(x[:-2]-2*x[1:-1]+x[2:])
    return x

def buckle(col,s,surf):
    # Strap follows the irregular wrist cross-section. Give the little
    # fold where thumb and wrist meet room to slide under the strap.
    t=2*pi*form(137,1)
    y=np.array([.0,.19,.44,.81,1.21,1.8,2.4,4.5,7.1,10.,12.,12.69,
              13.11,13.67,14.19,14.51,14.72])
    he=np.array([-.46,.31,.94,1.31,1.58,1.48,1.34,1.63,1.75,1.67,1.53,
              1.32,1.45,1.52,1.19,.69,-.35])
    def sample_strap(theta,bottom,depth):
        dh=797.4+4.91*np.sin(theta)+.37*np.sin(2.*theta-.3)+bottom
        axis=xyz(np.cos(theta),np.sin(theta),0.)
        c=xyz(271.31,12.4,dh)
        return surf.walk(c+axis*83.,-axis,depth)
    shell,nn=sample_strap(t[None,:],y[:,None],he[:,None])
    # One smooth continuous band around each wrist.
    shell=np.array([fair(row,6,True) for row in shell])
    ob=grid('Glove   /   fitted wrist strap'+side(s),col,shell,'Nappa',True,False,1,
            normal=(284,[s,.24,.0]),thick=.57)
    for j in [5,-6]:
        thread('Leather   /   saddle stitch'+side(s),col,np.vstack([shell[j],shell[j,0]]),
              'Blackstitch',np.vstack([nn[j],nn[j,0]]),2.26,.127,.162)
    for j in [2,-3]:
        welting('Leather   /   rolled edge'+side(s),col,shell[j],'Welt2',.44,.29,nn[j],loop=True)
    # Overlap on the little-finger side, rounded at the snap.
    t=np.linspace(-1.95,-.42,66)
    shape=.144*(1.-np.sqrt(np.maximum(0.,1.-((y-7.34)/7.36)**2)))
    post,ns=sample_strap(t[None,:]-shape[:,None]*H(t,-.68,-.41),y[:,None],he[:,None]+1.46)
    grid('Glove   /   strap return'+side(s),col,post,'Nappa',False,False,1,
          normal=(337,[.35*s,-1.,0]),thick=.78)
    for pts,normal in [(post[4],ns[4]),(post[-5],ns[-5]),(post[4:-4,-4],ns[4:-4,-4])]:
        thread('Leather   /   buckle seam'+side(s),col,pts,'Blackstitch',normal,2.28,.122)
    m,n=sample_strap(-.763,7.46,3.37)
    u=unit(np.cross(n,[0.,0.,1.]))
    rot=np.column_stack([u,unit(np.cross(n,u)),n])
    bead('Glove   /   fastener rim'+side(s),col,m,[4.55,4.55,.62],'Wire',rot)
    bead('Glove   /   fastener'+side(s),col,m+.49*n,[4.08,4.08,.87],'Bakelite',rot,2)

def staves(col,s,surf):
    # Three shallow points in the leather. Each dart is bound with
    # two tapering stitched edges. One point ends below each finger web.
    for j,(d0,d1,y0,y1) in enumerate([(-6.,-11.,822.,864.),(9.6,11.,825.,872.),(24.,32.,823.,869.)]):
        t=form(54)[:,None]
        y=y0+(y1-y0)*t
        u=d0+(d1-d0)*t+.63*np.sin(3.1*t+j)
        w=np.array([-2.23,-2.03,-1.68,-1.24,-.79,0.,.73,1.17,1.66,2.06,2.27])
        thick=np.array([-.37,.18,.39,.22,.6,1.01,.74,.31,.39,.21,-.39])
        gate=H(t,0.,.072)*H(t,1.,.843)
        dx=w*(.23+.77*gate)
        p,n=surf.walk(xyz(352.,u+dx,y),[-1.,0.,0.],thick*gate-.31*(1.-gate))
        grid('Glove   /   pin tuck'+side(s),col,p,'Nappa',False,False,1,
             normal=(270,[s,0.,0.]))
        for k in (2,-3):
            thread('Leather   /   tuck'+side(s),col,p[2:-4,k]+n[2:-4,k]*.06,'Blackstitch',n[2:-4,k],2.46,.105)

def fingers(col,s,surf,rest=False):
    """A single turned seam around each digit. Sample rays from inside
    the leather, so the thread cannot jump onto a neighbouring finger.
    The seam turns over the nail with no squared-off end cap.
    """
    for group,start,stop,tilt in [
        (64,897.,940.,.24),(68,905.,959.,.23),(72,906.,966.,.29),
        (76,905.,953.,.33),(80,857.,899.,.04)]:
        if group==80 and rest:start,stop=866.,895.
        mask=(surf.labels>=group)&(surf.labels<group+4)
        cloud=surf.p[np.unique(surf.f[mask])]
        rows=np.linspace(start-3.,stop+2.8,35)
        stations=[]
        for h in rows:
            ring=cloud[np.abs(cloud[:,2]-h)<3.1]
            if len(ring)<4:raise ValueError('Insufficient glove surface')
            x,d=.5*(np.percentile(ring[:,:2],3.,axis=0)+np.percentile(ring[:,:2],97.,axis=0))
            stations.append((x,d,h))
        v=np.array(stations)
        for _ in range(6):
            v[1:-1]=.25*v[:-2]+.5*v[1:-1]+.25*v[2:]
        tang=unit(np.gradient(v,axis=0))[2:-2]
        v=v[2:-2]
        axis=[1,0,0] if group!=80 else [0.,1.,0.]
        sidewise=unit(np.cross(tang,axis))
        up=unit(np.cross(sidewise,tang))
        alpha=np.linspace(0.,np.pi,35)[1:-1,None]
        turn=sidewise[-1]*np.cos(alpha)+tang[-1]*np.sin(alpha)+up[-1]*tilt
        path=np.vstack([v,np.broadcast_to(v[-1],turn.shape),v[::-1]])
        ray=unit(np.vstack([sidewise+up*tilt,turn,(-sidewise+up*tilt)[::-1]]))
        q,n=surf.walk(path,ray,.0)
        for _ in range(2):
            q[1:-1]=q[1:-1]*.5+(q[2:]+q[:-2])*.25
            n[1:-1]=unit(n[1:-1]*.5+(n[2:]+n[:-2])*.25)
        if np.max(length(np.diff(q,axis=0)))>3.6:
            raise ValueError(('Check leather seam',s,group))
        # Fine piping, tapered at the webs, with a recessed running stitch.
        edge=H(np.minimum(np.arange(len(q)),np.arange(len(q))[::-1]),0.,3.)
        line=q+n*(.076-.53*(1.-edge))[:,None]
        welting('Glove   /   turned edge %d'%group+side(s),col,line,'Nappa',.51,.293,n)
        a=unit(np.cross(n,np.gradient(q,axis=0)))
        if np.mean(a[:12,0])*s<0:a=-a
        thread('Leather   /   fingertip %d'%group+side(s),col,
               q[2:-2]+1.08*a[2:-2]+.067*n[2:-2],'Blackstitch',n[2:-2],2.42,.129,.172)

def thumb_panel(col,s,surf):
    # Use the actual topological thumb loop. The gusset bends in and out
    # of the thumb web and cannot be projected from a plane.
    use=(surf.labels>=80)&(surf.labels<84)
    shared=np.intersect1d(surf.f[use],surf.f[~use])
    f=surf.f[use]
    edges=np.column_stack([f.ravel(),np.roll(f,-1,axis=1).ravel()])
    edges=edges[np.isin(edges,shared).all(1)]
    from collections import Counter
    count=Counter(tuple(sorted(e)) for e in edges)
    ind={i:j for i,j in edges if count[tuple(sorted((i,j)))]==1}
    start=i=next(iter(ind))
    loop=[]
    while i in ind:
        loop.append(i)
        i=ind.pop(i)
    assert i==start and len(ind)==0
    v=surf.p[loop]
    p=np.vstack([v,v[0]])
    q=at(p,np.linspace(0.,lens(p)[-1],146,endpoint=False))
    for _ in range(11):
        q+=.25*(np.roll(q,1,axis=0)+np.roll(q,-1,axis=0)-2.*q)
    def reproject(q):
        result=[surf.tree.find_nearest(Vector(row)) for row in q]
        return np.array([p for p,n,i,d in result]),np.array([n for p,n,i,d in result])
    q,n=reproject(q)
    lateral=unit(np.cross(n,np.roll(q,-1,axis=0)-np.roll(q,1,axis=0)))
    a,b=reproject(q+lateral*1.16)
    u=mirror(q+n*.14,s)
    welting('Glove   /   saddle thumb'+side(s),col,u,'Nappa',.649,.399,mirror(n,s),loop=True)
    thread('Leather   /   thumb ramp'+side(s),col,mirror(np.r_[a,a[:1]],s),
           'Blackstitch',mirror(np.r_[b,b[:1]],s),2.25,.124,.157)

def palm_seams(col,s,surf):
    # The palm-side reinforcement is cut on the bias, leaving the
    # first crease clear for finger closure. A stitch follows the turned edge.
    def bound(name,path):
        dist=lens(path)
        q=at(path,np.linspace(0.,dist[-1],119))
        t=unit(np.gradient(q,axis=0))
        lateral=unit(np.cross([1.,0.,0.],t))
        span=np.array([-2.6,-2.29,-1.88,-1.58,-1.37,-1.,-.72,-.39,-.24,.05,
                       .24,.51,.86,1.41,1.85,2.15,2.55])
        off=np.array([-.34,.029,.139,.201,.231,.117,.287,.59,.68,.53,
                      .31,.14,.042,.131,.133,-.018,-.32])
        origin=q[:,None,:]+lateral[:,None,:]*span[None,:,None]
        edge=H(form(len(q)),.0,.08)*H(form(len(q)),1.,.92)
        p,n=surf.walk(origin,[1.,0.,0.],(off+.33)*edge[:,None]-.33)
        grid('Glove   /   '+name+side(s),col,p,'Grip',False,False,1,
             normal=(48,[-s,0.,0.]))
        thread('Sewn   /   '+name+side(s),col,p[5:-5,4]+n[5:-5,4]*.04,
               'Blackstitch',n[5:-5,4],2.37,.152,.178)
    t=form(90)
    def curve4(coords):
        d,h=sample(coords,t).T
        return xyz(147.,d,h)
    bound('thenar band',curve4([(0.,-9.,808.),(.12,1.,815.),(.35,12.,830.),
        (.53,17.,842.),(.74,23.,850.),(1.,36.,853.)]))
    bound('palm facing',curve4([(0.,-24.,829.),(.11,-22.,848.),(.47,-14.,869.),
        (.66,-5.,875.),(.84,14.,875.),(1.,34.,867.)]))

def settle(objects,s):
    """Both sides meet the ribbed cuff at the same wrist section.
    Apply the forward drape to the leather panels and stitches together.
    """
    for ob in objects:
        if ob.type=='MESH':seq,k=ob.data.vertices,'co'
        elif ob.type=='CURVES':seq,k=ob.data.attributes['position'].data,'vector'
        else:continue
        p=np.empty((len(seq),3),'f')
        seq.foreach_get(k,p.ravel())
        x,d,h=(p/TO).T
        x-=25.5*s
        d+=13.46+.073*np.maximum(0.,h-805.)
        # Compression under the folded rib at the front of the wrist.
        # Let the strap and the base of the thumb keep their actual depth.
        d-=2.26*H(d,29.,49.)*H(h,802.,773.)
        seq.foreach_set(k,(xyz(x,d,h)*TO).astype('f').ravel())
        if ob.type=='MESH':ob.data.update()
        else:ob.data.update_tag()
