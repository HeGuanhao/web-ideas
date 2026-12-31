"""Validate the packed colour master after reopening it from disk."""
import json
import bpy
import numpy as np
from mathutils import Vector

D = bpy.data


def check():
    head, seated, fitting, scale, lab = list(D.scenes)
    assert not D.libraries, list(D.libraries)
    for scene in [head, seated, fitting, scale]:
        assert scene.camera is not None and scene.frame_end == 90 and scene.render.fps == 42
    assert lab.frame_end == 110
    cloth = [o for o in lab.objects if any(m.type == 'CLOTH' for m in o.modifiers)]
    assert len(cloth) == 3 and sum(len(o.data.vertices) for o in cloth) == 13430
    for name in ('00-driver.png', '02-close-up.png', 'instruments.png', 'registration.png'):
        assert name in D.images
    sources = [x for x in D.images if x.source == 'FILE']
    assert len(sources) == 10
    for x in sources:
        assert x.packed_file and x.packed_file.size > 1024, x.name
    print('AUDIT five scenes, three cloth panels, ten packed images')
    bpy.context.window.scene = seated
    bpy.context.view_layer.update()
    root = seated.objects['Driver   /   Head']
    assert (root.matrix_world.translation - Vector((-.322, -.418, 1.145))).length < .0001
    shell = next(c for c in seated.collection.children if c.name.startswith('81   '))
    assert len(shell.all_objects) > 100 and not shell.hide_render
    assert shell.name in scale.collection.children
    for prefix in ('80   ', '87   ', '89   '):
        old = next(c for c in seated.collection.children if c.name.startswith(prefix))
        assert old.hide_render, old.name
    cabin = next(c for c in seated.collection.children if c.name.startswith('82   '))
    assert not cabin.hide_render and len(cabin.all_objects) >= 21
    for name in ('poster', 'interior', 'footwell', 'cover', 'drape', 'macro'):
        assert 'CAM   /   ' + name in seated.objects, name
    clip = json.loads(D.texts['Motion channels.json'].as_string())
    for name, count in [('Blink', 17), ('Breeze', 129), ('Jersey', 3)]:
        data = clip[name]
        weights = np.asarray(data['weights'])
        assert weights.shape == (90, len(data['keys'])) and np.isfinite(weights).all()
        if name == 'Blink':
            assert weights[26, 0] == 1 and weights[11, 0] == weights[43, 0] == 0
        members = {o.data for o in D.objects if (o.get('motion') or o.get('expression')) == name}
        assert len(members) == count, (name, len(members))
        for m in members:
            keys = m.shape_keys
            assert keys.animation_data.action, m.name
            assert list(keys.key_blocks.keys())[1:] == data['keys'], m.name
        bpy.context.window.scene = fitting if name == 'Jersey' else head
        for t in (1, 12, 27, 35, 90):
            bpy.context.scene.frame_set(t)
            actual = [[k.value for k in m.shape_keys.key_blocks[1:]] for m in members]
            assert np.allclose(actual, weights[t-1], atol=1.e-6), (name, t)
        print('AUDIT', name, count, 'animated meshes, 90 samples')
    print('AUDIT OK', bpy.data.filepath)


if __name__ == '__main__':
    check()
