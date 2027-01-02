"""Verify gestures after reopening a saved file, on the evaluated cage.
An optional output folder enables two Cycles detail frames per gesture.
"""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
from gesture import entries,groups_for,TMP,flex
from performance import lids
from acting import FIRST,FPS,cues,blink_keys

def probe():
    sc=bpy.context.scene
    refs=entries()
    action=[r for r in refs if r['name'] in ('Glove   /   continuous glove.L','Lash line  /  Upper.L',
        'Meniscus  /  Lower.L','Tapered lashes  /  Upper.L','Tapered lashes  /  Lower.L',
        'Glove   /   turned edge 76.L','Leather   /   fingertip 72.L')]
    assert len(action)==7
    disabled=[]
    for r in action:
        item=bpy.data.objects[r['name']]
        assert any(m.type=='NODES' and m.name.startswith('Performance') for m in item.modifiers)
        for m in item.modifiers:
            if m.show_viewport and not m.name.startswith('Performance'):
                disabled.append(m);m.show_viewport=False
    # Probe both attack and contact. The score uses seconds, and a downbeat
    # seldom lies on an integer frame in either the 24 fps or 60 fps file.
    trials=[(f,b,None) for f,b in blink_keys() if any(abs(f-k)<.01 for k in (25.,86.8,88.,89.2,165.))]
    trials.extend((FIRST+FPS*c['t'],None,c) for c in cues()['beats']+cues()['touch'][::11])
    try:
        for frame,closure,c in trials:
            sc.frame_set(int(frame),subframe=frame-int(frame))
            deps=bpy.context.evaluated_depsgraph_get()
            worst=0.
            for r in action:
                glove=r['group']==11
                if glove!=(c is not None):continue
                obj=bpy.data.objects[r['name']]
                v=obj.evaluated_get(deps).data
                pts=np.load(TMP/'posed'/(r['key']+'.npy')).astype('d')
                out=np.zeros_like(pts,dtype='f')
                v.attributes['position'].data.foreach_get('vector',out.ravel())
                m=np.array(obj.matrix_basis)
                a=out@m[:3,:3].T+m[:3,3]
                q=(a-[-.322,-.418,1.145])*[-1000.,1000.,-1000.]
                if glove:
                    ids,s=groups_for(r)
                    pts=flex(pts,ids,s,np.array(c['angles']),c['roll'])
                else:
                    (_,shut),(_,arc)=lids(r)
                    pts+=shut*closure+arc*(4.*closure*(1.-closure))
                d=np.linalg.norm(pts-q,axis=1)
                worst=max(worst,float(d.max()))
                assert d.max()<.08,(frame,r['name'],d.max(),np.percentile(d,[0,50,95,99,100]))
            print('ACTION','lid' if c is None else 'beat' if 'i' in c else 'hand',
                  round(frame,4),'max mm',round(worst,5),flush=True)
    finally:
        for m in disabled:m.show_viewport=True
        sc.frame_set(17)

def render(dest,labels):
    here=Path(__file__).resolve().parent
    sys.path.insert(0,str(here.parent/'portrait'))
    from studio import gpu
    scene=bpy.context.scene
    scene.cycles.device=gpu()
    scene.render.use_persistent_data=True
    scene.render.use_simplify=True
    scene.render.simplify_subdivision_render=0
    scene.cycles.samples=int(os.getenv('CHECK_SAMPLES','8'))
    scene.cycles.adaptive_threshold=.027
    for item in labels:
        label,frame=item.split('-')
        scene.frame_set(int(frame))
        cam=bpy.data.objects['CAM   /   '+label]
        for marker in scene.timeline_markers:
            if marker.frame<=int(frame) and marker.camera:marker.camera=cam
        scene.camera=cam
        scene.render.resolution_x=924
        scene.render.resolution_y=round(924/cam['ratio'])
        scene.render.filepath=str((Path(dest)/(item+'.png')).resolve())
        print('RENDER',item,flush=True)
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    probe()
    if '--' in sys.argv:
        args=sys.argv[sys.argv.index('--')+1:]
        if args:render(args[0],args[1:])
