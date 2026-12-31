"""Compress the offline physical simulations into shared, editable shape-key actions.

Run on the fitted scene from direction.py. It remains untouched. Both the .blend
and the glTF exporter use exactly the same motion basis and playback clock.
"""
import bpy
import sys,json,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import wind, drape

def drapery(cache):
    result={}
    room=bpy.data.scenes[2]
    fields=np.load(cache/'motion.npz')
    for i,name in enumerate(drape.SOURCE):
        ob=room.objects[name]
        p,proxy,faces,pin,blur=drape.patch(ob)
        motion=fields['sim'+str(i)][20:].copy()
        # Remove part of the mean ease. Use broad folds rather than transferring
        # a simulator's edge noise directly to the high resolution outer layer.
        d=np.pad(motion,((1,1),(0,0),(0,0)),mode='edge')
        motion=.2*d[:-2]+.6*d[1:-1]+.2*d[2:]
        motion-=motion.mean(axis=0)*.64
        weight=np.minimum(1.,(1-pin)*1.42)[:,None]
        for f,q in enumerate(motion):
            q=.58*q+.42*blur(q)
            q=.73*q+.27*blur(q)
            motion[f]=q*weight
        result[name]=np.pad(motion,((0,0),(0,len(ob.data.vertices)-len(p)),(0,0)))
        print('MOTION',name,'max displacement, mm',np.round(np.max(wind.magnitude(motion))*1000.,3))
    return result

def factor(label,tracks,rank,clip):
    n=len(next(iter(tracks.values())))
    m=np.concatenate(list(tracks.values()),axis=1).astype(np.float64).reshape(n,-1)
    energy,q=np.linalg.eigh(m@m.T)
    report=np.cumsum(energy[::-1])/np.sum(energy)
    print('MOTION',label,'energy by rank',np.round(report[:10],6),flush=True)
    coeff=q[:,::-1][:,:rank]
    gain=np.abs(coeff).max(0)
    basis=(coeff.T@m)*gain[:,None]
    coeff/=gain
    residual=wind.magnitude((m-coeff@basis).reshape(n,-1,3))*1000.
    print('MOTION',label,'rank',rank,'variance retained',round(report[rank-1],6),'RMS error (mm)',round(float(np.sqrt(np.mean(residual**2))),5),'max (mm)',round(float(residual.max()),4),flush=True)
    offsets=basis.reshape(rank,-1,3).astype('f')
    names=[label+' %02d'%(i+1) for i in range(rank)]
    clip[label]={'keys':names,'weights':coeff.round(7).tolist()}
    a=0
    shared=None
    for name,track in tracks.items():
        ob=bpy.data.objects[name]
        points=drape.values(ob.data)
        assert len(points)==track.shape[1]
        ob['motion']=label
        ob.shape_key_add(name='Basis',from_mix=False)
        blocks=[]
        for idx,s in enumerate(names):
            key=ob.shape_key_add(name=s,from_mix=False)
            key.slider_min=-1.
            key.slider_max=1.
            key.data.foreach_set('co',(points+offsets[idx,a:a+len(points)]).ravel())
            blocks.append(key)
        a+=len(points)
        driver=ob.data.shape_keys
        if shared is None:
            for k,row in enumerate(coeff):
                for b,val in zip(blocks,row):
                    b.value=float(val)
                    b.keyframe_insert(data_path='value',frame=k+1)
            action=driver.animation_data.action
            action.name='Air over sill  /  '+label
            slot=driver.animation_data.action_slot
            shared=action,slot
            for layer in action.layers:
                for strip in layer.strips:
                    for channelbag in strip.channelbags:
                        for curve in channelbag.fcurves:
                            for k in curve.keyframe_points:k.interpolation='LINEAR'
        else:
            ad=driver.animation_data_create()
            ad.action,ad.action_slot=shared
        if label=='Breeze':wind.layout(ob)
    return n

def run(tag,out):
    start=time.monotonic()
    cache=HERE.parent/'scratch'/tag
    filaments=np.load(cache/'locks.npz')
    strands={name:filaments[name][20:] for name in filaments.files}
    fabric=drapery(cache)
    clip={}
    # The WebGL2 implementation uses VTF. Seven shape targets allow room for
    # normals while retaining the directional lag of the breeze.
    frames=factor('Breeze',strands,7,clip)
    assert frames==factor('Jersey',fabric,7,clip)
    for scene in list(bpy.data.scenes):
        scene.frame_start=1
        scene.frame_end=frames
        scene.render.fps=42
        scene.frame_set(1)
        if scene!=bpy.data.scenes[3]:
            scene.timeline_markers.new('Glass contact',frame=26)
            scene.timeline_markers.new('Wind peak',frame=29)
            scene.timeline_markers.new('Recovery',frame=47)
    bpy.data.texts.new('Motion channels.json').write(json.dumps(clip,separators=(',',':')))
    print('MOTION actions',[(a.name,a.users) for a in bpy.data.actions])
    # Retain editable garment simulation with the same wind animation.
    room,units=drape.setup('Physics • drape',110,540.)
    room['settle']=20
    room['guidance']='Frames 21–110 in this lab map to 1–90 in the seated edit.'
    studio,car,pose,scale=list(bpy.data.scenes)[:4]
    bpy.context.window.scene=car
    car.frame_set(1)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    dest=HERE.parent/'scratch'/out
    dest.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'baked.blend'),compress=True)
    print('SAVE',dest/'baked.blend','elapsed',round(time.monotonic()-start,2),'s')

if __name__=='__main__':
    run(*sys.argv[sys.argv.index('--')+1:])
