"""Blender 5.3 seat fitting stage. Read the B archive without overwriting it."""
import bpy,sys,os,math
from pathlib import Path
from mathutils import Vector as V, Matrix
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from reference import *
from studio import gpu
SC=bpy.context.scene
def scene_coords(q):
    return (q*np.array([-1,1,-1])+[-322,-418,1145])*.001
import turn
def exposed_wrist(ob,coloured=False):
    """Reuse the continuous, formerly covered forearm under the left strap.
    Extend the skin a few mm under the rolled edge. Never open a wrist seam.
    """
    op=ob.data
    key='11   /   Wrist skin'
    mat=bpy.data.materials.get(key)
    if mat is None:
        mat=bpy.data.materials.new(key)
        mat.use_nodes=True
        tree=mat.node_tree
        bs=tree.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=.526
        bs.inputs['Specular IOR Level'].default_value=.27
        bs.inputs['Subsurface Weight'].default_value=.094
        bs.inputs['Subsurface Scale'].default_value=.0012
        bs.inputs['Subsurface Radius'].default_value=(1.,.42,.23)
        xyz=tree.nodes.new('ShaderNodeTexCoord');xyz.location=(-937,0)
        pore=tree.nodes.new('ShaderNodeTexNoise');pore.location=(-736,0)
        pore.inputs['Scale'].default_value=351.
        pore.inputs['Detail'].default_value=2.15
        grain=tree.nodes.new('ShaderNodeBump');grain.location=(-411,-83)
        grain.inputs['Distance'].default_value=.000079
        grain.inputs['Strength'].default_value=.116
        tree.links.new(xyz.outputs['Generated'],pore.inputs['Vector'])
        tree.links.new(pore.outputs['Fac'],grain.inputs['Height'])
        tree.links.new(grain.outputs['Normal'],bs.inputs['Normal'])
    tint=(.44,.223,.178,1.) if coloured else (.394,.394,.394,1.)
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=tint
    mat.diffuse_color=tint
    if op.materials.get(key):return
    idx=len(op.materials)
    op.materials.append(mat)
    raw=load(next(e for e in entries() if e['name']==ob.name))['p']
    v=np.empty(len(op.loops),'i')
    op.loops.foreach_get('vertex_index',v)
    pol=np.empty(len(op.polygons),'i')
    m=np.empty_like(pol)
    op.polygons.foreach_get('material_index',m)
    op.polygons.foreach_get('loop_start',pol)
    m[np.maximum.reduceat(raw[v,2],pol)<800.8]=idx
    op.polygons.foreach_set('material_index',m)

def install_character(yaw,pitch):
    assert 'relaxed hands' in SC.get('release','')
    SC.timeline_markers.clear()
    ctrl,arm=turn.rig()
    turn.mark(ctrl)
    data=entries()
    keep=set(e['name'] for e in data)
    for o in list(SC.objects):
        if o.type in ('MESH','CURVES') and o.name not in keep and not o.name.startswith('Studio'):
            o.hide_render=True;o.hide_viewport=True
    for e in data:
        ob=SC.objects[e['name']]
        op=ob.data
        if 'continuous glove.L' in e['name']:exposed_wrist(ob)
        q=np.load(TMP/'posed'/(e['key']+'.npy')).astype(float)
        if e['group']==1:turn.skin(ob,arm,q)
        elif e['group']<7:turn.attach(ob,ctrl)
        inv=np.array(ob.matrix_world.inverted())
        p=(scene_coords(q)@inv[:3,:3].T+inv[:3,3]).astype('f')
        if ob.type=='MESH':
            cloth=TMP/'posed'/(e['key']+'.uv.npy')
            if cloth.exists():
                op.calc_loop_triangles()
                tri=np.empty((len(op.loop_triangles),3),'i')
                op.loop_triangles.foreach_get('loops',tri.ravel())
                st=np.empty((len(op.loops),2),'f')
                st[tri]=np.load(cloth)
                assert np.isfinite(st).all()
                op.uv_layers.active.uv.foreach_set('vector',st.ravel())
            op.vertices.foreach_set('co',p.ravel());op.update()
            turn.expression(ob,e,q,inv)
        else:
            op.attributes['position'].data.foreach_set('vector',p.ravel());op.update_tag()
    turn.animate(ctrl,yaw,pitch)
    SC.name='REDLINE II   /   B • Seated'
    SC['release']='V2 • B • seat fitting / pose study'
    SC['pose yaw']=yaw
    SC['pose pitch']=pitch
    bpy.context.view_layer.update()
    print('ACTOR',len(data),'objects fitted',flush=True)
