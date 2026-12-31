"""Flowing sheets across the occiput and nape.
Coordinates in the charts are angle around the head, height and lift off
the base. Width changes are independent of relief and local roll.
"""
from meshkit import *
from flutes import section

# Sculpted envelope with a continuous tangent at the back of the head.
# z, lateral radius, rear distance, frontward offset of centre.
PROFILE=[
 (-100,56,74,7),(-90,55.7,71,7.8),(-80,55.9,68,8.1),
 (-70,57.3,65.6,9.5),(-60,60.,66.9,10.),(-50,64.1,72.5,9.),
 (-40,67.1,80.,9.),(-30,70.6,88.,9.),(-20,73.3,95.,9.),
 (-10,76.,101.5,8.),(0,79.6,106.6,7.4),(10,81.3,109.,6.3),
 (20,82.6,110.,5.1),(30,83.9,109.6,4.2),(40,84.7,108.3,3.9),
 (50,84.3,106.,3.4),(60,83.4,103.,3.),(70,80.7,98.,2.),
 (80,75.9,91.7,1.7),(90,70.3,83.1,1.),(100,64.,74.,1.),
 (110,54.2,61.6,1.),(120,43.,48.,.4),(130,28.,30.3,0.)]
P=[np.array(k[1:],dtype=float) for k in PROFILE]

# Front edge is rolled; accents have a narrow, lower underside.
SECTION=[(-1,0),(-.96,.14),(-.8,.47),(-.57,.72),(-.31,.95),(-.15,1.),(.03,.94),
         (.25,.75),(.54,.55),(.74,.39),(.96,.12),(1.,0),(.964,-.18),(.674,-.59),
         (.28,-.75),(-.31,-.77),(-.73,-.49),(-.978,-.159)]

# root, elevation; terminal elevation; crest half-width; radial relief;
# sideways parting at the tip, secondary turn and tip lift.
LAYERS=[
 # close cropped underlayer
 [(-68,-22,-62,8.6,5.1,2.5,-4.5,2),(-59,-16,-74.7,9.2,5.1,1.2,-2.7,3),
  (-48,-8,-71.1,9.56,5.93,3.8,1.3,1),(-35,-12,-73.1,10.8,6.42,3.3,2.7,1.5),
  (-22,-14,-77.5,9.8,5.55,-.8,1.12,3),(-9,-12,-88.1,9.46,6.46,-1.2,-.3,2),
  (3,-18,-79.1,9.5,5.98,1.67,-2.5,3.5),(15,-7,-83,9.4,6.36,2.4,-1.6,3),
  (28,-9,-75.7,10.37,6.01,-1.48,3.41,2.7),(42,-17,-75.3,11.16,6.46,-.9,4.31,3),
  (56,-8,-71.6,9.71,5.77,1.33,2.58,1.8),(65,-6,-66.2,9.41,5.76,2.66,-1.87,3.6)],

 # S-bend over the mastoid and sideburns
 [(-68,20,-55,10.6,7.1,2.41,4.4,3.6),(-56,31,-65,9.78,6.67,1.24,-3.81,3.4),
  (-42,40,-73.6,12.67,6.39,-2.7,-5.,2.1),(-28,32,-60.1,10.41,7.74,3.4,5.52,4.2),
  (-16,34,-72.,11.6,7.51,3.2,6.22,3.41),(0,22,-66,12.4,7.61,4.7,-2.8,3.94),
  (15,22,-77,12.78,7.72,.8,4.63,3),(29,28,-56.8,10.71,7.01,-2.5,-5.,2.5),
  (42,37,-70.,12.34,7.6,5.4,-4.1,3.6),(57,32,-61,12.34,7.31,-2.7,2.34,4.3),
  (59.1,17,-55,8.86,7.7,3,-4.1,2.76)],
 # across back
 [(-62,78,-38,12.3,8.8,2,-5.7,3.4),(-46,68,-49,13.94,9.3,-3,3.9,4.8),
  (-26,72,-31,12.7,8.2,1.3,-3.3,3.5),(-13,82,-54.6,12.17,9.41,4.5,-5.7,4.2),
  (3,68,-39.4,12.96,9.8,-1.,6.,3.),(22,77,-48.9,14.24,9.4,-2.,5.33,3.64),
  (42,72,-33.6,16.1,9.68,5.4,4.3,4.3),(61,69,-48,14.48,8.23,-2.,-5.3,4.)],
 # covering the low parietal ridge
 [(-66,97,-3.6,13.9,10.,-3.7,3.3,6.1),(-46,97,-22,15.41,10.4,6.4,5.6,5.4),
  (-24,112,-6.3,16.48,10.26,2.,6.2,4.34),(-5,101,-18.8,14.46,11.26,3.2,-5.4,6.1),
  (13,109,-1.2,17.14,10.28,-3.6,-4.8,4.7),(33,104,-24.1,16.68,10.38,2.94,-5.89,4.83),
  (53.1,86,6.8,13.17,10.34,2.6,6.13,4.1)],
 # upper wave
 [(-68,118,35,17.,10.,4.5,-4.61,7.1),(-40,130,11.5,19.76,13.,-4.4,-6.1,5.24),
  (-14,129,32.4,19.62,12.6,5.5,4.7,6.1),(11,126,9.83,16.46,12.8,-3.,3.61,7.43),
  (33,130,21.,17.86,12.6,-2.4,6.18,6.64),(58,127,27.1,18.68,12.,-4.4,-5.4,6.26)]]

