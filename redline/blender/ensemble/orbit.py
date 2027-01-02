"""Reopen the saved car or assembly. Render labelled stations, verifying f131."""
import sys,os,time,json,hashlib
from pathlib import Path
import numpy as np
import bpy
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coach import BLENDER
from gallery import ANGLES
sys.path.insert(0,str(BLENDER/'acting'))
from frames import record,gpu

def state(sc):
    return hashlib.sha256(np.rint(np.array([list(np.array(o.matrix_world).ravel()) for o in sorted(sc.objects,key=lambda o:o.name)
                      if o.type in {'MESH','CURVE','CURVES','ARMATURE'}])*1e6).astype('<i4').tobytes()).hexdigest()
def main():
    path,width,samples,level,*views=sys.argv[sys.argv.index('--')+1:]
    directory=Path(path).resolve();directory.mkdir(exist_ok=True,parents=True)
    w=int(width);s=int(samples);level=int(level)
    sc=bpy.context.scene
    person='B  /  Standing rig' in sc.objects
    if not views:views=['orbit']
    cam=[]
    for k in views:
        if k in ('orbit','driver'):
            cam.extend((k+'-'+str(a).zfill(3),k.capitalize()+' '+str(a).zfill(3)) for a in ANGLES)
        elif k.startswith(('orbit-','driver-')):cam.append((k,k.replace('-',' ').capitalize()))
        elif k.startswith('study-'):cam.append((k,'Study • '+k[6:]))
        else:cam.append((k,k.capitalize()))
    sc.frame_set(131)
    sc.render.engine='CYCLES'
    sc.cycles.device=gpu()
    sc.render.use_simplify=(level<3);sc.render.simplify_subdivision_render=min(3,level)
    sc.render.resolution_percentage=100;sc.render.resolution_x=w
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8';sc.render.image_settings.compression=20
    sc.render.use_persistent_data=True;sc.render.use_stamp=False
    sc.cycles.samples=s;sc.cycles.seed=3;sc.cycles.use_denoising=True
    sc.cycles.adaptive_threshold=.006 if s>25 else .013
    print('DEVICE',sc.cycles.device,'CAMERAS',len(cam),'SOURCE',bpy.data.filepath,flush=True)
    digest=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    bpy.context.view_layer.update()
    original=state(sc)
    for key,name in cam:
        sc.camera=sc.objects[name]
        sc.camera.data.dof.use_dof=False
        sc.render.resolution_y=round(w/sc.camera['aspect']/2)*2
        bpy.context.view_layer.update()
        assert state(sc)==original
        if person:
            pose=record(sc)['pose']
            assert pose==sc['pose_digest']
        else:pose=None
        out=directory/(key+'.png');metadata=directory/(key+'.json')
        summary=dict(name=name,source=Path(bpy.data.filepath).name,sha256=digest,frame=sc.frame_current,
            pose=pose,geometry=original,station=sc.camera['azimuth'],width=w,height=sc.render.resolution_y,
            samples=s,subdivision=level,lens=sc.camera.data.lens,location=list(sc.camera.location))
        if out.exists() and metadata.exists() and out.stat().st_size>8192:
            done=json.loads(metadata.read_text('utf8'))
            if all(done.get(k)==v for k,v in summary.items()):continue
        print('DRAW',key,w,sc.render.resolution_y,s,level,(pose or original)[:12],flush=True)
        now=time.perf_counter();sc.render.filepath=str(out)
        bpy.ops.render.render(write_still=True)
        summary['seconds']=round(time.perf_counter()-now,3)
        metadata.write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
        print('DONE',key,summary['seconds'],flush=True)
    print('COMPLETE',len(cam),flush=True)
if __name__=='__main__':main()