def vehicle():
    for name in ['shell','trim']:
        c=bpy.data.collections.new('80   /   '+name)
        SC.collection.children.link(c)
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(TMP.parent/(name+'.glb')))
        for ob in set(bpy.data.objects)-before:
            for link in list(ob.users_collection):link.objects.unlink(ob)
            c.objects.link(ob)
            if ob.type!='MESH':ob.empty_display_size=.001
    for m in bpy.data.materials:
        if not m.name.startswith(('Cabin','Shell')):continue
        n=m.name.lower()
        bs=m.node_tree.nodes.get('Principled BSDF')
        val=.069
        metal=0;rough=.43
        if 'printed instrument' in n:
            nd=m.node_tree.nodes
            atlas=nd.new('ShaderNodeTexImage')
            atlas.image=bpy.data.images.load(str(TMP.parent/'instruments.png'))
            atlas.image.pack()
            gray=nd.new('ShaderNodeRGBToBW');gray.location=(-373,311);atlas.location=(-654,336)
            m.node_tree.links.new(atlas.outputs[0],gray.inputs[0])
            for key in ('Base Color','Emission Color'):m.node_tree.links.new(gray.outputs[0],bs.inputs[key])
            bs.inputs['Emission Strength'].default_value=.7
        if 'windscreen' in n or 'reeded' in n or 'glass' in n or 'gauge crystal' in n:
            val=.13
            bs.inputs['Alpha'].default_value=.042
            rough=.42
            if 'windscreen' in n:
                from pane import glazing
                glazing(m)
                continue
        elif any(s in n for s in ('nickel','chrome','steel','alloy','brass','polished','laced')):
            val=.42;metal=.91;rough=.206
        elif 'obsidian' in n or 'coachwork' in n:
            val=.023;metal=.51;rough=.21;bs.inputs['Coat Weight'].default_value=.41
        elif 'rubber' in n or 'tyre' in n or 'carbon' in n or 'bakelite' in n:val=.017;rough=.5
        elif 'walnut' in n:val=.087;rough=.29
        elif 'ivory' in n:val=.53
        elif 'oxblood' in n or 'leather' in n or 'hide' in n:val=.094;rough=.47
        bs.inputs['Base Color'].default_value=(val,val,val,1.)
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal
    print('CAR INSTALLED',flush=True)

