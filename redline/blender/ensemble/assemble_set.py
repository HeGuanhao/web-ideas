"""Join the full-size coachwork, fitted B2 driving station and original motion.
Input - the new B2 motion-window file. Writes separate car and ensemble scenes.
"""
import sys,os,re,json
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coach import HERE,BLENDER,geometry,SHELL
from gallery import collection,lights,aim,ANGLES
from finish import palette
sys.path.insert(0,str(BLENDER/'acting'))
from frames import record

def cowl(dash,leather,welt):
    # Rolled, stitched leather binnacle above the instruments. X is transverse,
    # Y runs toward the bonnet, Z is height in mm. Keep all dials readable.
    rows=[(148,118,851,81),(149,146,852,103),(151,171,853,115),(155,181,854,120),
          (160,185,854,122),(173,187,854,123),(198,187,854,122),(221,183,855,118),
          (243,177,853,112),(268,169,851,101),(291,154,849,82),(308,142,846,62),
          (330,121,842,38),(344,85,833,18),(348,51,824,11)]
    n=100
    rings=[];faces=[]
    for i,(y,width,h,height) in enumerate(rows):
        a=np.arange(n)*(2.*np.pi/n);v=np.cos(a)
        radius=np.where(v>0.,height,37.)
        ring=np.stack((-317.+width*np.sin(a),y+np.zeros(n),h+radius*v),axis=1)
        rings.append(ring)
        if i:
            for j in range(n):
                u=(i-1)*n+j;w=(i-1)*n+(j+1)%n
                faces.append((u,w,w+n,u+n))
    faces.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))])
    mesh=bpy.data.meshes.new('Binnacle • padded brow')
    mesh.from_pydata((np.vstack(rings)*.001).tolist(),[],faces)
    mesh.update();mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    mesh.materials.append(leather)
    cover=bpy.data.objects.new(mesh.name,mesh);dash.objects.link(cover)
    sub=cover.modifiers.new('Rolled edge','SUBSURF');sub.levels=1;sub.render_levels=2
    for row,r,mat in ((5,1.78,leather),(6,.58,welt)):
        y,width,h,height=rows[row]
        curve=bpy.data.curves.new('Binnacle • bound edge','CURVE')
        curve.dimensions='3D';curve.bevel_resolution=4;curve.bevel_depth=r*.001
        spline=curve.splines.new('POLY')
        t=np.linspace(-1.516,1.516,133)
        xyz=np.stack(((-317.+width*np.sin(t))*.001,np.full(len(t),y*.001),
                        (h+height*np.cos(t))*.001,np.ones(len(t))),axis=1)
        spline.points.add(len(t)-1);spline.points.foreach_set('co',xyz.astype('f').ravel())
        curve.materials.append(mat)
        obj=bpy.data.objects.new(curve.name,curve);dash.objects.link(obj)
def shell(sc):
    contact=next(c for c in sc.collection.children if c.name.startswith('70 '))
    contact.name='70   /   B2 • fitted controls'
    local=next(c for c in sc.collection.children if c.name.startswith('73 '))
    local.name='73   /   Door rail & column'
    for o in list(local.objects):
        if not o.name.startswith(('Cap •','Column •')):local.objects.unlink(o)
    # The driver buck contains the measured pedal faces and seat track.
    path=BLENDER/'driver-v2-cruise-b2-motion.blend'
    fittings=('pedals','Angled bulkhead','Bulkhead','Pedal','Backing','Upper chrome','Rack stay','Seat for stay','Top for stay',
              'Kick rail','Pivot cap','Carrier bolt','Skirt','Heel stop','Link','Steering rack','Swivel','Rack flange','Rack mount',
              'Heel mat','Heel rib','Lower channel','Return','Slide','Rail','Pedestal','Flange bolt','Pivot','Seat foot')
    with bpy.data.libraries.load(str(path),link=False) as (source,dest):
        dest.objects=[k for k in source.objects if k.startswith('Buck • ') and k[7:].startswith(fittings)]
    for o in dest.objects:
        for slot in o.material_slots:
            m=slot.material
            if m and re.search(r'\.\d{3}$',m.name) and m.name[:-4] in bpy.data.materials:
                slot.material=bpy.data.materials[m.name[:-4]]
        contact.objects.link(o)
    assert len([o for o in contact.objects if o.name.startswith('Buck • pedals')])>=5
    # Linked upholstery and slide hardware ensure both seats have identical trim.
    passenger=collection(sc,'74   /   Passenger • Lusso')
    for src in list(contact.objects):
        if not src.name[7:].startswith(('Backrest','Cushion','Lower channel','Return','Slide','Rail','Pedestal',
                                         'Flange bolt','Pivot.','Pivot ','Seat foot')):continue
        if src.name.startswith('Buck • Pivot cap'):continue
        ob=src.copy();ob.name='Passenger • '+src.name[7:]
        ob.location.x+=.778
        passenger.objects.link(ob)
    assert len(passenger.objects)>25
    groups={part:collection(sc,k) for part,k in [
        ('Shell','75   /   Roadster • coachwork & glazing'),
        ('Floor','76   /   Footwell & firewall'),('Tunnel','77   /   Tunnel • shifter'),
        ('Doors','78   /   Doors & tonneau'),('Dash','79   /   Dashboard')]}
    groups['Instruments']=groups['Dash']
    for side in SHELL:groups[side]=collection(sc,'80   /   '+side+' • wire wheel')
    mats=palette()
    cowl(groups['Dash'],mats['Dashboard • black hide'],mats['Saddle thread'])
    stats={}
    for part,mat,i,p,n,uv,t in geometry():
        name=f'{part} {i:03d} • {mat}'
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(p.tolist(),[],t.tolist())
        mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(t),bool))
        mesh.normals_split_custom_set_from_vertices(n.tolist())
        mesh.materials.append(mats[mat])
        layer=mesh.uv_layers.new(name='Print')
        layer.uv.foreach_set('vector',uv[t.ravel()].astype('f').ravel())
        obj=bpy.data.objects.new(name,mesh);groups[part].objects.link(obj)
        stats[part]=stats.get(part,0)+len(t)
    print('INSTALLED',stats,'STATION',len(contact.objects),'SEAT',len(passenger.objects),flush=True)

