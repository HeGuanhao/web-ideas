"""Collect the foreground bodywork and original glazing in driver space.
These props are limited to the upper cabin for the studio portrait. They
never write to the vehicle or the authoritative seated study.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
from buck import components
def collect(folder):
    """Read actual GLB node transforms, normal directions and component groups."""
    matpacks={}
    def store(n,q,t,normals):
        if not len(t):return
        ids,corners=np.unique(t.ravel(),return_inverse=True)
        matpacks.setdefault(n,[]).append((q[ids].astype('f'),corners.reshape(-1,3),normals[ids].astype('f')))
    for stem in ('shell','trim'):
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(TMP.parent/(stem+'.glb')),merge_vertices=False)
        bpy.context.view_layer.update()
        for ob in sorted(set(bpy.data.objects)-before,key=lambda o:o.name):
            if ob.type!='MESH':continue
            m=ob.data
            if len(m.materials)!=1:continue
            label=m.materials[0].name
            name=label.split(' • ',1)[-1]
            if 'Printed instrument' in name or 'Enamel registration' in name:continue
            M=np.array(ob.matrix_world)
            x=np.empty((len(m.vertices),3),'f')
            m.vertices.foreach_get('co',x.ravel())
            q=local(x@M[:3,:3].T+M[:3,3])
            # Keep the actual chromed body, mirror, windscreen and door lips.
            if q[:,2].min()>590. or q[:,1].min()>1460. or q[:,1].max()<-1260.:continue
            m.calc_loop_triangles()
            t=np.empty((len(m.loop_triangles),3),'i')
            m.loop_triangles.foreach_get('vertices',t.ravel())
            n=np.empty_like(x);m.vertices.foreach_get('normal',n.ravel())
            n=unit(n@np.linalg.inv(M[:3,:3]))
            if stem=='shell':
                store(label,q,t,n)
            else:
                # Exclude the donor driver seat, original steering system and
                # lower interior. The seated rig already carries its own.
                groups=[]
                for f,a,b in components(q,t):
                    x,d,h=(a+b)*.5
                    if a[2]>554. or b[1]<-900.:continue
                    if 'handwheel' in name:continue
                    if b[0]<-312. or a[1]>505. or b[1]<-483. or a[0]>278.:
                        groups.append(f)
                if groups:store(label,q,np.concatenate(groups),n)
    folder.mkdir(exist_ok=True,parents=True)
    out={'materials':np.array(list(matpacks))}
    for i,(name,parts) in enumerate(matpacks.items()):
        v,t,n=zip(*parts)
        off=np.cumsum([0]+[len(a) for a in v[:-1]])
        out['t'+str(i)]=np.concatenate([x+b for x,b in zip(t,off)]).astype('i')
        out['q'+str(i)]=np.concatenate(v)
        out['n'+str(i)]=np.concatenate(n)
        print(name,len(out['q'+str(i)]),bounds(out['q'+str(i)]),flush=True)
    np.savez_compressed(folder/'upper-cabin.npz',**out)
if __name__=='__main__':
    collect(Path(sys.argv[-1]).resolve())
