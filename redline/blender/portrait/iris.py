"""Model the fine structures of the gaze for the material proof only."""
import bpy
import numpy as np
from math import pi, sin, cos
from forms import PALETTE,mesh,flat,add_float,hair_curves,grid_faces,hermite,norm
from cranium import G,H
from anatomy import ocular as globe
from surface import Graph

def palette():
    # A translucent outer dome and recessed iris. Only reflections picked
    # up from actual studio emitters move across the dome.
    from eyes import clear
    PALETTE['Wet']=clear('02  /  Tear coat',.088,.063)
    PALETTE['Wetline']=flat('02  /  Inner lid',.136,.288,.4)
    PALETTE['Lacrimal']=flat('02  /  Lacrimal fluid',.162,.092,.81,coat=.73)
    PALETTE['Lashes']=flat('02  /  Silk lashes',.011,.44,.35)
    PALETTE['Vein']=flat('02  /  Scleral capillary',.132,.25,.24)
    g=Graph(flat('02  /  Iris   •   stroma and limbus',.49,.387,.21))
    val=g.val('Iris value')
    spec=g.val('Sclera')
    lift=g.val('Iris scatter')
    g.shade(**{'Base Color':val,'Roughness':g.remap(spec,0.,1.,.45,.245,'Wet sclera'),
            'Specular IOR Level':g.remap(spec,0,1,.18,.36,'Surface scatter'),
            'Emission Color':lift,'Emission Strength':.091,
            'Subsurface Weight':g.mul(spec,.16),'Subsurface Scale':.00061,'Subsurface Radius':(1.,1.,1.)})
    PALETTE['Orb']=g.route()
    PALETTE['Orb'].cycles.emission_sampling='NONE'

def structures(r,t,k,s,val):
    # Every column follows the radial folds as they turn around the pupil.
    phase=t+.026*np.sin(7*t-.66*r+.5*s)+.015*np.cos(11*t+.35*r)
    phase+=.010*np.sin(19*t+s+.47*r)+.006*np.cos(27*t+1.33*r)
    shade=.52+.235*np.sin(76*phase+.365*r)+.261*np.sin(112*phase-.73*r+s)
    shade+=.14*np.cos(45*phase+1.23*r)+.133*np.sin(94*phase+.91*s)
    folds=.5+.33*np.sin(28*phase)+.120*np.cos(65*phase)
    scale=3.84+.20*np.cos(14*t+.57*s)+.143*np.sin(19*t+s)+.1*np.sin(34*t+1.13)
    edge=G((r-scale)/.102)
    outer=G((r-4.91-.05*np.sin(9*phase))/.51)
    ring=.6*G((r-5.12-.05*np.cos(3*phase))/.078)+G((r-4.93-.078*np.sin(6*phase))/.052)
    crypts=np.zeros_like(r)
    rng=np.random.default_rng(85021+s)
    for i in range(31):
        a=rng.uniform(-pi,pi)
        dist=np.arctan2(np.sin(phase-a),np.cos(phase-a))
        crypts+=rng.uniform(.35,.87)*G(dist/rng.uniform(.018,.059))*G((r-scale-rng.uniform(.01,.49))/rng.uniform(.14,.56))
    bottom=H(k,2.3,-3.86)
    pigment=.032+(.022+.092*bottom)*(.33+.94*shade)
    pigment+=.022*outer+.024*folds+.022*ring*folds
    pigment*=1.-.78*np.minimum(1.,crypts)
    pigment+=edge*(.051+.056*shade)
    pigment*=1.-.39*G((r-3.25)/.32)
    pigment*=1.-.48*H(k,.53,2.7)
    pigment=pigment*H(r,2.61,2.84)+.005*H(r,2.84,2.61)
    pigment=pigment*H(r,6.,5.28)+.016*H(r,5.28,6.)
    f=H(r,5.98,6.5)
    z=val*f+pigment*(1.-f)
    z*=1.-f*.15*H(k,.46,3.28)
    scatter=H(r,2.72,3.1)*pigment*(.31+.813*bottom)*(1.-f)
    elevation=(.041*(shade-.5)+.049*edge-.061*crypts+.014*ring)*H(r,2.82,3.16)*H(r,5.91,5.56)
    z*=1.-.43*H(k,-2.91,.93)-.12*G((r-5.37)/.96)
    z*=1.-.413*H(r,5.95,9.46)*H(k,-4.11,1.6)
    z*=1.-.425*H(r,6.87,12.32)*H(k,-4.1,-1.41)
    return z,elevation,scatter,f

def vessels(c,s,xc,zc):
    rng=np.random.default_rng(1402+s)
    pp=[];rr=[]
    for side in (-1,1):
        for i in range(24):
            t=np.linspace(0,1,17)
            path=rng.uniform(0.,pi*2)
            x=xc+side*(rng.uniform(13.31,17.2)-t*rng.uniform(2.25,6.4))
            z=rng.uniform(-6.,3.)+np.sin(path+4.2*t)*.49+np.sin(14.*t+path)*.149+np.sin(23*t)*.055
            z+=rng.uniform(-1.,1.)*t
            r=np.hypot(x-xc,z-zc)
            medial=H(x+.17*(z-zc+2.18)**2,21.35,18.82)
            d=globe(x,z)-.90*H(r,12,20)*(1.-.82*medial)-.025
            rad=rng.uniform(.014,.045)*(.05+.95*H(t,1.,.13))
            pp.append(np.stack([s*x,d,z],1));rr.append(rad)
    return hair_curves('Fine vessels'+('.L' if s>0 else '.R'),c,pp,rr,'Vein')

def attach(eye,xx,f,scatter):
    for label,data in [('Sclera',f),('Iris scatter',scatter)]:
        add_float(eye.data,label,np.concatenate([data.ravel(),np.zeros(xx.size)]))
