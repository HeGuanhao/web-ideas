"""Read the packaged B model and render with its stored studio lighting.
Usage after -- : destination, pixel width, sample limit and camera names.
"""
from pathlib import Path
import sys,os,bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from propose import shot
from studio import gpu,shoot
from workshop import CAMERAS,CLOSE

def verify(sc):
    assert sc.get('Fit')=='B'
    assert sc.get('sewn shell') and sc.get('short fibres',0)>0
    assert len(sc.timeline_markers)==len(CAMERAS)
    for index,marker in enumerate(sorted(sc.timeline_markers,key=lambda m:m.frame)):
        assert marker.camera.data.name=='Driver_'+CAMERAS[index]
    for ob in sc.objects:
        if ob.type=='MESH' and not ob.hide_render:
            assert len(ob.data.polygons)>0,ob.name
    for img in bpy.data.images:
        if img.users and img.source=='FILE':assert img.packed_file,img.name
    for label in CAMERAS+CLOSE:
        assert bpy.data.objects.get('CAM   /   Driver_'+label) is not None,label
    print('STANDING B',bpy.data.filepath,len(sc.objects),'objects',
          len([i for i in bpy.data.images if i.packed_file]),'packed pictures',flush=True)

def render(args):
    sc=bpy.context.scene
    verify(sc)
    if args==['check']:
        from clearance import inspect
        if inspect():raise RuntimeError('Check garment clearance report')
        return
    dest,w,ss,*labels=args
    target=Path(dest).resolve()
    assert labels,'A shot list is required'
    sc.timeline_markers.clear()
    sc.render.use_persistent_data=True
    sc.cycles.device=gpu()
    sc.cycles.adaptive_threshold=float(os.getenv('LIMIT','.01' if int(ss)<50 else '.007'))
    cams=bpy.data.collections['91   /   Wardrobe cameras']
    if os.getenv('HIDE_FAR'):
        # Isolate the near glove and sleeve only for underside inspections.
        if not all(key.startswith(('glove','cuff','knuckle','thumb')) for key in labels):
            raise ValueError('Use HIDE_FAR only on wrist detail shots')
        for col in sc.collection.children:
            if col.name[:2] in ('01','02','03','04','05','06','07','10','12'):
                col.hide_render=True
            if col.name[:2] not in ('08','11'):continue
            for ob in list(col.all_objects):
                if '.R' in ob.name:ob.hide_render=True
    if labels[0]=='turntable':
        # Render a true rotation about the vertical axis, at the same
        # orthographic scale as the three standing plates.
        count=int(labels[1]) if len(labels)>1 else 48
        if count<4 or count%4:raise ValueError('Turntable needs a multiple of four views')
        for i in range(count):
            path=target/('spin_%03d.webp'%i)
            if path.exists() and os.getenv('RESUME_TURN'):
                if path.stat().st_mtime>=Path(bpy.data.filepath).stat().st_mtime:continue
            c=shot(cams,'catalog%g'%(360.*i/count))
            print('ORBIT',i+1,'/',count,flush=True)
            shoot(sc,c,int(w),path,int(ss))
        return
    for label in labels:
        key=label.split('@')[0]
        width=int(label.split('@')[-1]) if '@' in label else int(w)
        c=bpy.data.objects.get('CAM   /   Driver_'+key) or shot(cams,key)
        if os.getenv('RAKE_LIGHT'):
            from fabriclight import grazing
            grazing(sc,c)
        print('SHOT',key,flush=True)
        shoot(sc,c,width,target/(key+'.png'),int(ss))
if __name__=='__main__':render(sys.argv[sys.argv.index('--')+1:])
