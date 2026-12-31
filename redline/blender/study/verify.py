"""Read-only review of the saved REDLINE study. Run inside Blender in background.

blender -b blender/driver.blend --python-exit-code 1 -P blender/study/verify.py
The process exits with an error on a failed test. No file is saved.
"""
from collections import defaultdict
from math import isfinite
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def only(items,prefix):
    found=[item for item in items if item.name.startswith(prefix)]
    if len(found)!=1:
        raise ValueError(f'Expected a single {prefix!r}, found {len(found)}')
    return found[0]

def enter(scene):
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()

def build_tree(mesh,matrix):
    return BVHTree.FromPolygons([matrix@v.co for v in mesh.vertices],
                               [list(p.vertices) for p in mesh.polygons])

def separated(a,b,label):
    count=len(a.overlap(b))
    assert not count,f'{label} | {count} intersecting face pairs'

def check_self(mesh,tree):
    # Shared topology has zero clearance by design.
    polygons=mesh.polygons
    for a,b in tree.overlap(tree):
        if a<b and set(polygons[a].vertices).isdisjoint(polygons[b].vertices):
            raise AssertionError(f'{mesh.name}: self-intersection at polygons {a} and {b}')

def quad_surface(o,expected_boundary):
    bm=bmesh.new()
    bm.from_mesh(o.data)
    try:
        assert all(len(f.verts)==4 and f.calc_area()>1e-14 for f in bm.faces),o.name
        assert all(e.is_boundary or (e.is_manifold and e.is_contiguous) for e in bm.edges),o.name
        assert all(v.is_manifold and v.link_faces for v in bm.verts),o.name
        edges={e for e in bm.edges if e.is_boundary}
        loops=[]
        while edges:
            todo=[edges.pop()]
            count=0
            while todo:
                edge=todo.pop()
                count+=1
                for v in edge.verts:
                    for other in v.link_edges:
                        if other in edges:
                            edges.remove(other)
                            todo.append(other)
            loops.append(count)
        assert sorted(loops)==expected_boundary,(o.name,loops)
        # A single continuous skin instead of a collection of closed parts.
        visited=set()
        todo=[next(iter(bm.verts))]
        while todo:
            v=todo.pop()
            if v in visited:
                continue
            visited.add(v)
            todo.extend(e.other_vert(v) for e in v.link_edges)
        assert len(visited)==len(bm.verts),o.name
        print(f'QUADS   {o.name} | {len(bm.verts)} verts, {len(bm.faces)} quads, {expected_boundary} boundary loops (edges)')
    finally:
        bm.free()

def same_matrix(a,b):
    return max(abs(x-y) for p,q in zip(a,b) for x,y in zip(p,q))<1e-6

