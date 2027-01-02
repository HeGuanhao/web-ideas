"""Extract a bind pose, evaluated joints, actual textile coordinates and cameras.
Run read-only on the Stage 3 window scene and then the cutaway scene.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from armature import bpy, RIG, readmat, matrix_set
from proof import record

def aget(seq,k,n=1,typ='f'):
    arr=np.empty((len(seq),n),typ)
    seq.foreach_get(k,arr.ravel())
    return arr[:,0] if n==1 else arr

def normals(g):
    n=aget(g.data.vertex_normals,'vector',3)
    return unit((n@np.linalg.inv(read_matrix(g)))*AXIS)

def surface(g,withUV=False):
    p=pos(g)
    me=g.data
    t=triangles(g)
    n=normals(g)
    mats=[m.name if m is not None else '' for m in me.materials]
    ids=aget(me.loop_triangles,'material_index',1,'i')
    out=dict(p=p,n=n,t=t,mat=ids,labels=np.array(mats,dtype='U'))
    if withUV and len(me.uv_layers):
        layer=me.uv_layers.active
        u=aget(layer.uv,'vector',2)
        out['uv']=u[aget(me.loop_triangles,'loops',3,'i')]
    return out

def views(sc,car):
    lenses={}
    for ob in sc.objects:
        if ob.type!='CAMERA' or not ob.name.startswith('Study • ') or 'aspect' not in ob:continue
        m=np.array(ob.matrix_world)
        lens=ob.data
        lenses[ob.name[8:]]=dict(position=(YUP@m[:3,3]).tolist(),rotation=(YUP@m[:3,:3]).tolist(),
                                target=world(np.array(ob['focus_mm'])).tolist(),aspect=ob['aspect'],
                                ortho=lens.ortho_scale if lens.type=='ORTHO' else 0.,
                                fov=np.degrees(2*np.arctan(.5*lens.sensor_height/lens.lens)),
                                near=lens.clip_start)
    write(SOURCE/('window.json' if car else 'cut.json'),lenses,True)
    log('Lenses',list(lenses))

def interior(sc,dg,car):
    out=[]
    sc.render.use_simplify=True;sc.render.simplify_subdivision=1
    for c in sc.collection.children:
        log('Collection',c.name,len(c.all_objects))
        if not c.name.startswith(('70 ','73 ','74 ')):continue
        number=int(c.name[:2])
        for ob in c.all_objects:
            if ob.type!='MESH' or ob.hide_render:continue
            g=ob.evaluated_get(dg);dat=surface(g)
            name=('W' if car else 'C')+str(len(out))
            save(SOURCE/f'{name}.npz',**dat)
            out.append(dict(key=name,name=ob.name,group=number,materials=dat['labels'].tolist(),nt=len(dat['t'])))
    write(SOURCE/('window-car.json' if car else 'cut-car.json'),out,True)
    log(len(out),'fixture pieces',sum(v['nt'] for v in out))
    others=[(o.name,o.type,len(o.data.attributes['position'].data)) for o in sc.objects if o.type in ('MESH','CURVES') and not o.hide_render and o.name not in set(x['name'] for x in BIND) and not any(q.name.startswith(('70 ','73 ','74 ')) for q in o.users_collection)]
    log('Additional geometry',others[:30])

def driver(sc,dg):
    report=[]
    offmesh(sc)
    sc.frame_set(STILL);bpy.context.view_layer.update()
    mark=sc.objects.get('Beauty mark  /  left')
    if mark:log("mark mm",local(np.array(mark.matrix_world.translation)))
    if mark and mark.type=="MESH":save(SOURCE/'320.npz',**surface(mark.evaluated_get(dg)))
    for i,e in enumerate(BIND):
        ob=sc.objects[e['name']]
        if ob.hide_render:log('Invisible',i,ob.name)
        g=ob.evaluated_get(dg)
        dat=surface(g,True) if e['kind']=='MESH' else dict(p=pos(g))
        r=load(e)
        assert len(dat['p'])==len(r['p']),(i,len(dat['p']),len(r['p']))
        if e['kind']=='CURVES':
            dat.update({k:r[k] for k in ('r','offset','light') if k in r})
        if i<19 or i in [108,109,167,208,242]:
            log(i,ob.name,len(dat['p']),dat.get('labels',[]),'uv',('uv' in dat))
        if (CACHE/f'{i}.npy').exists():
            diff=length(dat['p']-seat_reference(i,sc)).max()
            if diff>.05:log('Reference difference',i,diff)
        save(SOURCE/f'{i}.npz',**dat)
        report.append(dict(name=e['name'],group=e['group'],type=e['kind'],points=len(dat['p']),tri=len(dat.get('t',[])),
                           active=[m.name for m in ob.modifiers if m.name.startswith('03')],visible=not ob.hide_render))
    write(SOURCE/'inventory.json',report,True)
    log('Actor',len(report),sum(x['points'] for x in report),sum(x['tri'] for x in report))
    rig=sc.objects[RIG]
    bones=list(NAMES)+['Clavicle.L','Clavicle.R']
    write(SOURCE/'bones.json',dict(names=bones,parents=[bones.index(b.parent.name) if b.parent else -1 for b in (rig.pose.bones[k] for k in bones)]),True)
    matrices=[]
    for f in range(FIRST,LAST+1):
        sc.frame_set(f);bpy.context.view_layer.update()
        g=rig.evaluated_get(dg)
        matrices.append([(np.array(g.matrix_world)@np.array(g.pose.bones[k].matrix)) for k in bones])
    np.save(SOURCE/'rig.npy',np.array(matrices))
    assert np.abs(matrices[0][4]-matrices[-1][4]).max()<1.e-5

if __name__=='__main__':
    sc=bpy.context.scene
    car=windows(sc)
    sc.frame_set(STILL);bpy.context.view_layer.update()
    assert record(sc)['pose'].startswith('2570d3b78a0a')
    dg=bpy.context.evaluated_depsgraph_get()
    views(sc,car)
    if car:np.save(SOURCE/'bind.npy',matrix_set(sc.objects[RIG]))
    interior(sc,dg,car)
    if car and 'skip' not in sys.argv:driver(sc,dg)
