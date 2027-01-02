"""Orthographic fitting booth. Run on the clay .blend only.
The wheel, seat and door bead are sections of the actual production geometry,
not proxies positioned by eye. The proof never writes to the model.
"""
from pathlib import Path
import sys
import bpy,bmesh, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import review
from quality import carmesh
from assemble import scene_coords

BOOTH=((-0.409,-0.316,.929),0.,.885,1.184)
CLOSE=((-0.402,-0.327,.932),0.,.885,1.13)
THREE=((-0.405,-0.277,.919),2.98,.905,1.12)
WHOLE=((-0.395,-0.181,.719),0.,1.324,1.025)
review.SHOTS.update({
    'cap':(1,54.,2.7,((-.643,-.511,.929),0.,.323,1.092)),
    'cap-high':(1,35.,25.,((-.625,-.495,.935),0.,.362,1.236)),
    'cap-front':(270,1.6,1.,((-.607,-.469,.928),0.,.383,1.419)),
    'arm-study':(1,55.,10.7,((-.445,-.356,.904),1.91,.428,2.074)),
    'elevation':(270,7.,4.8,((-.402,-.458,.881),0.,.575,1.7)),
    'rest-arm':(1,73.,17.,((-.692,-.369,.916),1.38,.522,1.41)),
    'wrist-arm':(1,32.,13.,((-.624,-.387,.927),1.61,.59,1.45)),
    'bend-arm':(270,-60.,10.,((-.132,-.285,.894),1.71,.615,1.565)),
    'pecs':(270,5.,2.,((-.343,-.45,.89),1.86,.582,1.337)),
    'top-arm':(270,16.,67.,((-.47,-.38,.923),0.,1.,1.64)),
    'straight':(270,0.,2.,BOOTH),'quarter':(1,54.,2.7,THREE),
    'whole':(270,83.,3.,WHOLE),'facing':(1,0.,2.,BOOTH),
    'vamp':(270,39.,8.,((-.324,.151,.354),1.65,.349,1.512)),
    'side-hem':(270,82.,2.3,((-.43,.19,.354),1.83,.332,1.468)),
    'left-rail':(1,93.,2.5,CLOSE),'opposite':(1,-43.,2.,BOOTH),
    'arc':(1,27.,1.7,THREE),'back':(270,180.,2.,BOOTH),
    'neutral':(270,0.,2.,BOOTH),
    'close':(270,5.,.2,((-.354,-.496,1.173),1.7,.344,.95)),
    'look':(1,55.7,2.15,((-.412,-.417,1.175),1.61,.359,1.166)),
    'eyeline':(1,55.7,2.15,((-.408,-.424,1.2),1.61,.137,1.843)),
})

