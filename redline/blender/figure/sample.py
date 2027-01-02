"""Render a cut piece of the actual trouser shader at two distances.
Flat part, roll and reverse roll share one UV chart of true arc length.
"""
from pathlib import Path
import bpy,sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from pattern import *
from swatches import gabardine
from studio import cam,flat,shoot,pt,gpu

def run(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.world=bpy.data.worlds.new('Paper')
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.13,.13,.13,1.)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.66
    sc.render.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.cycles.device=gpu()
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=4
    sc.cycles.adaptive_threshold=.008
    c=collection('Cloth cut')
    PALETTE['Twill']=gabardine()
    PALETTE['Yarn']=flat('Blind stitch',.057,.81,.16)
    x=np.linspace(-188.,188.,509)
    d=19.*G((x-3.)/22.)-12.*G((x-35.)/17.2)+28.*G((x-67.)/24.)
    z=np.linspace(-153.,153.,41)
    p=xyz(x,d,z[:,None])
    a=.27
    def tilt(p):
        x,d,h=np.moveaxis(p,-1,0)
        return xyz(x*np.cos(a)-h*np.sin(a),d,x*np.sin(a)+h*np.cos(a))
    p=tilt(p)
    grid('2/1   /   Draped fabric',c,p,'Twill',False,False,1,griduv(p),normal=(0,[0,1,0]))
    # A turned edge, with a 2.6 mm visible stitch pitch as a scale cue.
    u=np.array([-211.,-91.,-58.,-57.3,-56.83,-56.6,-56.34,-56.31,-56.44,-56.77,-57.64])
    v=np.array([1.5,1.5,1.41,1.63,1.51,1.32,.97,.71,.38,.16,.03])
    patch=tilt(xyz(u,v,z[:,None]))
    grid('Turned edge',c,patch,'Twill',False,False,2,griduv(patch),normal=(0,[0,1,0]))
    thread('Blind stitch',c,tilt(xyz(-59.14,1.674,z)),'Yarn',(0,1,0),2.58,.117,.152)
    for key,pos,power,w,h in [
        ('Left',(-326.,237.,365.),10.9,.22,.62),('Top',(125.,350.,572.),6.1,.47,.48),
        ('Fill',(403.,114.,-121.),1.38,.47,.33)]:
        l=bpy.data.lights.new(key,'AREA')
        l.energy=power;l.shape='RECTANGLE';l.size=w;l.size_y=h
        ob=bpy.data.objects.new(key,l);c.objects.link(ob)
        ob.location=pt(pos)
        ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
    for name,w,t in [('twill',201.,(0.,0.,0.)),('weave',70.,(-40.,7.,-13.))]:
        shoot(sc,cam(c,name,3.,3.,t,w,1.641),1514,path/(name+'.png'),66)
if __name__=='__main__':run(Path(sys.argv[-1]))
