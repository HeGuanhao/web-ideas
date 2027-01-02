"""The grey material study. Shape guides in a light headwind.

The displacement is prescribed in 3D, not an animation. Keep a fixed follicle
and tangent while allowing separate layers to bend by different amounts.
"""
import os
import numpy as np
from math import pi, sin, cos
from cranium import G,H
STRENGTH=float(os.getenv('REDLINE_BREEZE','1'))
SHINE=float(os.getenv('REDLINE_SILVER','.319'))

def shift(name,i,u,c):
    if name.startswith(('Hairline','Breeze')):return 1.,1.
    x,d,z=c[-1]
    f=sin(i*2.366+.72)
    g=cos(i*1.277)
    p=.57+.28*f+.15*g
    airy='Air' in name or 'Contour' in name or 'separated' in name or 'crescent' in name
    n=H(u,.018,.936)
    kick=H(u,.679,1.)**1.45
    bend=np.sin(pi*u)**1.61
    lift=H(u,.23,1.)**1.23
    thin=1.;fan=1.
    if name.startswith('Nape'):
        free=.32 if 'undercoat' in name else (.7 if 'falling' in name else 1.06)
        q=(.66+.6*p)*free
        X=(6.85+3.6*f)*n-1.8*bend+1.36*kick
        D=-q*(3.53*n+(2.45+2.46*g)*kick+1.05*bend)
        Z=q*(.27*lift+(1.+2.91*f)*kick)
        X*=q
        thin=.96;fan=1.06
    elif name.startswith('Crown'):
        free=1.03 if 'airy' in name else .43
        q=(.62+.87*p)*free
        X=q*(2.2*bend+(5.51+2.23*f)*lift)
        D=-q*(2.9*bend+(4.+4.*p)*lift+4.4*kick)
        Z=q*(3.05*bend+1.51*lift+(4.66+4.*g)*kick)
        thin=.91;fan=1.10
    elif name.startswith('Temple'):
        X=np.sign(x)*(.65+1.45*p)*lift
        D=-(1.5+3.41*p)*lift
        Z=.74*n+1.25*bend
        thin=.98
    elif abs(x)<65 and d>93:
        # The crescent over the nose stays long. Shorter strands passing
        # over the brow turn out a little and fan against it.
        q=.51+.72*p
        X=-3.7*bend+(4.48+3.88*g)*lift
        D=q*(1.2*n+(2.76+1.87*g)*bend)
        Z=q*(2.92*bend+(3.55 if z<5 else 2.81)*lift)
        if x>0:X=.51*X+1.94*bend
        if z>16:Z*=.64
        thin=.745;fan=1.24
    else:
        outer=H(abs(x),53.,94.)
        h=H(z,95.,35.)
        s=1. if x>=0 else -1.
        # Lift the upper wave away from the skull most on the exposed side.
        q=(.39+.89*p)*(.94 if airy else .684)*(.69+.34*outer)
        if z>88:q*=.61
        if z<21 and d>5 and abs(x)<89:q*=.71
        push=(8.6+6.4*h)*outer
        rise=(12.51+6.9*h) if s>0 else 10.6+4.57*h
        X=q*((2.15+s*push)*lift+s*(3.91+1.13*g)*bend+2.9*s*kick)
        D=-q*((11.67+11.43*h)*lift+5.4*kick+1.84*bend)
        Z=q*((rise*.54)*lift+(6.45+2.27*p)*bend+rise*(.13+.38*p)*kick)
        thin=.84 if airy else .92
        fan=1.19 if airy else 1.08
    # Keep the crest inside the orthographic presentation area.
    Z=Z*H(c[:,2],155.,111.)
    c+=np.column_stack([X,D,Z])*STRENGTH
    return thin,fan

def silk(m,mix):
    # Keep a soft neutral value range in the grey pass. The internal fibre
    # lobe provides the long anisotropic glint along each tapered hair.
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    p=n['Principled BSDF']
    p.location=(-56,143)
    p.inputs['Roughness'].default_value=.441
    p.inputs['Emission Strength'].default_value=.026
    k=n.new('ShaderNodeBsdfHairPrincipled')
    k.model='CHIANG';k.parametrization='COLOR';k.location=(-27,586)
    k.label='Silver  /  fibre scattering'
    for tag,num in [('Roughness',.344),('Radial Roughness',.485),('Coat',.073),
                    ('IOR',1.483),('Random Roughness',.147)]:
        k.inputs[tag].default_value=num
    # Shade the recesses just under a lock. Keep individual glints intact.
    power=n.new('ShaderNodeMath');power.operation='POWER';power.location=(-243,574)
    power.inputs[1].default_value=1.145
    link(mix.outputs[0],power.inputs[0])
    link(power.outputs[0],k.inputs['Color'])
    blend=n.new('ShaderNodeMixShader');blend.location=(328,409)
    blend.inputs[0].default_value=SHINE
    link(p.outputs[0],blend.inputs[1]);link(k.outputs[0],blend.inputs[2])
    out=n['Material Output'];out.location=(559,399)
    link(blend.outputs[0],out.inputs[0])

