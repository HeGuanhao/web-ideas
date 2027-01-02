"""Neutral studio for full length, footwear and material plates."""
import bpy
import numpy as np
from math import pi
from pattern import *
from studio import cam,flat,pt,gpu,shoot
GROUND=1784.
def lights(sc):
    # Large diffuse key with a shoulder strip on each side. The same
    # physical lighting is used for every view of the garment.
    col=collection('90   /   Standing studio')
    for label,pos,target,power,w,h in [
        ('Large silk',(-1310,1980,1030),(0,0,-620),121.,1.53,2.36),
        ('Full length right', (1490,1490,180),(0,10,-720), 34.8,1.17,2.1),
        ('Top seam', (460,-730,1460),(0,0,-145),41.,1.14,.72),
        ('Edge   /   left', (1230,-1200,240),(0,0,-720),103.,.46,2.46),
        ('Edge   /   right',(-1180,-843,-51),(0,0,-799),62.,.423,2.31),
        ('Bounce   /   shoe',(-633,1240,-1230),(0,0,-1560),10.7,1.34,.48),
        ('Catch light',(-260,1079,286),(0,40,-6),1.12,.119,.092),
        ('Low iris strip',(106,917,149),(0,46,0),.213,.099,.035)]:
        l=bpy.data.lights.new(label,'AREA');l.energy=power
        l.shape='RECTANGLE';l.size=w;l.size_y=h
        ob=bpy.data.objects.new(label,l)
        col.objects.link(ob)
        ob.location=pt(pos)
        ob.rotation_euler=(pt(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    # Continuous round studio backing and floor, radius in mm.
    wall=[]
    t=np.linspace(0,pi/2,38)
    R=3190+753*np.sin(t)
    HH=GROUND-753*(1.-np.cos(t))
    wall.extend(zip(R,HH))
    wall.extend([(3943.,-1600.),(3943.,-3700.)])
    wall=np.array([[.1,GROUND],[300.,GROUND],[1500.,GROUND]]+wall)
    a=2*pi*form(128,1)
    ground=flat('Studio    /    plaster',.278,.89,.115)
    v=xyz(wall[:,0,None]*np.sin(a),wall[:,0,None]*np.cos(a),wall[:,1,None])
    bg=grid('Cyclorama    /    grey',col,v,ground,True,sub=1,normal=(145,[0,0,-1]))
    bg.visible_shadow=False
    sc.cycles.device=gpu()
    sc.cycles.samples=64
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5
    sc.cycles.adaptive_threshold=.012
    sc.render.use_persistent_data=True
    sc.render.use_simplify=False
    sc.render.resolution_percentage=100
    sc.render.image_settings.compression=18
    sc.view_settings.exposure=.0
    sc.view_settings.look='AgX - Medium High Contrast'
    return col

def camera(c,key):
    args={
      'chest':(0,0,(0,0,-452),784.,1.04),
      'chest3':(33,2,(0,0,-451),786.,.99,2620),
      'chest9':(90,0,(0,4,-453),557.,.76),
      'chestB':(180,0,(0,0,-450),781.,1.03),
      'caplight':(72.,14.,(201.,-6.,-238.),201.,1.407,1263),
      'selvedge':(44.,4.,(111.,89.,-590.),86.,1.315,771),
      'raglan':(41.,21.,(145,21,-232),364.,1.42,1029),
      'throat9':(83.,1.,(0.,38.,-144.),198.,1.18),
      'backneck':(144.,10.,(0.,-46.,-148.),267.,1.46,1308),
      'adam':(26.,1.,(0.,39.,-153.),201.,1.017,1210),
      'knit':(0.,0.,(0.,35.,-146.),278.,1.22),
      'top':(0.,1.,(0,32,-174),218.,1.495),
      'loop':(37.,7.,(0,30,-170),235.,1.33,848),
      'crew':(-15.,4.,(0,71,-206),116.,1.086,601),
      'stitch':(11.,3.,(43,53,-166),76.,1.14,744),
      'stand':(0.,0.,(0,28,-174),260.,2.05),
      'zip':(21,5,(27,110,-358),209.,1.26,886),
      'facefront':(0.,0.,(0.,5.,-46.),432.,.91),
      'upright':(0.,0.,(0.,5.,-126.),656.,1.116),
      'front3':(25.,1.3,(0.,10.,-122.),631.,1.071,2011.),
      'profile':(90.,0.,(0.,5.,-77.),538.,1.013),
      'breast':(19,1,(0,22,-118),613.,.942,1977),
      'weft':(29.,4.,(225,31,-372),252.,.862,1217),
      'elbow':(69.,5.,(251,-28,-507),353.,1.14,1340),
      'jersey':(14.,2.,(111.,103.,-521.),127.,1.411,776),
      'twill':(12.,2.,(96.,103.,-914.),142.,1.411,827),
      'band':(14.,-1.,(75,108,-585),321.,1.1,1457),
      'arms':(0,0,(0,16,-756),795.,1.24),
      'hip':(25.,1.,(0,5,-825),652.,.86,2572),
      'pockets':(168.,8.,(0,0,-713),531.,1.4,2000),
      'hand':(78.,-4.,(266.,8.,-862.),223.,.678,861),
      'palm':(-47.,-4.,(258.,7.,-881.),249.,.845,820),
      'finger':(32.,-5.,(257.,0.,-851.),284.,.741,982),
      'grip':(114.,3.,(273.,0.,-890.),208.,.799,1089),
      'welt':(68.,1.,(279.,9.,-800.),158.,1.05,776),
      'backhand':(90,2.,(262.,8.,-894.),192.,.786),
      'sole':(83.,4.,(127.,32.,-1754.),356.,2.37,1410),
      'shoes':(27.,14.,(0.,31.,-1697.),527.,1.62,1617),
      'shoe':(56.,11.,(137.,22.,-1707.),372.,1.78,1215),
      'vamp':(6.,22.,(138.,109.,-1722.),214.,1.28,866),
      'heel':(145.,6.,(141.,-20.,-1708.),361.,1.42,1168),
      'leg':(11.,1.,(0.,0.,-1290.),583.,.542,3175),
      'hero':(19,3,(0,-4,-804),1162.,.552,5300),
      'half':(21,3,(0,0,-386),895.,.788,3050),
      'handside':(89.,-3.,(204.,-7.,-796.),445.,.72),
      'pants':(0,1,(0,0,-1122),801.,.669),
      'hero45':(42,2,(0,0,-804),1112.,.528,5480)}
    if key in args:return cam(c,'Driver_'+key,*args[key])
    return cam(c,'Driver_'+key,float(key),0,(0,5,-816.),967.,.465)
