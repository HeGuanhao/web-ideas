"""Pose the door hand in its own orthonormal frame.

The angular controls still operate in knuckle space. The wrist, not the
phalanges, bears the weight at the crown of the painted door. Units are mm.
"""
import numpy as np

def ease(x,a,b):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)

def frame(pronation,flexion,outward):
    a,b,c=np.radians([-pronation,flexion,-outward])
    ca,cb,cc=np.cos([a,b,c]);sa,sb,sc=np.sin([a,b,c])
    return (np.array([[cc,-sc,0],[sc,cc,0],[0,0,1.]])
            @np.array([[1.,0,0],[0,cb,-sb],[0,sb,cb]])
            @np.array([[ca,0,sa],[0,1.,0],[-sa,0,ca]]))

R=frame(29.7,24.6,22.4)
ORIGIN=np.array([430.,257.,291.])
WRIST=np.array([468.,235.,295.1])
OFFSET=WRIST-R@ORIGIN
def local(p):
    return (p-OFFSET)@R
def vehicle(p):
    return p@R.T+OFFSET

def hang(q,p):
    # The fitted glove is still a single continuous surface all the
    # way under the sleeve. Extend its concealed portion into the wrist.
    # The skin-to-leather boundary sits within the rolled wristband.
    r=vehicle(q)
    y=p[:,2]
    # The strap compresses the heel, the dome of the palm lifts clear.
    r[:,2]+=4.51*np.exp(-((y-807.)/17.)**2)+.58
    # The forearm runs underneath the cuff. Blend the two skin creases
    # into the side of the wrist, away from the knuckles.
    # The jacket is pushed back. Recover anatomical wrist diameter where
    # the original standing glove cuff was hidden inside the ribbing.
    age=ease(y,799.,763.)
    t=np.clip((y-753.)/45.,0.,1.)
    tube=np.column_stack((440.+27.1*t,140.+94.*t,279.8+16.5*t))
    center=np.column_stack((460.+.157*(y-762.),210.+.606*(y-762.),274.+.628*(y-762.)))
    rel=r-center
    # Undo a portion of the pronation as far back as the cuff opening.
    rel[:,0]*=1.+.193*age
    rel[:,1]*=1.-.29*age
    rel[:,2]*=1.+.23*age
    transition=1.-ease(y,783.,798.)
    axial=tube+rel
    r+=(axial-r)*transition[:,None]
    r[:,2]-=.69*np.exp(-((y-789.)/3.4)**2)*ease(r[:,0],449.,479.)
    # Match the yoke of the slipped-back cuff in vehicle coordinates.
    # The bottom of the hand is lower than the centre of the sleeve. Blend
    # that offset across the open wrist, after rolling the hand into pose.
    x,station,z=r.T
    inner=1.-ease(station,178.,216.)
    clearance=1.-ease(station,183.,203.)
    x+=clearance*(.81-.056*(x-(448.5+.253*(station-176.))))
    z-=inner*(6.78+.063*(176.-station))+.078*clearance*(z-(289.7+.096*(station-176.)))
    return r
