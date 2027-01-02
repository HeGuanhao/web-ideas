"""Re-open a portable GLB as a rigged and lit Blender shot.
The rig is for playback and editing the low meshes; the source IK and
card-generation controls remain with their archived high-resolution masters.
"""
import bpy,sys,json,os,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Vector
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'ensemble'))
from gallery import lights,collection
output=Path(os.environ['REDLINE_TRANSFER'])/'release'

def first(sc,level):
    src=output/f'Redline-{level}.glb'
    sc.render.fps=30;sc.render.fps_base=1.
    sc.render.engine='CYCLES'
    sc.unit_settings.system='METRIC'
    state=bpy.ops.import_scene.gltf(filepath=str(src),bone_heuristic='BLENDER',disable_bone_shape=True,import_pack_images=True,merge_vertices=False,import_shading='NORMALS')
    if 'FINISHED' not in state:raise RuntimeError('Could not import '+src.name)
    arm=next(ob for ob in sc.objects if ob.type=='ARMATURE')
    print('Rig',arm.name,len(arm.data.bones))
    meshes=[o for o in sc.objects if o.type=='MESH']
    animated=[obj for obj in meshes if obj.data.shape_keys]
    maps=sum(len(o.data.shape_keys.key_blocks)-1 for o in animated)
    print('Geo',len(meshes),sum(len(o.data.polygons) for o in meshes),'tri',len(animated),'animated',maps,'targets')
    assert len(arm.data.bones)==31 and maps==203
    for o in [arm,animated[0].data.shape_keys]:
        ac=o.animation_data
        print('action',ac.action.name if ac.action else 'none',list(ac.action.frame_range) if ac.action else [],len(ac.nla_tracks))
        print('strips',[(s.name,s.frame_start,s.frame_end,t.mute) for t in ac.nla_tracks for s in t.strips][:3])
    print('first',animated[0].name,list(animated[0].data.shape_keys.key_blocks.keys())[:4])
    print('frame',sc.frame_start,sc.frame_current,sc.frame_end)
    for f in (0,28,70,131):
        sc.frame_set(f);print('Keys',f,[round(k.value,4) for k in animated[0].data.shape_keys.key_blocks][:8])
    print('Packed',len(bpy.data.images),[o.name for o in bpy.data.images if o.source=='FILE' and not o.packed_file and o.users])
    print('Cameras',[(o.name,round(o.data.lens,3),o.data.sensor_fit) for o in sc.objects if o.type=='CAMERA'][:6])
    return arm,meshes,animated

def position(obj,dg):
    g=obj.evaluated_get(dg)
    v=np.empty(len(g.data.vertices)*3,dtype='f')
    g.data.vertices.foreach_get('co',v)
    m=np.array(g.matrix_world)
    p=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    return p[:,[0,2,1]]*np.array([1.,1.,-1.])

def correct(sc,arm,meshes,animated,level):
    import struct,collections
    src=(output/f'Redline-{level}.glb').read_bytes()
    size=struct.unpack_from('<I',src,12)[0]
    gltf=json.loads(src[20:20+size])
    srcFaces={}
    for entry in gltf['nodes']:
        if 'mesh' not in entry:continue
        prim=gltf['meshes'][entry['mesh']]['primitives'][0]
        srcFaces[entry['name']]=gltf['accessors'][prim['indices']]['count']//3
    found={}
    for ob in meshes:
        name=ob.name.split('.')[0]
        found[name]=len(ob.data.polygons)
        if found[name]!=srcFaces.get(name):print('different mesh',name,found[name],srcFaces.get(name))
    assert srcFaces==found,(len(srcFaces),len(found))
    print('All Blender faces match glTF',sum(found.values()),flush=True)
    for ob in animated:
        for k in list(ob.data.shape_keys.key_blocks)[1:]:
            k.slider_min=-1.05
            k.slider_max=1.05
    # Match the high file's editorial frame offsets exactly.
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for p in curve.keyframe_points:
                            p.co.x+=61
                            p.interpolation='LINEAR'
                        curve.update()
    for obj in [arm]+[o.data.shape_keys for o in animated]:
        for t in list(obj.animation_data.nla_tracks):
            if t.mute:obj.animation_data.nla_tracks.remove(t)
    sc.frame_start=61;sc.frame_end=252
    for f in [61,89,131,192,252]:
        sc.frame_set(f)
        print('Changed',f,[round(k.value,4) for k in animated[0].data.shape_keys.key_blocks][:8])
    for f,label in [(61,'Forward'),(89,'Blink A'),(131,'Approved B2'),(163,'Tap A'),(196,'Tap B'),(202,'Blink B')]:
        sc.timeline_markers.new(label,frame=f)
    sc['High source SHA-256']=gltf['extras']['sourceSHA256']
    sc['Approved pose']=gltf['extras']['poseId']
    sc['Source GLB']=f'Redline-{level}.glb'
    sc['Triangles (glTF)']=sum(srcFaces.values())
    sc['Timing']='30 fps | 61–252 | 131 = locked B2 | 253 wraps to 61'
    sc['LOD']=level
    return sc