def flow(z,a):
    # A large coherent sweep. Local turns fall out of the whorl.
    t=a/70.
    return (6.1*sin((z+39.)*.052-.84*t)+3.65*sin((z+46.)*.022+2.34*t)
            -6.34*t*smooth((-z-24.)/48.))*(1.-.59*abs(t)**1.7)

def sheet(a,zt,zb,curve,hook,w,h,roll,alpha,t,g,rise):
    z=lin(zt,zb,t)
    # The outer edge travels a little farther down the skull.
    z+=w*alpha*roll*.24
    m,d,o=interp(P,(z+100.)/230.)
    centre=(a+flow(z,a)+curve*sin(pi*t)+hook*smooth((t-.39)/.44)-.63*hook*smooth((t-.83)/.17))
    theta=radians(centre)+alpha*w/(.65*m+.35*d)
    soft=(1.-.37*smooth((abs(a)-47.)/25.))*(1.-.57*smooth((z-87.)/40.))
    extrude=(rise+h*(g+.29*alpha*roll))*.825*soft
    q=unit((sin(theta),-m*cos(theta)/(d+o),0))
    return V((m*sin(theta),o-(d+o)*cos(theta),z))+q*extrude

def dress(col,lock):
    for i,band in enumerate(LAYERS):
        for j,(a,start,end,w,h,k,c,tip) in enumerate(band):
            name=['Nuchal','Return','Lower crown','Ridge','Whorl'][i]+'  %02d'%(j+1)
            rows=[]
            seed=(j+5*i)%13
            for l,t in enumerate((0,.122,.228,.334,.448,.56,.67,.765,.853,.919,.969,1.)):
                f=(.26,.61,.83,.96,1.,.946,.79,.598,.40,.22,.092,.008)[l]
                f*=1.+.12*sin(4.*t+seed)
                width=w*f
                depth=h*f**.87*(.94 if i<2 else .83)
                rotation=sin(1.42*seed+5.*t)
                centre=[1.16,6.5,11.36,17.11,22.36][i]
                rise=lin(-6.,centre,smooth(t/.58))
                rise+=(tip+2.75*(i>0))*smooth((t-.56)/.33)
                if i>1:
                    rise+=1.8*smooth((t-.81)/.15)
                if abs(a)>53 and i>=2:
                    rise-=12.3*smooth((abs(a)-52.)/9.)*smooth((37.-end)/42.)
                if a>52. and i==3:
                    rise-=16.93*smooth((52.-lin(start,end,t))/22.)
                if abs(a)>65 and i==1:
                    rise-=4.8*smooth((.72-t)/.46)
                shape=section(SECTION,l,12,seed,w)
                ribbon=[sheet(a,start,end,k,c,width,depth,rotation,alpha,t,g,rise) for alpha,g in shape]
                if a>53 and i in (0,1,2):
                    for p in ribbon:
                        p.y-=5.79*gauss((p.z+7.6)/15.3)*smooth((p.y+53)/26.)
                rows.append(ribbon)
            loft(name,col,rows,('white','light','white')[(j+i)%3],2,caps=True)
            if (i,j) in BREAKS and not (i>=2 and abs(a)>39) and abs(a)<50 and (i,j) not in [(3,3),(3,2),(4,3),(2,5),(1,3)]:
                add_break(col,i,j,name,band[j],seed)
# A handful of finer extensions ride individual waves. The last knots lift
# clear of the supporting mass and turn back on themselves.
BREAKS={
    (0,1):(-1,2.,-4.), (0,4):(1,2.6,6.),(0,6):(-1,2.1,-9.), (0,9):(-1,2.5,3.),
    (1,1):(-1,3.6,-8.), (1,3):(-1,3.8,7.),(1,4):(1,2.46,-3.6),
    (1,6):(-1,3.4,-7.7),(1,8):(1,3.21,8.34),(1,9):(1,2.7,-6.3),
    (2,1):(1,3.83,6.1),(2,2):(-1,3.5,-8.),(2,4):(1,3.98,7.),(2,5):(-1,4.6,-6.21),
    (3,1):(1,3.71,-9.2),(3,2):(1,4.5,4.35),(3,3):(-1,3.86,-6.),(3,4):(1,4.34,3.),
    (3,5):(-1,4.7,-9.5), (4,1):(1,3.8,-6.), (4,2):(-1,4.71,4.3),(4,3):(-1,5.04,-9.8),
    (4,4):(1,4.67,4.),(4,5):(-1,4.38,-8.4)}

def add_break(col,i,j,name,guide,seed):
    sign,w,dz=BREAKS[i,j]
    w*=.82
    a,start,end,k,c,tip_width,h,curve=guide
    rows=[]
    for l,t in enumerate((.24,.385,.5,.62,.73,.831,.91,.964,1.)):
        z=lin(start,end,t)+dz*smooth((t-.36)/.59)
        f=(.17,.59,.85,1.,.85,.61,.359,.158,.025)[l]
        offset=sign*(4.32+1.83*cos(3.1*t+.83*seed))
        h0=(.42+.49*smooth((t-.18)/.44))
        rise=([4.3,11.3,16.3,22.2,28.4][i]+h*.47)*h0+1.72*sin(4.*t+.88*seed)
        rise+=1.75*smooth((t-.66)/.29)
        rotation=sin(1.42*seed+5.*t)
        rows.append([sheet(a+offset,z,z,k,c,w*f,w*f*.84,rotation,alpha,t,g,rise)
                     for alpha,g in SECTION])
    loft('Slip  /  '+name,col,rows,'light' if j%3 else 'white',2,caps=True)
