"""Geometric checks for the neutral portrait, run inside Blender."""
import numpy as np
from mathutils.bvhtree import BVHTree
from collections import Counter
from pathlib import Path
import bpy,bmesh
def check(head,verbose=True):
    m=head.data
    bm=bmesh.new()
    bm.from_mesh(m)
    bm.normal_update()
    print('MESH',head.name, len(bm.verts),Counter(len(p.verts) for p in bm.faces),'volume',round(bm.calc_volume(signed=True)*1e6,1),'cm3')
    loose=sum(not e.is_manifold for e in bm.edges)
    flipped=sum(not e.is_contiguous for e in bm.edges)
    area=min(p.calc_area() for p in bm.faces)
    print('NONMANIFOLD',loose,'inverted',flipped,'area min',area*1e6)
    if loose or flipped or area<1e-13 or bm.calc_volume(signed=True)<=0:
        bm.free()
        raise RuntimeError('Check shell continuity, normals and face areas')
    tree=BVHTree.FromBMesh(bm)
    bm.faces.ensure_lookup_table()
    overlaps=tree.overlap(tree)
    bad=[(i,j) for i,j in overlaps if i<j and not set(bm.faces[i].verts)&set(bm.faces[j].verts)]
    print('INTERSECT',len(bad))
    if bad and verbose:
        xyz=np.array([bm.faces[i].calc_center_median() for i,j in bad])*[1000,-1000,1000]
        print('centers',xyz.min(0).round(3),xyz.max(0).round(3))
        print('sample',xyz[::1+len(xyz)//6].round(2))
    bm.free()
    return len(bad)

def fittings(sc,head):
    """Check eyeglass-to-skin clearance, collar and brow rooting after save."""
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    tree=BVHTree.FromObject(head,dg)
    for name in ['04   /   Optics','07   /   Collar']:
        collection=bpy.data.collections[name]
        pieces=[p for p in collection.all_objects if p.type=='MESH']
        for ob in pieces:
            relative=head.matrix_world.inverted()@ob.matrix_world
            if relative.is_identity:
                other=BVHTree.FromObject(ob,dg)
            else:
                shape=bmesh.new()
                shape.from_mesh(ob.evaluated_get(dg).data)
                shape.transform(relative)
                other=BVHTree.FromBMesh(shape)
                shape.free()
            hit=tree.overlap(other)
            if hit:
                print('OVERLAP',len(hit),ob.name,flush=True)
                raise ValueError('Penetration at '+ob.name)
        print('CLEAR',name,len(pieces),'parts',flush=True)
    for brow in bpy.data.collections['03   /   Brow'].objects:
        h=brow.data
        p=np.empty(len(h.points)*3,dtype='f')
        h.attributes['position'].data.foreach_get('vector',p)
        steps=len(h.points)//len(h.curves)
        result=[]
        for x in p.reshape(-1,3)[::steps]:
            q,n,idx,d=tree.find_nearest(x)
            result.append(np.dot(x-np.asarray(q),np.asarray(n))*1000.)
        print('FOLLICLES',brow.name,len(result),'root distance mm',
                np.round([min(result),np.median(result),max(result)],4),flush=True)
        if max(result)>.01 or min(result)<-.22:raise ValueError('Check the brow roots')
        if 'lid bias' in sc:
            rise=[]
            for x in p.reshape(-1,3)[steps//2::steps]:
                q,n,idx,d=tree.find_nearest(x)
                rise.append(np.dot(x-np.asarray(q),np.asarray(n))*1000.)
            print('BROW RELIEF',brow.name,'P10, P50, P90 (mm)',
                  np.percentile(rise,[10,50,90]).round(3),flush=True)
            if np.median(rise)<.25 or np.max(rise)>2.75:
                raise ValueError('Check the stand-off of lifted hairs')

    if 'lid bias' in sc:
        lower=[o for o in bpy.data.collections['02   /   Gaze'].objects
               if o.name.startswith('Tapered lashes  /  Lower')]
        if len(lower)!=2:raise ValueError('Two lower eyelids expected')
        for row in lower:
            strands=row.data
            p=np.empty(len(strands.points)*3,dtype='f')
            strands.attributes['position'].data.foreach_get('vector',p)
            q=p.reshape(len(strands.curves),-1,3)
            roots=q[:,0]
            offset=[]
            for root in roots:
                point,n,idx,d=tree.find_nearest(root)
                offset.append(1000.*np.dot(root-np.asarray(point),np.asarray(n)))
            # Measure the length in the frontal projection, without foreshortening
            # from either the curved cornea or the outside of the face.
            lens=np.linalg.norm((q[:,-1]-roots)[:,[0,2]],axis=1)*1000.
            x=np.abs(roots[:,0])*1000.
            thirds=[lens[x<29.],lens[(x>=29.)&(x<37.)],lens[x>=37.]]
            inner,middle,outer=[np.median(part) for part in thirds]
            print('LOWER LASHES',row.name,'count',len(roots),
                  'root range mm',np.round([min(offset),max(offset)],4),
                  'projected median mm, inner to outer',
                  np.round([inner,middle,outer],3),flush=True)
            if max(offset)>.012 or min(offset)<-.18:
                raise ValueError('Check lash roots '+row.name)
            if not (min(map(len,thirds))>=6 and .3<inner<middle<outer<4.):
                raise ValueError('Check lash lengths '+row.name)
