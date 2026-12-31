"""Rig the driver's blink. Preserve upper lash thickness and push it over the globe.
Both driver cages use the same orbital rings. The eye chart remains independent.
"""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'study')]
from meshkit import *
from gaze import eye_point,lid_coords
from sculpture import EYET
from drape import values
BLINK=[(1,0),(23,0),(24,.055),(25,.32),(26,.78),(27,1),(28,1),(29,.875),(30,.56),(31,.29),
       (32,.124),(33,.04),(34,.013),(35,0),(90,0)]

def profile(s,t):
    _,upper,lower=lid_coords(t,s)
    return upper,lower,lin(lower,upper,.225)

def move(s,q,dz,off=0.):
    x,d,z=q
    dep=eye_point(s,abs(x),z+dz).y-eye_point(s,abs(x),z).y
    return xyz((x,d+dep+off,z+dz))

def eyelids(face,base):
    for s,side in zip((1,-1),('L','R')):
        idx=face.vertex_groups['Orbital.'+side].index
        ids=[v.index for v in face.data.vertices if any(g.group==idx for g in v.groups)]
        assert len(ids)==242
        for r in range(1,11):
            for j in range(1,22):
                k=ids[r*22+j]
                t=EYET[j if j<=11 else 22-j]
                q=local(base[k])
                upper,lower,meet=profile(s,t)
                fade=sin(pi*t)**.75
                if j<11:
                    weight=[0.,.065,.21,.28,.40,.54,.71,.88,1.,1.,.995][r]
                    dz=(meet-upper-.087*fade)*weight
                    offset=.19*weight*fade
                else:
                    weight=[0.,.15,.32,.41,.51,.64,.73,.88,1.,1.,.995][r]
                    dz=(meet-lower+.015*fade)*weight
                    offset=.08*weight*fade
                base[k]=move(s,q,dz,offset)
    return base

def trim(ob,base):
    s=1 if ob.name.endswith('.L') else -1
    for i in range(len(base)):
        q=local(base[i])
        t=sat((abs(q.x)-13.51)/41.22)
        a=sin(t*pi)**.62
        hi,lo,fold=profile(s,t)
        if ob.name.startswith('Upper lash'):
            dz=fold-hi-.13*a
            off=.138*a
        elif ob.name.startswith('Lash tip'):
            dz=(fold-hi)*.70
            off=.13*a
        elif ob.name.startswith('Tear duct'):
            dz=(fold-q.z)*.955
            off=-.34*a
        elif ob.name.startswith('Tear shelf'):
            dz=fold-lo
            off=-.57*a
        elif ob.name.startswith('Lower rim'):
            dz=fold-lo
            off=-.19*a
        elif ob.name.startswith(('Lid break','Lid tail')):
            dz=(fold-hi)*.365
            off=-.28*a
        else:
            dz=(fold-lo)*.55
            off=-.115*a
        base[i]=move(s,q,dz,off)
    return base

def apply():
    studio,car=list(bpy.data.scenes)[:2]
    bpy.context.window.scene=studio
    face=next(o for o in studio.objects if o.name.startswith('01   Face'))
    posed=next(o for o in car.objects if o.name.startswith('Driver   /   Skin'))
    assert face.data==posed.data
    items=[face]+[ob for ob in studio.objects if ob.name.startswith(('Upper lash','Tear shelf','Tear duct','Lower rim','Lash tip','Lid break','Lid tail','Lower nick'))]
    shared=None
    for ob in items:
        base=values(ob.data)
        target=(eyelids if ob==face else trim)(ob,base)
        ob['expression']='Blink'
        ob.shape_key_add(name='Basis',from_mix=False)
        key=ob.shape_key_add(name='Eye closure',from_mix=False)
        key.data.foreach_set('co',target.ravel())
        data=ob.data.shape_keys
        if shared is None:
            for frame,value in BLINK:
                key.value=value
                key.keyframe_insert(data_path='value',frame=frame)
            action=data.animation_data.action
            action.name='Reflex  /  blink'
            slot=data.animation_data.action_slot
            shared=action,slot
            for layer in action.layers:
                for strip in layer.strips:
                    for channels in strip.channelbags:
                        for f in channels.fcurves:
                            for k in f.keyframe_points:k.interpolation='LINEAR'
        else:
            ad=data.animation_data_create()
            ad.action,ad.action_slot=shared
    posed['expression']='Blink'
    clip=bpy.data.texts['Motion channels.json']
    info=json.loads(clip.as_string())
    frames,weights=zip(*BLINK)
    info['Blink']={'keys':['Eye closure'],'weights':np.interp(np.arange(1,91),frames,weights)[:,None].round(6).tolist()}
    clip.clear()
    clip.write(json.dumps(info,separators=(',',':')))
    print('FACE',len(items),'meshes driven')
    for sc in list(bpy.data.scenes)[:3]:
        sc.timeline_markers.new('Reflex',frame=27)
        sc.frame_set(1)
    bpy.context.window.scene=car

if __name__=='__main__':
    tag=sys.argv[sys.argv.index('--')+1]
    apply()
    bpy.context.preferences.filepaths.save_version=0
    dst=HERE.parent/'scratch'/tag
    dst.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dst/'rigged.blend'),compress=True)
    print('SAVE',dst/'rigged.blend')
