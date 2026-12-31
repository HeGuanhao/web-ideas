"""Cycles material library for the live driver, with the same cloth charts as GLB."""
from pathlib import Path
import math, bpy
from takes import PALETTE,category
HERE=Path(__file__).resolve().parent
D=bpy.data
KEEP={}
MAPS={}
def shade(code):
    rgb=[int(code[j:j+2],16)/255. for j in (0,2,4)]
    return tuple(q/12.92 if q<.04045 else ((q+.055)/1.055)**2.4 for q in rgb)+(1.,)

def image(path,raw=True):
    if path not in MAPS:
        file=D.images.load(str(path))
        if raw:file.colorspace_settings.name='Non-Color'
        file.pack()
        # Relative paths are also valid if the packed data are ever unpacked.
        file.filepath=('//../textures/' if raw else '//scratch/')+path.name
        MAPS[path]=file
    return MAPS[path]

def paint(ob):
    """Layer lip, cheek, tear trough, nose and ear warmth on the smooth cage."""
    m=ob.data
    if 'Complexion' in m.color_attributes:return
    field=m.color_attributes.new('Complexion','FLOAT_COLOR','POINT')
    def mix(a,b,t):
        return tuple(x+(y-x)*t for x,y in zip(a,b))
    def falloff(x,z):return math.exp(-x*x-z*z)
    for v in m.vertices:
        x,y,z=v.co*1000
        x=abs(x); d=-y
        cheek=falloff((x-45)/25,(z+28)/14)
        lips=falloff(x/21,(z+68)/5)
        nose=falloff(x/14,(z+45)/9)
        orbit=falloff((x-33)/19,z/11)
        c=shade('e8b39c')
        if d>46:
            c=mix(c,shade('e9846a'),.37*cheek)
            c=mix(c,shade('d3786b'),.54*lips)
            c=mix(c,shade('e88374'),.23*nose)
            c=mix(c,shade('a96154'),.156*orbit)
        if x>69:c=mix(c,shade('e68d76'),.4*falloff((x-80)/9,(z+16)/29))
        field.data[v.index].color=c

