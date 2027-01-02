"""Weft-knit swatches, metric UVs and a short-scale yarn grain.
A scanned fleece supplies the mapped albedo, fibres, occlusion, roughness
and normals. Soft directional ribbing is restricted to elastic pieces.
"""
from surface import Graph
from studio import flat

CUFF_RIBS=118

def interlock(name,images,base=.037,gauge=.734,rib=False,surface=.173):
    g=Graph(flat(name,base,.724,.203))
    uv=g.node('TexCoord','Cut pattern').outputs['UV']
    q=g.vec(uv,(gauge,gauge*1.064,1.),'Wale and course density')
    def layer(k):
        im=g.node('TexImage',k,image=images[k],extension='REPEAT',interpolation='Linear')
        return g.set(im,Vector=q).outputs[0]
    albedo=layer('Diffuse')
    normal=layer('nor_gl')
    components=g.set(g.node('SeparateColor','Fibre: occlusion / roughness'),layer('arm'))
    occ,rgh=components.outputs[0],components.outputs[1]
    nap=g.noise(q,73.,3.1,.591,.18,'Short staple fibres').outputs[0]
    slub=g.noise(g.vec(q,(2.6,.67,1.),'Anisotropic yarn'),22.,3.4,.611,.31,'Spun yarn').outputs[0]
    toss=g.noise(q,5.6,4.4,.681,.4,'Fine yarn count variation').outputs[0]
    strand=g.remap(albedo,.185,.405,.27,1.77,'Loop dye')
    shadow=g.remap(occ,.764,.985,.56,1.09,'Between stitches')
    fleck=g.remap(nap,.27,.72,.854,1.149,'Brushed tip')
    neps=g.remap(slub,.17,.805,.846,1.157,'Heather')
    pick=g.remap(toss,.134,.848,.918,1.078,'Yarn count')
    color=g.mul(g.mul(g.mul(strand,shadow),g.mul(fleck,neps)),pick)
    profile=g.add(g.mul(albedo,1.47),g.add(g.mul(slub,.35),g.mul(nap,.315)))
    if rib=='cuff':
        # U is one circumference, exactly CUFF_RIBS wales. Paired slanting
        # yarns form the knitted V and turn at a softer horizontal loop.
        coords=g.set(g.node('SeparateXYZ','Grain locked to wrist'),uv)
        ux,vy=coords.outputs[:2]
        phase=g.add(g.mul(ux,CUFF_RIBS*6.2831853),g.mul(g.sub(slub,.5),.64))
        raised=g.math('COSINE',phase,0.,'Raised knit crown')
        slope=g.math('ABSOLUTE',g.math('SINE',g.mul(phase,.5),0.,'Wale side'),0.,'V shape')
        course=g.add(g.mul(vy,180.*6.283185/.969),g.mul(slope,5.66))
        eye=g.math('COSINE',g.add(course,g.mul(nap,.85)),0.,'Loop return')
        crown=g.remap(raised,-1.,.67,.08,.99,'Channel depth',smooth=True)
        yarn=g.mul(eye,g.add(.41,g.mul(crown,.59)))
        color=g.mul(color,g.mul(g.remap(raised,-1.,.84,.62,1.27,'Rib occlusion'),
                   g.remap(yarn,-1.,1.,.76,1.185,'Twin threads')))
        profile=g.add(g.mul(profile,.72),g.add(g.mul(yarn,.235),g.mul(raised,.135)))
    elif rib:
        # Tall and narrow catch channels. The slight wandering phase
        # follows the grain in the unfolded, metric UV map.
        u=g.set(g.node('SeparateXYZ','Binding axis'),uv).outputs[0]
        phase=g.add(g.mul(u,462.),g.mul(slub,.79))
        ribby=g.math('SINE',phase,0.,'Elastic knit')
        profile=g.add(profile,g.mul(ribby,.59))
        color=g.mul(color,g.remap(ribby,-1.,1.,.53,1.29,'Raised ribs'))
    elif base<.2:
        # The double knit has interlocked columns on its face. Two
        # inclined legs join in a loop, with a recessed line next to it.
        # The yarn pitch is measured in the unfolded cut piece, not XYZ.
        warp_axis=g.set(g.node('SeparateXYZ','Cut piece in 180 mm'),uv)
        ux,vy=warp_axis.outputs[:2]
        a=g.add(g.mul(ux,6.2831853*180./.924),g.mul(g.sub(slub,.5),1.15))
        bed=g.math('COSINE',a,0.,'Two wales under tension')
        w=g.math('SINE',g.mul(a,.5),0.,'Loop arc')
        arc=g.math('ABSOLUTE',w,0.,'Two arms')
        b=g.add(g.mul(vy,6.2831853*180./.733),g.mul(arc,5.371))
        knit=g.math('COSINE',g.add(b,g.mul(nap,1.27)),0.,'Interlocking return')
        course=g.mul(knit,g.add(.69,g.mul(.31,bed)))
        loops=g.add(g.mul(course,.49),g.mul(bed,.29))
        color=g.mul(color,g.add(1.,g.mul(loops,.54)))
        profile=g.add(g.mul(profile,.87),g.mul(loops,.49))
    color=g.mul(base,color,'Knit colour')
    warp=g.set(g.node('NormalMap','Knitted fleece',space='TANGENT'),1.37,normal).outputs[0]
    relief=g.bump(profile,.72,.146 if not rib else .183,warp,'Purl relief')
    g.shade(**{'Base Color':color,'Normal':relief,'Roughness':g.remap(rgh,.495,.739,.489,.891,'Knapped surface'),
           'Sheen Weight':surface,'Sheen Tint':(.213,.213,.213,1.),'Sheen Roughness':.59,
           'Specular IOR Level':.197,'IOR':1.445})
    return g.route()
