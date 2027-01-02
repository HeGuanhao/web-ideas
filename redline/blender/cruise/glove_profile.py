"""Isolate shape from lighting with the same pair of low soft boxes on B and B2."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from second_fit import DETAILS,study
from armature import *
from proof import main
import cyclorama as plate
def card(sc,label,pos,target,w,h,watt,tint):
    ld=bpy.data.lights.new(label,'AREA')
    ld.shape='RECTANGLE'
    ld.size=w;ld.size_y=h
    ld.energy=watt;ld.color=tint
    lamp=bpy.data.objects.new(label,ld)
    sc.collection.objects.link(lamp)
    lamp.location=point(pos)
    lamp.rotation_euler=(point(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
    # Restrict this comparison light to the glove so it doesn't burn
    # a white reflection through the edge of the black enamel door.
    link=bpy.data.collections.new(label+' • receivers')
    for ix in range(208,242):
        link.objects.link(sc.objects[BIND[ix]['name']])
    lamp.light_linking.receiver_collection=link
    return lamp
if __name__=='__main__':
    sc=bpy.context.scene
    if not sc.objects.get('Glove • reflection card'):study(sc)
    plate.SHOTS.clear()
    plate.SHOTS['edge']=(21.,8.9,1.36,(404.,175.,360.),250.,1300.,10.)
    plate.camera_set(sc)
    card(sc,'Trace • soft kick',[529.,433.,531.],[438.,182.,404.],.128,.337,1.84,(1.,.944,.915))
    card(sc,'Trace • cold fill',[658.,-76.,646.],[442.,154.,389.],.303,.46,1.79,(.894,.919,1.))
    dest,width,samples=sys.argv[sys.argv.index('--')+1:]
    main(sc,dest,int(width),int(samples),0,['edge'])