def studio(yaw):
    SC.cycles.device=gpu()
    SC.render.engine='CYCLES'
    SC.cycles.max_bounces=4;SC.cycles.diffuse_bounces=2
    SC.cycles.transparent_max_bounces=8
    SC.render.use_persistent_data=True
    SC.render.resolution_percentage=100
    SC.render.image_settings.file_format='PNG'
    for col in list(SC.collection.children):
        if col.name.startswith('91'):
            for o in list(col.objects):bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.collections.remove(col)
            continue
        if not col.name.startswith('90'):continue
        for o in col.all_objects:
            if o.type=='LIGHT':
                # Front before = -Y. Front of car = +Y. Head is turning
                # to world -X; illuminate from above the near-side window.
                tr=Matrix.Translation((-.322,-.418,1.145))@Matrix.Rotation(math.radians(180+32),4,'Z')
                o.matrix_world=tr@o.matrix_world
                if 'Bounce' in o.name:o.data.energy=2.
            else:
                o.hide_render=False;o.hide_viewport=False
                o.location.z+=1.78
                o.scale.x*=1.8;o.scale.y*=1.8
    for key,pos,power,size,h in [
            ('Wrist bounce',(-1.51,.295,.841),1.6,.142,.62),
            ('Door silk',(-1.85,.68,2.18),53.,1.15,1.6),
            ('Back strip',(.384,-1.47,2.26),64.,1.18,.33),
            ('Eye card',(-.88,-.019,1.36),.41,.114,.076),
            ('Driver edge',(-1.3,-1.87,1.43),21.,.24,1.62)]:
        l=bpy.data.lights.new(key,'AREA');l.energy=power;l.size=size;l.shape='RECTANGLE';l.size_y=h
        o=bpy.data.objects.new(key,l);col=next(c for c in SC.collection.children if c.name.startswith('90'))
        col.objects.link(o);o.location=pos
        target=(-.828,-.111,.805) if key=='Wrist bounce' else (-.344,-.298,1.075)
        o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
    SC.view_settings.exposure=.036
    SC.cycles.use_denoising=True
    SC.cycles.adaptive_threshold=.012
    SC.render.filepath='//renders/seat/driver-'
    SC.render.image_settings.color_mode='RGB'
    SC.render.image_settings.color_depth='8'
    cams=bpy.data.collections.new('91   /   In the car')
    SC.collection.children.link(cams)
    for i,(label,az,el,dist,height,ratio,target) in enumerate(SHOTS):
        a=math.radians(az);e=math.radians(el)
        pos=V(target)+dist*V((-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
        camera=bpy.data.cameras.new(label)
        camera.lens=camera.sensor_width*dist/(height*ratio)
        camera.clip_start=.008
        if label in ('window','portrait'):
            camera.dof.use_dof=True
            camera.dof.focus_distance=(V((-.424,-.425,1.22))-pos).length
            camera.dof.aperture_fstop=5.8 if label=='portrait' else 4.2
            camera.dof.aperture_blades=9
        obj=bpy.data.objects.new('CAM   /   '+label,camera)
        cams.objects.link(obj)
        obj.location=pos;obj.rotation_euler=(V(target)-pos).to_track_quat('-Z','Y').to_euler()
        obj['ratio']=ratio
        SC.timeline_markers.new(label,frame=frame_of(i)).camera=obj
    SC.frame_start=1;SC.frame_end=len(SHOTS)
    SC.frame_set(1)
    SC.camera=cams.objects[0]
    SC.render.resolution_x=1800;SC.render.resolution_y=1200
    bpy.context.view_layer.update()
SHOTS=[
 ('hero',79,4,2.70,.878,1.59,(-.383,-.227,.915)),
 ('face',59,4,1.39,.425,1.22,(-.379,-.479,1.164)),
 ('profile',86,10,2.49,.87,1.46,(-.385,-.241,.92)),
 ('wheel',310,19,1.15,.48,1.43,(-.197,-.109,.931)),
 ('door',111,22,.8,.326,1.28,(-.763,-.12,.865)),
 ('top',4,68,2.42,1.11,1.53,(-.328,-.231,.776)),
 ('three',11,8,2.42,.917,1.35,(-.334,-.21,.947)),
 ('rear',139,22,2.32,1.,1.53,(-.368,-.193,.907)),
 ('grip',269,20,.589,.264,1.28,(-.203,-.058,1.004)),
 ('wrist',50,31,.638,.31,1.36,(-.202,-.058,1.004)),
 ('wide',66,10,7.6,2.5,1.93,(0.,0.,.671)),
 ('lap',163,61,1.448,.91,1.48,(-.297,-.167,.611)),
 ('portrait',66,4.4,1.84,.544,1.49,(-.399,-.463,1.129)),
 ('window',76.3,6.,2.97,.819,1.93,(-.441,-.276,.953)),
 ('road',80.2,4.8,2.82,.883,1.56,(-.412,-.263,.918)),
 ('reverse',329,9,2.53,.813,1.61,(-.367,-.244,.941)),
 ('sleeve',67,16,1.712,.491,1.735,(-.62,-.313,.914)),
 ('drape',323,23.,1.32,.547,1.66,(-.171,-.265,.887)),
 ('fingers',76,16,.734,.276,1.482,(-.809,-.192,.828)),
 ('knuckles',279,16,.364,.161,1.48,(-.195,-.007,1.016)),
 ('inside',314,25,.196,.165,1.48,(-.21,-.001,1.011)),
 ('pads',17,54,.235,.172,1.52,(-.21,-.013,1.014)),
 ('jaw',49.3,.7,.692,.219,1.48,(-.38,-.434,1.095)),
 ('throat',97.,1.2,.817,.258,1.53,(-.389,-.48,1.089)),
 ('browline',46,3.5,.983,.392,1.53,(-.364,-.475,1.168)),
 ('coast',69.8,2.6,2.51,.678,1.78,(-.465,-.257,1.007)),
 ('low',61.,1.1,2.677,.575,1.777,(-.47,-.267,1.029)),
 ('fall',107,34,.784,.273,1.477,(-.793,-.17,.836))]

def frame_of(i):
    # Interior hand studies sit beyond the play range, so the performance
    # can loop from 264 to 25 without an unexpected camera cut.
    return i+1 if i<16 else i+6 if i<19 else 265+i-19

def render(path,w,ss,labels):
    SC.cycles.device=gpu()
    SC.cycles.samples=ss
    SC.cycles.adaptive_threshold=.016 if ss<24 else .009
    SC.render.use_persistent_data=True
    if os.getenv('FIT_TEST'):
        SC.render.use_simplify=True;SC.render.simplify_subdivision_render=0
    for label in labels:
        i=next(i for i,row in enumerate(SHOTS) if row[0]==label)
        SC.frame_set({'road':40,'reverse':198}.get(label,frame_of(i)))
        o=SC.camera=bpy.data.objects['CAM   /   '+label]
        SC.render.resolution_x=w;SC.render.resolution_y=round(w/o['ratio'])
        SC.render.filepath=str((path/(label+'.png')).resolve())
        print('RENDER',label,flush=True)
        bpy.ops.render.render(write_still=True)
def main(args):
    output,yaw,pitch,dest,w,ss,*labels=args
    if 'seat fitting' not in SC.get('release',''):
        import performance
        install_character(float(yaw),float(pitch));vehicle();studio(float(yaw));turn.guide()
        performance.install()
        if output!='-':
            path=Path(output).resolve()
            assert path!=Path(bpy.data.filepath).resolve()
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    if labels:render(Path(dest),int(w),int(ss),labels)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
