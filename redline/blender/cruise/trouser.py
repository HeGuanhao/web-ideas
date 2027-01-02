"""B twill seated fitting. The leg loops remain welded at the inseam.
Panel courses wrap the pelvis, then follow each individual patella pole.
"""
from tailoring import *

H=np.r_[np.linspace(618.,861.,87),np.linspace(861.,1494.,154)[1:],
        np.linspace(1494.,1688.,73)[1:],1690.,1691.1,1691.94,1692.15]
def panels():
    n=len(H)+3;m=121;j=86
    one=np.arange(n*m).reshape(n,m);two=one.copy()+one.size
    for ids in (one,two):ids[j:,-1]=ids[j:,0]
    two[:j+1,0]=one[:j+1,0]
    two[:j+1,-1]=one[:j+1,-1]
    _,enc=np.unique(np.stack([one,two]),return_inverse=True)
    ids=enc.reshape(2,n,m)
    assert ids.max()+1==len(rest(167))
    return ids

def shin(i,k):
    sign=sym(i)
    a,b,c=GOAL[i+2,:3]
    t=unit(b-a);s=unit(c-b)
    length1=length(b-a);length2=length(c-b)
    # The fabric is pulled up the tibia in flexion. The shoe collar and
    # the ankle ribbing have to remain visible under the trouser return.
    axial=mapcurve(k,[861.,930.,1100.,1221.,1360.,1552.,1689.,1692.15],
                   [163.,211.,341.,length1,length1+118.,length1+294.,length1+length2-83.,length1+length2-80.])
    w=axial-length1
    r=65.
    f=np.clip(.5+.5*w/r,0,1)
    T=unit((1.-f[...,None])*t+f[...,None]*s)
    tangent=np.clip(w+r,0.,2.*r)
    centre=b+w[...,None]*t+(s-t)*(tangent*tangent/(4.*r)+np.maximum(w-r,0.))[...,None]
    U=unit(np.array([sign,0.,0.])-T*(sign*T[...,0:1]))
    V=sign*np.cross(T,U)
    return centre,T,U,V,w

def knee_curve(i):
    # Closed starboard/port curves, pressed fronts centred on the patella.
    h=H[86:,None]
    a=np.linspace(0.,2.*pi,121)[None,:]
    n=-cos(a);p=sin(a)
    C,T,U,V,d=shin(i,h)
    radius=mapcurve(h,[861.,923.,1050.,1160.,1221.,1293.,1390.,1560.,1670.,1692.],
                   [90.,86.,79.,69.,66.,65.,64.,58.,56.,56.])
    front=mapcurve(h,[861.,948.,1071.,1160.,1221.,1293.,1370.,1520.,1640.,1692.],
                   [102.,98.,90.,84.,79.,80.,80.,73.,68.,68.])
    inside=ease(-p,.05,.86)
    outside=ease(n,-.39,.84)
    z=-1 if i else 1
    feel=2.62*gauss(a-pi*.5,.135)*ease(h,906.,1045.)*ease(h,1660.,1582.)
    feel+=2.34*gauss(a-1.5*pi,.186)*ease(h,1268.,1315.)*ease(h,1674.,1560.)
    # Asymmetric fans at the hollow of the knee. The loaded surface over
    # the patella is almost smooth, unlike the slack fabric beneath it.
    dy=d+28.*n+5.7*z
    feel+=inside*(5.8*fold(dy+21.,9.4)+7.6*fold(d-16.-19.*n,8.87)+4.16*fold(-dy+47.,11.7))
    feel+=ease(n,-.1,.89)*(4.3*fold(d-22.+61.*p,9.67)+3.7*fold(d+3.-26.*p,10.2))
    feel-=3.2*gauss(a-.81*pi,.46)*bell((d-17.)/27.)
    # Short returns on the outseam fade before the front plane of the
    # knee. Never wrap rings around the loaded part of the patella.
    at_side=gauss(a-pi+.17,.864)
    feel+=at_side*(5.4*fold(d+37.+55.*p+5.*z,11.3)
                  +4.05*fold(-d+25.+47.*p+3.*z,10.2)
                  +2.42*fold(d-72.+33.*p,13.3))
    feel+=gauss(a-2.46,.742)*(3.34*fold(h-945.+38.*n+24.*p,14.65)+2.77*fold(h-1007.+36.*p-29.*n,17.))
    # The hip draws on the upper medial side of the twill, the outseam
    # stays long and straight. No ripples down the shin.
    feel+=4.72*gauss(a-.39,.75)*fold(h-904.-45.*p+10.*z,11.8)
    feel+=3.85*gauss(a-.92,.72)*fold(h-951.-57.*p-10.*z,14.)
    feel+=2.54*gauss(a-.09,.79)*fold(h-1002.-97.*p,13.1)
    feel+=2.18*gauss(a+.72,.57)*fold(1617.-h+19.*p,14.)
    # The return line is reinforced with two thin stitched edges.
    feel+=.4*bell((h-1667.)/2.9)-.45*bell((h-1672.)/2.6)-.91*ease(h,1688.,1692.)
    x=(radius*(1.+.05*p*p)+feel)*n
    y=(front*(1.+.055*n*n)+feel)*p
    q=C+x[...,None]*U+y[...,None]*V
    # At the fork both halves share a single vertex and open gradually.
    fork=xyz(sym(i)*94.*(1.-cos(a)),109.-10.*p+12.*cos(a),555.-96.*p)
    fork[:,:,2]-=7.*bell((p-.94)/.32)
    # Avoid an abrupt change of slope where the side seam crosses the hip.
    q=mix(fork,q,ease(h,861.,997.))
    fade=(1.-ease(h,861.,997.))*ease(h,861.,896.)
    q[:,:,1]+=fade*19.
    q[0]=fork[0]
    # A weighted buttock, a slight compressive flattening at the
    # supporting edge and the break from the cushion behind the knee.
    floor=662.-.121*(q[:,:,1]-5.)-4.4*bell((q[:,:,1]-240.)/65.)
    q[:,:,2]-=np.logaddexp(0.,(q[:,:,2]-floor)/7.)*7.*ease(h,1280.,1140.)
    return q

