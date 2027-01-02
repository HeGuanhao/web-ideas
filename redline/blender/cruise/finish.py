"""One glance held between shots. Aim in the bind portrait frame, never
from the active camera. Frames 1 and 49 use the same face and hairstyle.
"""
from armature import *
from correctives import correct
from optics import optics,shape

def glance(i):
    e=BIND[i];p=rest(i)
    x,d,h=p.T
    delta=(shape(p,e['name'])-p)*.57
    if e['name'].startswith(('Globe ','Corneal dome')):
        # Scleral corners stay where they were. Carry iris, pupil, front
        # bulge and the camera reflections together along the curved globe.
        neutral,move=optics(p,'Corneal' in e['name'])
        sign=1 if x.mean()>0 else -1
        delta+=neutral+move(3.89-.127*sign,-.19+.115*sign)
    return delta@ROT[4].T

def sockets(ob,i,bake):
    p=np.empty((len(ob.data.attributes['position'].data),3),'f')
    ob.data.attributes['position'].data.foreach_get('vector',p.ravel())
    m=np.array(ob.matrix_world)[:3,:3]
    q=(p+(glance(i)*AXIS*.001)@np.linalg.inv(m).T).astype('f')
    if bake:correct(ob,q,'49  /  Held glance')
    else:
        ob.data.attributes['position'].data.foreach_set('vector',q.ravel())
        if ob.type=='MESH':ob.data.update()
        ob.data.update_tag()

def pore_space(sc):
    # Stop micro-normal and roughness textures from sliding over a rotated
    # face. Reuse the undeformed portrait attribute on the standing mesh.
    nt=sc.objects[BIND[0]['name']].data.materials[0].node_tree
    coord=nt.nodes.get('Rest space')
    if not coord:return
    bind=nt.nodes.new('ShaderNodeAttribute')
    bind.attribute_name='Portrait space'
    bind.location=(coord.location.x,coord.location.y-210)
    for link in list(coord.outputs['Object'].links):
        nt.links.new(bind.outputs['Vector'],link.to_socket)

def wrist_binding(sc):
    # Let the skin continue underneath the sloping leather band. A
    # horizontal material boundary can project a small black triangle.
    for i in (208,242):
        mesh=sc.objects[BIND[i]['name']].data
        raw=rest(i)
        ang=np.arctan2(raw[:,1]-25.,abs(raw[:,0])-245.)
        ring=raw[:,2]-4.9*np.sin(ang)
        vert=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',vert)
        start=np.empty(len(mesh.polygons),'i')
        slots=np.empty_like(start)
        mesh.polygons.foreach_get('loop_start',start)
        mesh.polygons.foreach_get('material_index',slots)
        mat=mesh.materials.find('11   /   Wrist skin')
        assert mat>=0
        slots[np.maximum.reduceat(ring[vert],start)<804.68]=mat
        mesh.polygons.foreach_set('material_index',slots)

def color(sc):
    from assemble import exposed_wrist
    import silver
    silver.complexion()
    silver.eyes()
    silver.cloth()
    for i in [208,242]:exposed_wrist(sc.objects[BIND[i]['name']],True)
    m=bpy.data.materials['11   /   Wrist skin']
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.423,.217,.185,1.)
    g=silver.Graph(silver.find('Skin   •   window light'))
    silver.replace(g,g.p.inputs['Base Color'],(.866,.762,.739),'Warm shadow')
    g.p.inputs['Subsurface Weight'].default_value=.187
    g.p.inputs['Subsurface Scale'].default_value=.00136
    g.route()
    g=silver.Graph(silver.find('Silver   /   cold pearl'))
    for node in list(g.nodes):
        if node.bl_idname=='ShaderNodeBsdfHairPrincipled':
            silver.replace(g,node.inputs['Color'],(.764,.741,.785),'Cool undercoat')
            node.inputs['Roughness'].default_value=.326
    silver.replace(g,g.p.inputs['Base Color'],(.705,.703,.728),'Cool undercoat')
    g.route()
    for label,tone in [('Fine double knit',(1.08,.97,.994)),('Glacé glove',(1.004,.881,.871)),
                       ('Charcoal  •',(1.625,1.452,1.494)),('Scleral capillary',(1.,1.,1.))]:
        g=silver.Graph(silver.find(label))
        silver.replace(g,g.p.inputs['Base Color'],tone,'Window dye')
        g.route()
    sc['finish']='Silver, knit, nappa and oxblood'
