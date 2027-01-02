"""Native render and shape-key build. Always open a fresh standing rig as input.
The work file has two checkpoints. Camera changes cannot select another pose.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
from bind import save
from correctives import correct
import finish,os
import cyclorama as plate
def grey_studio(sc):
    for c in sc.collection.children:
        if c.name.startswith('90'):
            for o in list(c.all_objects):
                if o.type=='MESH':o.hide_render=o.hide_viewport=True
    # Move the neutral studio sources to the seated chest and head.
    old=Vector((0.,0.,-.12));new=point([-6.,-159.,7.])
    for o in sc.objects:
        if o.type!='LIGHT':continue
        o.location=old+Matrix.Rotation(np.pi,3,'Z')@(o.location-old)+new-old
        o.rotation_euler=(new-o.location).to_track_quat('-Z','Y').to_euler()
    plate.studio(sc)
    for name,energy in (('Large silk',38.),('Full length right',12.),('Top seam',42.),('Edge   /   left',12.),('Edge   /   right',19.),('Bounce   /   shoe',2.5),('Catch light',1.),('Low iris strip',.8)):
        ob=sc.objects.get(name)
        if ob:
            ob.data.energy=energy
            if name.startswith('Bounce'):
                ob.location.z=.51
                ob.rotation_euler=(point([80.,566.,659.])-ob.location).to_track_quat('-Z','Y').to_euler()
    for name,p,w,h,energy in [('Rake',[-1530,-804,200],.37,1.44,24.),('Window', [1352,392,-790],1.2,1.61,25.),('Top rim',[294,-965,-352],.95,.375,26.)]:
        data=bpy.data.lights.new(name,'AREA')
        data.shape='RECTANGLE';data.size=w;data.size_y=h
        data.energy=energy
        o=bpy.data.objects.new(name,data);sc.collection.objects.link(o)
        o.location=point(p);o.rotation_euler=(new-o.location).to_track_quat('-Z','Y').to_euler()
        if name=='Window':
            o.visible_glossy=False
            data.color=(1.,.924,.896)
    # An offset key skims the brow, separating the two facial planes.
    data=bpy.data.lights.new('Silk • cheek','AREA')
    data.shape='RECTANGLE';data.size=.953;data.size_y=.848
    data.energy=29.;data.color=(1.,.825,.807)
    o=bpy.data.objects.new(data.name,data);sc.collection.objects.link(o)
    o.location=point([148.,999.,-1200.])
    o.rotation_euler=(point([0.,-173.,-14.])-o.location).to_track_quat('-Z','Y').to_euler()
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.253
    for name in ['Rail silk','Edge   /   left','Top rim']:
        obj=sc.objects.get(name)
        if obj:obj.visible_glossy=False
    sc.view_settings.exposure=-.6

def set_cameras(sc):
    plate.SHOTS.clear()
    plate.SHOTS.update({
     'door':(55.,6.3,1.045,(52.,297.,311.),1450.,4920.,9.),
     'profile':(90.,.4,1.446,(34.,291.,308.),1368.,0.,9.),
     'front':(0.,2.,.821,(70.,208.,297.),1347.,0.,9.),
     'rear':(133.,13.,1.29,(40.,303.,298.),1550.,0.,9.),
     'back':(180.,4.,.843,(48.,261.,307.),1430.,0.,9.),
     'wheel':(-54.,8.,1.23,(43.,330.,299.),1556.,5820.,9.),
     'plan':(180.,84.,.683,(68.,343.,359.),1843.,0.,9.),
     'portrait':(45.,2.4,1.246,(26.,-3.,91.),896.,2364.,9.),
     'window':(57.,3.,1.4,(75.,-10.,86.),864.,3749.,9.),
     'look':(50.,4.,1.24,(6.,-174.,-120.),413.,1720.,9.),
     'jaw':(99.,.6,1.09,(7.,-182.,-100.),466.,2300.,9.),
     'coach':(55.,4.2,1.098,(52.,56.,108.),946.,2320.,9.),
     'tap':(71.,17.,1.25,(377.,158.,361.),258.,1080.,6.),
     'grip':(-78.,16.,1.27,(-61.,381.,44.),307.,1122.,6.),
     'arms':(-46.,2.,1.35,(-53.,-7.,92.),894.,3450.,9.),
     'sleeve':(62.,10.,1.34,(239.,-68.,172.),608.,2214.,9.),
     'rest':(0.,.1,.576,(0.,0.,820.),2064.,0.,9.),
     'standing':(0.,2.,.942,(0.,0.,303.),1021.,0.,9.),
     'pedals':(180.,29.,1.449,(58.,931.,802.),424.,397.,3.),
     'heels':(97.,7.,1.51,(53.,823.,768.),458.,1850.,8.),
    })
    plate.camera_set(sc)
    plate.fit(sc)
    plate.view(sc,'door',1692)

def bind_correct(sc,bake=False):
    # The fast in-memory test pass sets the same basis-space values as
    # the final shape keys. Do not save a test version over a bound file.
    rig=sc.objects[RIG]
    sc.frame_set(SEATED);bpy.context.view_layer.update()
    mat=matrix_set(rig)
    print('Joint basis check',np.max(abs(mat[:,:3,:3]-TRANSFORMS[:,:3,:3])),flush=True)
    for i,e in enumerate(BIND):
        k=e['group']
        if k==2:
            finish.sockets(sc.objects[e['name']],i,bake)
            continue
        if 1<k<7:continue
        p=OUT/'panels'/(str(i)+'.npy')
        if not p.exists():continue
        o=sc.objects[e['name']]
        q=np.load(p).astype(float)
        if k==1:q+=finish.glance(i)
        original=rest(i)
        w=weights(original,k,e['name'])
        if e['kind']=='MESH':
            # Blender preserves the relative weight after storage in
            # the 1024-step skin groups. Invert those very same values.
            w=np.rint(1024.*w)
            w/=w.sum(1,keepdims=True)
        src=reverse(q,w,mat)
        data=stage(src).astype('f')
        if bake:correct(o,data)
        else:
            o.data.attributes['position'].data.foreach_set('vector',data.ravel())
            if o.type=='MESH':o.data.update()
            o.data.update_tag()
    bpy.context.view_layer.update()

def main():
    dst,folder,w,ss,*views=sys.argv[sys.argv.index('--')+1:]
    sc=bpy.context.scene
    if dst!='-':
        bind_correct(sc,dst!='quick')
        from buck import setup as chassis
        buck=chassis(sc)
        finish.pore_space(sc)
        finish.wrist_binding(sc)
        sc['finish']='Clay figure on the colour stand'
        if os.environ.get('CRUISE_LOOK')=='color':finish.color(sc)
        import textile
        textile.apply(sc)
        grey_studio(sc)
        set_cameras(sc)
        if dst!='quick':
            plate.show_rest(sc,buck)
            import delivery
            delivery.complete(sc,os.environ.get('CRUISE_LOOK')!='color')
            save(dst)
    if int(ss):
        plate.render(sc,folder,int(w),int(ss),views)
if __name__=='__main__':main()
