"""Render a proof run from a *reopened* .blend. No change is saved to it.

Blender 5.3  -b ../driver-head-v2.blend  -P proof.py -- OUT 1600 72 cover 0 30 90 180
Shot prefixes free, bare, clean, clay are temporary visibility / value changes.
An 'orbit' argument produces 72 independent WebP orbit previews.
"""
import sys,os,re,time
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from portrait import frame
from studio import cam,gpu,shoot,flat,pt,V
from inspect_mesh import check

def verify(sc,head):
    assert sc.camera and sc.camera.name=='CAM   /   cover'
    edited='Lacrimal recess' in head.data.attributes
    assert len(sc.timeline_markers)==(18 if edited else 16)
    assert len(head.data.polygons)==sc['head control quads'] and len(head.data.uv_layers)>=1
    assert len(head.data.polygons) in (51792,207168)
    assert all(len(p.vertices)==4 for p in head.data.polygons)
    pack=[i for i in bpy.data.images if i.packed_file]
    fine=sc.get('material study',False)
    assert len(pack)==(7 if fine else 4), [im.name for im in pack]
    if fine:
        brow=bpy.data.collections['03   /   Brow']
        assert len(brow.objects)==2 and all(o.type=='CURVES' for o in brow.objects)
        assert not any(o.name.startswith('Brow  /  body') for o in bpy.data.objects)
        for o in brow.objects:
            assert o['base']=='None' and len(o.data.curves)>250
        assert len([i for i in pack if i.name.startswith('Fleece')])==3
        assert 'T-zone' in head.data.attributes
        assert 'Lip mask' in head.data.attributes
        if edited:
            assert 'Lens  /  low reflection' in bpy.data.materials
            assert not any(o.name.startswith('Lacrimal papilla') for o in bpy.data.objects)
            assert len([o for o in bpy.data.objects if o.name.startswith('Corneal dome')])==2
            if 'lid bias' in sc:
                marker=bpy.data.objects['Beauty mark  /  left']
                assert marker.type=='EMPTY'
                assert head.data.materials[0].node_tree.nodes['Beauty mark centre'].object==marker
                assert sc['lid bias']==head['lid bias']
                print('LID BIAS',sc['lid bias'],'MARKER',marker.name,'pigment on skin',flush=True)
        assert len([a for a in bpy.data.materials if a.name.startswith('Lead   /   eyebrow')])==0
        print('FIBRE CHECK',sc['hair strands'],sc['eyebrow hairs'],'no backing mesh',flush=True)
    assert bpy.data.collections['97   /   V1    •    GLB scale gauge'].hide_render
    assert len(bpy.data.collections['97   /   V1    •    GLB scale gauge'].objects)==276
    assert bpy.data.objects['Head'].matrix_world.translation.length<.0001
    for i,m in enumerate(sc.timeline_markers,1):
        sc.frame_set(m.frame)
        assert sc.camera==m.camera
    sc.frame_set(1)
    print('VERIFIED',len(sc.timeline_markers),'angles.',[im.name for im in pack],flush=True)
    if os.getenv('TOPOLOGY')=='1':
        if check(head):raise RuntimeError('Intersecting face')
        ev=head.evaluated_get(bpy.context.evaluated_depsgraph_get())
        if check(ev):raise RuntimeError('Intersecting smoothed surface')
        if fine:
            from inspect_mesh import fittings
            fittings(sc,head)

def main(args):
    src,density,ss,*shots=args
    width=int(density)
    out=Path(src).resolve()
    out.mkdir(parents=True,exist_ok=True)
    sc=bpy.context.scene
    head=bpy.data.objects['01   /   Visage  •  ears  •  neck']
    verify(sc,head)
    sc.timeline_markers.clear()
    cams=bpy.data.collections['91   /   View']
    sc.cycles.device=gpu()
    sc.cycles.adaptive_threshold=float(os.getenv('LIMIT','.009' if int(ss)>36 else '.015'))
    sc.render.use_persistent_data=True
    sc.cycles.use_denoising=True
    sc.render.image_settings.compression=18
    col={c.name[:2]:c for c in sc.collection.children}
    pure=flat('Sculpture  /  neutral chalk',.43,.58,.29)
    base_material=head.data.materials[0]
    def variant(mode):
        col['04'].hide_render=mode not in ('full','probe')
        col['06'].hide_render=mode in ['bare','clean','clay','probe']
        col['05'].hide_render=mode in ['bare','clean','clay']
        col['03'].hide_render=mode in ['clean','clay']
        col['07'].hide_render=mode=='clay'
        bpy.data.objects['Beauty mark  /  left'].hide_render=mode=='clay'
        for ob in col['02'].objects:
            ob.hide_render=mode=='clay' and not ob.name.startswith('Globe  /  ')
        bpy.context.view_layer.material_override=pure if mode=='clay' else None
        head.data.materials[0]=pure if mode=='clay' else base_material

    prev='full'
    def take(label,key,mode,fmt='png'):
        nonlocal prev
        dest=out/f'{label}.{fmt}'
        if os.getenv('RESUME')=='1' and dest.is_file() and dest.stat().st_size>5000:return
        if mode!=prev:
            variant(mode)
            prev=mode
        c=bpy.data.objects.get('CAM   /   '+key) or frame(cams,key)
        shoot(sc,c,width,dest,int(ss))
    for shot in shots:
        if shot=='orbit':
            for i in range(72):
                az=(i*5+175)%360-175
                take(f'az{i*5:03d}',str(az),'full','webp')
        else:
            mode='full';key=shot
            for m in ['free','bare','clean','clay','probe']:
                if shot.startswith(m):mode=m;key=shot[len(m):];break
            take(shot,key,mode)

if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
