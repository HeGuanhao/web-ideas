"""Secondary sculpture after the first Catmull-Clark pass.
No texture files are required. Scalar attributes separate maquette values.
"""
import bpy
from studio import DETAIL
import numpy as np
from cranium import G,S,H,B,spline
from numpy import sqrt,abs,sign,clip
def trace(a,z,anchors,width):
    # Smooth stroke along a broken anatomical contour.
    points=np.asarray(anchors)
    l=1e6
    for p,q in zip(points[:-1],points[1:]):
        x,y=q-p
        u=clip(((a-p[0])*x+(z-p[1])*y)/(x*x+y*y),0,1)
        l=np.minimum(l,(a-p[0]-u*x)**2+(z-p[1]-u*y)**2)
    return np.exp(-l/width**2)
def ear(q):
    x,d,z=q.T
    a=abs(x)
    sel=(a>60)&(d>-44)&(d<23)&(z>-54)&(z<25)
    r=q[sel]
    x,d,z=r.T
    s=sign(x)
    a=abs(x)
    # Project to a local oblique plane. Positive U goes toward the tragus.
    u=d+5.25-.45*(a-78)
    w=z-2.05
    h=a+.45*(d+5.25)+2.
    on=H(h,70,78)*H(a,62,70)*B(u,-26,11,4,5)*B(w,-34,4,6,6)
    def ridge(k,width):return trace(u,w,k,width)
    # Scapha, cymba conchae and triangular fossa
    scapha=[(0,6.1),(-6,6),(-12,4.25),(-16,1),(-18,-4),(-18,-10),
            (-17,-16),(-15,-20),(-13,-24),(-9,-28),(-3,-31)]
    m=-1.65*ridge(scapha,2.02)
    m-=1.65*G((u+6)/5)*G((w+2)/3)
    m+=1.95*ridge([(-12,1),(-11,-3),(-10.5,-7),(-11,-11),(-11.5,-15),
                   (-10.5,-20),(-7.5,-24),(-5,-27),(-1,-29)],2.94)
    m+=1.73*ridge([(-10,-9),(-8,-6.2),(-5,-4),(-1,-3),(1.4,-3.5)],2.01)
    m-=.84*ridge([(-7,-10),(-5,-8),(-3,-8),(1,-9)],1.95)
    # Upper helix sweeps over the entrance. Antitragus and notch.
    m+=2.1*ridge([(9,-5),(7,-9),(4,-12),(0,-13),(-3,-13.5)],2.65)*H(h,68,75)
    m+=1.6*G((u+1)/3.25)*G((w+30.75)/3)
    m-=1.56*G((u-6)/2.55)*G((w+31.75)/2.65)
    m+=1.04*G((u-12.9)/2.35)*G((w+20)/4.36)
    m-=.80*ridge([(15,-12),(14,-16),(15,-20)],2.2)
    m+=.88*G((u-5)/5)*G((w+40)/5.2)
    fall=H(h,60,75)*H(a,61,69)*B(u,-26,13,5,6)*B(w,-34,5,7,5)
    # The conchal wall descends more steeply than the rim.
    m=m*on+fall*(2.02*G((u+3)/3.1)*G((w+29)/4.3)+2.85*G((u-5.6)/4.9)*G((w+15)/3.1))
    r[:,0]+=s*m*.86
    r[:,1]+=m*.46
    r[:,2]+=1.6*G((u-6)/3.2)*G((w+29)/4.8)*fall
    q[sel]=r
    return q