def pelvis(i,leg):
    s=sym(i);theta=np.arange(121)/120.
    # Each key line runs from the fly around its own hip to the centre back.
    # The last descends between the thighs before the two inseams separate.
    atlas=np.array([
    [[0,61,424],[58,56,428],[111,31,441],[144,-7,459],[151,-51,470],
     [144,-92,494],[104,-135,510],[56,-157,514],[0,-161,513]],
    [[0,82,455],[50,77,449],[106,60,453],[149,10,476],[167,-41,502],
     [159,-100,532],[116,-144,556],[51,-164,564],[0,-167,563]],
    [[0,101,483],[49,92,463],[105,77,455],[162,45,479],[180,-9,540],
     [163,-89,591],[110,-131,614],[48,-151,622],[0,-148,617]],
    [[0,112,514],[43,99,476],[103,91,455],[167,74,483],[187,34,553],
     [166,-42,620],[99,-67,649],[38,-91,651],[0,-85,642]],
    [[0,117,538],[35,108,485],[97,103,454],[162,92,484],[188,69,557],
     [164,27,629],[98,8,660],[33,-4,645],[0,5,608]],
    [[0,120,549],[30,113,490],[95,106,454],[161,95,483],[188,86,557],
     [163,79,629],[96,70,657],[30,67,630],[0,77,578]],
    ],float)
    atlas[:,:,0]*=s
    lines=CubicSpline(np.linspace(0.,1.,9),atlas,axis=1)(theta)
    p=rest(167)[panels()[i,:87]]
    waist=bodice(p.reshape(-1,3)).reshape(p.shape)
    keys=np.concatenate([waist[[0,13]],lines,leg[None,0]],0)
    q=PchipInterpolator([618.,H[13],700.,733.,766.,796.,829.,849.,861.],keys,axis=0)(H[:87])
    # Continue the front fastening without placing a seam through the belt.
    q=mix(waist,q,ease(H[:87,None],651.,700.))
    x,d,z=q.transpose(2,0,1)
    t=H[:87,None]
    span=ease(t,676.,751.)*ease(t,870.,827.)
    drape=3.38*fold(t-746.-.42*abs(x),8.72)+2.7*fold(t-794.-.33*abs(x),11.2)
    u=span*drape*ease(d,1.,71.)*ease(abs(x),7.,35.)
    u+=span*2.2*fold(t-747.-.22*abs(x)+3.*s,13.4)*ease(d,7.,62.)*ease(abs(x),24.,72.)*ease(abs(x),132.,77.)
    q[:,:,1]+=.55*u
    q[:,:,2]-=u
    q[:,:,0]=s*np.abs(q[:,:,0])
    return q
def pants():
    ids=panels()
    a=load(BIND[167]);p=a['p'].astype(float)
    q=np.empty_like(p);g=[]
    for i in range(2):
        leg=knee_curve(i)
        hip=pelvis(i,leg)
        ring=leg[-1]
        n=unit(ring-ring.mean(0))
        axis=unit(GOAL[i+2,2]-GOAL[i+2,1])
        returns=np.stack([ring-n*1.11-axis*.48,ring-n*2.56-axis*4.7,ring-n*3.08-axis*13.8])
        g.append(np.vstack([hip[:-1],leg,returns]))
    for j in (0,-1):
        u=(g[0][:87,j]+g[1][:87,j])*.5
        u[:,0]=0.
        for x in g:x[:87,j]=u
    for i in range(2):q[ids[i]]=g[i]
    w=ease(p[:,2],651.,740.)*ease(p[:,2],986.,882.)
    q=relax(q,a['tri'].astype('i'),w,35,.43)
    dump(167,q)
    pull=Transfer(a,q)
    for i in range(168,208):
        dump(i,pull(rest(i)))
    for i in range(276,320):
        j=int(i>=298)
        if i in (297,319):
            p=rest(i)
            w=weights(p,12,BIND[i]['name'])
            q=skin(p,w)
            # Rib knit fills the ankle between the loafer and risen trouser.
            q+=ease(p[:,2],1630.,1544.)[:,None]*(-unit(GOAL[j+2,2]-GOAL[j+2,1])*41.)
        else:q=shoe(rest(i),j)
        dump(i,q)
if __name__=='__main__':pants()
