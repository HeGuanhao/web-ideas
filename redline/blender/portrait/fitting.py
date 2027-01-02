"""Final facial fit after the grooming and grey material studies.

The bridge is fitted in object space to the evaluated skin. Both sides of
the nose receive the same low-profile saddle construction, with independent
contact surfaces. No scripting required to use the resulting portrait.
"""
from pathlib import Path
import sys,math
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forms import mesh,grid_faces,Surface
from cranium import spline,H,G
from surface import coords,Graph
from hardware import depth
from studio import flat

def crest(head):
    v=coords(head)
    x,d,z=v.T
    skin=H(d,98.,111.)*H(z,-38.,-28.)*H(z,-4.,-12.)
    hump=skin*G((z+19.45)/6.43)
    # A shallow bony plane breaks into the softer cartilaginous mid-vault.
    # Flatten the highlight across the ridge, without widening the alae.
    shoulder=G((np.abs(x)-4.45)/3.65)
    d+=hump*(1.28*G(x/5.87)+.65*shoulder)-.32*skin*G((z+28.5)/6.)*G(x/7.1)
    x+=hump*(.184*x*G(x/5.25)-.098*G(x/8.))
    # Restrained, curved recession from medial orbital roof to nasion.
    # Keep the upper lid, lacrimal contour and centre of the bridge unchanged.
    local=(np.abs(x)<45)&(z>-13.)&(z<21.)&(d>68)
    a=np.abs(x[local]);h=z[local]
    nodes=np.array([[10.8,-7.5,2.19,.09],[11.25,-4.,2.72,.28],[11.5,-1.0,3.1,.42],
                    [12.75,2.4,3.28,.53],[15.,5.21,3.28,.57],[19.2,7.24,3.48,.51],
                    [24.2,8.53,3.61,.362],[28.5,9.35,3.37,.223],[33.,9.91,3.09,.035]])
    from forms import hermite
    q=hermite(nodes,np.linspace(0.,1.,65))
    fac=np.zeros_like(a)
    for cx,cz,scale,amt in q:
        fac=np.maximum(fac,amt*np.exp(-((a-cx)**2+(h-cz)**2)/scale**2))
    d[local]-=fac*H(d[local],68.,92.)*H(a,7.,10.)
    print('Periorbital recession mm',round(float(fac.max()),3))
    a=(v*[.001,-.001,.001]).astype('f')
    head.data.vertices.foreach_set('co',a.ravel())
    head.data.update()
    bpy.context.view_layer.update()

def paired(sf,oldface):
    # Match the mass, thickness and arc at 1 mm intervals. Retain individual
    # tufts and short flyaways. Weight the mean by each fibre's local radius.
    curves=[]
    at=np.arange(6.,59.)
    for o in bpy.data.collections['03   /   Brow'].objects:
        h=o.data
        r=np.empty(len(h.points),'f')
        p=np.empty(len(r)*3,'f')
        h.attributes['radius'].data.foreach_get('value',r)
        h.attributes['position'].data.foreach_get('vector',p)
        q=p.reshape(-1,3)*[1000.,-1000.,1000.]
        x,d,z=q.T
        a=np.abs(x)
        k=np.exp(-((a[None,:]-at[:,None])/2.40)**2)*r
        n=k.sum(axis=1)
        mu=k@z/n
        sigma=np.sqrt(np.sum(k*(z[None,:]-mu[:,None])**2,axis=1)/n)
        curves.append((h,q,r,np.array([mu,sigma,n])))
    goal=np.mean([c[-1] for c in curves],axis=0)
    for h,q,r,stats in curves:
        x,d,z=q.T
        a=np.abs(x)
        sample=lambda u:spline(a,list(zip(at,u)))
        old=np.array([oldface.face(v,w) for v,w in zip(x,z)])
        t=H(a,5.8,10.5)*H(a,58.,54.)
        z+=t*(.94*sample(goal[0]-stats[0])+
              .83*(z-sample(stats[0]))*sample(goal[1]/stats[1]-1.))
        d+=np.array([sf.face(v,w) for v,w in zip(x,z)])-old
        r*=1.+t*.72*sample(goal[2]/stats[2]-1.)
        raw=(q*[.001,-.001,.001]).astype('f')
        h.attributes['position'].data.foreach_set('vector',raw.ravel())
        h.attributes['radius'].data.foreach_set('value',r)
        h.update_tag()
    print('Brow centre before fit',np.max(abs(curves[0][-1][0]-curves[1][-1][0])))