class Surface:
    def __init__(self,name,tone,rough=.5,metal=0.,level=.34):
        self.tone=shade(tone)
        m=D.materials.new('R  /  '+name)
        self.m=m
        m.diffuse_color=self.tone
        m.use_nodes=True
        self.nt=m.node_tree
        self.p=self.nt.nodes['Principled BSDF']
        self.i=self.p.inputs
        self.p.location=(300,240)
        self.nt.nodes['Material Output'].location=(640,240)
        self.param('Base Color',self.tone)
        self.param('Roughness',rough)
        self.param('Metallic',metal)
        self.param('Specular IOR Level',level)
    def param(self,key,val):self.i[key].default_value=val
    def node(self,kind,x,y,label=''):
        n=self.nt.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        n.label=label
        return n
    def link(self,src,dst):
        if isinstance(dst,str):dst=self.i[dst]
        self.nt.links.new(src,dst)
    def values(self,key,stops,x,y,label):
        n=self.node('ValToRGB',x,y,label)
        ramp=n.color_ramp
        ramp.interpolation='EASE'
        ramp.elements[0].position=stops[0][0]
        ramp.elements[1].position=stops[-1][0]
        for i,(pos,col) in enumerate(stops):
            e=ramp.elements.new(pos) if 0<i<len(stops)-1 else ramp.elements[0 if i==0 else 1]
            e.color=shade(col) if isinstance(col,str) else col
        self.link(key,n.inputs[0])
        return n.outputs[0]
    def coat(self,weight=.22,rough=.14):
        self.param('Coat Weight',weight)
        self.param('Coat Roughness',rough)
    def glow(self,f):
        self.param('Emission Color',self.tone)
        self.param('Emission Strength',f)
    def thin(self,weight):
        """Single sheet with no path-length distortion, including at both frames."""
        n=self.node('BsdfTransparent',240,470,'Clear optical sheet')
        mix=self.node('MixShader',660,385)
        out=self.nt.nodes['Material Output']
        out.location=(880,385)
        mix.inputs[0].default_value=weight
        self.link(n.outputs[0],mix.inputs[1])
        self.link(self.p.outputs[0],mix.inputs[2])
        self.link(mix.outputs[0],out.inputs[0])
    def coords(self,scale,uv=False,y=130):
        t=self.node('TexCoord',-1430,y)
        m=self.node('VectorMath',-1220,y,'Metres to repeats')
        m.operation='MULTIPLY'
        self.link(t.outputs['UV' if uv else 'Object'],m.inputs[0])
        m.inputs[1].default_value=scale
        return m.outputs[0]
    def textile(self,wool=False,tiles=5.25,glove=False):
        base='knitted_fleece' if wool else 'brown_leather'
        mapping=self.coords((3.08,3.04,1) if wool else (tiles,)*3,wool)
        def pic(tag,y,title):
            n=self.node('TexImage',-975,y,title)
            n.image=image(HERE.parents[1]/'textures'/(base+'_'+tag+'.jpg'))
            if not wool:
                n.projection='BOX'
                n.projection_blend=.65
            self.link(mapping,n.inputs[0])
            return n.outputs['Color']
        c=pic('Diffuse',600,'Fibre' if wool else 'Grain')
        arm=pic('arm',190,'Occlusion • roughness • metal')
        nor=pic('nor_gl',-220,'OpenGL normals')
        sep=self.node('SeparateColor',-530,175)
        self.link(arm,sep.inputs[0])
        # Normalize open-pore variation without transferring the hue of the scan.
        n=self.node('VectorMath',-544,566,'Dye density')
        n.operation='DOT_PRODUCT'
        n.inputs[1].default_value=(.3/.303,.6/.303,.1/.303) if wool else (.51/.236,.37/.236,.12/.236)
        self.link(c,n.inputs[0])
        mod=self.node('Math',-312,543,'Fibre value × occlusion')
        mod.operation='MULTIPLY'
        self.link(n.outputs['Value'],mod.inputs[0])
        self.link(sep.outputs[0],mod.inputs[1])
        dye=self.node('VectorMath',-90,547,'Dyed yarn' if wool else 'Leather dye')
        dye.operation='SCALE'
        dye.inputs[0].default_value=self.tone[:3]
        self.link(mod.outputs[0],dye.inputs['Scale'])
        self.link(dye.outputs[0],'Base Color')
        gloss=self.node('Math',-245,125,'Roughness response')
        gloss.operation='MULTIPLY_ADD'
        gloss.use_clamp=True
        self.link(sep.outputs[1],gloss.inputs[0])
        gloss.inputs[1].default_value=.81 if wool else .46
        gloss.inputs[2].default_value=.212 if wool else .062 if glove else .124
        self.link(gloss.outputs[0],'Roughness')
        if wool:
            norm=self.node('NormalMap',-44,-160,'Along stitch direction')
            norm.uv_map='Wale • metre repeat'
            norm.inputs[0].default_value=.84
            self.link(nor,norm.inputs['Color'])
            self.param('Sheen Weight',.18)
            self.param('Sheen Tint',shade('c3a6aa'))
            self.param('Sheen Roughness',.545)
            self.link(norm.outputs[0],'Normal')
        else:
            # Box projection works on finger gussets and the round bolsters with no
            # UV seams. Derive two crossing micro-gradients and add a pore layer.
            norm=self.node('Bump',-308,-295,'Pore relief')
            self.link(n.outputs['Value'],norm.inputs['Height'])
            norm.inputs['Strength'].default_value=.228
            norm.inputs['Distance'].default_value=.00034
            detail=self.node('Bump',-54,-248,'Grained finish')
            detail.inputs['Strength'].default_value=.218
            detail.inputs['Distance'].default_value=.00029
            self.link(nor,detail.inputs['Height'])
            self.link(norm.outputs[0],detail.inputs['Normal'])
            self.link(detail.outputs[0],'Normal')
            self.coat(.096 if glove else .135,.385)
    def wisps(self):
        mapping=self.coords((64.,1.82,.1),True)
        noise=self.node('TexNoise',-969,174,'From root to point')
        noise.inputs['Scale'].default_value=2.1
        noise.inputs['Detail'].default_value=2.45
        noise.inputs['Roughness'].default_value=.68
        self.link(mapping,noise.inputs[0])
        col=self.values(noise.outputs[0],[(.18,tuple(c*.599 for c in self.tone[:3])+(1.,)),
                         (.81,self.tone)],-610,260,'Tapered pearl')
        self.link(col,'Base Color')
        detail=self.node('Bump',-106,20,'Fibres')
        detail.inputs['Strength'].default_value=.195
        detail.inputs['Distance'].default_value=.000096
        self.link(noise.outputs[0],detail.inputs['Height'])
        self.link(detail.outputs[0],'Normal')
        tangent=self.node('Tangent',-505,-208)
        tangent.direction_type='UV_MAP'
        tangent.uv_map='Fibre • from parting'
        self.link(tangent.outputs[0],'Tangent')
        self.param('Anisotropic',.706)
        self.param('Anisotropic Rotation',.25)
        self.param('Sheen Weight',.135)
        self.param('Sheen Roughness',.24)
        self.param('Subsurface Weight',.093)
        self.param('Subsurface Scale',.002)

    def walnut(self):
        vec=self.coords((1.35,6.15,25.2))
        noise=self.node('TexNoise',-920,205,'Heartwood')
        noise.inputs['Scale'].default_value=7.5
        noise.inputs['Detail'].default_value=4.2
        noise.inputs['Roughness'].default_value=.61
        noise.inputs['Distortion'].default_value=1.27
        self.link(vec,noise.inputs[0])
        col=self.values(noise.outputs[0],[( .23,'27130e'),( .42,'5c2214'),(.557,'87371c'),(.68,'572311'),(.82,'9b4f21')],-528,264,'Quarter sawn')
        self.link(col,'Base Color')
        self.coat(.78,.145)
    def stroma(self):
        v=self.node('VertexColor',-1050,202,'Radial striations')
        v.layer_name='Striae'
        col=self.values(v.outputs[0],[(.013,'2a0f0d'),(.083,'60351f'),(.147,'ad6025'),(.213,'dc8451')],-562,211,'Burnt amber')
        self.link(col,'Base Color')
        self.link(col,'Emission Color')
        self.param('Emission Strength',.23)
        self.coat(.085,.22)