def deck(sc,level):
    station=read('cameras.json')
    groups=[collection(sc,title) for title in [
        '01   /   Driver • armature and surface','02   /   Roadster • cabin and chassis',
        '03   /   Spoked wheels • linked pairs','04   /   Lenses • original stations']]
    def move(ob,group):
        for parent in list(ob.users_collection):parent.objects.unlink(ob)
        groups[group].objects.link(ob)
    for ob in list(sc.objects):
        if ob.type=='CAMERA':
            key=ob.name.split('Shot_')[-1]
            lens=station[key]
            d=ob.data
            d.sensor_width=36.
            d.sensor_fit='HORIZONTAL'
            d.lens=18./(math.tan(math.radians(lens['fov'])*.5)*lens['aspect'])
            d.shift_x=lens['dx'];d.shift_y=lens['dy']/lens['aspect']
            d.display_size=.13;d.passepartout_alpha=1.
            ob['aspect']=lens['aspect']
            move(ob,3)
            continue
        if ob.type=='ARMATURE' or ob.name.startswith('Driver_'):
            move(ob,0)
            if ob.type=='ARMATURE':ob.data.display_type='STICK'
        elif ob.name.removeprefix('Pair_').startswith(('FL_','FR_','Wheel_')):move(ob,2)
        else:move(ob,1)
    sc.camera=sc.objects['Shot_focus']
    sc.name='REDLINE  /  B2  •  '+level
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.resolution_x=1884;sc.render.resolution_y=1200;sc.render.resolution_percentage=100
    sc.cycles.samples=40;sc.cycles.max_bounces=6;sc.cycles.transparent_max_bounces=18
    sc.cycles.use_denoising=True
    sc.render.image_settings.file_format='PNG';sc.render.filepath='//frames/'
    sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new('Dark room');sc.world.color=(.043,.039,.043)
    lights(sc)
    def flood(name,at,to,width,height,power,color):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.shape='RECTANGLE';lamp.size=width;lamp.size_y=height
        lamp.energy=power;lamp.color=color
        obj=bpy.data.objects.new(name,lamp);group.objects.link(obj)
        obj.location=at
        obj.rotation_euler=(Vector(to)-obj.location).to_track_quat('-Z','Y').to_euler()
    group=next(c for c in sc.collection.children if c.name.startswith('81 '))
    flood('Portrait • key',(-1.76,1.22,2.79),(-.33,-.49,1.12),1.48,1.72,76.,(1.,.919,.856))
    flood('Portrait • fill',(.68,1.04,1.719),(-.33,-.46,1.13),1.09,.724,22.,(.873,.92,1.))
    flood('Portrait • rim',(-.06,-2.15,2.186),(-.36,-.46,1.3),1.33,.32,46.,(1.,.757,.687))
    for tree in bpy.data.screens:
        for area in tree.areas:
            if area.type!='VIEW_3D':continue
            sp=area.spaces.active
            sp.overlay.show_overlays=False;sp.camera=sc.camera;sp.clip_start=.006
            sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True
            sp.shading.cavity_type='WORLD'
            if sp.region_3d:
                sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=12.
                sp.region_3d.view_distance=4.;sp.region_3d.view_location=(-.32,-.36,1.)
    for obj in sc.objects:obj.select_set(False)
    sc.frame_set(131)
    bpy.context.view_layer.update()
    sc.render.use_file_extension=True;bpy.context.preferences.filepaths.save_version=0
    dest=output/f'Redline-{level}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    print('Saved',dest,dest.stat().st_size,flush=True)
def read(file):
    return json.loads((output/file).read_text('utf8'))
def probe(sc,level):
    md=output/(level+'-reopen');md.mkdir(exist_ok=True)
    assert not any(i.source=='FILE' and i.users and not i.packed_file for i in bpy.data.images)
    assert not any(lib.users_id for lib in bpy.data.libraries)
    print('Recheck',sc.name,'poses',sc.frame_current,'images',len(bpy.data.images))
    assert sc.frame_current==131
    for f in (61,89,131,167,178,202,213,252):
        sc.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        vec={}
        for obj in sc.objects:
            if obj.type!='MESH' or not obj.name.startswith('Driver_'):continue
            vec[obj.name.split('.')[0]]=position(obj,dg).astype('f')
        np.savez(md/(str(f)+'.npz'),**vec)
    sc.frame_set(131)
    print('Reopened',level,len(vec),flush=True)

def main():
    level=sys.argv[sys.argv.index('--')+1]
    if 'verify' in sys.argv:
        probe(bpy.context.scene,level)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    arm,meshes,animated=first(sc,level)
    correct(sc,arm,meshes,animated,level)
    deck(sc,level)
if __name__=='__main__':main()
