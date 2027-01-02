"""Render a registered series from a *reopened* master, changing the camera only.
Alongside each frame store camera projections of the evaluated native armature.
"""
from pathlib import Path
import sys, hashlib, json, math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
import cyclorama as plate
from bpy_extras.object_utils import world_to_camera_view as project

STILLS='door coach profile pedals front rear wheel back plan sleeve arms tap grip heels look jaw shoulders rest'.split()
def record(sc):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    rig=sc.objects[RIG].evaluated_get(dg)
    axes={}
    state=[]
    for b in rig.pose.bones:
        pos=[]
        for v in (b.head,b.tail):
            v=rig.matrix_world@v
            u=project(sc,sc.camera,v)
            pos.append([round(u.x,6),round(1.-u.y,6)])
        state.extend(np.asarray(b.matrix).ravel())
        axes[b.name]=pos
    for obj in sorted(bpy.data.shape_keys,key=lambda k:k.name):
        state.extend(k.value for k in obj.key_blocks)
    pose=hashlib.sha256(np.rint(np.array(state)*1e5).astype('<i4').tobytes()).hexdigest()
    return dict(frame=sc.frame_current,pose=pose,axes=axes,width=sc.render.resolution_x,
                height=sc.render.resolution_y,camera=sc.camera.name,azimuth=round(sc.camera['azimuth'],4))

def turn(sc,count,w,labels):
    camdata=bpy.data.cameras.new('Orbit')
    cam=bpy.data.objects.new('Orbit',camdata)
    sc.collection.objects.link(cam)
    sc.camera=cam
    sc.render.resolution_x=w
    sc.render.resolution_y=round(w/1.335)
    camdata.type='ORTHO'
    camdata.sensor_fit='VERTICAL'
    camdata.clip_start=.01
    e=math.radians(7.4)
    # Fixed orbit axis between the toe box and the backrest. Allow one
    # margin for the nearest object and the head through the entire turn.
    ctr=point(np.array([40.,323.,305.]))
    camdata.ortho_scale=1.542
    for j in map(int,labels or range(count)):
        cam['azimuth']=j*360./count
        a=math.radians(cam['azimuth'])
        v=Vector((-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
        cam.location=ctr+v*5.8
        cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        yield '%03d'%j

def frames(sc,w,labels):
    for k in (labels or STILLS):
        f=1 if k in ('rest','standing') else SEATED
        if sc.frame_current!=f:sc.frame_set(f)
        # Expose the shoulder girdle without moving the body or camera.
        if k=='shoulders':
            backs=[(obj.users_collection[0],obj) for obj in sc.objects if obj.name.startswith('Buck • Backrest')]
            assert len(backs)>=3
            for collection,obj in backs:collection.objects.unlink(obj)
        plate.view(sc,'rear' if k=='shoulders' else k,w)
        yield k
        if k=='shoulders':
            for collection,obj in backs:collection.objects.link(obj)

def main(sc,directory,w,samples,count,labels):
    dst=Path(directory).resolve();dst.mkdir(parents=True,exist_ok=True)
    sc.frame_set(SEATED)
    sc.cycles.device=plate.gpu()
    sc.render.use_simplify=True
    sc.render.simplify_subdivision_render=0 if samples<=17 else 1
    sc.cycles.samples=max(1,samples)
    sc.cycles.adaptive_threshold=.02 if samples<24 else .006
    sc.render.use_persistent_data=True
    sc.cycles.use_denoising=True
    if count:
        sc.render.image_settings.file_format='JPEG'
        sc.render.image_settings.quality=94
        sc.render.image_settings.color_mode='RGB'
    stream=turn(sc,count,w,labels) if count else frames(sc,w,labels)
    seen={}
    for name in stream:
        data=record(sc)
        if name=='shoulders':data['cutaway']='backrest removed including shadows'
        f=data['frame']
        assert seen.setdefault(f,data['pose'])==data['pose'], ('Pose changed',name)
        image=dst/(name+('.jpg' if count else '.png'))
        meta=dst/(name+'.json')
        sc.render.filepath=str(image)
        print('SHOT',name,'frame',f,'pose',data['pose'][:12],flush=True)
        if samples:
            if image.exists() and meta.exists() and json.loads(meta.read_text())==data:continue
            bpy.ops.render.render(write_still=True)
            assert image.exists() and image.stat().st_size>4096
        meta.write_text(json.dumps(data),encoding='utf8')
if __name__=='__main__':
    out,width,spp,count,*selection=sys.argv[sys.argv.index('--')+1:]
    main(bpy.context.scene,out,int(width),int(spp),int(count),selection)
