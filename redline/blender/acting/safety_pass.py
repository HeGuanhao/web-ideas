"""Fresh BVHs at the rendering subdivision. No projection, pose or remesh
is applied. These tests cover named mesh pairs, not stitching or shader relief.
"""
from pathlib import Path
import sys,time
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from beats import *
from armature import bpy
from quality import make

def final_cages(sc,selected):
    # Mirror the render switches only on the measured surfaces.
    offmesh(sc)
    sc.render.use_simplify=True
    sc.render.simplify_subdivision=1
    for item in selected:
        for m in item.modifiers:
            if m.type in ('SUBSURF','WEIGHTED_NORMAL','SOLIDIFY','BEVEL'):
                if m.type=='SUBSURF':m.levels=min(1,m.render_levels)
                m.show_viewport=m.show_render

def frame_geometry(obj,dg):
    g=obj.evaluated_get(dg)
    data=g.data
    p=np.empty((len(data.vertices),3),dtype='f')
    data.vertices.foreach_get('co',p.ravel())
    # FromObject builds the actor's hierarchy in object space in C. The
    # bound character meshes have identity object transforms. Store static
    # parts in the same world-space metres, with a fallback for any transforms.
    common=g.matrix_world.is_identity
    if not common:
        mat=np.array(g.matrix_world)
        p=p@mat[:3,:3].T+mat[:3,3]
    return p,obj,p.min(0),p.max(0),common

def hierarchy(entry,dg):
    p,obj,_,_,common=entry
    if common:return BVHTree.FromObject(obj,dg,deform=True,cage=False)
    return make(p,triangles(obj.evaluated_get(dg)))

def measure(sc):
    sc.frame_set(49)
    is_window=windows(sc)
    parts=[0,81,93,94,108,109,120,133,208,209,242]
    if not is_window:parts+=[167,276,293,296,298,315,318]
    objects={j:sc.objects[BIND[j]['name']] for j in parts}
    # The buck, cabin and strike panel are static throughout the take.
    sources={}
    for c in sc.collection.children:
        if c.name.startswith(('70 ','73 ','74 ')):
            for ob in c.all_objects:
                if ob.type=='MESH' and not ob.hide_render:sources[ob.name]=ob
    final_cages(sc,[*objects.values(),*sources.values()])
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    bounds={k:frame_geometry(ob,dg) for k,ob in sources.items()}
    cache={}
    fixture='Obsidian coachwork' if is_window else 'Door contact'
    target=next(k for k in sources if fixture in k)
    def static(k):
        if k not in cache:cache[k]=hierarchy(bounds[k],dg)
        return cache[k]
    def close(q,xyz,max_d):
        return np.all((q>xyz[2]-max_d)&(q<xyz[3]+max_d),axis=1)
    def pair(a,b):
        return np.all((a[2]<=b[3])&(b[2]<=a[3]))
    def moving(j):
        if j not in current:current[j]=hierarchy(meshes[j],dg)
        return current[j]
    cases=sorted(set([49,61,80,89,96,101,107,113,121,131,142,151,156,160,165,170,
                      181,186,191,200,205,218,224,229,235,240,248,252]+
                      [g for f,i in notes() for g in (f-1,f,f+1)]))
    detailed=[]
    for f in cases:
        start=time.perf_counter()
        print('Subdivision check',f,flush=True)
        sc.frame_set(f);bpy.context.view_layer.update()
        item=dict(f=f,checked=0,hits=[],clearance={})
        meshes={};current={}
        for j,ob in objects.items():
            # Feet and trouser panels are fixed for this take.
            if j in (167,276,293,296,298,315,318) and f not in (49,61,131,213,252):continue
            q=meshes[j]=frame_geometry(ob,dg)
            for k in bounds:
                item['checked']+=1
                collisions=moving(j).overlap(static(k)) if pair(q,bounds[k]) else []
                if collisions:
                    item['hits'].append((j,k,len(collisions)))
                if (j==208 and (k==target or 'Leather landing' in k)) or (j==242 and 'Walnut' in k):
                    seg=q[0][close(q[0],bounds[k],.065)]
                    if len(seg):
                        item['clearance'][k]=round(1000.*min(static(k).find_nearest(p)[3] for p in seg),5)
        if f==49:
            vertices={j:len(m[0]) for j,m in meshes.items()}
            print('Tested vertices',vertices,flush=True)
        # Include the actual thickness of the collar and cuffs when these
        # have a live solidify modifier. Keep the inner termination surfaces.
        for j,k in [(0,81),(0,93),(0,94),(0,108),(0,109),(208,133),(133,209)]:
            item['checked']+=1
            left,right=meshes[j],meshes[k]
            if not pair(left,right):continue
            a=moving(j).overlap(moving(k))
            if a:item['hits'].append((j,k,len(a)))
        if item['hits']:print('HIT',f,item['hits'][:6],flush=True)
        detailed.append(item)
        print('tested',item['checked'],'in',round(time.perf_counter()-start,2),'s',flush=True)
        current.clear();meshes.clear()
    results=dict(fixed=sorted(sources),actors={j:BIND[j]['name'] for j in parts},
                 sample_vertices=vertices,subdivision_limit=1,units='mm',frames=detailed)
    name='window' if is_window else 'full'
    (WORK/(name+'-polish.json')).write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')
    print('Pairs',sum(i['checked'] for i in detailed),'Frames with intersections',sum(bool(i['hits']) for i in detailed))
    for k in detailed[0]['clearance']:
        d=[i['clearance'][k] for i in detailed if k in i['clearance']]
        print(k,round(min(d),5),round(max(d),5))
if __name__=='__main__':measure(bpy.context.scene)