def lace(groom):
    """Sparse, individually placed overhanging locks with air beneath them.
    Each is entirely strands, including its root. Sizes here are half-widths.
    """
    groom.start('Breeze   /   crest')
    def lock(r,pts,tw=0.,gain=1.10,wt=1.,open=1.):
        u=np.linspace(0,1,len(pts))
        a=np.sin(pi*u)**.84*(1.28-.68*u)+.037
        w=r*a*(1-.42*H(u,.44,.94))
        k=[(*pt,j,.475*j) for pt,j in zip(pts,w)]
        groom.lock(k,tw,density=.702*wt,width=.082,volume=0,light=gain,wisp=open,seg=32)
    # A high S on the strong side of the part, and overhanging echoes.
    lock(7.2,[(13,77,75),(17,103,102),(33,111,119),(54,99,123),(75,81,116),
              (94,63,109),(100,44,102),(99,12,91)],-.55,1.01,1.04,.92)
    lock(3.6,[(15,88,84),(18,102,112),(39,107,126),(59,99,126),(83,81,117),
              (96,65,116),(112,35,114)],.28,1.16,.79,.98)
    lock(3.3,[(13,65,86),(11,82,110),(19,88,134),(36,80,145),
              (55,63,139),(76,39,124),(89,13,116)],-.45,1.04,.68,.99)
    lock(5.36,[(2,65,93),(-21,66,129),(-42,52,137),(-56,33,137),
               (-79,12,125),(-96,-11,120),(-102,-34,115)],-.31,1.14,1.02,1.17)
    lock(3.65,[(7,64,94),(-3,74,120),(-18,64,137),(-44,48,144),
               (-70,37,138),(-92,22,136)],.49,1.02,.73,1.13)
    lock(4.64,[(6,78,88),(1,102,107),(-18,107,123),(-40,98,125),
               (-65,80,119),(-78,60,118),(-91,30,122)],.31,1.22,.84,1.17)
    groom.finish()
    # Long, lower vanes overlap the short sideburn. A distinct thin free
    # portion survives in profile across the negative space above the ear.
    groom.start('Breeze   /   temple')
    lock(8.9,[(21,104,66),(27,121,83),(47,121,92),(67,109,89),
              (89,90,84),(109,61,76),(124,27,75),(130,-8,80)],-.28,.99,1.35,1.24)
    lock(3.5,[(14,84,72),(33,111,96),(56,108,103),(76,94,98),
              (98,74,93),(109,35,90),(116,-6,88)],.58,1.13,.86,.93)
    lock(6.8,[(30,93,62),(54,114,68),(79,107,60),(93,82,52),
              (107,54,47),(115,24,46),(117,-24,37)],.27,1.21,1.07,.91)
    lock(4.3,[(32,98,57),(51,110,62),(74,103,59),(96,89,47),
              (109,67,39),(117,42,32),(124,8,35)],.46,1.03,.86,1.16)
    lock(3.1,[(36,90,51),(59,104,46),(84,89,31),(104,59,24),
              (106,30,17),(97,0,10)],-.27,1.05,.85,.97)
    lock(4.7,[(-6,105,76),(-28,121,100),(-55,119,100),(-76,104,93),
              (-92,82,84),(-104,69,81),(-121,45,79)],-.25,1.11,.91,1.)
    lock(6.7,[(-26,103,59),(-46,127,75),(-67,120,68),(-86,105,54),
              (-102,92,43),(-110,76,34),(-112,48,17)],.37,.98,1.,1.07)
    lock(3.4,[(-59,84,62),(-81,97,66),(-97,89,53),(-109,82,28),(-121,62,16),
              (-127,44,14)],.57,1.26,.62,1.11)
    lock(2.96,[(-12,126,64),(-20,141,56),(-22,146,38),(-19,146,20),
               (-11,139,10),(0,132,5),(6,129,4)],.29,1.16,.84,.74)
    lock(2.9,[(-24,128,67),(-39,142,63),(-51,142,51),(-63,136,38),
              (-68,122,19),(-67,113,1)],-.39,.92,.69,.85)
    groom.finish()
    groom.start('Breeze   /   trailing')
    lock(6.51,[(70,35,55),(91,32,66),(106,-1,61),(112,-35,56),(111,-70,53),
               (99,-101,50),(90,-124,53)],-.33,1.08,.87,1.03)
    lock(4.65,[(87,21,32),(99,4,41),(108,-33,44),(106,-61,40),
               (95,-92,35),(75,-115,28),(55,-126,14)],-.56,.96,.9,.97)
    lock(4.72,[(-68,42,49),(-92,31,57),(-103,4,50),(-113,-27,42),
               (-111,-55,38),(-104,-86,46)],.53,1.18,.93,1.19)
    lock(6.7,[(-61,-23,69),(-82,-44,75),(-86,-69,62),(-87,-89,44),
              (-74,-107,28),(-56,-123,23),(-39,-136,25)],.41,1.12,.88,1.27)
    lock(3.94,[(29,-47,98),(46,-71,109),(51,-93,96),(46,-112,79),(31,-124,64),
               (16,-124,57)],-.51,1.09,.81,1.13)
    lock(4.68,[(14,-70,64),(40,-99,63),(50,-106,45),(49,-114,22),
               (43,-116,-6),(47,-112,-20)],.41,.94,.85,1.27)
    # Stagger the bottom edge above the rolled collar.
    for s in (-1,1):
        lock(4.9,[(51*s,-40,1),(54*s,-61,-12),(51*s,-71,-36),(50*s,-72,-58),
                  (53*s,-73,-71),(54*s+6,-80,-77)],-.52*s,.93,.69,1.11)
        lock(2.92,[(43*s,-57,-18),(47*s,-74,-42),(46*s,-78,-60),
                  (42*s,-80,-74),(42*s+6,-85,-84)],.42*s,1.08,.63,1.15)
    groom.finish()

