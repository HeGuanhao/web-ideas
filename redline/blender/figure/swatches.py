"""Native value-study shaders. Yarn, brushed twill, glove nappa, calfskin,
stitched welt and rubber are deliberately different even in neutral light.
"""
import bpy
import math
from studio import flat,ROOT
from forms import PALETTE as M
from surface import Graph
import tailor

def reuse(label,name,number,rough=.5,metal=0.,spec=.3):
    ob=bpy.data.materials.get(name)
    if ob is None: ob=flat('08   /   '+name,number,rough,spec,metal)
    M[label]=ob
    return ob

def gabardine():
    """A matte charcoal twill, two warp floats over a single weft pick.
    Thread pitch is in millimetres. Crossings drive all three responses.
    """
    g=Graph(flat('10   /   Charcoal  •  2 over 1 twill',.028,.787,.177))
    uv=g.node('TexCoord','Paper pattern').outputs['UV']
    m=g.vec(uv,(180.,180.,0.),'Millimetres')
    plane=g.set(g.node('SeparateXYZ','Straight grain'),m)
    u,v=plane.outputs[:2]
    # Slight twist in each thread. Intersections and thread heights follow
    # the same counter on both axes, keeping the diagonal in the cloth.
    a=g.noise(g.vec(m,(1.,.12,1.),'Warp grain'),.932,2.3,.59,.162,'Warp twist').outputs[0]
    b=g.noise(g.vec(m,(.13,1.,1.),'Weft grain'),.799,2.15,.62,.113,'Weft twist').outputs[0]
    slub=g.noise(m,.29,3.41,.673,.343,'Short wool slubs').outputs[0]
    fleck=g.noise(m,4.63,2.6,.66,.18,'Combed fibres').outputs[0]
    dye=g.noise(m,.046,4.61,.66,.31,'Piece dye').outputs[0]
    # Fine matte fuzz softens the highlight at the turn of the roll.
    lint=g.noise(g.vec(m,(2.11,.958,1.),'Fibre tilt'),3.19,2.18,.56,.38,'Yarn ends').outputs[0]
    barr=g.noise(g.vec(m,(.071,1.17,1.),'Pick variation'),1.21,1.69,.57,.083,'Thread count').outputs[0]
    x=g.add(g.mul(u,2*math.pi/.334),g.add(g.mul(a,2.37),g.mul(slub,2.26)))
    y=g.add(g.mul(v,2*math.pi/.409),g.add(g.mul(b,2.03),g.mul(slub,1.45)))
    warp=g.math('COSINE',x,0.,'Warp section')
    weft=g.math('COSINE',y,0.,'Weft section')
    diag=g.math('COSINE',g.mul(g.sub(x,y),1./3.),0.,'Twill repeat')
    face=g.remap(diag,-.865,-.046,0.,1.,'Over and under',smooth=True)
    pick=g.add(g.mul(warp,face),g.mul(weft,g.sub(1.,face)))
    tooth=g.add(g.mul(diag,.211),g.mul(pick,.152))
    fibre=g.add(g.mul(g.sub(a,.5),.608),g.mul(g.sub(fleck,.5),.817))
    fluff=g.add(fibre,g.mul(g.sub(slub,.5),.732))
    fluff=g.add(fluff,g.add(g.mul(g.sub(lint,.5),1.43),g.mul(g.sub(barr,.5),.412)))
    color=g.add(g.remap(dye,.15,.81,.0198,.0306,'Carbon dye'),
                g.add(g.mul(tooth,.0237),g.mul(fluff,.0332)))
    color=g.math('MAXIMUM',.0049,color,'Dark thread floor')
    relief=g.add(g.mul(tooth,1.42),g.mul(fluff,.65))
    nn=g.bump(relief,.545,.070,label='Worsted wool yarns')
    rough=g.add(g.remap(fleck,.22,.79,.698,.866,'Combed finish'),g.mul(diag,-.048))
    g.shade(**{'Base Color':color,'Roughness':rough,'Normal':nn,'Sheen Weight':.174,
               'Sheen Tint':(.175,.175,.175,1.),'Sheen Roughness':.669,
               'Specular IOR Level':.171,'IOR':1.427})
    return g.route()

def skins():
    images={}
    for key in ('Diffuse','arm','nor_gl'):
        f=ROOT/'textures'/('brown_leather_'+key+'.jpg')
        img=bpy.data.images.load(str(f),check_existing=True)
        img.name='Nappa   /   '+key
        img.colorspace_settings.name='Non-Color'
        if not img.packed_file:img.pack()
        img.filepath_raw='//../textures/'+f.name
        images[key]=img
    return images

