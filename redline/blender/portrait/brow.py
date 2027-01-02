"""Brow groom confined to the actual forehead. Positions and diameters in mm.
Every stroke grows from skin. There is neither a silhouette mesh nor a diffuse mask.
"""
from math import pi
import numpy as np
from cranium import H,G,spline
from forms import hair_curves,PALETTE

def course(x,s):
    # A restrained crest above the outer orbital corner, not a painted arch.
    y=spline(x,[(6,10.8),(11,11.33),(16,12.24),(24,13.81),(32,15.67),
                (39,17.10),(43,17.55),(48,17.09),(53,15.92),(57,14.35)])
    return y+s*(.43*G((x-40)/12)-.14*G((x-16)/9))+.074*np.sin(.59*x+.5*s)
def band(x):
    return spline(x,[(6,.68),(10,2.43),(15,3.08),(22,3.24),(31,3.02),(38,2.62),
                     (43,2.34),(47,1.85),(52,1.06),(55,.32),(57,.09)])
def shape(c,s,sf):
    label='.L' if s>0 else '.R'
    rng=np.random.default_rng(5609+s)
    variation=np.random.default_rng(31517+s)
    distal=np.random.default_rng(41386+s)
    paths=[];rads=[];values=[]
    w=np.linspace(0.,1.,14)
    sine=np.sin(pi*w)
    # Follicles occur singly and occasionally in pairs. Fan the inner ends
    # up, interleave the two rows over the orbit, and soften into the tail.
    i=0
    for low,high,N in [(7.22,11.8,34),(11.8,19.3,97),(19.3,32.,131),
                       (32.,41.,83),(41.,47.2,54),(47.2,52.3,26)]:
        for a in range(N):
            xx=low+(high-low)*(a+rng.random())/N
            u0=rng.uniform(-1,1)
            if rng.random()<.24:u0=rng.uniform(-.73,.57)
            if xx<13.:u0=.71*u0-.23
            family=rng.uniform(-.16,.16)
            for b in range(1+(rng.random()<.32)):
                i+=1
                x0=xx+rng.normal(0,.29)+.15*np.cos(.58*i)
                u=u0+rng.normal(0,.137)-b*.068
                t=H(x0,6.8,19.8)
                tail=H(x0,33,53)
                stray=rng.random()<.075
                if stray:u*=1.16
                ha=course(x0,s)
                z0=ha+band(x0)*u+.23*np.cos(i*.73)
                # The front is short and vertical, outer follicles lie flat.
                dx=rng.uniform(4.35,8.85)*(.363+.637*t)
                if u<-.58:dx*=.858+.13*np.sin(i*.843)
                x1=min(x0+dx,rng.uniform(53.5,56.3))
                # Scatter the outer tips into several uneven fans. Keep all
                # original follicles, strand radii and the overall arch.
                taper=H(x1,39.,53.)
                front=H(x0,14.0,7.5)
                v=variation.normal()
                guard=variation.random()<.186
                delta=variation.uniform(-.72,.72)
                if guard or taper>.31:
                    x1+=taper*(.68*v+.77*np.sin(.86*x0+1.95*s)-.32)
                    x1=min(56.7+delta,max(x0+1.4,x1))
                # Distal tufts peel away independently. Shorter, descending hairs
                # sit beneath the longer, flatter hairs on the top edge. Do not
                # squeeze all tips back through the narrow end of the root bed.
                release=H(x0,37.,48.)
                d0=.84*u0+.3*np.sin(xx*2.13+s)+.17*distal.normal()
                tuft=np.tanh(d0*2.72)
                dropout=distal.random()<.19
                if release>0.:
                    x1+=(.8*tuft+distal.uniform(-1.48,.93)-1.25*dropout)*release
                    x1=max(x0+1.47,x1)
                # Break the otherwise combed inner line with a few rising ends.
                x1-=front*((1.43+delta) if guard else .26)
                beta=.61*u+.09+.084*np.sin(.86*x0)+family+rng.normal(0,.20)
                beta=(1.-t)*(.69+.32*u+rng.normal(0,.266))+t*beta
                beta+=.032*(1.-u*u)+.12*G((x0-14.7)/6.)+.142*np.cos(.38*i)
                beta=np.clip(beta,-1.16,1.41)
                z1=course(x1,s)+band(x1)*beta+rng.normal(0,.20+stray*.13)
                fan=.292*np.cos(.92*x0+.33*s)+.16*np.sin(x0*2.15-.58*s)
                z1+=taper*(fan+.27*v+(delta+.14*np.sign(v) if guard else .0))
                z1+=release*(.80*tuft+.31*distal.normal()-.15)
                z1+=release*dropout*(.64*tuft-.3)
                z1+=front*(.55+.38*delta if guard else .062*v)
                z1+=.11*delta+.14*(1.-taper)*v*guard
                xs=x0+(x1-x0)*w-sine*((1-t)*.332+rng.uniform(-.30,.37))
                bow=(.27+.25*u+.176*np.sin(x0*.75)+rng.normal(0,.24))*(1.-.46*tail)
                bow+=taper*(.19*np.cos(i*1.42)+delta*.23)
                bow+=release*(.27*tuft+.11*np.sin(.93*xx)+.17*delta)
                # Avoid a hooked silhouette on the few short guard hairs.
                bow+=release*(max(-.134,bow)-bow)
                z=z0+(z1-z0)*w+sine*(bow+.018*(1.-t)+.086*np.sin(w*4.1+i*.39))
                proj=np.array([sf.face(s*a,b) for a,b in zip(xs,z)])
                # Use two levels of spring. Adjacent follicles intermittently
                # lift together while the undersides remain close to the bone.
                v=rng.uniform(.14,.55)
                crest=.5+.30*np.cos(x0*1.24+s*.38)+.20*np.sin(.57*x0+.84*s)
                sprung=H(v,.252,.492)*(.41+.59*crest)
                lift=(.238+.52*v+.09*crest+1.03*sprung)*(.97-.43*tail+.17*(1.-t))
                bow3=np.sin(w*pi*(.803+.094*np.sin(.51*i)))**.83
                d=proj-.041+lift*bow3+w*(.108+.157*sprung)
                if stray:d+=sine*.314+w*.229
                paths.append(np.column_stack([s*xs,d,z]))
                rad=rng.uniform(.027,.050)*(.92+.14*t-.17*tail)
                if stray:rad*=.62
                rads.append(rad*np.maximum(.014,1.-w**1.92)**.65*(.36+.64*H(w,0.,.34)))
                values.append(rng.uniform(.023,.075)*(.88+.70*stray+.43*(1-t)))
    ob=hair_curves('Brow  /  individual follicles'+label,c,paths,rads,'Sable',[np.asarray(values)])
    ob['base']='None'
    ob['groom']='Rooted pairs, staggered depth, offset tufts and tapered guard hairs'
    ob['follicles']=len(paths)
    return ob