def verify():
    portrait,seat,room,scale=[only(bpy.data.scenes,p) for p in ('01 ','02 ','03 ','04 ')]
    # Plates are embedded, so moving the .blend does not break the art comparison.
    for file in ('00-driver.png','02-close-up.png'):
        assert bpy.data.images[file].packed_file,file
    for scene,name in ((portrait,'three'),(seat,'seat'),(room,'pose'),(scale,'car')):
        assert scene.camera.data.name==name,scene.name
    for key,angle in [('front',0),('three',40),('profile',90)]:
        cam=portrait.objects['CAM   /   '+key]
        assert cam.data.type=='ORTHO' and cam.data.sensor_fit=='HORIZONTAL'
        assert abs(cam.data.ortho_scale-.368)<1e-6 and abs(cam.data['aspect_width_over_height']-.855)<1e-6
        assert cam.data['azimuth_deg']==angle
        assert (cam.matrix_world@Vector((0,0,-1.4))-Vector((0,-.018,-.031))).length<1e-5
    print('CAMERAS   0, 40, 90 deg | 368 mm width | matched line of sight')

    # The photographic plates, reference car and original pilot are not new geometry.
    ref=only(seat.collection.children,'80   Reference')
    prior=only(seat.collection.children,'89   Original')
    assert prior.hide_render and prior.hide_viewport
    assert all(o.hide_select for o in ref.objects)
    assert scale.collection.children[ref.name]==ref
    enter(seat)
    car_meshes=[o for o in ref.objects if o.type=='MESH']
    assert all(o.name in scale.objects and scale.objects[o.name]==o for o in car_meshes)
    xyz=list(zip(*(o.matrix_world@v.co for o in car_meshes for v in o.data.vertices)))
    extent=[1000*(max(q)-min(q)) for q in xyz]
    # These are the dimensions without the now-hidden original pilot.
    assert abs(extent[0]-1949.94)<.1 and abs(extent[1]-4665.15)<.1,extent
    frame=seat.objects['Driver   /   Torso'].matrix_world.copy()
    head=seat.objects['Driver   /   Head'].matrix_world.copy()
    for label in ('Torso','Head','Forearms'):
        ob=seat.objects['Driver   /   '+label]
        assert ob.instance_type=='COLLECTION' and ob==scale.objects[ob.name]
        assert all(o.name in room.objects and o==room.objects[o.name] for o in ob.instance_collection.all_objects)
    assert same_matrix(frame,seat.objects['Driver   /   Forearms'].matrix_world)
    assert (frame.translation-Vector((-.322,-.418,1.145))).length<1e-5
    assert (head.translation-frame.translation).length<1e-6
    posed=only(seat.objects,'Driver   /   Skin')
    assert same_matrix(posed.matrix_world,head)
    assert any(m.type=='NODES' for m in posed.modifiers)
    dg=enter(seat)
    skin=posed.evaluated_get(dg).data
    check_self(skin,build_tree(skin,posed.matrix_world))
    top=max(max(xyz[2]),0.)
    eyes=[(head@portrait.objects['Pupil.'+s].data.vertices[0].co).z for s in ('L','R')]
    assert all(.105<top-eye<.17 for eye in eyes)
    print(f'FIT   {extent[1]:.2f} x {extent[0]:.2f} mm footprint | eyes below highest windscreen trim {[(round(1000*(top-eye),2)) for eye in eyes]} mm')

    # The intentionally transparent lens placeholders are turned off in Solid view.
    # Re-enable them here to include the final modifiers in the geometric checks.
    group=only(room.collection.children,'10   Study')
    driver=[o for o in group.all_objects if o.type=='MESH']
    for o in driver:
        if o.name.startswith('Optical blank'):
            o.hide_viewport=False
    dg=enter(room)
    face=only(driver,'01   Face')
    assert face.data==posed.data and face==portrait.objects[face.name]
    for sign in ('.L','.R'):
        quad_surface(only(driver,'Pinna'+sign),[])
    quad_surface(face,[22,22]) # two open 22-edge eyelid loops
    jacket=only(driver,'Jacket  /  continuous')
    quad_surface(jacket,[80,80,318])  # two elbows and the open front, waist and neck
    for sign in ('.L','.R'):
        quad_surface(only(driver,'Glove  /  fitted leather'+sign),[])
        quad_surface(only(driver,'Forearm + cuff'+sign),[80])
    ref_ids={o.data for o in [*ref.objects,*prior.objects] if o.type=='MESH'}
    trees={}
    total_tris=0
    for o in driver:
        assert o.data not in ref_ids,o.name
        assert all(isfinite(x) for v in o.data.vertices for x in v.co),o.name
        assert all(m.type!='SUBSURF' or m.levels==m.render_levels for m in o.modifiers),o.name
        mesh=o.evaluated_get(dg).data
        total_tris+=len(mesh.loop_triangles)
        trees[o]=build_tree(mesh,o.matrix_world)
        check_self(mesh,trees[o])
    print(f'DRIVER   {len(driver)} editable meshes, {sum(len(o.data.vertices) for o in driver)} base vertices, {total_tris} subdivided triangles')
    print('SELF   no non-neighbour face crossings in the driver meshes or posed skin')

    # Deliberate assembly contacts, for example the nose pads or an iris
    # under its eyelid, are not clearance tests.
    specs=only(bpy.data.collections,'04   Acetate')
    cranium=only(bpy.data.collections,'10   HEAD')
    for o in specs.all_objects:
        for p in cranium.all_objects:
            if p.name in specs.all_objects or (o.name.startswith('Saddle') and p==face):
                continue
            separated(trees[o],trees[p],o.name+' / '+p.name)
    print('GLASSES   rims, bridge, temples and lenses clear hair, face, ears, brows and eyes')

    controls=only(room.collection.children,'80   Steering')
    wheel=only(controls.objects,'Walnut_001')
    assert wheel.data==seat.objects['Walnut_001'].data
    assert same_matrix(frame@wheel.matrix_world,seat.objects['Walnut_001'].matrix_world)
    parts={o:build_tree(o.data,o.matrix_world) for o in controls.objects}
    for o in driver:
        if o.name.startswith(('Glove','Forearm','Cuff binding')):
            for part,bvh in parts.items():
                separated(trees[o],bvh,o.name+' / '+part.name)
    for s in ('.L','.R'):
        o=only(driver,'Glove  /  fitted leather'+s)
        for p in driver:
            if p.name.startswith(('Forearm + cuff'+s,'Cuff binding'+s,'Sleeve stud'+s)):
                separated(trees[o],trees[p],o.name+' / '+p.name)
        distances=defaultdict(lambda:float('inf'))
        for v in o.evaluated_get(dg).data.vertices:
            if not v.groups:
                continue
            group=o.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name
            if group.startswith(('I','V')):
                dist=parts[wheel].find_nearest(o.matrix_world@v.co)[3]
                distances[group]=min(1000*dist,distances[group])
        assert len(distances)==5 and max(distances.values())<1.0,(s,distances)
        print(f'GRIP {s}   nearest evaluated vertices to actual rim in mm | '+', '.join(f'{k}: {distances[k]:.3f}' for k in sorted(distances)))
    # Check the jacket and gloves against the unscaled car, including door
    # trim, seat ribs, windshield and dash. Work in the fitting-room frame.
    large=[o for o in driver if o.name.startswith(('Jacket  /  continuous','Forearm + cuff','Glove  /  fitted leather'))]
    for ob in car_meshes:
        other=build_tree(ob.data,frame.inverted()@ob.matrix_world)
        for o in large:
            separated(trees[o],other,o.name+' / '+ob.name)
    print('CLEAR   sleeves, jacket and gloves clear the car reference')
    print('PASS   REDLINE gray-model checks')

if __name__=='__main__':
    verify()
