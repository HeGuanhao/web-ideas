"""Millimetre-scale surfaces for the separate monochrome material proof."""
import math, os
import bpy
import numpy as np
from pathlib import Path
from cranium import H,G,B,spline
from forms import flat,PALETTE,add_float,norm,mesh,hair_curves
from studio import ROOT

class Graph:
    """Small helpers for named, native and editable Cycles nodes."""
    def __init__(self,mat):
        self.mat=mat
        self.nodes=mat.node_tree.nodes
        self.link=mat.node_tree.links.new
        self.p=self.nodes['Principled BSDF']
        self.out=self.nodes['Material Output']
        self.tail=self.p
        self.n=self.p
    def node(self,kind,label,**attrs):
        n=self.nodes.new("ShaderNode"+kind)
        n.name=n.label=label
        for key,val in attrs.items():setattr(n,key,val)
        self.n=n
        return n
    def set(self,n,*ops,**params):
        for k,v in list(enumerate(ops))+list(params.items()):
            if v is None:continue
            s=n.inputs[k]
            if isinstance(v,bpy.types.NodeSocket):self.link(v,s)
            else:s.default_value=v
        return n
    def shade(self,**kw):self.set(self.p,**kw)
    def val(self,name):
        return self.node('Attribute',name,attribute_name=name).outputs['Fac']
    def mul(self,a,b,label='Scale'):return self.math('MULTIPLY',a,b,label)
    def add(self,a,b,label='Sum'):return self.math('ADD',a,b,label)
    def sub(self,a,b,label='Difference'):return self.math('SUBTRACT',a,b,label)
    def math(self,op,a,b,label='Math'):
        return self.set(self.node('Math',label,operation=op),a,b).outputs[0]
    def remap(self,s,a,b,c,d,label,clamp=True,smooth=False):
        n=self.node('MapRange',label,clamp=clamp)
        if smooth:n.interpolation_type='SMOOTHSTEP'
        return self.set(n,s,a,b,c,d).outputs[0]
    def mix(self,a,b,f,label):
        return self.set(self.node('MixRGB',label),f,a,b).outputs[0]
    def vec(self,a,b,label='Direction',mode='MULTIPLY'):
        return self.set(self.node('VectorMath',label,operation=mode),a,b).outputs[0]
    def noise(self,uv,freq,detail,rough,warp,label):
        return self.set(self.node('TexNoise',label),Vector=uv,Scale=freq,
                        Detail=detail,Roughness=rough,Distortion=warp)
    def voronoi(self,uv,freq,label):
        return self.set(self.node('TexVoronoi',label),Vector=uv,Scale=freq,Detail=0.,Randomness=1.)
    def bump(self,height,power,mm,normal=None,label='Relief'):
        return self.set(self.node('Bump',label),**{'Strength':power,'Distance':mm*.001,
                        'Filter Width':.58,'Height':height,'Normal':normal}).outputs[0]
    def route(self):
        # Space texture branches apart. Native shader editor, no custom nodes.
        depth={}
        def visit(n,level):
            if depth.get(n,-1)>=level:return
            depth[n]=level
            for s in n.inputs:
                for a in s.links:visit(a.from_node,level+1)
        visit(self.out,0)
        for k in list(self.nodes):
            if k not in depth:self.nodes.remove(k)
        for j in range(max(depth.values())+1):
            col=[n for n in depth if depth[n]==j]
            y=(len(col)-1)*216
            for n in col:
                n.location=(200-j*295,y)
                n.width=245 if n.type in ('VALTORGB','BSDF_PRINCIPLED','TEX_IMAGE') else 208
                y-=550 if n.type.startswith('TEX_') or n.type.startswith('BSDF_') else 389
        return self.mat

def coords(ob):
    v=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
    ob.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3)*[1000.,-1000.,1000.]

def zones(head):
    # These masks are stored directly on the sculpt, before the final
    # subdivision. The same material covers the ear, neck and face.
    x,d,z=coords(head).T
    a=abs(x)
    f=H(d,42,90)
    nose=G(a/16.2)*B(z,-42,6,13,13)*H(d,92,115)
    cheek=G((a-35.)/24.)*G((z+28)/16.8)*H(d,48,84)
    eye=G((a-33.2)/18.9)*G((z+2.41)/9.92)*H(d,54,86)
    jaw=H(d,35,79)*G((z+82)/19.)*G((a-31)/33.)
    forehead=G((z-23.)/22.)*G(a/28.)*H(d,74,92)
    mouth=np.empty(len(x),dtype=np.float32)
    head.data.attributes['Clay concentration'].data.foreach_get('value',mouth)
    lips=mouth*G((z+67.)/18.)*H(d,79.,94.)*H(a,28.,23.)
    chin=G(a/17.1)*G((z+95)/11.8)*H(d,79,105)
    oil=np.clip(.12+.63*nose+.36*cheek+.41*forehead+.66*lips+.31*eye+.26*chin,0.,1.)
    pores=(.46+.365*f+.54*nose+.44*cheek+.16*jaw-.53*eye-.56*lips)*(.58+.42*H(z,-178,-37))
    crease=G((a-24.8)/16)*G((z+11.1)/4.8)*H(d,65,88)
    malar=G((a-52)/11.9)*G((z+29.7)/14.5)*H(d,32,63)
    for key,val in [('T-zone',oil),('Pore weight',np.clip(pores,.17,1.47)),
                    ('Lip mask',lips),('Malar plane',malar),('Lid margin',eye),
                    ('Tear trough',crease),('Jaw shade',jaw)]:
        add_float(head.data,key,val)

