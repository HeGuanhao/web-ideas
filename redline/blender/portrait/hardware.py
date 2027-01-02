"""Full-rim acetate study with camber, lens groove, temples and red-band hoop."""
from forms import mesh,uvball,ribbon,hermite,grid_faces,flat,PALETTE
from eyes import clear
from studio import DETAIL
from cranium import H
import numpy as np
from math import pi,sin,cos
OUT=[(4.45,1.1),(4.8,4.4),(6.6,6.9),(10.4,8.25),(18.,9.47),(29.5,10.94),(43,11.95),(54,12.08),
     (60.74,11.69),(65.5,10.9),(67.24,9.14),(67.56,6.62),(67.24,2.0),(66.16,-4.7),(65.13,-12.98),
     (63.71,-18.81),(60.92,-22.31),(55.55,-24.24),(47,-25.01),(36.57,-25.38),(25.08,-24.85),
     (19.26,-23.75),(15.05,-21.47),(12.22,-18.3),(9.13,-12.1),(6.22,-4.53)]
IN=[(8.76,.22),(9.24,2.02),(10.87,3.76),(13.71,4.87),(20.51,6.11),(30.62,7.13),(42.99,7.93),(53.12,8.12),
    (58.77,7.87),(61.54,7.07),(63.06,5.68),(63.53,3.93),(63.46,1.6),(62.87,-4.92),(61.95,-12.68),
    (60.84,-17.14),(58.62,-20.14),(54.03,-21.96),(46.32,-22.65),(36.73,-22.93),(26.67,-22.48),
    (21.1,-21.5),(17.52,-19.71),(14.74,-16.92),(11.78,-11.56),(9.47,-4.45)]
def depth(x,z):
    return 115.87-.00431*x*x+.110*z
def rim(c,s):
    label='.L' if s==1 else '.R'
    count=len(OUT)*4
    arc=np.arange(count)/count
    out=hermite(OUT,arc,True);inside=hermite(IN,arc,True)
    # Relative position in the frame wall and physical depth.
    section=np.array([[0,1.10],[.022,1.62],[.081,1.94],[.208,2.12],[.65,2.105],[.865,2.0],[.966,1.78],[1,1.37],
                     [1,.59],[.976,.35],[.934,.13],[.934,-.47],[.99,-.71],[1,-1.12],[.97,-1.55],[.85,-1.86],
                     [.58,-1.94],[.18,-1.95],[.056,-1.8],[.008,-1.52],[0,-.93]])
    m=len(section)
    a=section[None,:,0]
    x,z=np.moveaxis(out[:,None,:]*(1-a[:,:,None])+inside[:,None,:]*a[:,:,None],2,0)
    d=depth(x,z)+section[None,:,1]
    P=np.stack((s*x,d,z),2)
    f=[[j*m+k,j*m+(k+1)%m,((j+1)%count)*m+(k+1)%m,((j+1)%count)*m+k] for j in range(count) for k in range(m)]
    mesh('Frame  /  polished bevel'+label,c,P.reshape(-1,3),f,'Acetate',2)
    # A weak reflection only, so both eyelids can be checked through it.
    p=[]
    for t in np.linspace(.02,1.016,18):
        x,z=((inside-[36,-6.3])*t+[36,-6.3]).T
        d=depth(x,z)+1.76*(1-t*t)-.065
        p.extend(np.stack((s*x,d,z),1))
    f=grid_faces(18,count,True)
    f.append(list(reversed(range(count))))
    lens=mesh('Lens  /  clear witness'+label,c,p,f,'Optical',1)
    lens.visible_shadow=False;lens.display_type='WIRE'
    # Laminated end pieces taper into the shield and expose tiny silver pins.
    for x0,z0,r in [(63.40,6.5,.61),(65.34,6.27,.54)]:
        d0=depth(x0,z0)+1.98
        angle=-.45*s
        uvball('Corner stud'+label,c,[s*x0,d0,z0],[r,.23,r*.92],'Nickel',
               [[cos(angle),-sin(angle),0],[sin(angle),cos(angle),0],[0,0,1]],nu=18,nv=12)