def fixtures(sc):
    group=bpy.data.collections.new('Clearances')
    sc.collection.children.link(group)
    def finish(name,value,metal=0.):
        m=bpy.data.materials.new('Fit / '+name)
        m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(value,value,value,1.)
        p.inputs['Roughness'].default_value=.43 if metal else .61
        p.inputs['Metallic'].default_value=metal
        return m
    seat=finish('leather',.181)
    welt=finish('piping',.139)
    wheel=finish('hoop',.106)
    rail=finish('side',.086)
    metal=finish('steel',.374,.66)
    hub=finish('horn',.048)
    def place(name,v,t,mat,box=None):
        if not len(t):return
        ids,flat=np.unique(t.ravel(),return_inverse=True)
        pts=scene_coords(v[ids])
        mesh=bpy.data.meshes.new('Fit / '+name)
        mesh.from_pydata(pts.tolist(),[],flat.reshape(-1,3).tolist())
        mesh.update()
        if box:
            b=bmesh.new()
            b.from_mesh(mesh)
            for axis,lo,hi in box:
                for x,side in [(lo,-1.),(hi,1.)]:
                    bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],
                        plane_co=np.eye(3)[axis]*x,plane_no=np.eye(3)[axis]*side,
                        clear_outer=True,dist=.000002)
            b.to_mesh(mesh)
            b.free()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
        ob=bpy.data.objects.new(mesh.name,mesh)
        group.objects.link(ob)
        mesh.materials.append(mat)
    # The original walnut ring and rim contact stay in car coordinates.
    for name,p,t in carmesh(depth=-457.):
        x,d,h=p.T
        def take(ok):
            return t[ok[t].any(1)]
        if name.startswith(('Oxblood','Seat back','Rolled piping','Saddle thread')):
            choose=(x>-282.)&(x<298.)&(d<336.)&(d>-448.)&(h<706.)
            if not name.startswith('Seat back'):
                choose&=(h>520.)|(d<-141.)
            place(name,p,take(choose),seat if 'Oxblood' in name or 'Seat back' in name else welt)
        if '--seat-only' not in sys.argv and name.startswith(('Walnut','Polished nickel','Brushed steel','Satin nickel','Horn','Bakelite','Vermilion')):
            z=(d-351.)*.3903-(h-265.)*.9207
            a=(d-351.)*.9207+(h-265.)*.3903
            r=np.hypot(x,z)
            ok=(r<206.5)&(a>-83.)&(a<25.)
            ok&=((r>45.)|(a<6.))
            place(name,p,t[ok[t].all(axis=1)],wheel if 'Walnut' in name else hub if name.startswith(('Horn','Bakelite')) else metal)
    if '--rail' in sys.argv:
        # Close the section under the measured sill with a matte cut face.
        # One contiguous section avoids exposing the inside of the door.
        from support import FILE
        with np.load(FILE) as f:
            z=f['rail'];a,b=f['rail_min']
        x=np.arange(z.shape[0])*3.+a
        d=np.arange(z.shape[1])*3.+b
        use=np.flatnonzero((x>=306.)&(x<=511.))
        sections=[]
        for j in np.flatnonzero((d>=-202.)&(d<354.)):
            w=z[use,j]
            if not np.isfinite(w).any():continue
            ok=np.isfinite(w)
            top=np.interp(x[use],x[use][ok],w[ok])
            X=np.r_[x[use],518.,520.,520.,516.,511.,316.,310.,306.]
            H=np.r_[top,top[-1]+15.,top[-1]+35.,467.,473.,475.,475.,472.,462.]
            sections.append(np.column_stack([X,0.*X+d[j],H]))
        v=np.vstack(sections)
        M=len(sections);N=len(sections[0])
        i=np.arange(len(v)).reshape(M,N)
        mm=np.roll(i,-1,axis=1)
        t=np.stack([i[:-1],mm[:-1],mm[1:],i[1:]],axis=2).reshape(-1,4)
        mesh=bpy.data.meshes.new('Sill section')
        mesh.from_pydata(scene_coords(v).tolist(),[],t[:,::-1].tolist()+[i[0].tolist(),i[-1,::-1].tolist()])
        mesh.update()
        smooth=np.ones(len(mesh.polygons),dtype=bool)
        smooth[-2:]=False
        mesh.polygons.foreach_set('use_smooth',smooth)
        ob=bpy.data.objects.new(mesh.name,mesh)
        group.objects.link(ob)
        mesh.materials.append(rail)
        bevel=ob.modifiers.new('Cut edge','BEVEL')
        bevel.limit_method='ANGLE';bevel.width=.002;bevel.segments=3
        bevel.angle_limit=.75
    return group

def main(args):
    dest,w,s,*shots=args
    sc=bpy.context.scene
    assert 'seat fitting' in sc['release']
    group=fixtures(sc)
    studio=review.studio
    def fit(sc):
        studio(sc)
        sc.view_settings.exposure=-.672
        sc.cycles.max_bounces=4
        sc.cycles.diffuse_bounces=2
        sc.render.image_settings.color_mode='BW'
    review.studio=fit
    # Add or remove the same supports for a second, unobstructed inspection.
    group.hide_render='--bare' in shots
    shots=[k for k in shots if not k.startswith('--')]
    def show(tag):
        no_props=tag in ('neutral','cap','cap-high','cap-front','elevation','arm-study','pecs','wrist-arm','bend-arm','rest-arm','top-arm','rest-body','turn-body','front','front-body','side-body','back-body','seat-front','vamp','side-hem','seat','profile','back','close','eyeline','look')
        group.hide_render=no_props or '--bare' in args
    review.render(sc,dest,w,s,shots or ['straight','quarter','whole'],show)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