def relief(q):
    # Oblique cartilage frame. Slide the crura together over the shallow
    # cymba. Keep their bifurcation separate from the transverse helix.
    x,d,z=q.copy().T
    a=abs(x)
    mask=(a>57)&(d>-42)&(d<28)&(z>-45)&(z<17.1)
    x,d,z=q[mask].copy().T
    a=abs(x)
    h=(a-75)*.9063+(d+5)*.4226
    u=-(a-75)*.4226+(d+5)*.9063
    def stroke(keys,w):return trace(u,z,keys,w)
    sup=stroke([(-11,-10),(-11,-6),(-12,-2),(-13,2),(-13,4)],2.52)
    inf=stroke([(-11.2,-10.9),(-9.6,-7.18),(-6.8,-4.52),(-4,-3.06),(-1.,-2.08)],3.38)
    plate=stroke([(-3.7,-16.4),(-.58,-14.7),(1.64,-13.32),(3.7,-11.76),(4.4,-9.8),
            (5.4,-7.2),(5.56,-4.4)],3.11)
    scaph=stroke([(-14.,4),(-16.,-2),(-16.35,-7),(-15.,-14),(-12.5,-21),
            (-8.6,-27),(-4.6,-31)],1.91)
    outer=stroke([(-16,8),(-19,4),(-20.4,-1),(-20,-6),
            (-18.9,-12),(-17,-17),(-15,-22),(-11.5,-27),(-8,-30)],2.48)
    deeper=G((u-.28)/9.2)*G((z+18.63)/10.15)
    adv=2.71*deeper
    adv+=2.1*sup+3.47*inf
    adv+=7.83*plate*H(h,7.,-6.)
    adv+=2.62*G((u-4)/5)*G((z+9)/6)
    adv+=1.52*G((u-7.)/3.41)*G((z+4.)/6.1)*H(h,-2.22,1.2)
    adv+=2.26*G((u-4.72)/4.8)*G((z+12.28)/2.31)
    # In the inferior conchal wall the deep surface returns to the lobe,
    # breaking the otherwise straight shadow of the external meatus.
    adv+=H(h,4.,-6.6)*(7.7*G((u-10.6)/8.5)*G((z+30.)/6.6)
                        +2.4*G((u-2.3)/7.3)*G((z+24.)/3.1))
    adv-=.68*G((u+5.6)/2.95)*G((z-1.)/4.3)
    adv+=2.33*outer-2.24*scaph
    adv+=1.36*G((u+8)/4.7)*G((z+21)/4.3)
    adv+=2.05*G((u-3.8)/3.6)*G((z+29.8)/3.13)
    adv-=1.1*G((u-8.7)/3.44)*G((z+30.5)/2.25)
    tragus=G((u-12.72)/4.29)*G((z+21.6)/4.72)*H(h,-5.5,.5)
    adv+=4.97*tragus-2.39*G((u-16.33)/2.06)*G((z+20)/5.83)
    adv+=1.66*G((u+6.8)/6.4)*G((z+20.63)/4.79)
    adv+=1.64*G((u+1.7)/4.88)*G((z+14.6)/3.3)
    adv-=1.59*G((u-2)/4.87)*G((z+18.2)/2.83)
    adv*=H(h,-13.6,-6.87)*H(z,12,6)
    adv*=B(u,-23,16,3.8,4.15)
    shift=-2.69*tragus-2.67*G((u-12.6)/3.9)*G((z+28)/3.8)*H(h,-5.,1.)
    shift+=2.8*G((u-4.2)/4.51)*G((z+26.8)/4.6)*H(h,-2.,5.)
    q[mask,0]+=sign(x)*(.9063*adv-.4226*shift)
    q[mask,1]+=.4226*adv+.9063*shift
    q[mask,2]+=1.92*G((u-4.2)/4.5)*G((z+27.4)/3.8)*H(h,-3,4)
    return q