def driver(key):
    if key in KEEP:return KEEP[key]
    code={'skin':'e8b39c','ivory':'f4f0f2','silver':'e8e2e4','ash':'d5cacf',
          'knit':'231c24','stripe':'f7ece2','sclera':'fff2e6','mouth':'502023',
          'leather':'282027','ridge':'493435','thread':'957359',
          'silk':'282027','brow':'25161a','tuft':'341d1e','ink':'150f15'}.get(key,PALETTE[key])
    s=Surface(key,code,.57,0.,.24)
    if key=='skin':
        n=s.node('VertexColor',-235,320,'Cheek, eyelid and lip glazes')
        n.layer_name='Complexion'
        s.link(n.outputs[0],'Base Color')
        s.param('Subsurface Weight',.145)
        s.param('Subsurface Scale',.0022)
        s.param('Subsurface Radius',(1.,.45,.31))
        s.param('Specular IOR Level',.28)
    elif key=='iris':s.stroma()
    elif key in ('ivory','silver','ash'):
        s.wisps()
        s.param('Roughness',.399)
        s.param('Specular IOR Level',.4)
    elif key=='metal':
        s.param('Metallic',.97);s.param('Roughness',.196)
    elif key in ('knit','stripe','braid'):
        s.textile(wool=True)
        s.param('Specular IOR Level',.21)
    elif key in ('boot','leather','ridge','gusset'):
        s.textile(glove=True)
        s.param('Specular IOR Level',.4)
    elif key=='pants':
        s.param('Sheen Weight',.11)
    elif key in ('shine','bounce','sclera','wet'):
        s.glow({'shine':2.1,'bounce':.68,'sclera':.215,'wet':.14}[key])
        s.param('Roughness',.365)
        s.param('Specular IOR Level',.15)
    elif key=='crimson':
        s.coat(.332,.18)
    elif key=='acetate':
        s.param('Roughness',.21)
        s.param('Specular IOR Level',.34)
        s.coat(.398,.155)
    elif key=='lens':
        s.param('Base Color',shade('080506'))
        s.param('Metallic',.55)
        s.param('Roughness',.052)
        s.coat(.685,.05)
        s.thin(.068)
    elif key in ('ink','limbus','tear','crease','brow','tuft','line','pupil','mouth'):
        s.param('Specular IOR Level',.071)
    KEEP[key]=s.m
    return s.m