def slips(groom):
    # Small lifted filaments bridge the larger S-curves. Keep each curl
    # attached at its first interval and separate it from its neighbours.
    from forms import norm,hermite
    groom.start('Breeze   /   filaments')
    rng=np.random.default_rng(3061)
    seeds=[
      [(8,71,86),(10,101,119),(26,101,138),(49,94,141),(81,70,125),(103,46,127)],
      [(19,73,97),(46,92,124),(78,72,118),(99,55,109),(122,30,111)],
      [(25,103,77),(55,116,98),(91,91,93),(117,62,78),(135,35,84)],
      [(52,93,77),(83,91,80),(111,58,76),(127,16,65),(134,-18,48)],
      [(59,96,53),(94,90,46),(112,62,31),(116,24,33),(125,-3,48)],
      [(45,87,50),(63,110,45),(89,94,32),(111,53,30),(116,14,15)],
      [(4,76,86),(-8,85,124),(-38,71,140),(-80,46,135),(-96,17,125)],
      [(-13,73,96),(-52,82,121),(-83,73,101),(-112,52,89),(-130,36,92)],
      [(-12,118,73),(-39,140,91),(-75,118,71),(-104,94,64),(-120,72,67)],
      [(-52,83,70),(-85,97,64),(-102,88,36),(-120,63,19),(-124,33,8)],
      [(-47,104,39),(-72,121,46),(-91,111,22),(-92,83,-7),(-99,62,-14)],
      [(-20,118,76),(-41,138,60),(-55,135,39),(-51,133,14),(-39,132,-8)],
      [(-12,126,62),(-17,138,42),(-9,133,22),(1,129,13),(12,124,11)],
      [(18,105,65),(38,114,58),(48,113,46),(49,110,28),(38,105,17)],
      [(-13,27,115),(-8,18,138),(13,-9,148),(42,-48,135),(60,-72,116)],
      [(41,-9,92),(73,-14,116),(93,-50,101),(105,-81,79),(112,-97,68)],
      [(86,6,49),(102,-28,58),(108,-68,47),(92,-106,35),(58,-132,31)],
      [(-31,-70,74),(-58,-90,94),(-83,-95,75),(-93,-103,60),(-98,-114,45)],
      [(-32,-60,61),(-57,-101,51),(-65,-109,25),(-59,-112,-9),(-64,-106,-29)],
      [(32,-62,-17),(39,-86,-16),(47,-86,-46),(53,-81,-64),(60,-86,-73)]
    ]
    T=np.linspace(0,1,32)
    for group,control in enumerate(seeds):
        G=hermite(control,T)
        N=rng.integers(8,21)
        warps=rng.normal(0,1,(4,5,3))
        warp=np.array([hermite(w,T) for w in warps])
        P=G[None,:,:]+(1.22+T[None,:,None]*1.79)*warp[rng.integers(0,4,N)]
        P+=np.array([hermite(rng.normal(0,1,(7,3)),T) for i in range(N)])*.74
        P+=rng.normal(0,1,(N,1,3))*T[None,:,None]*2.08
        P+=rng.uniform(-11.,8.,(N,1,1))*norm(np.gradient(G,axis=0))[None,:,:]*H(T,.53,1.)[None,:,None]
        r=rng.uniform(.022,.046,(N,1))*(.018+.982*H(T,1.,.38)**.6)
        groom.hairs.append(P.astype('f'))
        groom.rads.append(r.astype('f'))
        groom.tints.append(rng.uniform(.73,1.36,N).astype('f'))
    groom.finish()
