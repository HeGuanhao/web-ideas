"""Shared 24 fps performance timing for the editable Blender files.

score.cjs samples the web curves at 60 Hz. Use fractional scene times to keep
the attack/release and eye-lead timings independent of either frame rate.
"""
import json,math,functools
import numpy as np
from reference import TMP,RELAX,FULCRUM,NEUTRAL,NECK_RATIO,neck_weight
from gesture import smooth

FPS=24
TURN=56
FIRST=78
@functools.lru_cache(None)
def cues():
    return json.loads((TMP/'score.json').read_text('utf8'))
def blink_keys():
    # Combine the two glances with one slow blink while still looking out.
    values={1:0.,24:0.,25:0.,264:0.}
    for k in cues()['glance']:
        f=TURN+FPS*(k['t']-.92)
        values[f]=k['blink']
    for f,scale in [(88,.99),(165,1.),(211,.87),(246,.78)]:
        anchor=.039 if f==88 else 0.
        for k in cues()['blink']:
            values[f+FPS*(k['t']-.25)]=max(anchor,scale*k['closure'])
    return sorted(values.items())
def score(yaw=48.,pitch=2.8):
    # Frame / yaw, pitch, bank / delayed upper body / gaze / cheek lift.
    angles=np.radians([yaw,pitch,11.2])
    keys=[(1,*angles,.52,.94,.73),(24,*angles,.52,.94,.73),
          (25,.087,.008,-.012,0.,0.,.058)]
    for i,k in enumerate(cues()['glance']):
        if i%3:continue
        f=TURN+FPS*(k['t']-.92)
        keys.append((f,k['yaw'],k['pitch'],k['tilt'],k['ribs'],
                     2.86*k['eyes'],.057+.665*k['soften']))
    for f,a,p,t,b,e,h in [
            (145,5.8,.44,-.8,.008,.002,.07),(158,5.5,.9,-.4,.007,-.01,.08),
            (162,5.4,1.,-.3,.005,-.04,.083),(167,3.2,2.,-.35,.008,-.62,.086),
            (173,-4.8,1.3,-.46,-.035,-.57,.092),(183,-14.5,-1.,-1.8,-.177,-.42,.13),
            (196,-18.7,-1.85,-2.,-.313,-.35,.14),(207,-17.9,-1.58,-1.66,-.298,-.37,.13),
            (213,-15.8,.51,-1.37,-.287,.13,.13),(219,-6.32,1.,-.9,-.226,.23,.1),
            (232,4.61,.79,-.53,-.038,.02,.061),(241,5.51,.48,-.71,.001,.01,.066),
            (254,5.32,.34,-.773,.018,.0,.073),(264,4.98,.46,-.68,0.,0.,.058)]:
        keys.append((f,*np.radians([a,p,t]),b,e,h))
    # Keep the diagnostic profile straight, then offer the long lens
    # vehicle shot outside the looping take.
    keys.extend([(270,*np.radians([4.98,.46,-.68]),0.,0.,.058),
                 (271,*angles,.52,1.11,.73),(273,*angles,.52,.93,.73)])
    return keys

def breathe(f):
    if f<25:return 0.
    t=(f-25)/FPS
    return float(smooth(t*1.57)*smooth((264.-f)/13.)*(.78*math.sin(1.52*t-.32)+.22*math.sin(2.96*t)))
def pose_shift(f,a,nod,bank,lean):
    if f<25:return np.zeros(3)
    breath=breathe(f)
    return np.array([7.3*lean+5.7*a,1.35*breath+4.8*a-4.6*lean,-.73*breath+1.91*lean+4.25*nod])

def turn(p,r):
    c=np.cos(r)
    s=np.sin(r)
    x,d,h=p.T
    y=c[:,1]*d-s[:,1]*h
    z=c[:,1]*h+s[:,1]*d
    X=c[:,2]*x+s[:,2]*z
    return np.column_stack((c[:,0]*X+s[:,0]*y,c[:,0]*y-s[:,0]*X,c[:,2]*z-s[:,2]*x))

def shoulder(p,neck=False):
    x,d,h=p.T
    w=(1.-smooth((abs(x-NEUTRAL[0])-106.)/284.))*(1.-smooth((d-67.)/151.))*(1.-smooth((h-225.)/221.))
    # Stop scapular slip at the seat pleats and isolate the loaded ulna.
    w*=1.-smooth((-d-108.)/69.)*smooth((h-109.)/67.)
    w*=1.-smooth((x-279.)/97.)*smooth((h-178.)/71.)
    if neck:w*=1.-neck_weight(p)
    a=w[:,None]*np.array([.187,.012,.043])
    delta=p-FULCRUM
    plus=turn(delta,a)-delta
    minus=turn(delta,-a)-delta
    return [
        ('Rib cage',.5*(plus-minus)+w[:,None]*[6.65,1.27,2.15]),
        ('Rib arc',.5*(plus+minus)),
        ('Respiration',w[:,None]*[0.,2.53,-1.82])]

def tendon(p):
    b=(p-RELAX)/NECK_RATIO
    x,d,h=p.T
    s=b[:,0]-7.-.064*(b[:,2]-87.)
    radius=39.-.39*(b[:,2]-81.)
    w=np.exp(-((abs(s)-radius)/10.2)**2)*smooth((b[:,1]-1.)/37.)
    w*=smooth((b[:,2]-62.)/31.)*(1.-smooth((b[:,2]-118.)/31.))
    return [(name,np.column_stack([.36*np.sign(s),.93*np.ones(len(p)),np.zeros(len(p))])
             *(1.58*w*(sign*s<0.))[:,None]) for sign,name in ((1,'SCM right'),(-1,'SCM left'))]
