"""Recomb the window side of the seated groom.

Coordinates in the original head frame (millimetres). The cut retains the
standing scalp, part line and nape. Each section has a body, secondary
clusters and a deliberately staggered edge, with an independent roll.
Nothing depends on view direction, light, output size or frame number.
"""
import numpy as np
from scipy.interpolate import CubicSpline

# density, half-width, roll, path from root to tip
DOWN = [
 (277,8.1,.48,[(8,90,-42),(29,107,-53),(49,111,-50),(64,108,-31),(74,97,-9),(80,86,1),(84,63,17)]),
 (216,5.4,-.32,[(10,92,-42),(31,109,-50),(52,117,-46),(70,112,-29),(80,97,-13),(92,79,-1),(94,61,11)]),
 (101,3.1,-.23,[(11,93,-42),(34,110,-48),(51,113,-42),(65,108,-18),(81,87,1),(94,70,5)]),
 (281,8.8,.37,[(11,95,-42),(37,112,-57),(57,116,-54),(80,110,-37),(92,98,-21),(100,73,-13),(106,51,-15)]),
 (185,5.1,.66,[(17,94,-45),(40,111,-57),(63,114,-58),(83,111,-48),(95,88,-28),(108,53,-19),(114,29,-6)]),
 (156,4.6,-.43,[(10,94,-43),(35,119,-55),(58,123,-57),(78,115,-48),(91,99,-37),(96,79,-26)]),
]
ACROSS = [
 (182,5.8,.51,[(11,96,-41),(35,119,-59),(58,122,-58),(82,117,-38),(98,89,-34),(110,58,-39),(118,25,-39)]),
 (305,8.7,-.45,[(13,97,-46),(35,113,-62),(63,117,-64),(88,102,-55),(103,74,-48),(111,44,-45),(113,4,-34)]),
 (147,3.6,-.56,[(16,96,-46),(45,117,-59),(76,117,-64),(99,91,-57),(110,59,-53),(112,32,-53),(121,7,-57)]),
]
LIFT = [
 (317,9.4,.6,[(6,88,-45),(30,107,-59),(63,114,-71),(88,87,-80),(108,57,-70),(118,32,-58),(120,16,-39)]),
 (189,5.5,.08,[(7,89,-47),(38,116,-66),(74,107,-78),(98,83,-74),(114,54,-67),(123,22,-77)]),
 (264,8.2,-.55,[(6,86,-47),(43,104,-73),(70,93,-87),(92,59,-89),(100,29,-81),(105,-11,-57)]),
 (214,6.4,-.32,[(8,88,-48),(36,110,-75),(48,100,-92),(68,69,-103),(84,44,-99),(94,-20,-80)]),
 (167,5.4,.21,[(83,44,-66),(101,41,-48),(106,24,-29),(104,13,-15),(98,-4,-4),(93,-33,6)])
]
# Separated tufts above the temple. Low points overhang the hinge, a
# staggered second row sweeps backwards, and two fine locks cross the gap
# towards the crown. Their roots share the existing parting.
FLICKS = [
 (171,4.15,.23,[(10,93,-44),(30,112,-54),(51,120,-49),(72,117,-28),(84,98,-9),(86,79,1),(81,68,10)]),
 (153,4.2,-.53,[(14,94,-44),(29,114,-55),(46,125,-50),(62,126,-36),(71,116,-18),(83,95,-8),(99,72,-8)]),
 (213,6.27,-.42,[(11,94,-45),(31,117,-59),(56,125,-55),(75,119,-45),(97,99,-32),(116,68,-27),(122,44,-20)]),
 (156,3.83,.4,[(9,94,-44),(31,116,-63),(54,128,-65),(79,115,-59),(99,91,-54),(109,69,-52),(123,35,-43)]),
 (159,4.66,.27,[(5,90,-45),(29,115,-62),(54,125,-70),(73,111,-75),(94,94,-73),(111,67,-75),(123,40,-85)]),
 (107,3.11,.21,[(10,89,-46),(23,110,-58),(44,117,-70),(70,106,-83),(91,89,-90),(96,76,-97)]),
 (71,2.08,-.45,[(9,93,-43),(24,109,-46),(36,116,-38),(42,123,-21),(36,126,-6),(26,123,2)]),
]
BREAK = [
 (77,3.5,-.24,[(9,92,-42),(33,109,-50),(48,118,-41),(51,114,-24),(46,112,-10),(33,112,2)]),
 (65,2.48,.43,[(8,92,-41),(29,109,-49),(42,116,-40),(47,117,-21),(43,114,-8),(34,115,-3)]),
 (110,4.72,.25,[(70,86,-44),(81,94,-24),(80,78,-2),(78,63,17),(72,54,35),(67,39,48)]),
 (143,5.3,-.32,[(70,78,-33),(81,73,-11),(83,61,14),(77,46,38),(78,32,53)]),
]
FORE = [
 (76,3.1,.42,[(8,97,-49),(5,125,-58),(-5,145,-53),(-12,147,-32),(-7,146,-15),(2,132,1),(8,115,12)]),
 (129,4.32,-.18,[(10,94,-46),(14,124,-59),(-1,140,-67),(-26,140,-51),(-37,133,-25),(-39,129,1),(-36,115,18)]),
 (102,3.62,-.21,[(8,95,-49),(19,125,-69),(7,142,-82),(-16,136,-79),(-38,136,-63),(-62,125,-59),(-96,96,-61)]),
 (88,4.1,.43,[(7,98,-50),(18,115,-71),(9,127,-96),(-21,135,-90),(-51,130,-80),(-81,100,-76),(-100,70,-86)]),
 (64,3.2,-.27,[(6,95,-52),(9,123,-76),(-1,139,-71),(-28,139,-49),(-55,121,-23),(-75,109,0),(-106,83,12)]),
 (82,2.86,.7,[(3,93,-68),(-1,126,-76),(-16,144,-70),(-40,135,-52),(-53,130,-34),(-66,122,-14),(-74,103,-4)])]