def sculpture(q):
    q=relief(ear(q))
    x,d,z=q.copy().T
    a=abs(x)
    # Eye bag, lower orbital rim, lid fold and nasal ala.
    o=H(d,78,92)
    bottom=-5.16+.12*(a-30)+.012*(a-30)**2
    t=H(a,17,26)*H(a,52,42)*o
    q[:,1]+=t*(.26*G((z-bottom+1.65)/1.93)-.38*G((z-bottom+4.48)/2.15))
    # Retain a narrow double-lid fold even in the shadow of the frame.
    upper=spline(a,[(15,0),(18,1.26),(23,3.82),(28,5.5),(34,6.35),(39,6.56),(44,5.72),(49,3.1),(54,1.8)])
    lid=H(a,15,25)*H(a,52,45)*H(d,68,92-.26*(a-20))
    q[:,1]+=(.274*G((z-upper+1.14)/1.24)-.474*G((z-upper)/.837))*lid*(0. if DETAIL else 1.)
    q[:,1]-=.23*G((z-bottom+1.3)/.81)*t
    q[:,1]-=.36*G((a-17)/4)*G((z+6.1)/2.75)*o
    q[:,1]+=.48*G((a-40)/10)*G((z-14.)/4.3)*o
    q[:,1]-=.43*G((a-18)/6)*G((z-4.6)/3.25)*o
    q[:,1]+=.32*G((a-14.25)/3.8)*G((z+41.5)/3.6)*H(d,105,113)
    q[:,1]-=.49*trace(a,z,[(15.6,-38.8),(16.7,-41.4),(16.5,-44),(15.1,-46.1),(11.9,-47.2)],1.7)*H(d,99,107)
    q[:,1]+=.55*G((a-4)/5.4)*G((z+38)/4.3)*H(d,120,127)
    q[:,1]-=.47*G((z+40)/2.4)*G(a/4.25)*H(d,121,127)
    q[:,2]-=.55*G((z+40)/5.)*G(a/6.1)*H(d,119,125)
    # Round the nasal tip in profile and turn the lower wings out.
    q[:,1]-=1.02*G((z+35)/9.)*G(a/6.9)*H(d,116,128)
    q[:,1]+=.71*G((z+41)/6.)*G((a-8.25)/3.7)*H(d,112,121)
    q[:,2]+=.72*G((z+41.5)/5.)*G((a-8.)/4.)*H(d,110,118)
    q[:,2]-=.84*G((z+39.5)/4.65)*G((a-13.)/3.6)*H(d,99,112)
    # Philtral columns and a gentle lip roll. A small central tubercle
    # breaks the long line of contact. Vermilion receives a denser clay.
    lip_top=spline(a,[(0,-61.6),(3.5,-61.2),(6.5,-60.9),(10,-61.5),(15,-63.2),(20,-64.85),(24,-65.88),(30,-66.7)])
    lip_bot=spline(a,[(0,-75.4),(6,-75.1),(10,-74.1),(15,-72.46),(20,-69.63),(24,-66.97),(30,-67)])
    p=H(d,103-.36*a,109-.36*a)
    q[:,1]+=p*H(a,23,13)*(.30*G((z-lip_top)/1.28)-.14*G((z-lip_top-1.55)/1.35))
    q[:,1]+=.53*G((z+65.8)/1.6)*G(a/3.45)*p
    q[:,2]-=.43*G((z+67)/2.25)*G(a/3.03)*p
    q[:,1]-=.29*G((z+71.7)/3.05)*G(a/2.68)*p
    q[:,1]+=.24*G((z+73.8)/2.23)*G((a-6)/6.4)*p
    q[:,1]-=.31*G((z+67)/1.96)*G((a-25.4)/2.83)*p
    q[:,1]+=.26*G((z+68)/2.76)*G((a-28.9)/3.82)*p
    # A continuous bow with a quiet upturn at both corners.
    q[:,1]-=.47*G((z+60.6)/2.56)*G((a-6.5)/4.1)*p
    q[:,2]-=.39*G((z+59)/4.1)*G((a-6)/4.9)*p
    q[:,1]+=.37*G((z+71.2)/2.29)*G(a/15.)*p
    q[:,1]+=.84*G((z+80.8)/5.22)*G(a/12.8)*p
    q[:,2]+=(.62+.11*sign(x))*G((z+66)/6.3)*G((a-22.9)/6.2)*H(d,85,99)
    q[:,2]-=.22*G((z+67)/3)*G(a/8.7)*p
    q[:,0]+=1.01*sign(x)*G((z+67.)/9)*G((a-23.)/12.4)*H(d,83,102)
    q[:,1]+=1.24*G((z+99)/6.42)*G(a/14.2)*H(d,81,104)
    q[:,2]-=1.14*G((z+107)/4.8)*G(a/15.)*G((d-94.)/11)
    q[:,1]-=.66*G((z+87)/5.54)*G(a/14.8)*H(d,87,104)
    # Slight hollows either side of the chin pad.
    q[:,1]-=.42*G((z+88)/5.5)*G((a-16)/4.94)*p
    q[:,1]+=.24*G((z+92)/7)*G((a-7)/6.9)*p
    q[:,1]+=.86*G((z+137)/8.1)*G(a/9)*H(d,15,37)
    q[:,1]-=.64*G((z+151)/9.4)*G((a-12)/7.9)*H(d,15,30)
    tint=H(z,lip_bot-1.35,lip_bot+1.28)*H(z,lip_top+1.2,lip_top-1.06)*H(a,26.8,22.8)*H(d,87,97)
    # Toning of the eye ledge and crevice. No drawn contour lines.
    tint+=.75*G((z+1.42)/8.41)*G((a-33)/18)*o
    tint+=.42*G((z-upper)/.958)*lid*(0. if DETAIL else 1.)
    tint+=.35*G((z+43)/3.5)*G((a-9)/4.5)*H(d,102,111)
    return q,tint

