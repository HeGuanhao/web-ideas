"""Thin automotive glass. Two distant strip lights are defined in reflected
world space, so their images travel over the bowed screen with the camera.
Only specular rays see the studio flags. They never obscure the seat.
"""
def glazing(material,colour=False):
    tree=material.node_tree
    nodes=tree.nodes
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    for n in list(nodes):
        if n not in (bs,output):nodes.remove(n)
    for edge in list(tree.links):tree.links.remove(edge)
    def node(typ,label,x,y):
        n=nodes.new('ShaderNode'+typ)
        n.label=n.name=label
        n.location=(x,y)
        return n
    def port(n,*args):
        for arg,i in zip(args,n.inputs):
            if arg is None:continue
            if hasattr(arg,'is_output'):tree.links.new(arg,i)
            else:i.default_value=arg
        return n
    def math(op,a,b,name,x,y):
        n=node('Math',name,x,y);n.operation=op
        return port(n,a,b).outputs[0]
    def vec(op,a,b,name,x,y):
        n=node('VectorMath',name,x,y);n.operation=op
        return port(n,a,b).outputs[1 if op=='DOT_PRODUCT' else 0]
    def ramp(a,b,value,name,x,y):
        n=node('MapRange',name,x,y);n.interpolation_type='SMOOTHERSTEP'
        n.clamp=True
        return port(n,value,a,b,1.,0.).outputs[0]
    def tone(c):return (*c,1.) if colour else (sum(c)/3.,)*3+(1.,)
    bs.location=(-200,-340);output.location=(930,170)
    bs.inputs['Metallic'].default_value=1.
    bs.inputs['Roughness'].default_value=.065
    bs.inputs['Alpha'].default_value=1.
    # Keep large area lights out of the reflected softbox, which has its
    # own narrow, camera-dependent distribution below.
    bs.inputs['Base Color'].default_value=tone((.142,.148,.16))
    glass=port(node('BsdfTransparent','Laminated pane',-221,221),tone((.983,.986,.995)))
    f=port(node('Fresnel','Uncoated clear glass',-1222,830),1.476).outputs[0]
    ratio=math('MULTIPLY',f,.74,'Single surface',-956,813)
    ratio=math('MINIMUM',ratio,.231,'Limit grazing flare',-747,817)
    geom=node('NewGeometry','Window',-2481,360)
    v=vec('MULTIPLY',geom.outputs['Incoming'],(-1.,-1.,-1.),'View',-2201,380)
    r=vec('REFLECT',v,geom.outputs['Normal'],'Reflected direction',-1972,379)
    reach=vec('MULTIPLY',r,(1.91,1.91,1.91),'Flag distance',-1770,390)
    spot=vec('ADD',geom.outputs['Position'],reach,'Studio space',-1554,380)
    stripe=vec('DOT_PRODUCT',spot,(1.,0.,.275),'Strip cant',-1325,413)
    x=math('SUBTRACT',stripe,1.552,'Card centre',-1112,308)
    radial=math('ABSOLUTE',x,None,'Distance',-926,320)
    bright=ramp(.026,.134,radial,'Soft edge',-704,368)
    spill=ramp(.02,.476,radial,'Silk falloff',-708,-7)
    y=vec('DOT_PRODUCT',spot,(0.,-.24,1.),'End falloff',-1299,-211)
    h=math('SUBTRACT',y,1.522,'Height',-1107,-210)
    height=math('ABSOLUTE',h,None,'Ends',-901,-208)
    fade=ramp(.089,.558,height,'Feather',-689,-366)
    glow=math('MULTIPLY',spill,.194,'Penumbra',-470,68)
    glow=math('ADD',glow,bright,'Lightbox',-286,496)
    glow=math('MULTIPLY',glow,fade,'Feathered flag',-78,539)
    # A second, higher strip lights the reverse three-quarter. It is
    # canted relative to the lower card so it fades off before reaching
    # the driver. Both use the same reflected ray and glass Fresnel.
    upper=vec('DOT_PRODUCT',spot,(1.,.068,-.013),'High strip cant',-1331,-709)
    across=math('SUBTRACT',upper,.431,'High centre',-1104,-746)
    edge=math('ABSOLUTE',across,None,'High distance',-879,-765)
    core=ramp(.019,.131,edge,'Long box',-671,-703)
    halo=ramp(.02,.33,edge,'High scatter',-691,-1062)
    top=math('SUBTRACT',y,2.139,'High length',-1102,-1246)
    ends=math('ABSOLUTE',top,None,'High ends',-909,-1317)
    gate=ramp(.061,.449,ends,'High falloff',-677,-1440)
    high=math('MULTIPLY',halo,.235,'High silk',-445,-1087)
    high=math('ADD',high,core,'High reflection',-216,-880)
    high=math('MULTIPLY',high,gate,'High feather',-9,-1101)
    glow=math('ADD',glow,high,'Studio flags',138,-290)
    rays=node('LightPath','Optical path',-193,976)
    glow=math('MULTIPLY',glow,rays.outputs['Is Camera Ray'],'Camera response',107,498)
    card=port(node('Emission','Reflected softbox',124,188),tone((.506,.464,.553)),glow)
    add=port(node('AddShader','Reflection',389,124),card.outputs[0],bs.outputs[0])
    result=port(node('MixShader','Screen',667,179),ratio,glass.outputs[0],add.outputs[0])
    port(output,result.outputs[0])
    material.cycles.emission_sampling='NONE'