def unit(x):
    return x/np.maximum(1.e-8,np.linalg.norm(x,axis=-1,keepdims=True))

def fade(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def locks(coords,v,paths,seed):
    # Retain the original point counts, rest radii and tapered tips. Secondary
    # clumps are slightly twisted fans. Their centre lines part near the crest,
    # close at the ends and occasionally cross a neighbouring lock.
    rng=np.random.default_rng(seed)
    offsets=v['offset']
    order=rng.permutation(len(offsets)-1)
    rk=0
    for count,w,roll,path in paths:
        ids=order[rk:rk+count];rk+=count
        assert len(ids)==count
        nodes=np.array(path,'d')
        u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(nodes,axis=0),axis=1))];u/=u[-1]
        curve=CubicSpline(u,nodes,bc_type='natural')
        t=np.linspace(0.,1.,86)
        pts=curve(t)
        tangent=unit(curve(t,1))
        # Parallel transport avoids the half-turn of a Frenet frame at
        # an inflection point. Present the wide part of each swath outwards.
        normal=unit(np.array([pts[len(pts)//2]*[1.,.88,1.]])[0])
        if abs(np.dot(tangent[0],normal))>.91:normal=unit(np.array([.2,1.,-.43]))
        section=[]
        for direction in tangent:
            normal=unit(normal-direction*np.dot(direction,normal))
            section.append(normal)
        section=np.array(section)
        if (section[31]*pts[31]).sum()<0:section*=-1
        # Twist relative to the radial plane. Project a reference frame
        # near the widest section and carry it through the hairpin.
        center=33
        target=unit(pts[center]-tangent[center]*np.dot(tangent[center],pts[center]))
        angle=np.arctan2(np.dot(np.cross(section[center],target),tangent[center]),
                         np.dot(section[center],target))
        r=(angle+roll*(t-.36)*1.69+.134*np.sin(2*np.pi*t))[:,None]
        span=unit(np.cross(tangent,section))
        axis=CubicSpline(t,span*np.cos(r)-section*np.sin(r),bc_type='natural')
        outer=CubicSpline(t,section*np.cos(r)+span*np.sin(r),bc_type='natural')
        n=np.diff(offsets)[ids]
        rows=np.repeat(np.arange(count),n)
        index=np.repeat(offsets[ids],n)+np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n)
        s=(index-offsets[ids[rows]])/(n[rows]-1.)
        bunch=round(w*1.33)+3
        joint=rng.integers(0,bunch,count)
        def own():return rng.normal(0,1.,count)[rows]
        def shared():return rng.normal(0,1.,bunch)[joint[rows]]
        plane=np.linspace(-1.,1.,bunch)[joint[rows]]
        loose=(rng.random(count)<.097)[rows].astype(float)
        tip=fade((s-.34)/.66)
        f=s+(.058*shared()+.046*own()+.067*loose*own())*s*s
        f=np.clip(f,-.02,1.108)
        width=w*(.49+.54*np.sin(np.pi*np.clip(f,0.,1.))**.71)*(
            1.-.65*fade((s-.69)/.31))
        # Vary the distance between the secondary fans along the sweep.
        wrap=(2.7+.63*shared())*np.pi*s+1.29*shared()
        sway=(.11*np.sin(wrap)+.053*own()*np.sin(4.5*np.pi*s+2.1*own()))
        reach=fade((s-.035)/.47)
        fray=tip*(1.83+5.46*loose)
        lift=loose*fade((s-.14)/.4)
        lateral=(width*(plane+.124*own()+sway)+fray*own()+
                 .283*w*reach*np.sin(np.pi*s)*shared())
        depth=(width*(.419*shared()+.162*own()+.114*np.cos(wrap)+.316*(1.-plane*plane))
               +.82*fray*own()+lift*(2.2+1.8*own()))
        point=curve(f)+axis(f)*lateral[:,None]+outer(f)*depth[:,None]
        # Keep the outside of the temple leg clear of the long sideburns.
        if seed==117 and rk>210:
            point[:,0]+=np.maximum(0.,76.5-point[:,0])*fade((point[:,2]+8.)/8.)*fade((30.-point[:,2])/10.)
        if seed==257:
            pull=fade((point[:,0]-66.)/45.)*fade((-point[:,2]+12.)/51.)
            point[:,0]-=pull*6.27
            point[:,1]-=pull*2.04
            # The highest sweep grows out of the crown.
            point[:,2]+=pull*3.22
            # Keep the backed section under the broken top row so each
            # ridge catches a different part of the moving window.
            if rk<=sum(n for n,*_ in DOWN+ACROSS+LIFT):
                lower=fade((point[:,0]-28.)/45.)*fade((point[:,1]-16.)/63.)
                point[:,0]-=lower*1.39
                point[:,1]-=lower*2.43
            else:
                point[:,0]+=pull*2.46
                point[:,1]+=2.57*fade((s-.027)/.291)
                point[:,2]+=3.12*fade((s-.34)/.6)
        elif seed==863:
            pull=fade((-point[:,0]-40.)/57.)
            point[:,0]+=pull*3.14
            point[:,1]-=pull*6.55
        coords[index]=point
    return coords

def cut(e,v):
    p=v['p'].astype(float)
    name=e['name']
    if name.startswith(('Part  /  left','Part  /  crescent','Arc','Breeze')):
        x,d,h=p.copy().T
        # Recede the old full sheet above the ear. The foreground comb
        # carries the silhouette. Keep a soft foundation in its shadow.
        s=fade((x-31.)/47.)*fade((2.-h)/24.)*fade((h+111.)/24.)*fade((d+64.)/43.)
        p[:,0]-=s*(4.85+4.83*fade((x-85.)/24.))
        p[:,1]-=s*4.12*fade(d/50.)
        p[:,2]+=s*2.45
    if e['kind']=='CURVES':
        if name.startswith('Part  /  left'):return locks(p,v,DOWN+ACROSS+LIFT+FLICKS,257)
        if name.startswith('Part  /  crescent'):return locks(p,v,BREAK,117)
        if name.startswith('Forelock  /  separated'):return locks(p,v,FORE,863)
    return p
