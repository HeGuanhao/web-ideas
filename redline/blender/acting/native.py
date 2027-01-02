"""Bake the control curves, not a mesh cache. All playback is native to Blender."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from proof import record
from armature import *
from bind import save
from performance import motion_graph
from carriage import *
from knuckles import PARTS
import cyclorama as plate

def linear(owner,start):
    if not owner.animation_data:return
    ad=owner.animation_data
    action=ad.action
    if not action:return
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                if bag.slot_handle!=ad.action_slot.handle:continue
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        if key.co[0]>=start:
                            key.interpolation='LINEAR'
                    fc.update()

def body(sc,states):
    sc.frame_set(49)
    bpy.context.view_layer.update()
    rig=sc.objects[RIG]
    turns=(*BACK[1:],'Clavicle.L','Clavicle.R')
    basis={b.name:b.bone.matrix_local.copy() for b in rig.pose.bones}
    look={n:rig.pose.bones[n].rotation_quaternion.copy() for n in turns}
    base={n:rig.pose.bones[n].matrix_basis.copy() for n in turns}
    ctrl=sc.objects['Plant  /  Hand.L']
    loc=ctrl.location.copy()
    align0=ctrl.rotation_quaternion.copy()
    tracking=[sc.objects['Pole  /  '+names(i)[1]] for i in (0,1)]
    poles=[ob.location.copy() for ob in tracking]
    for f,s in zip(FRAMES,states):
        f=int(f)
        # Desired world-space transforms converted to parent space once.
        targets={n:localmat(s['mat'][i]) for i,n in enumerate(BACK)}
        for i in (0,1):
            n='Clavicle'+suffix(i)
            b=rig.pose.bones[n]
            root=local(np.array(b.bone.head_local));p=BASE[i,0]
            target=s['arms'][i,0]
            r=s['rot'][2]
            delta=target-((root-SPINE[2])@r.T+s['nodes'][2])
            turn=align(r@(p-root),delta)@r
            targets[n]=localmat(matrix(turn,p,target))
        for n in turns:
            pb=rig.pose.bones[n]
            t=basis[n].inverted()@targets[pb.parent.name].inverted()@targets[n]@basis[n]
            if f==STILL:t=base[n]
            rot=t.to_quaternion();rot.make_compatible(look[n]);look[n]=rot
            pb.rotation_quaternion=rot
            if not pb.bone.use_connect:pb.location=t.translation
            key(pb,f)
        if f==STILL:
            ctrl.location=loc;ctrl.rotation_quaternion=align0
        else:
            ctrl.location=point(s['arms'][0,2])
            ctrl.rotation_quaternion=localmat(matrix(wrist((f-FIRST)/FPS)[0],PAD,PAD)).to_quaternion()@align0
        key(ctrl,f)
        for i,(a,b,c,_) in enumerate(s['arms']):
            pen=unit(c-a)
            e=b-a
            pole=b+unit(e-pen*dot(e,pen))*293.
            ob=tracking[i]
            ob.location=poles[i] if f==STILL else point(pole)
            ob.keyframe_insert(data_path='location',frame=f,group=ob.name)
    for ob in (rig,ctrl,*tracking):linear(ob,FIRST)
    sc.frame_set(49)
    bpy.context.view_layer.update()
    print('Control channels in place',flush=True)

def graph(label,tags,rates):
    channels=[(str(t),[(1,0.),(49,0.)]+[(int(f),v) for f,v in zip(FRAMES,values)]) for t,values in zip(tags,np.array(rates).T)]
    tree=motion_graph(label,channels)
    linear(tree,FIRST)
    return tree

def offset(ob,tree,fields):
    for tag,delta in fields:
        assert len(delta)==len(ob.data.attributes['position'].data),(tag,ob.name,len(delta))
        assert not ob.data.attributes.get(tag)
        assert np.all(np.isfinite(delta))
        attr=ob.data.attributes.new(tag,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.ascontiguousarray(delta,dtype='f').ravel())
    md=ob.modifiers.new('03 • '+tree.name,'NODES')
    md.node_group=tree
    ob.modifiers.move(len(ob.modifiers)-1,0)

def hand(sc):
    folder=WORK/'finger'
    data=np.load(folder/'score.npz')
    tags=['B2 / '+x for x in data['names']]
    tree=graph('03C   /   Four fingers',tags,data['values'])
    ref=np.load(CACHE/'mat.npy')
    for i in PARTS:
        path=folder/f'{i}.npz'
        if not path.exists():continue
        ob=sc.objects[BIND[i]['name']]
        with np.load(path) as tab:
            # Wrist roll is on the IK target. Convert only the changing
            # finger offsets into the pre-armature object basis here.
            active=tab['active']
            fields=tab['fields']
            near=length(fields).max(0)>.01
            if np.any(near):assert samples(i)[near,7].min()>.999,(i,samples(i)[near,7].min())
            offset(ob,tree,[(str(n),(p@ref[7,:3,:3])*AXIS*.001) for n,p in zip(np.array(tags)[active],fields)])
    print('Finger graph registered',flush=True)

def shots(sc):
    from glove_profile import card
    plate.SHOTS.clear()
    if windows(sc):
        plate.SHOTS.update({
          'cab':(43.3,1.34,16/9,(84.,20.,110.),917.,3340.,10.),
          'eyes':(45.1,1.2,16/9,(34.,-126.,-113.),153.,1520.,10.),
          'irises':(39.,1.2,1.87,(34.,-119.,-158.),103.,1370.,10.),
          'corner':(47.,-.6,1.61,(81.,-119.,-153.),52.,1350.,10.),
          'knock':(27.,7.7,1.6,(397.,171.,375.),236.,1390.,10.),
          'ivory':(129.,-1.5,1.45,(406.,169.,377.),246.,1420.,10.),
          'index':(67.,-9.,1.45,(410.,175.,377.),223.,1390.,10.),
          'bevel':(154.,-1.6,1.45,(409.,174.,379.),216.,1420.,10.),
          'actor':(46.,2.2,1.25,(22.,-159.,-111.),450.,1840.,10.),
          'knit':(46.,6.82,1.5,(229.,-119.,149.),516.,2090.,10.),
          'throat':(59.,-3.,1.45,(16.,-160.,-25.),219.,1440.,10.),
          'line':(91.,-1.,1.3,(16.,-173.,-32.),205.,1490.,10.),
          'coast':(66.,5.3,1.78,(62.,-35.,87.),997.,3250.,10.),
          'sidelong':(77.,3.2,1.6,(45.,-68.,106.),951.,3300.,10.),
          'over':(122.,12.9,1.72,(38.,-47.,60.),824.,2710.,10.),
        })
        card(sc,'Trace • soft kick',[529.,433.,531.],[438.,182.,404.],.128,.337,1.84,(1.,.944,.915))
        card(sc,'Trace • cold fill',[658.,-76.,646.],[442.,154.,389.],.303,.46,1.79,(.894,.919,1.))
    else:
        plate.SHOTS.update({
          'rig':(63.,7.75,1.34,(16.,295.,334.),1520.,None,20.),
          'lapel':(19.,2.26,1.5,(18.,-155.,-26.),222.,1600.,10.),
          'atlas':(45.,9.4,1.53,(8.,268.,358.),1560.,None,10.),
          'rigside':(91.,1.35,1.32,(0.,308.,320.),1495.,None,10.),
          'nape':(-99.,4.,1.43,(12.,-169.,-33.),241.,1610.,10.),
          'far':(-31.,5.1,1.24,(-92.,15.,83.),801.,2315.,10.),
          'arc':(-37.,8.,1.52,(15.,-46.,68.),938.,2840.,10.),
        })
    plate.camera_set(sc)

def install(sc,mode):
    assert 'shoulder and glove refit' in sc
    sc.frame_start=1;sc.frame_end=LAST
    sc.render.fps=FPS;sc.render.fps_base=1.
    sc.use_preview_range=True
    sc.frame_preview_start=FIRST;sc.frame_preview_end=LAST-1
    sc.frame_set(49);start=record(sc)['pose']
    assert start.startswith('2570d3b78a0a'),start
    states=path()
    body(sc,states)
    hand(sc)
    if 'face' in mode:
        from eyelids import setup
        setup(sc,states,graph,offset)
    if 'sleeves' in mode:
        from corrections import apply
        apply(sc,states,graph,offset)
    if not windows(sc):
        from fixture import strike_plate
        strike_plate(sc)
    shots(sc)
    plate.view(sc,'cab' if windows(sc) else 'rig',1600)
    print('registered',start,record(sc)['pose'],flush=True)
    assert start==record(sc)['pose']
    return states

def inspect(sc,states,frames):
    offmesh(sc)
    dg=bpy.context.evaluated_depsgraph_get()
    rig=sc.objects[RIG]
    for f in frames:
        sc.frame_set(f);bpy.context.view_layer.update()
        m=matrix_set(rig)
        diff=abs(m-states[f-FIRST]['mat'])
        data=np.stack([np.stack([local(np.array(rig.pose.bones[n].head)) for n in names(i)]) for i in range(2)])
        print(f,'axes',round(diff[:,:3,:3].max(),6),'joints mm',length(data-states[f-FIRST]['arms'][:,:3]).max().round(6),end=' ')
        for i in [0,1,108,208]:
            q=pos(sc.objects[BIND[i]['name']].evaluated_get(dg))
            print(i,length(q-b2(i)).max().round(4),end=' ')
        print(flush=True)

if __name__=='__main__':
    target,*mode=sys.argv[sys.argv.index('--')+1:]
    sc=bpy.context.scene
    states=install(sc,mode)
    if target!='-':
        sc.frame_set(STILL)
        save(target)
    if 'inspect' in mode:inspect(sc,states,[61,89,110,131,163,167,176,199,214,251,253])
