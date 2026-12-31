"""Reconcile the original car GLB with the deeper production cabin."""
from meshkit import *
from pathlib import Path
FILE=Path(__file__).resolve().parents[1]/'scratch'/'trim.glb'

def new_interior(car):
    if not FILE.exists():
        raise FileNotFoundError('Run node tools/build-cabin.mjs before building the window pose.')
    bpy.context.window.scene=car
    body=next(c for c in car.collection.children if c.name.startswith('80 '))
    # Keep the fixed-size body intact and save the former positions as a muted layer.
    keep=collection('87   Old interior  •  hidden',car.collection,1)
    replaced={'Vermilion enamel_005','Walnut_001','Black rubber_017','Black rubber_018','Carbon_011'}
    for prefix,a,b in [('Black rubber',9,14),('Polished nickel',45,51),('Brushed steel',23,26),('Ivory',3,8),('Carbon',18,23),('Oxblood leather',1,20)]:
        replaced.update(prefix+'_%03d'%i for i in range(a,b+1))
    for name in sorted(replaced):
        o=body.objects[name]
        keep.objects.link(o)
        body.objects.unlink(o)
    keep.hide_render=True
    keep.hide_viewport=True
    col=collection('82   Cabin • driving position',car.collection,6)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(FILE))
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects)-before:
        for c in list(o.users_collection):c.objects.unlink(o)
        col.objects.link(o)
        if o.type=='MESH':
            n=o.data.materials[0].name.split(' • ')[1]
            mat={'Oxblood':'seat','Burr walnut':'body','Cream resin':'white','Polished nickel':'alloy','Satin nickel':'soft',
                'Brushed steel':'soft','Amber brass':'alloy','Printed instrument faces':'graphite','Walnut':'rim','Ivory':'light',
                'Vermilion enamel':'seat','Rolled piping':'seat','Carbon':'ink'}.get(n,'rubber')
            o.material_slots[0].link='OBJECT'
            o.material_slots[0].material=MAT['vehicle' if mat=='body' else mat]
            o.hide_select=True
        else:o.empty_display_size=.004
    bpy.context.view_layer.update()
    bpy.data.scenes[3].collection.children.link(col)
    print('CAR',len(col.objects),'objects',len(replaced),'original trim parts on the muted layer')