def leather(label,imgs,scale,value,rough,coat,relief):
    # The grain follows three projections, blended by the geometric normal.
    # Rotate each tangent-space normal to its respective projection plane.
    # An isotropic micrograin breaks up glancing highlights across the panels.
    g=Graph(flat(label,value,rough,.367))
    pos=g.node('TexCoord','At rest').outputs['Object']
    xyz=g.vec(pos,(scale,)*3,'Metric hide')
    xyz=g.vec(xyz,(.471,.617,.389),'Hide offset','ADD')
    def tex(id):return g.set(g.node('TexImage',id,image=imgs[id],projection='BOX',
                           projection_blend=.385,interpolation='Linear'),Vector=xyz).outputs[0]
    tone=tex('Diffuse')
    info=g.set(g.node('SeparateColor','Occlusion and gloss'),tex('arm'))
    ao=g.remap(info.outputs[0],.61,1.,.53,1.,'Grain valleys')
    grain=g.remap(tone,.13,.46,.68,1.31,'Chrome tanning')
    dust=g.noise(xyz,413.,1.9,.61,.19,'Fine bloom').outputs[0]
    wears=g.noise(xyz,4.35,3.23,.62,.35,'Burnished sheen').outputs[0]
    color=g.mul(value,g.mul(ao,g.mul(grain,g.remap(dust,.19,.77,.72,1.28,'Fine tone'))))
    sheen=g.remap(info.outputs[1],.23,.87,rough-.157,rough+.132,'Break up reflection')
    sheen=g.add(sheen,g.remap(wears,.14,.86,-.051,.037,'Cured leather'))
    base_normal=g.node('NewGeometry','Object geometry').outputs['Normal']
    align=g.set(g.node('SeparateXYZ','Normal axes'),base_normal)
    axes=align.outputs[:3]
    ns=[]
    # Match the TEX_IMAGE BOX convention. Derive signed tangents per axis
    # and use only the transverse normals, then add them to the smooth normal.
    for i in range(3):
        root=g.set(g.node('VectorMath','Planar UV '+str(i),operation='MULTIPLY'),xyz,(1.,1.,1.))
        sep=g.set(g.node('SeparateXYZ','Components '+str(i)),root.outputs[0])
        order=[(1,2),(0,2),(0,1)][i]
        coord=g.set(g.node('CombineXYZ','Texture plane '+str(i)),sep.outputs[order[0]],sep.outputs[order[1]],0.)
        texn=g.set(g.node('TexImage','Grain normal '+str(i),image=imgs['nor_gl']),Vector=coord.outputs[0])
        v=g.vec(texn.outputs[0],(.5,.5,.5),'Signed grain '+str(i),'SUBTRACT')
        channels=g.set(g.node('SeparateXYZ','Perturbation '+str(i)),v)
        axes_n=[0.,0.,0.]
        for k,j in enumerate(order):axes_n[j]=channels.outputs[k]
        nt=g.set(g.node('CombineXYZ','Tangent '+str(i)),*axes_n)
        k=g.mul(axes[i],axes[i])
        ns.append(g.vec(nt.outputs[0],g.mul(k,relief),'Soft blend '+str(i)))
    nn=base_normal
    for dn in ns:nn=g.vec(nn,dn,'Rotated normal','ADD')
    nn=g.set(g.node('VectorMath','Smooth pebble',operation='NORMALIZE'),nn).outputs[0]
    nn=g.bump(g.add(g.mul(tone,1.25),g.mul(dust,.253)),.48,.061*relief,nn,'Pores')
    g.shade(**{'Base Color':color,'Roughness':sheen,'Normal':nn,'Coat Normal':nn,
               'Coat Weight':coat,'Coat Roughness':g.add(g.mul(sheen,.69),.042),
               'Specular IOR Level':.365,'IOR':1.481})
    return g.route()
def rubber():
    g=Graph(flat('12   /   Moulded outsole',.016,.664,.27))
    xyz=g.node('TexCoord','Cut').outputs['Object']
    noise=g.noise(xyz,3210.,2.3,.58,.154,'Rubber grain').outputs[0]
    g.shade(**{'Base Color':g.remap(noise,.15,.84,.008,.022,'Carbon'),
        'Roughness':g.remap(noise,.15,.84,.41,.71,'Compound'),
        'Normal':g.bump(noise,.47,.105,label='Mould texture')})
    return g.route()
def assemble():
    M.clear()
    # Reuse the already packed collar samples so that the shoulders match it.
    for tag,full,v in [('Jersey','Double jersey',.033),('White','Ivory twill',.455),
                       ('Cotton','Crew knit',.411),('Rib','Ribbed stand',.044),
                       ('Thread','Dark thread',.075),('Silk','Warm thread',.36),
                       ('Piping','Cord edge',.026)]:
        reuse(tag,'07  /  '+full,v,.66)
    fabrics={k:bpy.data.images.get('Fleece  /  '+k) for k in ['Diffuse','arm','nor_gl']}
    if not all(fabrics.values()):fabrics=tailor.fabrics()
    from weave import interlock
    M['Jersey']=interlock('08   /   Fine double knit',fabrics,.036,.723,surface=.194)
    M['White']=interlock('08   /   Ivory knit tape',fabrics,.472,1.04,surface=.173)
    M['Wrist knit']=interlock('08   /   Wrist rib  •  linked knit',fabrics,.035,1.01,'cuff',surface=.205)
    M['Rib']=interlock('08   /   Elastic binding',fabrics,.033,.79,True)
    M['Twill']=gabardine()
    hide=skins()
    M['Nappa']=leather('11   /   Glacé glove leather',hide,8.23,.0287,.479,.083,1.017)
    M['Grip']=leather('11   /   Soft brushed palm',hide,7.38,.0259,.528,.051,1.03)
    M['Hide']=leather('12   /   Calfskin',hide,5.94,.024,.364,.287,.847)
    M['Burnish']=leather('12   /   Polished quarters',hide,7.76,.020,.314,.345,.655)
    M['Rubber']=rubber()
    for tag,tone,rough,metal,spec in [
         ('Wire',.313,.285,.91,.39),('Nickel2',.514,.222,.92,.41),
         ('Bakelite',.009,.248,.06,.38),('Tape',.016,.698,0.,.196),
         ('Shade',.009,.8,0.,.14),('Blackstitch',.063,.652,0.,.245),
         ('Cord',.022,.399,.018,.331),('Stitch',.120,.545,0.,.298),
         ('Welt2',.027,.46,.084,.31),('Heel',.016,.486,.0,.312),
         ('Ribseam',.0221,.72,0.,.221),('Snap',.289,.318,.89,.329)]:
        M[tag]=flat('Garment   /   '+tag,tone,rough,spec,metal)
