"""Body forms under the fitted jersey and twill. Closed, skinned collision
shells for fitting. Each joint has a soft cap so the crook cannot open up.
Kept out of beauty renders. This is a fitting cage, not a complete nude mesh.
"""
from anatomy import *
from bindings import *
import bpy
def helpers(rig,install):
    c=bpy.data.collections.new('09  /  Body • fitting volumes')
    bpy.context.scene.collection.children.link(c)
    def loft(n,grid,w):
        r,m=grid.shape[:2]
        f=[]
        for i in range(r-1):
            for j in range(m):
                a=i*m+j;b=i*m+(j+1)%m
                f.append([a,b,b+m,a+m])
        f+=[list(range(m))[::-1],list(range((r-1)*m,r*m))]
        # Ensure normals point out on mirrored chains as well.
        p=grid.reshape(-1,3)
        tr=np.array(f[:(r-1)*m])
        a,b,d=np.moveaxis(p[tr[:,:3]],1,0)
        centre=grid.mean(1)[tr[:,0]//m]
        sign=np.median(dot(np.cross(b-a,d-a),a-centre))
        if sign<0.:f=[v[::-1] for v in f]
        me=bpy.data.meshes.new(n)
        me.from_pydata(stage(p).tolist(),[],f)
        me.update()
        ob=bpy.data.objects.new('Fit • '+n,me);c.objects.link(ob)
        ob.display_type='WIRE';ob.color=(.61,.152,.103,1.);ob.hide_render=True
        install(ob,rig,w)
        mod=ob.modifiers.new('Soft form','SUBSURF');mod.levels=1
        ob.modifiers.new('Cloth contact','COLLISION')
        if ob.collision:
            ob.collision.thickness_outer=.003;ob.collision.thickness_inner=.002
            ob.collision.damping=.2
        ob.hide_set(True)
    a=np.linspace(0.,2.*np.pi,32,endpoint=False)[None,:]
    cs,sn=np.cos(a),np.sin(a)
    # Transverse thorax: lumbar curve, upper rib cage, shoulder shelf.
    table=np.array([(139,39,42,-11),(159,56,58,-11),(185,103,72,-12),
                    (202,151,88,-16),(236,178,100,-14),(274,180,110,-9),
                    (311,176,119,-3),(356,160,118,-2),(405,143,112,1),
                    (460,132,101,4),(510,126,98,6),(579,128,98,8),
                    (636,132,98,10),(687,111,90,4),(714,81,71,2)])
    h,x,d,y=table[:,:,None].transpose(1,0,2)
    grid=xyz(x*cs*(1.+.076*sn*sn),y+d*sn+9.3*bell((h-298.)/49.)*bell((abs(cs)-.52)/.34)*np.maximum(sn,0.),h)
    w=weights(grid.reshape(-1,3),8)
    w[:,0]+=w[:,5:].sum(1);w[:,5:]=0.
    loft('Thorax',grid,w)
    table=np.array([(620,86,72,4),(662,129,88,9),(729,147,98,3),
                    (773,147,104,1),(811,132,93,-3),(846,90,73,-2),(857,33,38,0)])
    h,x,d,y=table[:,:,None].transpose(1,0,2)
    grid=xyz(x*cs,y+d*sn,h);w=np.zeros((grid.size//3,COUNT));w[:,0]=1.
    loft('Pelvis',grid,w)
    radii=[
        [(-.146,16,22),(-.052,41,46),(.052,51,54),(.203,54,55),(.365,49,55),
         (.52,48,59),(.66,46,55),(.78,43,48),(.94,38,41),(1.,36,38),(1.083,18,19)],
        [(-.115,13,14),(-.048,31,33),(0.,36,36),(.15,43,46),(.32,43,46),
         (.59,34,37),(.86,24,29),(.98,22,28),(1.04,16,19)],
        [(-.123,35,42),(0.,72,84),(.14,80,90),(.31,78,89),(.55,68,74),(.73,58,67),
         (.94,47,51),(1.,42,46),(1.08,27,29)],
        [(-.068,18,22),(0.,42,46),(.13,48,54),(.28,54,60),(.43,49,56),(.65,38,47),
         (.85,32,35),(1.,31,32),(1.046,21,23)]
    ]
    for i,link in enumerate(BASE):
        for j in range(2):
            s=2*(i//2)+j
            t,r,l=np.array(radii[s])[:,:,None].transpose(1,0,2)
            v=link[j+1]-link[j];k=unit(v)
            x=unit(np.array([1.,0.,0.])-k*k[0]);d=np.cross(k,x)
            c0=link[j]+t*v
            grid=c0[:,None,:]+(cs*r)[...,None]*x+(sn*l)[...,None]*d
            if s==0:grid+=d*4.9*(np.maximum(sn,0.)*bell((t-.49)/.23))[...,None]
            w=np.zeros((grid.size//3,COUNT));w[:,5+3*i+j]=1.
            loft(names(i)[j],grid,w)
    return c
