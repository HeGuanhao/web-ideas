"""Loaded left shoulder. Finish the knitted crown on the seated garment.

The shoulder braid goes on after the body has settled. Build a common
centre path first, then lay out both parallel strips by *surface* distance.
The guide, including its side offsets, lives entirely in driver space.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d as blur
from reference import TMP,entries,load
from sleeve import unit,ease,bell
from support import pad

# Travelling from the neck to the loaded left elbow. Height increases
# downwards. A shallow plane rests across the acromion, then there is a
# longer convex turn over the flexor before the compressed elbow.
CUT=np.array([
 (78,-149.,105.,-143.,105.),(110,-147.,110.,-138.,94.),
 (153,-139.,117.1,-129.,90.),(194,-127.,124.4,-117.,86.),
 (221,-117.,129.1,-109.,83.),(253,-102.,134.8,-99.,79.),
 (280,-90.,140.3,-90.,74.),(309,-77.,149.7,-81.,68.),
 (332,-66.,162.2,-73.,59.),(356,-60.,179.2,-65.,55.),
 (384,-54.,201.6,-55.,53.),(410,-47.,218.,-47.,50.),
 (433,-42.,222.6,-38.,49.),(458,-22.,232.,-15.,46.)])
CROWN=CubicSpline(CUT[:,0],CUT[:,1:],bc_type='natural')

def settle(p,pat):
    x,d,h=p.T
    y,z,axis,r=CROWN(np.clip(x,74.,460.)).T
    # Build the entire sleeve mantle under the braid. Carry volume through
    # the arm instead of letting a dart run through the head of the biceps.
    t=d-y
    muscle=bell((x-326.)/55.)*ease(x,211.,272.)*ease(x,391.,365.)
    outer=ease(-t,3.,53.)
    q=p.copy()
    q[:,1]+=muscle*(7.7*ease(t,0.,57.)-11.3*outer)*ease(h,301.,250.)*ease(d,-215.,-116.)
    # Spread the biceps load over the *upper* part of the sleeve as well.
    q[:,2]-=muscle*(10.5+2.57*outer)*ease(h,267.,163.)*ease(abs(t),86.,23.)
    u=q[:,1]-y
    Z=z+u*u*.5/r+.00000038*u**4
    opacity=ease(x,95.,132.)*ease(x,408.,357.)*ease(abs(u),67.,29.)
    reachable=ease(q[:,2]-z,49.,14.)*ease(q[:,2]-Z,-29.,-9.)
    q[:,2]+=(Z-q[:,2])*opacity*reachable*.991
    # Spread the under-sleeve volume. Remove any stress fan left in the
    # relaxed part of the pattern, but retain the gathers in the armpit
    # and at the elbow itself.
    ids=np.flatnonzero((pat['group_Sleeve']>.5)&(pat['group_Armscye']<.5)).reshape(200,-1)
    Q=q[ids]
    j=np.arange(1.,201.)[:,None]
    a=2.*np.pi*np.arange(Q.shape[1])[None,:]/Q.shape[1]
    smooth=ease(j,14.,31.)*ease(j,87.,61.)*ease(np.cos(a-.55),-.26,.66)
    A=blur(Q,6.35,axis=0)
    Q+=.92*smooth[:,:,None]*(A-Q)
    # Carry the rounded flexor into the narrow inner elbow. While the
    # underside can form a tuck, the two tapes bridge its upper lip.
    T=ease(np.cos(a-.18),.39,.89)
    area=T*ease(j,60.,76.)*ease(j,150.,122.)
    Q+=area[:,:,None]*(blur(Q,7.72,axis=0)-Q)
    # Broaden the outside of the muscle from the yoke towards the elbow.
    Q[:,:,1]-=6.55*bell((j-57.)/19.)*ease(np.cos(a+.36),-.4,.9)
    Q[:,:,2]-=2.42*bell((j-61.)/19.)*ease(np.cos(a-.12),.07,.94)
    radius=Q-Q.mean(1,keepdims=True)
    Q+=unit(radius)*(4.3*bell((j-54.)/21.)*ease(np.cos(a-.56),.19,.94))[:,:,None]
    # Ease the excess at the wrist into the ribbing. Keep a tuck in the
    # shell, but reduce the high, concertina folds beneath the sewn braid.
    roll=T*ease(j,128.,147.)*ease(j,194.,174.)
    Q+=.71*roll[:,:,None]*(blur(Q,3.26,axis=0)-Q)
    # One short draw above the door. It finishes before it reaches either
    # stripe. A slight break here shows the compression inside the bend.
    tuck=bell((j-85.-9.3*np.sin(a-.84))/4.74)*bell((a-1.11)/.438)
    Q-=unit(radius)*(tuck*4.86)[:,:,None]
    q[ids]=Q
    # Fair the shoulder-cap join in the welded surface. Keep both the
    # collar perimeter and the original armscye stitch line in place.
    from scipy.sparse import coo_matrix,diags
    tri=pat['tri']
    i=tri.ravel();k=np.roll(tri,1,axis=1).ravel()
    M=coo_matrix((np.ones(len(i)),(i,k)),shape=(len(p),len(p))).tocsr()
    M=M+M.T
    M=diags(1./np.maximum(M.sum(axis=1).A1,1.))@M
    fade=ease(x,118.,167.)*ease(x,350.,281.)*ease(h,256.,175.)
    active=fade>.0001
    local=M[active]
    for _ in range(44):
        q[active]+=(local@q-q[active])*(.57*fade[active,None])
    # Keep the crown on the common tangent at the welded edge. A local
    # mesh average on the two dissimilar panels alone can dent the tape.
    x1,d1,h1=q.T
    c0,z0,ac,r0=CROWN(np.clip(x1,74.,438.)).T
    t=d1-c0
    T=z0+t*t*.5/r0+.00000038*t**4
    crown=ease(x1,99.,134.)*ease(x1,329.,267.)*ease(abs(t),58.,30.)
    w=crown*ease(h1-z0,44.,19.)*ease(h1-T,-24.,-8.)
    q[:,2]+=(T-h1)*w
    pad(q,'back',ease(-d,153.,196.)*ease(x,160.,223.)*ease(x,307.,273.)*ease(h,112.,160.)*ease(h,356.,239.),1.03,2.38)
    return q

def steering(raw,pat):
    q=raw.copy()
    ids=np.flatnonzero((pat['group_Sleeve']>.5)&(pat['group_Armscye']<.5)).reshape(200,-1)
    Q=q[ids]
    j=np.arange(1.,201.)[:,None]
    a=2.*np.pi*np.arange(Q.shape[1])[None,:]/Q.shape[1]
    # The inner braid used to travel through a pocket of compressed
    # fabric at the right elbow. Use the outside radius of the folded
    # sleeve. The loose tuck is allowed to continue inside the elbow.
    area=ease(np.cos(a-.21),.42,.893)*ease(j,51.,76.)*ease(j,139.,113.)
    Q+=area[:,:,None]*(blur(Q,7.34,axis=0)-Q)
    q[ids]=Q
    return q

def recut(objects,get,write,tag):
    import point_cloud_utils as pc
    name='sewn jacket'+tag
    shell=next(e for e in objects if name in e['name'])
    raw=get(shell)
    pat=load(shell)
    t=pat['tri'].astype('i')
    out=settle(raw,pat) if tag=='.L' else steering(raw,pat)
    write(shell,out)
    # Transport only the bonded threads here. The cotton tapes are recut
    # across the crown after this step.
    for e in objects:
        if e['group']!=8 or tag not in e['name']:continue
        if not any(m in e['name'] for m in ('armhole','Armscye','underarm','sleeve.','side seam')):continue
        q=get(e)
        _,f,b=pc.closest_points_on_mesh(np.ascontiguousarray(q),raw,t)
        write(e,q+np.sum((out-raw)[t[f]]*b[:,:,None],axis=1))
    normal=pc.estimate_mesh_vertex_normals(out,t,weighting_type='area')
    def project(P):
        shape=P.shape
        _,f,b=pc.closest_points_on_mesh(np.ascontiguousarray(P.reshape(-1,3)),out,t)
        def at(q):return np.sum(q[t[f]]*b[:,:,None],axis=1).reshape(shape)
        return at(out),unit(at(normal))

    strips=[e for e in objects if 'racing line'+tag in e['name'] and e['kind']=='MESH']
    old=[get(e).reshape(-1,9,3) for e in strips]
    centre=(old[0][:,4]+old[1][:,4])*.5
    num=len(centre)
    j=np.arange(num,dtype=float)
    # March the yoke by length with an uninterrupted tangent through
    # the panel boundary. Merge onto the existing forearm past the elbow.
    x=blur(centre[:,0],7.8,mode='nearest')
    y,z,axis,r=CROWN(np.clip(x,90.,445.)).T
    guide=np.column_stack((x,axis,z+(axis-y)**2*.5/r))
    k=ease(j,1.,21.)*ease(j,166.,130.)
    path=centre+k[:,None]*(guide-centre) if tag=='.L' else centre.copy()
    path=blur(path,5.96,axis=0,mode='nearest')
    bend=ease(j,100.,132.)*ease(j,208.,167.)
    path+=bend[:,None]*(blur(path,11.,axis=0)-path)
    if tag=='.R':
        path[:,0]-=5.65*bell((j-153.)/17.)
        path[:,2]+=6.54*bell((j-152.)/15.8)
    path,nn=project(path)
    advance=unit(np.gradient(blur(path,4.75,axis=0),axis=0))
    side=unit(np.cross(advance,unit(blur(nn,3.66,axis=0))))
    if np.median(np.sum((old[0][:,4]-old[1][:,4])*side,axis=1))<0.:side=-side
    u=np.linspace(-1.,1.,9)
    for i,(e,prior) in enumerate(zip(strips,old)):
        s=np.sign(np.median(np.sum((prior[:,-1]-prior[:,0])*side,axis=1)))
        offsets=(1.-2.*i)*10.59+u*s*5.33
        span=np.broadcast_to(offsets,(num,9)).copy()
        for _ in range(3):
            edge,n=project(path[:,None,:]+span[:,:,None]*side[:,None,:])
            d=(np.linalg.norm(edge-path[:,None,:],axis=2)*np.sign(span))
            span+=np.clip(offsets-d,-1.6,1.6)
        lift=.54+.196*(1.-u**4)
        row=edge+n*lift[None,:,None]
        goal=ease(j,0.,14.)*ease(j,211.,172.)
        row=prior+(row-prior)*goal[:,None,None]
        # Project the transition rows independently, avoiding a straight
        # chord through the sleeve. The two original sewn ends stay put.
        surf,n=project(row)
        target=surf+n*lift[None,:,None]
        tie=ease(j,5.,15.)*ease(j,237.,229.)
        row+=tie[:,None,None]*(target-row)
        write(e,row.reshape(-1,3))
        # Keep the spacing and arc position of the running stitches.
        from scipy.spatial import cKDTree
        for z in [1,2]:
            thread=objects[int(e['key'])+z]
            p=get(thread)
            order=1 if z==1 else -2
            seam=prior[:,order]
            new=row[:,order]+n[:,order]*.139
            mid=(seam[1:]+seam[:-1])*.5
            f=cKDTree(mid).query(p)[1]
            step=seam[f+1]-seam[f]
            r=np.sum((p-seam[f])*step,axis=1)/np.maximum(1.e-7,np.sum(step*step,axis=1))
            r=np.clip(r,-.31,1.31)
            v=new[f]+r[:,None]*(new[f+1]-new[f])
            follow=ease(f+r,0.,13.)*ease(f+r,239.,230.)
            write(thread,p+follow[:,None]*(v-p))

def finish(objects,source=None):
    def get(e):return np.load((source or TMP/'posed')/(e['key']+'.npy')).astype(float)
    def write(e,v):np.save(TMP/'posed'/(e['key']+'.npy'),v.astype('f'))
    for side in ('.L','.R'):recut(objects,get,write,side)
if __name__=='__main__':
    import sys
    objects=entries()
    finish(objects,Path(sys.argv[1]) if len(sys.argv)>1 else None)
    from weft import bake
    bake(objects)
