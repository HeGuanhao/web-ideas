"""Check actual triangle clearances after grading and subdivision.
All tests run on the mesh in Blender world space, in mm. Hidden margins of
sewn pieces are reported separately from skin and continuous shell checks.
"""
from pathlib import Path
import sys,bpy,numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from pattern import TO
from collections import Counter

def first(prefix):
    return next(o for o in bpy.context.scene.objects if o.name.startswith(prefix))

class Shape:
    def __init__(self,ob,live=True,crop=None,exterior=False):
        self.ob=ob
        dg=bpy.context.evaluated_depsgraph_get()
        obj=ob.evaluated_get(dg) if live else ob
        m=obj.data
        m.calc_loop_triangles()
        v=np.empty((len(m.vertices),3),'f')
        f=np.empty((len(m.loop_triangles),3),'i')
        m.vertices.foreach_get('co',v.ravel())
        m.loop_triangles.foreach_get('vertices',f.ravel())
        v=(v@np.array(obj.matrix_world.to_3x3()).T+np.array(obj.matrix_world.translation))/TO
        if exterior:
            assert live and ob.modifiers[-1].type=='SOLIDIFY' and ob.modifiers[-1].offset==-1.
            v=v[:len(v)//2]
            f=f[np.max(f,axis=1)<len(v)]
            assert len(f)>0
        if crop is not None:
            sel=crop(v)
            f=f[sel[f].any(1)]
            ids,indices=np.unique(f.ravel(),return_inverse=True)
            f=indices.reshape(-1,3)
            v=v[ids]
        self.v=v
        self.f=f
        self.tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    def intersects(self,other=None,detail=False):
        selftest=other is None
        if other is None:other=self
        hits=self.tree.overlap(other.tree)
        if selftest:
            hits=[(i,j) for i,j in hits if i<j and not set(self.f[i])&set(self.f[j])]
        found=np.asarray([i for i,j in hits],int)
        if not len(hits):return np.empty((0,3))
        pos=self.v[self.f[found]].mean(1)
        print('HIT',self.ob.name,'/',other.ob.name,len(hits),pos.min(0).round(2),pos.max(0).round(2),flush=True)
        if detail:print('sample',pos[::max(1,len(pos)//4)].round(2),flush=True)
        return pos

def contacts():
    """Check each worn opening against the solid part underneath. Keep
    the intentionally sewn sleeve/cuff joint separate from these checks.
    """
    bad=0
    hip=Shape(first('Trousers   /   continuous fork'),crop=lambda v:(v[:,2]<1020.)&(np.abs(v[:,0])>151.))
    for s in ('.L','.R'):
        wrist=Shape(first('Glove   /   continuous glove'+s))
        bad+=len(wrist.intersects(hip))
        cuff=Shape(first('Cuff   /   folded rib'+s))
        band=Shape(first('Glove   /   fitted wrist strap'+s))
        for other in (None,wrist,band):bad+=len(cuff.intersects(other))
        del wrist,cuff,band
        upper=Shape(first('Loafer   /   sculpted last'+s),crop=lambda v:v[:,2]<1717.)
        opening=Shape(first('Trousers   /   continuous fork'),crop=lambda v:v[:,2]>1500.)
        sock=Shape(first('Ankle   /   ribbed sock'+s))
        bad+=len(opening.intersects(upper))+len(opening.intersects(sock))
        for part in ('saddle','rolled apron','hand roll','heel stitch'):
            trim=Shape(first('Loafer   /   '+part+s))
            bad+=len(opening.intersects(trim))
            del trim
        del upper,opening,sock
        for tag in ('stacked heel','flexible outsole'):
            sole=Shape(first('Loafer   /   '+tag+s))
            bad+=len(sole.intersects())
            del sole
        print('WRIST AND SHOES',s,'checked',flush=True)
    return bad

def inspect(head=True,garment=True,legs=True,gloves=True):
    bad=0
    if gloves:
        for s in ['.L','.R']:
            m=Shape(first('Glove   /   continuous glove'+s))
            h=m.intersects(detail=True)
            print('GLOVE',s,len(m.v),'vertices',len(h),'self intersections',flush=True)
            bad+=len(h)
            del m
    if head:
        face=Shape(first('01   /   Visage'),crop=lambda v:v[:,2]>83.)
        for prefix in ['Stand  /  rolled','Insert  /  crew vest','Insert  /  crew rib','Tab  /  left']:
            obj=Shape(first(prefix))
            bad+=len(obj.intersects(face,True))
            if 'vest' not in prefix:bad+=len(obj.intersects())
            del obj
        print('NECK done',flush=True)
        del face
    if garment:
        tee=Shape(first('Insert  /  crew vest'))
        for s in ['.L','.R']:
            if bpy.context.scene.get('sewn shell'):
                shell=first('Shell   /   sewn jacket'+s)
                assert shell['largest seam error mm']<.05
                for live in [False,True]:
                    coat=Shape(shell,live=live,exterior=live)
                    bad+=len(coat.intersects(detail=True))
                    bad+=len(coat.intersects(tee,detail=True))
                    del coat
                continue
            arm=Shape(first('Sleeve   /   set-in'+s),False)
            body=Shape(first('Front   /   jersey'+s),False)
            rear=Shape(first('Back   /   jersey'+s),False)
            for part in [arm,body,rear]:
                bad+=len(part.intersects())
            inn=body.intersects(tee)
            bad+=len(inn)
            del arm,body,rear
        del tee
        print('JACKET done',flush=True)
    if legs:
        p=Shape(first('Trousers   /   continuous'))
        bad+=len(p.intersects(detail=True))
        print('PANTS done',flush=True)
    if legs and garment and gloves and any(o.name.startswith('Loafer') for o in bpy.context.scene.objects):
        bad+=contacts()
    print('CLEARANCE RESULT',bad,flush=True)
    return bad
if __name__=='__main__':
    sc=bpy.context.scene
    if 'Fit' not in sc:
        from standing import construct
        from proportions import head_size,Fit
        construct(sc,'jtg')
        head_size(sc,.946)
        Fit(sc).set('B')
    bpy.context.view_layer.update()
    if inspect():raise RuntimeError('Review the clearance report')