def pad_material():
    m=flat('Bridge   /   smoke crystal',.275,.244,.45,coat=.10)
    g=Graph(m)
    a=g.node('BsdfTransparent','Clear core')
    i=g.node('LayerWeight','Polished edge')
    value=g.remap(i.outputs['Facing'],0.,1.,.233,.066,'Visual edge',True,True)
    blend=g.set(g.node('MixShader','Smoked acetate'),value,a.outputs[0],g.p.outputs[0])
    g.link(blend.outputs[0],g.out.inputs[0])
    return g.route()
def pads(sf):
    c=bpy.data.collections['04   /   Optics']
    material=pad_material()
    for s in (-1,1):
        end='.L' if s>0 else '.R'
        ob=bpy.data.objects['Bridge  /  nose rest'+end]
        old=ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        if not old.users:bpy.data.meshes.remove(old)
        u=np.r_[.002,.006,.016,np.linspace(.035,.965,35),.984,.994,.998]
        ang=np.arange(40)*math.pi/20
        pts=[]
        for t in u:
            h=2.82+13.33*t
            # Follow the inside wall of the rim down the bridge. The
            # attachment flares into a narrow, rounded footprint on the skin.
            edge=spline(h,[(1.,6.35),(4.,7.31),(7.,8.64),(11.,10.13),(16.5,12.67)])
            nose=spline(h,[(1.,4.79),(4.,4.27),(7.,4.39),(11.,5.26),(16.5,7.12)])
            taper=math.sin(math.pi*t)**.51
            reach=.042+.958*H(t,.0,.57)*H(t,1.,.73)
            w=.93*taper
            for v in ang:
                curve=.5-.5*math.cos(v)
                x0=edge+(nose-edge)*curve*reach
                x=s*(x0+w*math.sin(v))
                z=-h-.19*math.sin(v)*taper
                b=depth(x,z)-1.23
                d0=sf.face(x,z)+.121
                d=b-(b-d0)*curve*reach
                pts.append([x,d,z])
        pad=mesh('Bridge  /  nose rest'+end,c,pts,grid_faces(len(u),len(ang),True,True),material,2)
        pad['fit']='Nasal sidewall • integral swept rest'
        pad['contact clearance mm']=.121

def stripe_ends():
    # Roll the ends into the shoulder following the curvature of the
    # stand. White cloth and its two stitching rails share the same field.
    for ob in bpy.data.collections['07   /   Collar'].objects:
        if not ob.name.startswith(('Cut  /  raglan','Cut  /  twin tape','Sewn  /  stripe')):continue
        p=coords(ob)
        x,d,z=p.T
        a=np.abs(x)
        rim=78.18*np.sqrt(np.maximum(.01,1.-((d+11.8)/82.5)**2))
        sep=a-rim
        affect=H(a,58.,69.)*H(d,44.,16.)*H(d,-61.,-42.)*H(z,-211.,-174.)
        z-=affect*(1.44*H(sep,4.,-.56)+1.67*H(sep,-.75,-3.92))
        if 'raglan' not in ob.name:
            z-=.48*H(sep,.32,-1.15)
        ob.data.vertices.foreach_set('co',(p*[.001,-.001,.001]).astype('f').ravel())
        ob.data.update()

def run(path):
    sc=bpy.context.scene
    assert 'skin finish' in sc and 'saddle fit' not in sc
    head=bpy.data.objects['01   /   Visage  •  ears  •  neck']
    oldface=Surface(head)
    crest(head)
    sf=Surface(head)
    paired(sf,oldface)
    pads(sf)
    stripe_ends()
    from hairline import feather
    feather(sf)
    bpy.context.view_layer.update()
    sc['saddle fit']='Anatomical ramp'
    bpy.data.texts['00   /   请先阅读.txt'].write('眉峰弧度已对齐，鼻梁中段增加浅转折。镜框内侧按鼻背贴合。眉弓内侧稍收，肩部条纹收进立领接缝。\n')
    bpy.context.preferences.filepaths.save_version=0
    assert path.resolve()!=Path(bpy.data.filepath).resolve()
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True,relative_remap=False)

if __name__=='__main__':
    run(Path(sys.argv[-1]))
