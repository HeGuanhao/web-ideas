"""Render the initial release from the saved B support test. No new keys.
Two locked detail cameras follow the exact same quarter-speed timeline.
The master always runs at 24 Hz. Slowdown comes from display time alone.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rehearsal import START,SEATED,FPS,record,plate,bpy
VIEWS=('tap','heels')
def render(sc,dst,w,n,frames):
    assert sc.frame_preview_start==START and sc.frame_preview_end==START+36
    assert sc.render.fps==FPS
    take=json.loads((dst/'audit'/'take.json').read_text(encoding='utf8'))
    assert not take['hits']
    out=dst/'motion'
    sc.cycles.device=plate.gpu()
    sc.render.use_simplify=True
    sc.render.simplify_subdivision_render=0
    sc.render.use_persistent_data=True
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=96
    sc.render.image_settings.color_mode='RGB'
    sc.cycles.samples=n
    sc.cycles.adaptive_threshold=.019
    sc.cycles.use_denoising=True
    sc.cycles.use_animated_seed=False
    sc.render.resolution_x=w
    sc.render.resolution_y=2*round(w/2.56)
    # Both cameras crop above the waist. Exclude the expensive offscreen
    # portrait groom in this dedicated detail take only.
    for group in sc.collection.children:
        if group.name[:2] in ('01','02','03','04','05','06'):
            group.hide_render=True
            group.hide_viewport=True
    for v in VIEWS:(out/v).mkdir(exist_ok=True,parents=True)
    for t in map(int,frames or range(16)):
        f=START+t
        sc.frame_set(f)
        assert take['frames'][t]['frame']==f
        for v in VIEWS:
            sc.camera=sc.objects['Study • '+v]
            path=out/v/('%03d.jpg'%t)
            item=record(sc)
            assert take['frames'][t]['pose']==item['pose'],(f,v,item['pose'],take['frames'][t]['pose'])
            meta=path.with_suffix('.json')
            if path.exists() and meta.exists() and json.loads(meta.read_text())==item:continue
            sc.render.filepath=str(path)
            print('MOTION',v,f,'mm',take['frames'][t]['lift'],flush=True)
            bpy.ops.render.render(write_still=True)
            assert path.stat().st_size>3800
            meta.write_text(json.dumps(item),encoding='utf8')
    print('Support • images ready',flush=True)
if __name__=='__main__':
    dst,w,s,*frames=sys.argv[sys.argv.index('--')+1:]
    render(bpy.context.scene,Path(dst).resolve(),int(w),int(s),frames)
