"""Build the standing model from the locked, independent head archive.
The original file and all its proportions are left untouched on disk.
"""
import sys,os,time
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from pattern import *
from lookbook import camera,lights,shoot
import swatches
OUT=HERE.parent/'scratch'/'figure'

def upper(sc):
    sc.timeline_markers.clear()
    old=bpy.data.collections['07   /   Collar']
    names=('Stand  /','Sewn  /  stand','Tab  /','Sewn  /  snap')
    for ob in list(old.objects):
        if not ob.name.startswith(names):bpy.data.objects.remove(ob,do_unlink=True)
    for k in ['90','91']:
        c=next(c for c in sc.collection.children if c.name.startswith(k+' '))
        for obj in list(c.all_objects):bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(c)
    sc.name='REDLINE II   /   Driver'
    sc.frame_set(1)

def construct(sc,parts,hands=False):
    upper(sc)
    swatches.assemble()
    if 'j' in parts:
        import jacket
        jacket.construct(collection('08   /   Track jacket'))
        if sc.get('shoulder rise mm'):
            import shoulder
            shoulder.ease(sc,sc['shoulder rise mm'])
    if 't' in parts:
        import trousers
        trousers.construct(collection('10   /   Trousers'))
    if 'g' in parts:
        import gloves
        gloves.construct(collection('11   /   Gloves'),rest=hands)
    if 's' in parts:
        import driving
        driving.construct(collection('12   /   Shoes'))
    lights(sc)
    for k in ['02','03','04','05','06']:
        c=next(c for c in sc.collection.children if c.name.startswith(k+' '))
        c.hide_render='h' not in parts
    sc.camera=None
    for m in bpy.data.meshes:
        if m.users and not len(m.vertices):raise ValueError('Empty mesh '+m.name)
    bpy.context.view_layer.update()
    return collection('91   /   Wardrobe cameras')
def run(args):
    folder,w,ss,parts,*takes=args
    sc=bpy.context.scene
    cams=construct(sc,parts)
    sc.cycles.adaptive_threshold=float(os.getenv('LIMIT','.018' if int(ss)<=28 else '.011'))
    root=OUT/folder
    print('BUILT',parts,len(bpy.data.objects),flush=True)
    for key in takes:
        ob=camera(cams,key)
        shoot(sc,ob,int(w),root/(key+'.png'),int(ss))

if __name__=='__main__':run(sys.argv[sys.argv.index('--')+1:])
