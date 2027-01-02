"""One loop, one clock for every lens. Resting f49 remains outside the acting range."""
from stage3 import *
from cuesheet import *
FRAMES=np.arange(FIRST,LAST+1)
SECONDS=(FRAMES-FIRST)/FPS
PAD=np.array([366.95,159.5,352.59])
ROLL=15.85

def ramp(t,start,end,shape=0.):
    s=np.clip((t-start)/(end-start),0.,1.)
    u=s+shape*s*(1.-s)
    return u**3*(10.+u*(-15.+6.*u))
def curve(t,a,b,c,d,shape=0.):
    return ramp(t,a,b,shape)*(1.-ramp(t,c,d,shape))
def pulse(t,c,width):return np.exp(-((t-c)/width)**2)

def handtime(t):
    return curve(t,2.39,3.095,5.28,6.265,.135)
def wrist(t):
    # Roll about the contact patch on the door. The proximal wrist travels
    # with a real hand IK target. The fingertips do not pull the arm longer.
    w=handtime(t)
    m=Y(-ROLL*w)
    return m,PAD-m@PAD

@lru_cache(None)
def played():
    # Land each note on a frame without flattening the easing of its attack.
    k=[n['t'] for n in score()['beats']]
    sequence=score()['touch']
    t=np.interp(SECONDS,[0.,ENTRY,*[(f-FIRST)/FPS for f,i in notes()],ENTRY+2.6,PERIOD],
                [0.,0.,*k,2.6,2.6])
    data=np.array([n['angles'] for n in sequence])
    tt=[n['t'] for n in sequence]
    a=np.stack([np.interp(t,tt,col) for col in data.reshape(len(data),-1).T],axis=-1)
    a=a.reshape(-1,4,3)
    for br,(f,i) in zip(score()['beats'],notes()):a[f-FIRST,i]=br['angles'][i]
    return a