def soften(q,m):
    # Selective tangential relaxation at the thin return of the concha and
    # at the notch. Keep the main relief, remove small cusps at the return.
    edges=np.empty(len(m.edges)*2,dtype=np.int32)
    m.edges.foreach_get('vertices',edges)
    x,d,z=q.T
    a=abs(x)
    u=-(a-75)*.4226+(d+5)*.9063
    h=(a-75)*.9063+(d+5)*.4226
    w=(.81*G((u-10.25)/7.78)*G((z+31.4)/5.2)
       +.45*G((u-7.7)/5.45)*G((z+11.5)/7.71)
       +.29*G((u+9)/11.41)*G((z+3.6)/13)
       +.11*G((u-5.)/18.2)*G((z+15.)/15.2))
    w*=H(a,53,66)*H(h,-16,-8)*H(z,14,6)*H(z,-44,-37)
    w=np.minimum(.81,w)*(.999-.993*G((u-5.4)/6.7)*G((z+5.2)/6.1))
    ed=edges.reshape(-1,2)
    ed=ed[(w[ed[:,0]]>.001)|(w[ed[:,1]]>.001)]
    i,j=np.concatenate((ed,ed[:,::-1])).T
    ids=np.unique(i)
    n=np.bincount(i,minlength=len(q))
    buf=np.empty_like(q)
    for k in range(12):
        buf[ids]=0.
        np.add.at(buf,i,q[j])
        q[ids]+=(buf[ids]/n[ids,None]-q[ids])*w[ids,None]
    # Feather the intertragic notch into the lobe. The anterior edge of
    # the concha is shallower at the notch than at the canal entrance.
    x,d,z=q.copy().T
    a=abs(x)
    h=(a-75)*.9063+(d+5)*.4226
    u=-(a-75)*.4226+(d+5)*.9063
    h0=H(h,-11.,-4.)
    lower=G((u-11.4)/5.4)*G((z+30.64)/4.35)*h0
    move=2.46*lower*H(h,7.52,-.21)
    move+=1.43*G((u-4.1)/4.33)*G((z+27.74)/2.71)*H(h,1,6.32)
    move+=1.1*G((u+13.25)/4.41)*G((z+24.)/8.83)*h0
    move-=.79*G((u+10.55)/2.2)*G((z+25.6)/5.23)*h0
    move-=1.33*G((u-13.94)/2.86)*G((z+20)/6.4)*h0
    move+=.97*G((u-9.34)/3.2)*G((z+22)/3.8)*H(h,-3.88,3.)
    move-=1.16*G((u+.9)/3.41)*G((z+18.5)/2.4)*h0
    move+=.83*G((u+.6)/5.1)*G((z+14.57)/3.4)*h0
    q[:,0]+=sign(x)*.9063*move
    q[:,1]+=.4226*move
    q[:,2]+=1.43*lower
    return q

def refine(head):
    bpy.context.view_layer.objects.active=head
    head.select_set(True)
    bpy.ops.object.modifier_apply(modifier=head.modifiers[0].name)
    head.select_set(False)
    m=head.data
    co=np.empty(len(m.vertices)*3,dtype=np.float32)
    m.vertices.foreach_get('co',co)
    q=co.reshape(-1,3)*[1000.,-1000.,1000.]
    q,tint=sculpture(q)
    q=soften(q,m)
    if DETAIL:
        from anatomy import mandible,refine_lids
        q=mandible(q,m)
    m.vertices.foreach_set('co',(q*[.001,-.001,.001]).astype(np.float32).ravel())
    at=m.attributes.new('Clay concentration','FLOAT','POINT')
    at.data.foreach_set('value',tint.astype(np.float32))
    m.update()
    # These gray values are a removable diagnostic layer.
    mat=m.materials[0].copy()
    mat.name='Clay   /   Pearl with grey slip'
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    attr=nodes.new('ShaderNodeAttribute');attr.attribute_name=at.name;attr.location=(-690,130)
    mix=nodes.new('ShaderNodeMixRGB');mix.location=(-430,160)
    mix.inputs[1].default_value=(.427,.427,.427,1)
    mix.inputs[2].default_value=(.242,.242,.242,1)
    link(attr.outputs['Fac'],mix.inputs[0])
    link(mix.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
    m.materials[0]=mat
    sub=head.modifiers.new('Polish   /   Catmull-Clark','SUBSURF')
    sub.levels=1;sub.render_levels=1
    sub.show_only_control_edges=True
    return refine_lids(head) if DETAIL else head