def write(sc,dest,body):
    sc['release']='REDLINE  /  B2 • '+('131   /   Driver & roadster' if body else 'Roadster • fitted')
    sc['turntable']=' '.join(f'Orbit {a:03d}' for a in ANGLES)
    sc.frame_set(131);sc.camera=sc.objects['Orbit 030']
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=sc.camera
    sc.camera.select_set(True)
    for t in list(bpy.data.texts):bpy.data.texts.remove(t)
    t=bpy.data.texts.new('00   /   请先阅读.txt')
    t.write('REDLINE   /   B2   ·   '+('车手与敞篷车' if body else '敞篷车')+'\n\n')
    t.write('集合 82 内含 6 台环拍相机 Orbit 和 6 台近景相机 Driver。车头正前方为 0°，每隔 60° 一站。\n')
    t.write('在大纲里选中相机，Ctrl + 数字键盘 0 切换机位。F12 渲染。\n')
    t.write('集合 70 保存实车驾驶位与座椅，73–80 保存车门、内饰、外壳和四个车轮。81 是灯光和影棚。\n')
    if body:
        t.write('第 131 帧是回眸审阅姿态。换相机时人物和视线保持固定。\n')
        t.write('61–252 帧，30 fps。第 1 帧站姿和第 49 帧参考驾驶姿态仅用于绑定核对。\n')
        t.write('全身与支点的无遮挡检查使用 driver-v2-cruise-b2-motion.blend。\n')
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file and i.users]
    for lib in list(bpy.data.libraries):
        # Append creates a provenance entry even without linked data.
        assert not lib.users_id, [k.name for k in lib.users_id]
        bpy.data.libraries.remove(lib)
    assert len(bpy.data.libraries)==0
    if body:
        pose=record(sc)['pose'];print('POSE',pose,flush=True);sc['pose_digest']=pose
    else:
        assert not any(o.type=='ARMATURE' for o in bpy.data.objects)
        assert not any(o.name.startswith('01   /') for o in bpy.data.objects)
    assert Path(bpy.data.filepath).resolve()!=dest.resolve()
    print('SAVE',dest,len(sc.objects),'objects',flush=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True,relative_remap=False)

def standalone(sc):
    # Keep the identical stage and six cameras, unlink all person collections.
    for col in list(sc.collection.children):
        if int(col.name.split()[0])<70 or col.name.startswith('72 '):
            sc.collection.children.unlink(col)
    for marker in list(sc.timeline_markers):sc.timeline_markers.remove(marker)
    for key in list(sc.keys()):
        if key!='release':del sc[key]
    sc.use_preview_range=False
    sc.frame_start=1;sc.frame_end=250
    for datablock in (*bpy.data.actions,*bpy.data.objects,*bpy.data.meshes,*bpy.data.materials,*bpy.data.images,*bpy.data.collections):
        if datablock.use_fake_user:datablock.use_fake_user=False
    for o in list(bpy.data.objects):
        if o.name not in sc.objects:bpy.data.objects.remove(o,do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)

def main():
    sc=bpy.context.scene
    assert Path(bpy.data.filepath).name=='driver-v2-cruise-b2-motion-window.blend'
    sc.frame_set(131)
    sc.camera=sc.objects['Study • cab']
    start=record(sc)['pose']
    shell(sc);lights(sc);aim(sc)
    root=Path(sys.argv[-1]).resolve() if '--' in sys.argv else BLENDER/'scratch'/'ensemble'
    if root==BLENDER:raise ValueError('Rebuild in a new directory to preserve the approved high model.')
    root.mkdir(parents=True,exist_ok=True)
    write(sc,root/'driver-v2-b2-roadster.blend',True)
    assert start==sc['pose_digest']
    standalone(sc)
    write(sc,root/'roadster-v2.blend',False)
if __name__=='__main__':main()
