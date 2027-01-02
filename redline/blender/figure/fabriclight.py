"""Cross-key wardrobe plate. One broad, directional reflection and
an unlit side for folds. Keep scene scale and garment colour intact.
"""
from studio import pt
def dresslight(sc):
    def aim(ob,p,t,energy,w,h):
        ob.location=pt(p)
        ob.rotation_euler=(pt(t)-ob.location).to_track_quat('-Z','Y').to_euler()
        ob.data.energy=energy
        ob.data.size=w
        ob.data.size_y=h
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.39
    for ob in sc.objects:
        if ob.type!='LIGHT':continue
        if ob.name.startswith('Large silk'):
            aim(ob,(-1560,1390,1010),(0,0,-494),166.,1.05,1.72)
        if ob.name.startswith('Top seam'):
            aim(ob,(340,-290,1490),(0,0,-180),34.,1.34,.66)
        if ob.name.startswith('Full length'):
            aim(ob,(1010,1630,25),(0,0,-585),16.6,1.49,2.39)
        if ob.name.startswith('Edge   /   left'):
            aim(ob,(1215,-931,-285),(0,0,-768),43.,.46,2.41)
        if ob.name.startswith('Edge   /   right'):
            aim(ob,(-985,-845,-186),(0,0,-889),14.,.33,1.89)
        if ob.name.startswith('Bounce'):
            aim(ob,(-861,1020,-1101),(0,0,-1519),12.41,1.56,.72)
    sc.view_settings.exposure=.013

def grazing(sc,camera):
    """Second exposure from the same camera. A strip along the knit catches
    ridges and hem thickness. Disable the original studio fills and move
    the light with the camera, leaving the materials and geometry alone.
    """
    from mathutils import Vector
    rotation=camera.matrix_world.to_quaternion()
    # The perspective studies use different lens-to-subject distances.
    # Keep the grazing angle identical in the macro shots.
    lens_to_subject={'raglan':1.029,'caplight':1.263,'selvedge':.771,
                     'weft':1.217,'elbow':1.34,'jersey':.776,'twill':.827,
                     'band':1.457,'leg':3.175,'sole':1.41,'shoes':1.617,'vamp':.866,'heel':1.168}
    key=camera.data.name.removeprefix('Driver_')
    distance=lens_to_subject.get(key,1.2)
    target=camera.location-rotation@Vector((0.,0.,distance))
    def aim(ob,p,w,h,power):
        ob.location=target+rotation@Vector(p)
        ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
        ob.data.size=w
        ob.data.size_y=h
        ob.data.energy=power
    for ob in sc.objects:
        if ob.type!='LIGHT':continue
        if ob.name.startswith('Large silk'):
            aim(ob,(1.58,.55,.44),.434,1.705,128.)
        elif ob.name.startswith('Full length'):
            aim(ob,(-.41,.63,1.82),1.82,2.53,23.2)
        elif ob.name.startswith('Edge   /   right'):
            aim(ob,(-1.62,.63,-.53),.331,1.52,29.)
        else:ob.data.energy=0.
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.346
