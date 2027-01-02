"""Small fly fibres on the outside of a fitted garment.

Lay a few loose ends at the actual surface, so a grazing light picks up
the cloth silhouette as well as the yarn relief in the shader. Units mm.
This detachable collection is for the Cycles high model only.
"""
import bpy
import numpy as np
from forms import hair_curves
from studio import flat,collection
from pattern import unit,length

def outer(ob,dg):
    """Evaluate the final curved panel. Discard the underside of the lining."""
    obj=ob.evaluated_get(dg)
    mesh=obj.data
    mesh.calc_loop_triangles()
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    v=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',v.ravel())
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    if any(m.type=='SOLIDIFY' for m in ob.modifiers):
        tri=tri[np.max(tri,axis=1)<len(v)//2]
    v=1000.*(v@np.asarray(obj.matrix_world.to_3x3()).T+np.asarray(obj.matrix_world.translation))
    return v[tri]

def scatter(ob,group,dg,rng,mat,density,span):
    tri=outer(ob,dg)
    area=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    pdf=length(area)*.5
    count=int(pdf.sum()*density)
    if count<3:return 0
    pick=rng.choice(len(tri),count,p=pdf/pdf.sum())
    q=tri[pick]
    n=unit(area[pick])
    root=np.einsum('ij,ijk->ik',rng.dirichlet([1.,1.,1.],size=count),q)
    # Most ends lie along a wale. Some bend across it. Start under the
    # face and return near it, with a thinner and slightly raised end.
    axis=unit(np.cross(n,np.array([0.,0.,1.])))
    across=unit(np.cross(n,axis))
    angle=(rng.normal(size=(count,1))*.864+np.pi*rng.integers(2,size=(count,1)))
    u=unit(np.sin(angle)*axis+np.cos(angle)*across)
    v=np.cross(n,u)
    size=span*np.clip(rng.lognormal(-.25,.35,size=(count,1)),.34,1.63)
    lift=size*rng.uniform(.13,.39,(count,1))
    side=v*rng.normal(0.,.124,(count,1))*size
    path=np.stack([root-.034*n,
                   root+.27*u*size+.8*lift*n+.22*side,
                   root+.68*u*size+lift*n+.84*side,
                   root+u*size+lift*rng.uniform(-.27,.83,(count,1))*n+side],axis=1)
    radius=rng.uniform(.0081,.0152,(count,1))*np.array([1.,.86,.62,.093])
    obj=hair_curves('Nap   /   '+ob.name.split('/')[-1].strip(),group,
                    [path*[1.,-1.,1.]],[radius],mat)
    obj['panel']=ob.name
    obj['staples']=count
    obj.hide_set(True)
    return count

def dress(sc):
    rng=np.random.default_rng(8235)
    rules=[('Shell   /   sewn jacket',.066,1.011),('Sleeve   /   set-in',.062,1.06),
           ('Front   /   jersey',.068,1.0),('Back   /   jersey',.068,1.0),
           ('Cuff   /   folded rib',.15,1.07),('Hem   /   knit facing',.137,.981),
           ('Slash pocket   /   knitted welt',.144,.977),
           ('Stand  /  rolled',.118,.86),('Trousers   /   continuous fork',.033,.74)]
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    total=0
    groups={}
    pile=flat('Textile   /   cut staple',.075,.733,.166)
    shader=pile.node_tree.nodes['Principled BSDF']
    shader.inputs['Sheen Weight'].default_value=.227
    shader.inputs['Sheen Tint'].default_value=(.199,.199,.199,1.)
    for c in list(sc.collection.children):
        if c.name[:2] not in ('07','08','10'):continue
        for ob in sorted(list(c.all_objects),key=lambda o:o.name):
            if ob.type!='MESH':continue
            for label,density,span in rules:
                if not ob.name.startswith(label):continue
                if c not in groups:groups[c]=collection(c.name[:2]+'.9   /   Fine nap',c)
                total+=scatter(ob,groups[c],dg,rng,pile,density,span)
                break
    print('FINISH',total,'fibres',flush=True)
    sc['short fibres']=total
    return total
