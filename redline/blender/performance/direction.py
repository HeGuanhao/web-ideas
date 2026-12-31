"""Build the second seated pose from the shared character cages.
This never replaces the original two-handed study or the source car.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(HERE),str(BASE/'study')]
import studio as st
from meshkit import *
import tailoring
import couture

def lenses(studio,seated,fitting):
    camera=st.camera
    bpy.context.window.scene=studio
    c=collection('96   Nape studies',studio.collection,2)
    for key,az in [('napeleft',124),('naperight',-139),('napeview',173)]:
        camera(c,key,az,3,(0,-1.5,14),.365,1.11)
    bpy.context.window.scene=seated
    c=collection('96   Over the sill',seated.collection,2)
    T=seated.objects['Driver   /   Torso'].matrix_world.copy()
    for key,az,el,target,w,aspect,dist in [
      ('ledge',62,7,(395,174,-266),.594,1.68,1.11),
      ('drape',81,13,(502,275,-335),.332,1.28,.86),
      ('palm',125,8,(504,278,-330),.354,1.48,.89),
      ('smirk',73,1.,(0,139,-78),.93,1.78,1.845),
      ('wideshot',70,6,(0,157,-166),1.42,1.78,2.47),
      ('lowshot',79,-7,(0,144,-108),1.04,1.8,1.91),
      ('passenger',-109,29,(0,132,-260),1.245,1.74,1.72),
      ('topshot',48,62,(103,148,-212),1.34,1.68,2.2),
      ('cabin',220,36,(-153,314,-395),1.25,1.75,1.48),
      ('console',224,58,(-241,268,-525),1.08,1.26,1.14),
      ('occupied',184,76,(-322,191,-428),1.787,1.46,1.997),
      ('saddle',343,39,(-426,167,-338),1.195,1.28,1.42),
      ('atrest',94,25,(129,177,-410),1.685,1.7,2.3)]:
        camera(c,key,az,el,target,w,aspect,T,dist=dist)
    bpy.context.window.scene=fitting
    c=collection('96   Seated figure',fitting.collection,2)
    for key,az,el,target,w,aspect in [
      ('doorarm',19,24,(315,103,-272),.792,1.69),
      ('loose',53,18,(501,291,-331),.304,1.24),
      ('palmar',-94,-28,(500,317,-339),.298,1.24),
      ('outer',143,-29,(241,48,-246),.857,1.67),
      ('fitted',14,0,(173,97,-160),.966,1.37),
      ('whole',41,17,(156,158,-445),1.55,1.03),
      ('lateral',90,0,(0,237,-459),1.37,.97),
      ('legs',-29,35,(0,218,-615),1.19,1.39)]:
        camera(c,key,az,el,target,w,aspect)
    bpy.context.window.scene=studio

def create(opt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    dev=False if opt.cpu else st.gpu()
    palette()
    tailoring.performance=couture
    studio,hd,body,face=st.portrait(opt,dev)
    from infill import cover
    cover()
    from haberdashery import dressing
    dressing(body)
    car=st.seated(opt,dev,hd,body,face)
    room=st.pose(opt,dev,hd,body)
    st.select_camera('fitted' if 'fitted' in st.CAM else 'pose',1600)
    st.scale_room(car,opt,dev)
    from coach import new_interior
    new_interior(car)
    lenses(studio,car,room)
    out=BASE/'scratch'/opt.tag
    out.mkdir(parents=True,exist_ok=True)
    if opt.save:
        st.include_plates(studio)
        st.select_camera('fitted',1600)
        st.select_camera('wideshot',1920)
        st.select_camera('three',1440)
        st.viewport(studio,face)
        for sc in bpy.data.scenes:
            sc.render.filepath='//renders/'+sc.camera.data.name+'.png'
            sc.render.use_persistent_data=False
            sc.cycles.samples=52
        file=out/'study.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
        print('SAVE',file)
    st.render_stills(opt,out,studio)

if __name__=='__main__':
    create(st.parse())
