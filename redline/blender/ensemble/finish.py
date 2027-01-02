"""Native Cycles finishes. Packed prints, contact-compatible black paint and glass."""
import bpy
from coach import DATA

def label(name):
    return next(m for m in bpy.data.materials if m.name.endswith(' /   '+name))

def finish(key,color,rough,metal=0.,clear=0.,glow=None,fibre=None,print_map=None,alpha=None):
    m=bpy.data.materials.new('Roadster  /  '+key)
    m.diffuse_color=(*color,1.)
    m.use_nodes=True
    graph=m.node_tree;bs=graph.nodes.get('Principled BSDF')
    def node(kind,xy):
        v=graph.nodes.new('ShaderNode'+kind)
        v.location=xy
        return v
    link=graph.links.new
    for k,v in [('Base Color',(*color,1.)),('Roughness',rough),('Metallic',metal),('Coat Weight',clear),('Coat Roughness',.138)]:
        bs.inputs[k].default_value=v
    if glow is not None:
        bs.inputs['Emission Color'].default_value=(*glow[:3],1.)
        bs.inputs['Emission Strength'].default_value=glow[3]
    if alpha is not None:bs.inputs['Alpha'].default_value=alpha
    if fibre:
        co=node('TexCoord',(-1270,-147))
        pat=node('TexNoise',(-828,-102))
        pat.inputs['Scale'].default_value=fibre[0];pat.inputs['Detail'].default_value=2.8
        pat.inputs['Roughness'].default_value=.574
        bump=node('Bump',(-317,-98))
        bump.inputs['Distance'].default_value=fibre[1]*.001
        bump.inputs['Strength'].default_value=fibre[2]
        link(co.outputs['Object'],pat.inputs['Vector'])
        link(pat.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],bs.inputs['Normal'])
    if print_map:
        tex=node('TexImage',(-714,423))
        path=DATA/(print_map+'.png')
        tex.image=bpy.data.images.load(str(path));tex.image.pack()
        tex.interpolation='Linear'
        link(tex.outputs['Color'],bs.inputs['Base Color'])
        if glow is not None:link(tex.outputs['Color'],bs.inputs['Emission Color'])
    if key=='Reeded optical glass':
        co=node('TexCoord',(-1300,-99))
        wave=node('TexWave',(-843,-90))
        wave.inputs['Scale'].default_value=96.
        bump=node('Bump',(-317,-98))
        bump.inputs['Distance'].default_value=.00054
        bump.inputs['Strength'].default_value=.72
        link(co.outputs['Object'],wave.inputs['Vector'])
        link(wave.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],bs.inputs['Normal'])
    if key=='Burr walnut • console':
        co=node('TexCoord',(-1503,140))
        grain=node('VectorMath',(-1250,145))
        grain.operation='MULTIPLY'
        grain.inputs[1].default_value=(4.6,78.,1.)
        link(co.outputs['UV'],grain.inputs[0])
        wood=node('TexNoise',(-920,130))
        wood.inputs['Scale'].default_value=2.2
        wood.inputs['Roughness'].default_value=.586
        wood.inputs['Detail'].default_value=5.
        wood.inputs['Distortion'].default_value=.38
        link(grain.outputs[0],wood.inputs[0])
        pigment=node('ValToRGB',(-612,135))
        low,high=pigment.color_ramp.elements
        low.position=.245;low.color=(.028,.005,.002,1.)
        high.position=.758;high.color=(.242,.063,.018,1.)
        pigment.color_ramp.elements.new(.5).color=(.102,.023,.006,1.)
        link(wood.outputs['Fac'],pigment.inputs[0])
        link(pigment.outputs[0],bs.inputs['Base Color'])
    return m

def palette():
    base={'Obsidian coachwork':'Obsidian','Windscreen':'Laminated light','Silvered driving mirror':'Silver',
          'Polished nickel':'Chrome','Vermilion enamel':'Carmine','Satin nickel':'Satin','Saddle thread':'Saddle thread',
          'Polished rims':'Chrome','Mirror • chrome backing':'Chrome','Rolled nickel • wire wheels':'Chrome'}
    lookup={name:label(key) for name,key in base.items()}
    lookup.update({'Oxblood • pleated':label('Oxblood • pleated'),
                   'Oxblood • facing':label('Oxblood • outer hide'),'Rolled piping':label('Oxblood • welt')})
    def add(key,*a,**kw):lookup[key]=finish(key,*a,**kw)
    add('Tyres • cross plies',(.011,.011,.014),.525,fibre=(948.,.168,.344))
    add('Black rubber',(.008,.007,.009),.517,fibre=(823.,.073,.14))
    add('Rubber pressings',(.012,.009,.011),.429)
    add('Bakelite',(.01,.007,.009),.27,.06,.31)
    add('Carbon',(.006,.0043,.005),.46,.24)
    add('Binding',(.021,.009,.012),.628)
    add('Footwell • Wilton',(.035,.014,.018),.783,fibre=(911.,.43,.645))
    add('Dashboard • black hide',(.016,.008,.009),.466,fibre=(976.,.254,.454))
    add('Burr walnut • console',(.137,.028,.007),.241,.063,.63)
    add('Laced steel',(.471,.421,.402),.226,.946)
    add('Brushed steel',(.412,.419,.43),.286,.923)
    add('Nickel • grille blades',(.512,.465,.446),.195,.944,.24)
    add('Enamel • nose badge',(.46,.012,.014),.191,.3,.86)
    add('Amber brass',(.43,.243,.085),.28,.82,.26)
    add('Ivory',(.768,.632,.502),.264,0.,.25)
    add('Enamel registration',(.043,.04,.039),.316,.13,.24,print_map='registration')
    add('Printed instrument faces',(.056,.052,.047),.427,glow=(1.,1.,1.,.41),print_map='instruments')
    add('Gauge crystal',(.02,.02,.02),.154,.11,.96,alpha=.084)
    add('Fluted lens',(.645,.57,.505),.16,.7,.36,glow=(1.,.724,.446,1.74))
    add('Reeded optical glass',(.21,.195,.167),.144,.094,.95,alpha=.32)
    add('Ruby prism',(.31,.002,.005),.151,.27,1.,glow=(.82,.009,.006,.77),fibre=(429.,.092,.25))
    add('Courtesy lens',(.739,.425,.292),.173,0.,.57,glow=(.64,.313,.115,.737))
    lookup['Heel pad']=lookup['Black rubber']
    lookup['Horn pad']=lookup['Bakelite']
    return lookup