COACH={
   'Obsidian coachwork':('121013',.155,.455),'Windscreen':('251b21',.06,.42),
   'Polished nickel':('f6eee6',.117,.99),'Carbon':('191619',.49,.14),
   'Black rubber':('151317',.563,0.),'Sidewall':('242223',.486,0.),
   'Fluted lens':('fff3e2',.216,.32),'Ruby prism':('df1228',.164,.24),
   'Ivory':('fff3e3',.32,.11),'Vermilion enamel':('fa151e',.25,.21),
   'Brushed steel':('ac9d96',.285,.927),'Walnut':('802c18',.279,.0),
   'Satin nickel':('c0b9b4',.237,.945),'Amber brass':('e6bc74',.287,.828),
   'Dashboard':('271921',.423,0.),'Horn pad':('1c171b',.415,.07),
   'Burr walnut':('73311d',.225,.145),'Oxblood':('940e20',.421,0.),
   'Rolled piping':('ba1824',.418,.08),'Bakelite':('161014',.193,.061),
   'Saddle thread':('ca8a78',.519,.0),'Binding':('4b242c',.42,0.),'Heel pad':('2b222a',.63,0.),
   'Footwell':('422634',.637,0.),'Printed instrument faces':('211a1c',.315,.026),
   'Mirror':('f5e9e1',.046,.991),'Silvered driving mirror':('fff7f2',.041,.98),
   'Polished rims':('d8c7ba',.155,.965),'Rubber pressings':('151518',.49,.012),
   'Tyres':('211f21',.496,.016),'Laced steel':('b5aaa1',.221,.97),
   'Enamel registration':('170f10',.274,.196)}
def coach(key):
    if key in KEEP:return KEEP[key]
    s=Surface(key,*COACH[key])
    if key in ('Polished nickel','Obsidian coachwork','Ivory','Vermilion enamel','Ruby prism','Fluted lens'):
        s.coat(.915 if key=='Obsidian coachwork' else .51,.083)
    if key in ('Walnut','Burr walnut'):s.walnut()
    if key in ('Oxblood','Dashboard','Horn pad'):s.textile(tiles=2.97)
    if key in ('Fluted lens','Ruby prism'):s.glow(1.44 if key=='Fluted lens' else .82)
    if key=='Windscreen':
        s.coat(.76,.054)
        s.thin(.189)
    if key=='Enamel registration':
        tex=s.node('TexImage',-244,272,'Rear registration')
        tex.image=image(HERE.parent/'scratch'/'registration.png',False)
        s.link(tex.outputs[0],'Base Color')
        s.coat(.66,.141)
    if key=='Printed instrument faces':
        tex=s.node('TexImage',-244,272,'Shared instrument plate')
        tex.image=image(HERE.parent/'scratch'/'instruments.png',False)
        s.link(tex.outputs[0],'Base Color')
        s.link(tex.outputs[0],'Emission Color')
        s.param('Emission Strength',.744)
    if key=='Footwell':
        t=s.node('TexNoise',-714,130,'Woven pile')
        t.inputs['Scale'].default_value=780.
        t.inputs['Detail'].default_value=1.7
        bump=s.node('Bump',-165,112)
        s.link(t.outputs[0],bump.inputs['Height'])
        bump.inputs['Strength'].default_value=.51
        bump.inputs['Distance'].default_value=.0016
        s.link(bump.outputs[0],'Normal')
        s.param('Sheen Weight',.265)
        s.param('Sheen Tint',shade('662d43'))
    KEEP[key]=s.m
    return s.m