def finish(mat):
    """Anisotropic glints run down the raised strands, not across a card."""
    n=mat.node_tree.nodes
    link=mat.node_tree.links.new
    p=n['Principled BSDF']
    p.inputs['Roughness'].default_value=.429
    p.inputs['Specular IOR Level'].default_value=.342
    tint=p.inputs['Base Color'].links[0].from_socket
    tint.node.location=(-651,215)
    k=n.new('ShaderNodeBsdfHairPrincipled')
    k.model='CHIANG'
    k.parametrization='COLOR'
    k.location=(-293,558)
    k.label='Dark fibre   /   highlight'
    link(tint,k.inputs['Color'])
    for name,value in [('Roughness',.352),('Radial Roughness',.408),
                       ('Coat',.073),('IOR',1.476),('Random Roughness',.164)]:
        k.inputs[name].default_value=value
    blend=n.new('ShaderNodeMixShader')
    blend.location=(297,354)
    blend.inputs[0].default_value=.325
    link(p.outputs[0],blend.inputs[1])
    link(k.outputs[0],blend.inputs[2])
    out=n['Material Output'];out.location=(521,344)
    link(blend.outputs[0],out.inputs[0])

def soften_ends(head):
    """Final minor proportion adjustment. Keep the same follicles, palette,
    stagger and fans. Re-project each hair using its pre-edit lift profile.
    """
    import bpy
    from forms import Surface
    sf=Surface(head)
    for ob in bpy.data.collections['03   /   Brow'].objects:
        h=ob.data
        pos=h.attributes['position'].data
        p=np.empty(len(pos)*3,dtype='f')
        pos.foreach_get('vector',p)
        q=p.reshape(len(h.curves),-1,3)*np.array([1000.,-1000.,1000.])
        s=np.sign(q[0,0,0])
        x,d,z=np.moveaxis(q.copy(),-1,0)
        w=np.linspace(0.,1.,q.shape[1])[None,:]
        v=np.abs(x)
        idx=np.arange(len(q))[:,None]
        t=H(v,35.,56.)
        arch=course(v,s)
        air=.55+.28*np.sin(.492*idx+1.6*s)+.17*np.cos(1.66*idx)
        slip=.12*np.cos(.54*idx+.41*s)+.12*np.sin(1.72*v[:,:1]+.7*s)
        # The thickness is a single envelope running *along* the arch.
        # Keep the inner fan light and let the silhouette crest just before
        # the bend. Carry some weight through the turn and delay the taper.
        flow=spline(v,[(6,0.),(13,.003),(20,.017),(28,.041),(35,.079),
                       (41,.126),(46,.20),(49,.224),(52,.177),(55,.041),(58,0.)])
        run=spline(v,[(6,0.),(15,.02),(26,.52),(36,1.12),(42,1.55),
                      (47,1.61),(52,1.31),(56,1.01),(58,.95)])
        offset=(z-arch)
        z2=z+flow*2.8*np.tanh(offset/2.8)+.088*H(v,14.,30.)
        z2+=slip*w**1.51*(.77+.26*t)-.25*t
        x2=x+s*(run+.212*(air-.5)*w*H(v,10.,24.))
        radius=h.attributes['radius'].data
        r=np.empty(len(radius),dtype='f')
        radius.foreach_get('value',r)
        r*= (1.+.92*flow+.047*H(v,23.,46.)*H(v,56.,52.)).reshape(-1)
        radius.foreach_set('value',r)
        lift=d-np.array([sf.face(a,b) for a,b in zip(x.flat,z.flat)]).reshape(v.shape)
        depth=np.array([sf.face(a,b) for a,b in zip(x2.flat,z2.flat)]).reshape(v.shape)
        depth+=lift+.095*air**2*np.sin(pi*w*.784)
        result=np.stack([x2,depth,z2],axis=-1)
        pos.foreach_set('vector',(result*[.001,-.001,.001]).astype('f').reshape(-1))
        h.update_tag()
        print('BROW TIP',ob.name,round(float(abs(x2).max()-v.max()),3),'mm',flush=True)
