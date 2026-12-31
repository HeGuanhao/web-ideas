"""Render any saved cameras at several samples of the motion, in Cycles."""
from pathlib import Path
import os,sys,bpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'study'))
import studio
RATIOS={'front':.855,'profile':.855,'three':.855,'eyes':1.84,'mouth':1.35,'ear':.88,
 'close':16/9,'seat':16/9,'wideshot':1.78,'grip':1.6,'wheel':1.52,'car':2.1,'carRear':2.1,
 'drape':1.28,'palm':1.48,'gloveR':1.3,'knuckles':1.21,'shoulder':1.33,'jacket':1.,
 'lowshot':1.8,'smirk':1.78,'passenger':1.74,'topshot':1.68,'cabin':1.75,'console':1.26,
 'occupied':1.46,'saddle':1.28,'atrest':1.7,'whole':1.03,'lateral':.97,'fitted':1.37,'pose':1.13,
 'ledge':1.68,'back':.855,'hero':.87,'high':.8,'loose':1.24,'palmar':1.24,'legs':1.39,'poster':16/9,
 'napeleft':1.11,'naperight':1.11,'napeview':1.11,'cover':9/16,'portrait':.80,'macro':1.3,'interior':1.78,'footwell':1.25}
def run(tag,views,frames,width,samples,fmt='png',mode='release'):
    folder=HERE.parent/('review' if fmt=='webp' and mode=='release' else 'scratch')/tag
    folder.mkdir(parents=True,exist_ok=True)
    gpu=studio.gpu()
    for view in views.split(','):
        cam=bpy.data.objects['CAM   /   '+view]
        sc=next(s for s in bpy.data.scenes if cam.name in s.objects)
        bpy.context.window.scene=sc
        sc.camera=cam
        sc.cycles.device='GPU' if gpu else 'CPU'
        sc.cycles.samples=int(samples)
        sc.cycles.adaptive_threshold=.018
        sc.render.use_persistent_data=True
        sc.render.image_settings.file_format='WEBP' if fmt=='webp' else 'PNG'
        sc.render.image_settings.quality=96
        sc.render.resolution_x=int(width)
        sc.render.resolution_y=round(int(width)/float(cam.get('ratio',RATIOS.get(view,1.))))
        for frame in map(int,frames.split(',')):
            sc.frame_set(frame)
            sc.render.filepath=str(folder/(view+f'-{frame:02d}.'+fmt))
            bpy.ops.render.render(write_still=True,scene=sc.name)
            print('WROTE',sc.render.filepath,flush=True)
    for sc in bpy.data.scenes:
        sc.render.use_persistent_data=False

if __name__=='__main__':
    run(*sys.argv[sys.argv.index('--')+1:])
