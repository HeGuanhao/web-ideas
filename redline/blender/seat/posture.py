"""Fit the seated B plate to the original car contact cage, in millimetres.
All garments move in the same space as the neck under the vest. Both hands,
the cuffs at the contact end of each forearm and the seated pelvis are pinned.
"""
import numpy as np
from reference import HEAD_SCALE,NEUTRAL,BLOCK_FACE,NECK_RATIO

def smooth(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)

def fit(q,group,name=""):
    from support import pad
    if group==11:return q
    if group==10:
        x,d,h=q.T
        seat=smooth(h,563.,650.)*smooth(d,-159.,-95.)*smooth(d,362.,216.)
        out=q.copy()
        out[:,2]+=6.95*seat
        pad(out,'cushion',seat,1.32,2.8)
        # The tilted instep shortens the front of the seated trouser. Carry
        # the whole hem and both darts across the same soft break. The
        # back of each leg hangs free just behind the corresponding heel.
        s=np.sign(x)
        u=s*x-np.where(s>0.,128.,110.)
        v=d-np.where(s>0.,562.,598.)-.45*(h-806.)
        front=smooth(v,7.,81.)
        grab=smooth(h,670.,792.)*front
        off=np.exp(-((u-5.)/39.)**2)
        overlap=np.exp(-((u+7.)/25.)**2)
        out[:,2]-=grab*(7.7+22.5*off+(1.-s)*2.9*overlap)
        out[:,2]-=3.4*smooth(h,765.,859.)*smooth(-v,8.,62.)
        out[:,0]+=s*(2.4*np.tanh(u/21.)-1.65)*smooth(h,710.,811.)
        edge=h-748.-.28*u+.12*s*u
        fold=3.21*np.exp(-((edge+8.)/10.)**2)-3.5*np.exp(-((edge-1.)/6.5)**2)
        out[:,1]+=front*(fold+3.6*np.exp(-((edge-13.)/11.8)**2))
        out[:,1]-=4.9*smooth(h,763.,846.)*smooth(-v,3.,45.)
        return out
    if group==12:
        # Both shoes rest on the angled heel pads. The sock under the
        # trouser follows the sloping tibia and turns at the ankle.
        out=q.copy()
        if 'sock' in name:
            x,d,h=q.T
            out[:,1]-=np.interp(h,[670.,751.,781.,801.,835.],[101.,61.,41.,21.,0.])
        out[:,2]+=.69
        return out
    if group>8:return q
    if group<7:
        skull=NEUTRAL+(q-BLOCK_FACE)*NECK_RATIO
        if group in (1,2):
            from optics import shape
            skull=NEUTRAL+HEAD_SCALE*shape((skull-NEUTRAL)/HEAD_SCALE,name)
        if group==6:
            # Fold only the outside ends inwards and flick the forelock
            # above the far iris. Preserve the roots, part line and nape.
            x,d,z=((skull-NEUTRAL)/HEAD_SCALE).T
            fan=smooth(abs(x),58.,121.)*smooth(z,41.,4.)
            fringe=smooth(d,98.,124.)*smooth(-x,-7.,21.)*smooth(-x,77.,51.)*smooth(z,-33.,10.)
            skull[:,0]-=(np.sign(x)*9.25*fan+2.7*fringe)*HEAD_SCALE
            skull[:,2]-=fringe*9.6*HEAD_SCALE
        if group!=1:return skull
    h0=NEUTRAL[2]-BLOCK_FACE[2]
    x,d,h=q.T
    # Restore the height compressed above the waistband. Keep the head
    # slightly forward of the clavicles and the sternum over the pelvis.
    upper=smooth(h,515.,204.)
    move=(NEUTRAL[0]-BLOCK_FACE[0])*upper
    move-=7.6*smooth(d,-20.,46.)*smooth(h,418.,284.)*smooth(h,155.,230.)
    dy=-19.*smooth(h,501.,261.)-4.6*smooth(h,491.,365.)*smooth(h,195.,314.)
    dh=(h0+8.)*upper
    # The short sleeve-side deltoid had been carried at shoulder height
    # all the way from the acromion to the elbow. Rotate the load line
    # down toward the door bead. The underside picks up earlier.
    if group==8:
        shoulder=smooth(x,142.,234.)*smooth(x,403.,269.)*smooth(h,397.,295.)
        # Re-open the compressed armpit and drape the upper sleeve.
        dh+=shoulder*(4.4+8.8*smooth(h,213.,292.))
        dh+=smooth(x,224.,374.)*smooth(x,417.,376.)*smooth(h,319.,200.)*12.6
        # Support the elbow with the sill, and the right wrist on the wood.
        left=1.-smooth(x,265.,418.)
        wheel=smooth(-x,83.,167.)*smooth(d,-60.,138.)
        wheel+=smooth(d,105.,220.)*(1.-wheel)
        pin=left*(1.-wheel)
        move*=pin
        dh*=pin
        dy*=pin
        # Allow weight at the outside of the elbow. Forward of this point
        # the bent forearm rolls over the sill and the cuff stays fixed.
        elbow=smooth(x,259.,386.)*smooth(x,457.,413.)*smooth(d,95.,-22.)
        move-=12.6*elbow
        dy-=9.2*elbow
    out=q+np.column_stack((move,dy,dh))
    if group==1:
        blend=smooth(h,87.,162.)[:,None]
        out=skull+(out-skull)*blend
    if group==8:
        # Fill out the proximal sleeve and level the ledge where the two
        # shoulder tapes used to turn over the deltoid at a right angle.
        X,D,H=out.copy().T
        bell=lambda a:np.exp(-a*a)
        gate=smooth(X,85.,151.)*smooth(X,384.,301.)*smooth(D,51.,-31.)
        crest=12.8*bell((X-202.)/59.)-6.1*bell((X-130.)/34.)-6.*bell((X-308.)/46.)
        out[:,2]+=gate*crest*smooth(H,241.,136.)
        out[:,2]+=7.4*smooth(H,213.,269.)*gate*bell((X-256.)/75.)
        out[:,1]+=9.7*bell((H-174.)/57.)*bell((X-203.)/57.)*smooth(D,-111.,-33.)
        # A broad contact across the anterior deltoid, not the deep notch
        # left by turning a relaxed shoulder out onto the door. Match both
        # sides of the armhole with a single displacement field.
        joint=225.-.158*(H-166.)
        cap=bell((X-joint)/42.)*bell((H-167.)/68.)
        out[:,1]+=32.8*cap*smooth(D,-157.,-88.)
        out[:,2]-=5.7*bell((X-224.)/59.)*smooth(H,182.,133.)
        # Knit follows the pectoral plane and relaxes into the waistband.
        panel=smooth(abs(X-12.),9.,62.)*smooth(abs(X-12.),187.,111.)
        cut=smooth(D,-82.,10.)*smooth(D,114.,23.)
        out[:,1]+=panel*cut*(9.7*bell((H-205.)/69.)+2.8*bell((H-313.)/97.))
        flank=smooth(abs(X-13.),53.,125.)*smooth(abs(X-13.),243.,164.)
        out[:,0]+=np.sign(X-13.)*flank*(6.9*bell((H-242.)/81.)+4.4*bell((H-369.)/91.))*smooth(D,147.,31.)
        # Bring the underside of the flexors down on to the rail. Spread
        # the load along the ulna, leaving the glove attachment at rest.
        arm=smooth(X,253.,411.)*smooth(D,153.,71.)
        out[:,2]+=arm*(13.5+4.35*smooth(D,42.,-13.))
        pad(out,'rail',smooth(X,265.,306.)*smooth(D,188.,145.),.94,2.05)
        # Support the scapulae and lumbar region through the knit.
        back=smooth(-D,89.,162.)*smooth(H,104.,178.)*smooth(H,505.,471.)
        back*=smooth(abs(X),264.,164.)
        pad(out,'back',back,1.38,3.5)
    return out