def complexion(head):
    zones(head)
    g=Graph(flat('01  /  Skin   •   unpigmented test',.396,.48,.44))
    uv=g.vec(g.node('TexCoord','Rest space').outputs['Object'],(1000.,)*3,'Millimetres')
    oil=g.val('T-zone');lips=g.val('Lip mask');pweight=g.val('Pore weight')
    tint=g.val('Clay concentration')
    cloud=g.noise(uv,.089,4.,.63,.16,'Slow tonal change').outputs[0]
    ridges=g.noise(uv,.82,3.5,.67,.13,'Small skin folds')
    grain=g.noise(uv,3.27,2.55,.63,.16,'Epidermis').outputs[0]
    lines=g.noise(g.vec(uv,(2.5,.72,.52),'Vermilion direction'),1.20,2.45,.59,.19,'Lip striae').outputs[0]
    pores_uv=g.vec(uv,g.vec(ridges.outputs['Color'],(.58,.60,.56),'Pore jitter'),'Warp','ADD')
    pores=g.voronoi(pores_uv,1.29,'Follicles')
    pit=g.remap(pores.outputs[0],.08,.365,1.,0.,'Dimple profile',True,True)
    varying=g.remap(pores.outputs['Color'],.18,.86,.25,1.28,'Size scatter')
    dimples=g.mul(g.mul(pit,varying),pweight,'Follicle relief')
    # Melanin and circulation are expressed in value only.
    overall=g.remap(cloud,.18,.82,.291,.383,'Broken skin tone')
    base=g.sub(overall,g.mul(tint,.139),'Eyes, lips, alae')
    base=g.sub(base,g.mul(g.val('Jaw shade'),.014),'Chin plane')
    base=g.sub(base,g.mul(g.val('Tear trough'),.025),'Infraorbital tint')
    base=g.add(base,g.mul(g.val('Malar plane'),.014),'Cheek highlight')
    small=g.add(g.remap(ridges.outputs[0],.25,.75,-.032,.032,'Warm and cool patches'),
                g.remap(grain,.1,.9,-.022,.024,'Fine grain'))
    base=g.add(base,small,'Complexion')
    base=g.mul(base,g.sub(1.,g.mul(dimples,.124)),'Pore depth')
    fleck=g.noise(uv,1.76,2.3,.67,.24,'Sparse freckles').outputs[0]
    specks=g.mul(g.remap(fleck,.654,.768,.0,.235,'Pigment threshold',True,True),
                 g.remap(cloud,.29,.72,.06,1.06,'Distribution'))
    base=g.mul(base,g.sub(1.,specks),'Subtle pigment')
    # The small nevus is pigment in the same shader, rather than a disk
    # above the skin. This movable Empty is snapped to the final cheek later.
    pin=bpy.data.objects.new('Beauty mark  /  left',None)
    head.users_collection[0].objects.link(pin)
    pin.empty_display_size=.00113
    pin.empty_display_type='SPHERE'
    pin['purpose']='Melanin position in the skin shader, local radius ~0.7 mm'
    spot=g.node('TexCoord','Beauty mark centre',object=pin).outputs['Object']
    local=g.vec(spot,(1000.,317.,1030.),'Spot in millimetres')
    radius=g.set(g.node('VectorMath','Melanin extent',operation='LENGTH'),local).outputs['Value']
    uneven=g.remap(ridges.outputs[0],.17,.79,-.119,.118,'Feathered edge')
    boundary=g.add(radius,g.add(uneven,g.remap(grain,.24,.8,-.049,.049,'Fine variation')))
    inside=g.remap(boundary,.442,.925,.787,0.,'Beauty mark pigment',True,True)
    base=g.mul(base,g.sub(1.,inside),'Retain skin pores through mark')
    # Multiscale normals remain procedural even at close range.
    fine=g.add(g.mul(ridges.outputs[0],.72),g.mul(grain,.56))
    relief=g.sub(fine,g.mul(dimples,.61),'Recessed follicles')
    relief=g.mix(relief,g.mul(lines,1.84),lips,'Smooth vermilion')
    bump=g.bump(relief,.62,.073,label='Epidermal relief')
    rough=g.sub(g.remap(grain,.22,.78,.398,.607,'Micro roughness'),g.mul(oil,.197))
    rim=g.val('Lid margin')
    rough=g.add(rough,g.mul(rim,.116),'Eyelid softness')
    rough=g.add(rough,g.remap(ridges.outputs[0],.25,.75,-.082,.083,'Sebum break-up'))
    recess=g.val('Lacrimal recess')
    base=g.mix(base,(.17,.17,.17,1.),recess,'Medial transition')
    rough=g.mix(rough,(.121,.121,.121,1.),recess,'Inner canthus')
    coat=g.add(g.mul(lips,.107),g.mul(recess,.68),'Wet areas')
    g.shade(**{'Base Color':base,'Specular IOR Level':g.sub(.455,g.mul(rim,.176)),'IOR':1.432,'Roughness':rough,
               'Subsurface Weight':.139,'Subsurface Radius':(1.,1.,1.),'Subsurface Scale':.00123,
               'Subsurface Anisotropy':.14,'Normal':bump,'Coat Weight':coat,
               'Coat Roughness':g.remap(recess,0.,1.,.326,.105,'Tear layer'),'Coat Normal':bump})
    head.data.materials[0]=g.route()
