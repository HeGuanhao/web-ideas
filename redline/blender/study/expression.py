"""Closed half-smile. Loops are part of the same surface as the cheek.
All values are control landmarks in mm. The lip line turns IN under the
upper lip, including at both corners. There is no overlaid line or decal.
"""
from meshkit import *

# Distribute edge loops along the tubercle as well as the corners.
U=[0,.022,.066,.130,.202,.28,.359,.436,.50,.564,.641,.72,.798,.87,.934,.978,1]

def seam(t):
    # A relaxed side, a shallow Cupid's bow, and a single raised corner.
    return (-68.67+.36*t+.135*t*t+2.66*t**7+.88*(1.-t)**6+.275*sin(2*pi*t)
            -.432*gauss((t-.51)/.076)+.199*gauss((t-.392)/.105)
            +.112*gauss((t-.63)/.091)-.18*gauss((t-.067)/.064))

def courses(t):
    a=abs(2*t-1)
    tip=gauss((t-.51)/.092)
    peak=gauss((a-.26)/.17)
    bow=1.22*peak-.53*tip
    pad=gauss((a-.31)/.29)
    # Shadow width varies with the overlap and with the pull on each corner.
    edge=(.52+.132*tip+.068*peak-.127*gauss((t-.71)/.127)
          +2.28*gauss((t-.972)/.067)+1.23*gauss((t-.04)/.064))
    # width beyond the corner, upper and lower z, upper and lower projection
    yield 5.69,9.4+.6*bow,-10.98,-3.55+.43*peak,-6.46
    yield 4.64,7.12+.94*bow,-8.72,-2.83+.41*peak,-5.6
    yield 3.48,5.57+bow,-7.80,-1.93+.52*peak,-5.18+.64*pad
    yield 2.74,4.74+bow,-6.99,-1.02+.62*peak,-3.89+.58*pad
    yield 2.12,3.61+.74*bow,-5.57,-.24+.45*peak,-2.61+.32*pad
    yield 1.56,2.46+.51*bow,-3.82,.48+.21*peak,-1.33+.288*pad
    yield 1.13,1.57+.26*bow,-2.13,.734+.113*tip,-1.24+.139*pad
    yield .79,edge+.55,-edge-.58,.64+.13*tip,-1.34
    yield .53,edge,-edge,.33+.034*tip,-1.56
    yield .31,.52*edge,-.55*edge,-.41,-1.89
    yield .11,.14,-.14,-1.91,-2.25
    yield 0.,.085,-.085,-2.51,-2.57

def lip_loop(b,hh):
    a,g=hh[-1],hh[1]
    top=[a[14,6],a[13,6]]+[a[12,i] for i in range(6,0,-1)]+[g[12,i] for i in range(7)]+[g[13,6],g[14,6]]
    low=[a[14,6],a[15,6]]+[a[16,i] for i in range(6,0,-1)]+[g[16,i] for i in range(7)]+[g[15,6],g[14,6]]
    prev=top+low[-2:0:-1]
    params=[list(courses(t)) for t in U]
    for j in range(len(params[0])):
        loop=[]
        for k in range(32):
            v=min(k,32-k)
            t=U[v]
            a=abs(2*t-1)
            fx=abs(sin(pi*t))**.67
            tip=gauss((t-.51)/.092)
            dx,hi,lo,upper,lower=params[v][j]
            dh,d=(hi,upper) if k<=16 else (lo,lower)
            x=52.76*(t-.5)+.39+dx*(2*t-1)
            hollow=(.79+.48*t)*gauss((a-.993)/.126)
            depth=106.06-12.42*a**1.95+.44*tip
            y=depth+lin(-dx*.476-hollow*(1-smooth((dx-1.)/3.6)),d,fx)
            z=seam(t)+dh*fx+.109*dx*t**5-.064*dx*(1-t)**4
            loop.append((x,y,z))
        row=b.row(loop)
        if j==9:
            dark=len(b.f)
        b.join(prev,row,True)
        b.label('Orbicularis',row)
        b.label('Lip crest' if j<=8 else 'Lip return',row)
        prev=row
    spine=[prev[0]]
    for k in range(2,15):
        p=V(b.v[prev[k]]).lerp(V(b.v[prev[-k]]),.5)
        p.y-=.21*sin(pi*k/16)
        spine.append(b.p(p))
    spine.append(prev[16])
    b.join(prev[1:16],spine)
    b.join(spine,prev[:16:-1])
    b.label('Orbicularis',spine)
    return range(dark,len(b.f))