def block(c,name,keys,s,mat,m=16,sub=2,along=1,shape=.43):
    # Profile keys (x,depth,z,lateral half-width,vertical half-width).
    t=np.arange(m)*2*pi/m
    def e(a):return np.sign(a)*np.abs(a)**shape
    P=[]
    for x,d,z,r,h in keys:
        if along:
            P.extend(np.column_stack([s*(x+r*e(np.cos(t))),np.full(m,d),z+h*e(np.sin(t))]))
        else:
            P.extend(np.column_stack([np.full(m,s*x),d+r*e(np.cos(t)),z+h*e(np.sin(t))]))
    return mesh(name,c,P,grid_faces(len(keys),m,True,True),mat,sub)
def bridge(c):
    keys=[(0,116.44,1.24,2.20,3.5),(2.26,116.36,1.16,2.27,3.68),
          (3.83,116.08,1.19,2.41,4.05),(5.89,115.66,1.28,2.48,4.96),(6.6,115.1,1.25,2.2,4.98),
          (7.45,115.01,1.35,1.86,4.4)]
    keys=[(-x,d,z,r,h) for x,d,z,r,h in keys[:0:-1]]+keys
    block(c,'Bridge  /  saddle',keys,1,'Acetate',m=20,along=0,shape=.49)
def temple(c,s):
    end='.L' if s>0 else '.R'
    block(c,'Temple  /  hinge block'+end,[
        (64.2,100.85,5.62,.84,3.27),(64.99,100.33,5.89,1.47,4.49),
        (65.89,99.61,5.84,1.69,5.01),(66.54,97.83,5.77,2.06,5.27),
        (66.8,96.42,5.86,2.12,5.29),(67.16,94.34,5.95,2.17,5.21),
        (67.28,93.85,5.99,2.02,5.07),(67.25,93.7,5.99,1.88,4.88)],s,'Acetate')
    block(c,'Temple  /  barrel'+end,[(67.05,94.48,5.9,1.58,4.13),(67.12,93.67,5.99,1.83,4.29),
       (67.3,93.26,6.,1.84,4.29),(67.49,92.61,6.08,1.59,4.21)],s,'Nickel')
    # Rises over the pinna then descends into the groove behind it.
    block(c,'Temple  /  swept arm'+end,[
        (67.39,93.42,6.05,1.79,4.87),(67.4,93.32,6.06,2.01,5.02),(67.48,92.91,6.12,2.16,5.21),
        (67.82,89.75,6.55,2.18,5.26),(68.5,83.5,7.24,2.17,5.23),(69.53,73,8.2,2.06,5.06),
        (71.89,58.1,9.34,1.94,4.67),(74.27,43.3,10.28,1.79,3.99),
        (76.38,29.62,12.25,1.67,3.36),(77.02,17.45,13.54,1.56,2.83),
        (76.82,9.26,14.43,1.33,2.25),(76.37,2.90,15.42,1.16,1.90),
        (76.20,-2.95,15.48,.95,1.67),(76.15,-7.,15.27,.85,1.43),
        (76.13,-10.35,14.85,.89,1.50),(75.88,-13.88,13.44,1.04,1.86),
        (75.31,-16.69,10.59,1.13,2.03),(74.29,-18.89,5.01,1.31,2.67),
        (73.19,-21.07,-3.35,1.42,3.18),(72.15,-22.41,-8.05,1.37,2.93),
        (71.96,-23.34,-9.45,1.22,2.67),(71.98,-23.97,-10.63,.67,1.16)
        ],s,'Acetate',m=20)
    for i in (0.,3.12):
        uvball('Temple rivet'+end,c,[s*(69.95+i*.115),89.3-i,6.9+i*.08],[.26,.61,.61],'Nickel',nu=16,nv=10)
    # Built up nose rest contoured along the two sides of the bridge.
    rest=.625 if DETAIL else 0.
    block(c,'Bridge  /  nose rest'+end,[
        (7.88,114.19,-4.69,1.1,3.43),(7.88,113.7,-4.75,1.74,4.2),
        (7.65,112.21,-4.89,1.85,4.91),(7.58,110.5,-5.1,1.9,4.61),(7.56,108.53,-5.31,1.77,4.05),
        (7.79,107.31,-5.62,1.64,3.75),(7.57,106.04+.42*rest,-5.32,1.58,3.32),(7.55,104.62+.86*rest,-5.01,1.36,2.94),
        (7.63,103.63+rest,-4.73,1.21,2.53),(7.74,103.16+rest,-4.56,1.10,1.93)
        ],s,'Acetate',m=16,shape=.78)
