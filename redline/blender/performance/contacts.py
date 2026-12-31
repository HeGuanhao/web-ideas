"""Level-2 self-contact and exterior-clearance diagnostics for the posed arm."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'study'))
from meshkit import *
from verify import only,build_tree,enter,quad_surface
from collections import defaultdict

def test():
    _,car,fitting,_=list(bpy.data.scenes)[:4]
    enter(car)
    inv=car.objects['Driver   /   Torso'].matrix_world.inverted()
    dg=enter(fitting)
    def vecs(points):
        x=np.asarray([local(p) for p in points])
        if len(x)==0:return '-'
        return [list(map(lambda v:round(float(v),2),f(x,axis=0))) for f in (np.min,np.max)]
    qty=0
    driver=only(fitting.collection.children,'10   Study')
    studies={}
    for o in driver.all_objects:
        if o.type!='MESH' or not o.name.startswith(('Jacket  /','Forearm + cuff','Glove  /','Cuff binding','Elbow seam','Raglan welt','Sleeve stud','Jean','Pants','Shoe','Belt')):
            continue
        m=o.evaluated_get(dg).data
        st=build_tree(m,o.matrix_world)
        v=[o.matrix_world@p.co for p in m.vertices]
        studies[o.name]=(st,m,v)
        indices=[(i,j) for i,j in st.overlap(st) if i<j and set(m.polygons[i].vertices).isdisjoint(m.polygons[j].vertices)]
        if indices:
            print('QC SELF',o.name,len(indices),vecs([p for i,j in indices for p in [m.polygons[i].center,m.polygons[j].center]]))
            qty+=1
    print('QC',len(studies),'surfaces;',qty,'objects with crossings')
    if not any('fitted' in n for n in studies):return
    body=only(car.collection.children,'80  ')
    geom={}
    trim=only(car.collection.children,'82   ')
    for ob in [*body.all_objects,*trim.all_objects]:
        if ob.type!='MESH':continue
        mat=inv@ob.matrix_world
        pts=[mat@V(x) for x in ob.bound_box]
        bb=np.asarray(pts)
        mn,mx=bb.min(axis=0),bb.max(axis=0)
        if np.any(mn>[.645,.31,.24]) or np.any(mx<[-.35,-1.13,-1.15]):continue
        geom[ob.name]=(build_tree(ob.data,mat),mn,mx)
    for name,(st,m,v) in studies.items():
        if not name.startswith(('Jacket','Forearm','Cuff binding','Glove  /','Elbow seam.L','Sleeve stud','Pants','Shoe')):continue
        other=defaultdict(list)
        nearest=[]
        for n,(bvh,mn,mx) in geom.items():
            pairs=st.overlap(bvh)
            if pairs:
                h=[m.polygons[i].center for i,j in pairs]
                other[n]+=h
            if not n.startswith('Cabin') and name.startswith(('Jacket','Forearm','Glove  /  fitted')) and mx[0]>.34 and mn[1]<.2 and mx[1]>-.45 and mx[2]>-.45 and mn[2]<-.25:
                q=np.array(v)
                q=q[(q[:,0]>.30)&np.all((q<=mx+.02)&(q>=mn-.02),axis=1)]
                if len(q):
                    d=min((bvh.find_nearest(p)[3],i) for i,p in enumerate(q))
                    nearest.append((round(d[0]*1000,2),n,tuple(round(z,2) for z in local(q[d[1]]))))
            if name.startswith(('Jacket','Pants  /  seated','Shoe  /  rubber')) and n.startswith(('Cabin • Oxblood','Cabin • Satin nickel','Cabin • Black rubber')):
                q=np.array(v)
                q=q[np.all((q<=mx+.03)&(q>=mn-.03),axis=1)]
                if len(q):
                    d=min((bvh.find_nearest(p)[3],i) for i,p in enumerate(q))
                    if d[0]<.033:print('FIT NEAR',name,n,round(d[0]*1000,2),tuple(round(z,2) for z in local(q[d[1]])))
        for n,pts in other.items():
            print('QC CAR',name,'vs',n,len(pts),vecs(pts))
        if nearest:print('FIT',name,*sorted(nearest)[:2])
    for k,(a,m,v) in studies.items():
        if 'fitted leather.L' not in k:continue
        for n,(b,_,_) in studies.items():
            if n.startswith(('Forearm','Cuff binding','Sleeve stud','Jacket')):
                pairs=a.overlap(b)
                if pairs:
                    print('QC SLEEVE',k,n,len(pairs),vecs([m.polygons[i].center for i,j in pairs]))
if __name__=='__main__':test()
