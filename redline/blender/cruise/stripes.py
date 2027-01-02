"""Cut parallel tapes *on* the fitted surface, with fitted raised seam thread."""
from tailoring import *
def trace(i):
    jacket=get(108+i);t=load(BIND[108+i])['tri'].astype('i')
    n=pc.estimate_mesh_vertex_normals(jacket,t,weighting_type='area')
    def project(q):
        _,f,b=pc.closest_points_on_mesh(np.ascontiguousarray(q.reshape(-1,3)),jacket,t)
        def pick(mat):return np.sum(mat[t[f]]*b[:,:,None],1).reshape(q.shape)
        return pick(jacket),unit(pick(n))
    pair=[123,126] if i==0 else [110,113]
    prior=[get(idx).reshape(-1,9,3) for idx in pair]
    line=(prior[0][:,4]+prior[1][:,4])*.5
    j=np.arange(len(line))
    step=length(np.diff(line,axis=0))
    u=np.r_[0.,np.cumsum(step)]
    def fair(l,s):
        pad=32
        a=np.arange(pad,0,-1)[:,None]
        v=np.vstack([l[:1]+a*(l[0]-l[4])*.25,l,l[-1:]+a[::-1]*(l[-1]-l[-5])*.25])
        return blur(v,s,axis=0)[pad:-pad]
    path=fair(line,7.8)
    path+=((1.-ease(j,119.,165.))*ease(j,9.,37.))[:,None]*(fair(path,8.25)-path)
    if i==0:
        # Align the two lanes over the flat of the shoulder, then let
        # them turn once as the upper arm runs towards the door.
        N=project(path)[1];tangent=unit(np.gradient(path,axis=0))
        toward=unit(np.cross(N,tangent))
        if np.mean(toward[69:104,1])<0.:toward*=-1.
        balance=11.53*bell((j-84.)/37.)-12.3*bell((j-148.)/32.)
        path+=toward*(balance*ease(j,21.,66.))[:,None]
        path=mix(path,fair(path,12.),ease(j,8.,48.)*ease(j,150.,103.))
        path=mix(path,fair(path,6.8),ease(j,104.,133.)*ease(j,195.,159.))
    path,normal=project(path)
    path,normal=project(mix(path,line,ease(j,238.,251.)))
    along=unit(np.gradient(fair(path,3.1),axis=0))
    side=unit(np.cross(along,unit(fair(normal,2.93))))
    if np.median(dot(prior[0][:,4]-prior[1][:,4],side))<0:side*=-1.
    # No repeated samples even on a compressed dart.
    w=np.linspace(-1.,1.,9)
    for a,(idx,old) in enumerate(zip(pair,prior)):
        s=np.sign(np.median(dot(old[:,-1]-old[:,0],side)))
        off=(1.-2.*a)*11.4+s*w*5.9
        grid=np.broadcast_to(off,(len(path),9)).copy()
        for _ in range(4):
            base,N=project(path[:,None,:]+grid[...,None]*side[:,None,:])
            gap=length(base-path[:,None,:])*np.sign(grid)
            grid+=np.clip(off-gap,-2.1,2.1)
        ends=ease(j,236.,251.)[:,None]+ease(j,8.,1.)[:,None]
        base,N=project(mix(base,old,ends))
        q=base+N*(.75+.23*(1.-w**4))[None,:,None]
        dump(idx,q.reshape(-1,3))
        for z in (1,2):
            thread=get(idx+z)
            k=1 if z==1 else -2
            old_line=old[:,k]
            new=q[:,k]+N[:,k]*.136
            j0=cKDTree((old_line[:-1]+old_line[1:])*.5).query(thread)[1]
            direction=old_line[j0+1]-old_line[j0]
            u0=dot(thread-old_line[j0],direction)/np.maximum(dot(direction,direction),1.e-8)
            out=mix(new[j0],new[j0+1],np.clip(u0,-.27,1.27))
            dump(idx+z,out)
if __name__=='__main__':
    for i in (0,1):trace(i)
