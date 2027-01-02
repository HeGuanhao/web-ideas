"""Static drape for the standing pose, in mm.
Construct folds only where adjacent pieces compete for fabric. All displacements
are applied to the pattern before the zipper, stripes and sewing are laid on it.
The standing pose has no bag, pocket load, chest twist or raised arm.
"""
from pattern import *

def roll(q):
    """Fold cross section with an adjacent valley and a softer return."""
    return G(q/1.07)-.81*G((q-1.22)/.69)-.23*G((q+1.4)/1.19)

def gather(u,slack,depth,anchors):
    """Short vertical tucks in a band of excess girth at the rib attachment.
    u runs along the seam, slack is measured back from the stitched edge.
    """
    field=np.zeros_like(u)
    for pos,tilt,reach,width in anchors:
        v=(u-pos-tilt*slack)/(width+.074*np.maximum(slack,0.))
        field+=roll(v)*H(slack,-1.,9.)*H(slack,reach,8.)
    return depth*field

def shell(p,s,front):
    pattern=p.copy()
    x,d,h=np.moveaxis(p,-1,0)
    path=p if front else p[:,::-1]
    u=np.c_[np.zeros(len(p)),np.cumsum(length(np.diff(path,axis=1)),axis=1)]
    if not front:u=u[:,::-1]
    n=normals(p,False)
    if n[len(p)//2,35,1]*(1. if front else -1.)<0:n=-n
    # The lower armhole is the only source of traction above the pockets.
    # Measured along the front/back row, rather than a slash across the pec.
    r=u.max(1)[:,None]-u
    anchor=379.+1.4*s if front else 376.-s
    span=82. if front else 71.
    lift=anchor-.77*r+.0011*r*r
    tension=H(r,0.,14.)*H(r,span,12.)
    relief=tension*roll((h-lift)/(8.+r*.071))*(2.08 if front else 2.28)
    # A smaller trailing crease where the seam passes under the arm.
    relief-=1.08*H(r,0.,12.)*H(r,63.,8.)*G((h-anchor-9.-.29*r)/(6.8+.07*r))
    # Hem surplus is gathered into the smaller ribbing. The narrow pleats
    # at the seam broaden and flatten upwards. No folds on the mid back.
    slack=p[-4,:,2][None,:]-h
    at_band=u[-5,:][None,:]
    anchors=[(56.+5.*s,-.21,48.,7.7),(96.-6.*s,.083,39.,6.9),
             (164.+4.*s,-.31,54.,8.4),(191.+s,.19,41.,6.6)]
    if not front:anchors=[(46.+s*5.,.17,43.,8.3),(127.-5.*s,.21,51.,7.6),(184.+s,-.33,58.,8.7)]
    relief+=gather(np.broadcast_to(at_band,u.shape),slack,2.04,anchors)
    # Low bias pulls. The welt has a firm facing which holds its lower
    # end against the vertical slack above the waistband. The ridge starts
    # at the bartack, spreading and disappearing towards the centre zip.
    a=abs(x)
    if front:
        bit=128.5-a
        waist=573.-(.78+.031*s)*bit+.00081*bit*bit
        pull=H(bit,-9.,18.)*H(bit,97.,34.)*H(d,13.,71.)
        relief+=pull*(4.53+.32*s)*roll((h-waist)/(12.43+.042*bit))
        relief+=pull*2.26*roll((h-waist-14.7-.302*bit-2.83*s)/14.28)
        # Outer flank: hollow just under the projecting front of the
        # arm, a small lateral fold where the returned ease meets the rib.
        relief-=H(a,73.,136.)*H(r,0.,22.)*2.71*G((h-403.-.58*r)/47.)
        relief+=H(a,71.,139.)*H(r,0.,27.)*2.37*roll((h-585.-.44*r-1.71*s)/14.)
    else:
        # Length released at the back of the sleeve seam hangs from
        # the scapula. Keep the centre seam above the waist unbroken.
        rear=H(a,44.,125.)*H(r,0.,26.)
        relief+=rear*2.64*roll((h-399.+.78*r-2.74*s)/18.3)*G(r/88.)
        relief-=rear*2.47*G((a-133.-.092*(h-405.))/18.)*G((h-424.)/74.)
    # Only the bartacks dimple the empty pocket.
    if front:
        for a,z in ((106.75,449.),(128.5,573.)):
            relief-=.86*G((abs(x)-a)/10.)*G((h-z)/5.5)
    # Never displace a sewn boundary, including the shoulder slope.
    p+=n*(relief*H(r,0.,5.)*H(u,6.,24.)*H(slack,-1.,5.))[...,None]

    from drape import settle_knit
    # Pocket facing resists local relaxation while the waist and
    # lower armhole take up a small amount of vertical ease.
    pocket=H(abs(x),32.,69.)*H(abs(x),153.,116.)*G((h-544.-.53*(abs(x)-92.))/65.)
    warp=.073*G((slack-23.)/23.)+.024*G((slack-61.)/39.)
    if front:warp+=.049*pull+.013*pocket
    else:warp+=.013*G((h-560.)/62.)*H(r,0.,22.)
    warp+=.012*G((h-391.)/55.)*G(r/78.)
    weft=.027*G((slack-33.)/38.)+.0058*tension*G((h-393.)/39.)
    settle_knit(p,pattern,warp,weft,first=86,open_piece=True)

def sleeve(p,s):
    pattern=p.copy()
    n=normals(p,True)
    if s*n[93,0,0]<0:n=-n
    h=p[...,2]
    theta=np.arange(p.shape[1])*(2*pi/p.shape[1])
    # Track along the sleeve grain from its real armscye to the cuff.
    from_join=np.vstack((np.zeros_like(theta),np.cumsum(length(np.diff(p,axis=0)),axis=0)))
    alpha=np.arctan2(np.sin(theta-pi/2),np.cos(theta-pi/2))
    inward=H(-np.cos(theta),-.19,.72)
    # The front axillary fold starts on the front-inside quarter, only
    # where the arm closes against the chest. Short return at the back.
    inner=np.arccos(np.clip(-np.cos(theta),-1.,1.))
    run=from_join
    # Lengthwise excess of the sleeve when the upper arm hangs down.
    # Let the ridge peel away from the seam on its way over the bicep.
    # Keep just a short catch about an inch past the stitch on the back.
    reach=H(inner,.14,.76)*H(inner,2.34,1.16)
    pressure=H(run,0.,10.)*reach*(.8+.2*np.sin(theta))
    rise=2.75+14.86*inner+.78*inner**2+1.53*s*np.sin(theta)
    turn=(run-rise)/(7.81+1.4*inner)
    relief=3.77*pressure*roll(turn)
    # The lower return merges into the same anchor under the axilla.
    release=H(inner,.39,.73)*H(inner,2.03,1.08)
    relief+=2.78*pressure*release*roll((run-rise-7.6-16.72*inner)/11.0)
    # The forearm turns forwards only a few degrees. Measure the angular
    # change in the upper and lower sleeve to limit how much it can gather.
    center=p.mean(1)
    a,b,c=[center[np.argmin(abs(center[:,2]-z))] for z in (430.,509.,656.)]
    upper,lower=unit(b-a),unit(c-b)
    bend=np.arccos(np.clip(np.dot(upper,lower),-1.,1.))
    front=np.clip((lower[1]-upper[1])/.145,0.,1.)
    pressure=front*np.clip(bend/.166,0.,1.25)
    # A broad catch and a smaller return on the flexor side; the back
    # stretches smoothly over the elbow. Never form a horizontal ring.
    offset=alpha[None,:]*54.
    band=H(abs(alpha),1.91,.45)*(.81+.19*inward)
    elbow=b[2]+4.75+(.291-.027*s)*offset-.00127*offset**2+1.99*s
    relief+=pressure*band*(5.37*roll((h-elbow)/10.2)
             +3.98*roll((h-elbow-22.8+.64*offset+.0025*offset**2)/9.78)*G((offset+12.)/43.))
    # Compression where the sleeve narrows into the smaller wrist band.
    # More along the inner forearm. The two stripes stay almost straight.
    slack=p[-3,:,2][None,:]-h
    arc=np.broadcast_to(theta*42.,h.shape)
    relief+=gather(arc,slack,2.72,[(40.+s*2.8,.17,40.,7.),
                    (73.+s*3.,-.26,56.,7.9),(110.,.16,39.,7.3),
                    (155.-s*4.,.24,49.,7.6),(211.-s*5.,-.24,47.,7.7)])
    relief+=1.97*G((slack-19.-7.*np.sin(theta+.44*s))/11.)*inward
    # A little ease at the cuff, checked on the outside by the tape.
    # The point of maximum compression trails the rotated wrist.
    biased=np.sin(theta+.58*s)
    relief+=(1.76+.54*biased)*roll((slack-42.-16.*biased)/11.3)*H(slack,0.,12.)*(.4+.6*inward)
    relief+=pressure*1.86*roll((h-542.+21.*np.cos(theta)-s*4.)/19.65)*H(-np.sin(theta),-.23,.83)*inward
    # The inside elbow takes up slack all the way to the nearest seam.
    # Tension across the underside of the joint eases the outside stripe.
    relief+=pressure*(2.55*roll((h-elbow+3.04+11.14*np.cos(theta))/16.13)*
                       G((alpha+1.38)/.56))
    # Oblique return where the tape limits expansion of the cloth
    # at the elbow. Keep the extensor side smooth across the joint.
    relief+=pressure*G((alpha+1.24)/.59)*2.3*roll((h-elbow+21.-.19*offset+.91*s)/11.)
    relief+=pressure*G((alpha-.31)/.66)*1.79*roll((h-elbow-43.-.121*offset)/13.5)
    p+=n*(relief*H(run,0.,9.)*H(slack,0.,8.))[...,None]
    from drape import settle_knit
    # The inside of the bend has a shorter path than the outside.
    # Preserve the differential length through both pressure folds.
    hinge=G((h-523.)/48.)
    reserve=G((slack-32.)/32.)
    warp= .0034+.127*pressure*hinge*H(np.sin(theta),-.41,.92)
    warp+=.088*reserve+.0063*G((h-607.)/77.)
    weft=.034*reserve+.014*hinge
    settle_knit(p,pattern,warp,weft,first=60)
