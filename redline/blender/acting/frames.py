"""Render from a saved, reopened .blend. Never re-aim the actor at a shot."""
from pathlib import Path
import sys,time,json,hashlib
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view as project
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'portrait'))
from studio import gpu

def record(sc):
    """Same registration as cruise/proof.py, independent of the old
    bind and tailoring caches. Use world-space evaluated endpoints.
    """
    bpy.context.view_layer.update()
    rig=sc.objects['B  /  Standing rig'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    axes={}
    state=[]
    for bone in rig.pose.bones:
        points=[project(sc,sc.camera,rig.matrix_world@p) for p in (bone.head,bone.tail)]
        axes[bone.name]=[[round(p.x,6),round(1.-p.y,6)] for p in points]
        state.extend(np.asarray(bone.matrix).ravel())
    for keys in sorted(bpy.data.shape_keys,key=lambda k:k.name):
        state.extend(k.value for k in keys.key_blocks)
    pose=hashlib.sha256(np.rint(np.asarray(state)*1.e5).astype('<i4').tobytes()).hexdigest()
    if sc.frame_current in (49,131):assert pose.startswith('2570d3b78a0a')
    return dict(frame=sc.frame_current,pose=pose,axes=axes,width=sc.render.resolution_x,
                height=sc.render.resolution_y,camera=sc.camera.name,azimuth=round(sc.camera['azimuth'],4))

def camera(sc,name,width):
    sc.camera=sc.objects['Study • '+name]
    sc.render.resolution_x=width
    sc.render.resolution_y=round(round(width/sc.camera['aspect'])/2)*2
    if name in ('cab','actor','eyes','irises','knock','knit'):
        # Closed working aperture. Keep the lash rim, knuckle arc and both
        # eyes legible at the furthest yaw.
        lens=sc.camera.data
        lens.dof.use_dof=False

def frames(text):
    if ':' in text:
        i,j,*r=[int(t) for t in text.split(':')]
        return list(range(i,j+1,r[0] if r else 1))
    return [int(t) for t in text.split(',')]

def render(sc,dest,width,spp,level,args):
    path=Path(dest).resolve();path.mkdir(exist_ok=True,parents=True)
    sc.render.engine='CYCLES'
    sc.cycles.device=gpu()
    sc.render.use_simplify=True
    sc.render.simplify_subdivision_render=level
    sc.cycles.samples=spp
    sc.cycles.use_denoising=True
    sc.cycles.use_animated_seed=False
    sc.cycles.seed=3
    sc.cycles.adaptive_threshold=.005 if spp>=24 else .013
    sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.compression=20
    sc.render.use_multiview=False
    sc.render.use_stamp=False
    sc.render.use_motion_blur=False
    print('RENDER',sc.cycles.device,width,'px',spp,'samples, level',level,flush=True)
    for shot in args:
        name,steps=shot.split('@')
        camera(sc,name,width)
        for f in frames(steps):
            key=f'{name}-{f:03}'
            frame=path/(key+'.png')
            meta=path/(key+'.json')
            if frame.exists() and meta.exists():
                d=json.loads(meta.read_text('utf8'))
                spec=(d['frame'],d['width'],d['height'],d['camera'],d['spp'],d['subdivision'])
                expected=(f,sc.render.resolution_x,sc.render.resolution_y,sc.camera.name,spp,level)
                if spec!=expected:raise ValueError((key,spec,expected,'Incompatible cached frame'))
                if frame.stat().st_size>8000:continue
            start=time.perf_counter()
            sc.frame_set(f)
            sc.render.filepath=str(frame)
            snapshot=record(sc)
            print('DRAW',key,snapshot['pose'][:12],flush=True)
            bpy.ops.render.render(write_still=True)
            snapshot.update(spp=spp,subdivision=level,seconds=round(time.perf_counter()-start,3))
            meta.write_text(json.dumps(snapshot,ensure_ascii=False),encoding='utf8')
            print('DONE',key,snapshot['seconds'],flush=True)

if __name__=='__main__':
    dest,w,s,level,*args=sys.argv[sys.argv.index('--')+1:]
    render(bpy.context.scene,dest,int(w),int(s),int(level),args)