def earring(c):
    # Hinged huggie hoop through the LEFT lobe, dark center inlay.
    origin=np.array([76.98,2.25,-46.64])
    axis=np.array([-.420,.9075,.0])
    axis/=np.linalg.norm(axis)
    forward=np.array([-axis[1],axis[0],0.])
    up=np.array([.0,.0,1.])
    outline=[(-1.83,4.31),(-1.86,5.53),(-1.83,5.91),(-1.61,6.08),(-1.27,6.08),(-1.16,5.92),
             (-1.08,5.85),(-.91,5.85),(.91,5.85),(1.08,5.85),(1.16,5.92),(1.27,6.08),(1.61,6.08),
             (1.83,5.91),(1.86,5.53),(1.83,4.31),(1.65,3.96),(1.35,3.83),(-1.35,3.83),(-1.65,3.96)]
    m=len(outline);n=84
    pts=[];midx=[];faces=[]
    for j,t in enumerate(np.arange(n)*2*pi/n):
        v=np.sin(t)*forward+np.cos(t)*up
        for k,(u,r) in enumerate(outline):
            # The narrow post passes through the lobe, the broad segment
            # closes around it and turns down to expose its inset stripe.
            fade=H(np.cos(t),.43,.765)
            rad=(r-4.9)*(1.-.42*fade)+5.4
            pts.append(origin+u*axis*(1.-.71*fade)+v*rad)
            a=j*m;b=(j+1)%n*m
            faces.append([a+k,a+(k+1)%m,b+(k+1)%m,b+k])
            midx.append(int(5<=k<10))
    mesh('Left ear  /  inset hoop',c,pts,faces,'Silver',2,midx=midx,mats=['Inlay'])
    return origin
def fittings(c,ears):
    # Anti-reflective coating. Suppress the frontal eye lights on the glass
    # while retaining the edge response that reveals the curved lens in profile.
    mat=clear('Lens  /  value check',.009,.115)
    if DETAIL:
        mat.name='Lens  /  low reflection'
        nd=mat.node_tree.nodes
        link=mat.node_tree.links.new
        face=nd.new('ShaderNodeLayerWeight')
        face.location=(-674,632)
        ramp=nd.new('ShaderNodeMapRange')
        ramp.location=(-373,632)
        ramp.interpolation_type='SMOOTHERSTEP'
        ramp.label='Anti-reflective coating'
        ramp.inputs['From Min'].default_value=.078
        ramp.inputs['From Max'].default_value=.817
        ramp.inputs['To Min'].default_value=.00036
        ramp.inputs['To Max'].default_value=.016
        mix=next(n for n in nd if n.type=='MIX_SHADER')
        link(face.outputs['Facing'],ramp.inputs[0])
        link(ramp.outputs[0],mix.inputs[0])
        nd['Principled BSDF'].inputs['Roughness'].default_value=.135
    PALETTE['Optical']=mat
    PALETTE['Nickel']=flat('Hinge   /   nickel',.52,.27,.38,.68)
    PALETTE['Inlay']=flat('Inlay  /  dark slip',.094,.31,.41,.14)
    bridge(c)
    for s in (-1,1):rim(c,s);temple(c,s)
    earring(ears)
