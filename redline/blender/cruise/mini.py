"""Export lightweight UI thumbnails through Blender's image datablocks."""
from pathlib import Path
import bpy,sys
source=Path(__file__).resolve().parent.parent/'scratch'/'cruise'/'film'
if '--' in sys.argv:source=Path(sys.argv[-1]).resolve()/'film'
if '--press' in sys.argv:source=source.parent/'portrait'/'press'
folder=(source if '--press' in sys.argv else source.parent)/'mini'
folder.mkdir(exist_ok=True)
sc=bpy.context.scene
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=91
sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.view_settings.exposure=0.
sc.view_settings.gamma=1.
for f in sorted(source.glob('*.png')):
    if not f.with_suffix('.json').exists():continue
    out=folder/(f.stem+'.jpg')
    if out.is_file() and out.stat().st_mtime>=f.stat().st_mtime:continue
    im=bpy.data.images.load(str(f))
    w,h=im.size
    im.scale(264,round(h*264/w))
    im.save_render(str(out),scene=sc)
    bpy.data.images.remove(im)
    print('Thumbnail',f.stem,flush=True)
