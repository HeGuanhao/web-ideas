"""Curved transverse sections for the hair sculpt, in neutral pose."""
from meshkit import *

def section(profile,i,m,seed,breadth):
    # Trace the dominant crest; one or two lesser lobes roll in and out.
    # These are offsets in the cage, retained with a clay material override.
    t=i/(m-1)
    y=next(j for j,p in enumerate(profile) if p[0]>.95 and p[1]<.078)
    cap=np.asarray(profile[:y+1])
    count=40 if breadth>=20 else 32 if breadth>=13 else 23
    value=smooth((breadth-6.2)/9.)
    offset=.242*sin(3.36*t-.61+seed*.69)*value
    wh=lin(1.,.878+.145*sin(t*pi+.31*seed),value)
    palm=.87+.13*cos(seed*1.33)
    a=.15+.232*sin(.5+seed*.931+2.5*t)+.183*t
    b=-.51+.144*cos(t*2.64+.7*seed)
    h=smooth((t+.01)/.36)*smooth((1.02-t)/.127)
    output=[]
    for x in np.linspace(-1.,cap[-1,0],count+1):
        aa=x+offset*(1-x*x)*.889
        v=np.interp(x,cap[:,0],cap[:,1])
        weight=h*min(1.,v*2.45)
        bulge=.071*gauss((x-a-.12)/.171)-.192*gauss((x-a)/.065)
        shoulder=.054*gauss((x-b+.128)/.161)-.147*gauss((x-b)/.056)
        channel=bulge*palm+shoulder*smooth((breadth-10.)/7.)*(.71+.28*sin(seed*.62+.92*t))
        f=.624+.104*cos(4*t+seed*.56)
        if breadth>20 and seed%3:
            channel+=.036*gauss((x-f-.09)/.09)-.091*gauss((x-f)/.049)
        output.append((aa,v*wh+channel*weight))
    for x,v in profile[y+1:]:
        output.append((x+offset*(1-x*x)*.889,v*wh))
    return output
