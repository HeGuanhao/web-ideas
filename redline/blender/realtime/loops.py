"""Adaptive quad cage for the face, traced to the original animation loops.

The two applied subdivision levels are folded back *without* fitting a
different head. A parent can be split once or twice. Children use exactly
the sculpt's edge/midpoint IDs. Neighbours share boundary split points.
"""
from common import *

def nets(data):
    # Recover both diagonals of a Blender quad from its two loop triangles.
    t=data['t'].reshape(-1,4,4,6)
    uv=data['uv'].reshape(*t.shape,2)
    corners=[0,1,4,5]
    grid=np.full((len(t),5,5),-1,'i')
    grain=np.zeros((*grid.shape,2),'f')
    for a,(y,x) in enumerate([(0,0),(0,1),(1,1),(1,0)]):
        for b,(i,j) in enumerate([(0,0),(0,1),(1,1),(1,0)]):
            for k,(v,u) in zip(corners,[(0,0),(0,1),(1,1),(1,0)]):
                r,c=y*2+i+v,x*2+j+u
                assert np.all((grid[:,r,c]<0)|(grid[:,r,c]==t[:,a,b,k]))
                grid[:,r,c]=t[:,a,b,k]
                grain[:,r,c]=uv[:,a,b,k]
    base=np.load(CODE.parent/'portrait'/'foundation.npz')['f']
    assert np.array_equal(base,grid[:,[0,0,4,4],[0,4,4,0]])
    return grid,grain

def ids(step):
    return [np.s_[:,v:v+step+1:step//2 if step>1 else 1,u:u+step+1:step//2 if step>1 else 1]
            for v in range(0,4,step) for u in range(0,4,step)]

def deviation(p,n,grid):
    c=grid[:,[0,0,2,2],[0,2,2,0]]
    m=grid[:,[0,1,2,1],[1,2,1,0]]
    centre=grid[:,1,1]
    # Distance to the chord in the local normal direction, with a small
    # penalty for long edges under deformation. Ignore tangential slide.
    a=p[c];b=np.roll(a,-1,axis=1)
    e=abs(dot(.5*(a+b)-p[m],n[m]))
    f=abs(dot(a.mean(1)-p[centre],n[centre]))
    return np.maximum(e.max(1),f)

def decisions(data,net):
    import eyelids
    p=head_frame(data['p'])
    x,d,h=p.T
    a,b=eyelids.measure(abs(x),np.sign(x))
    margin=np.minimum(abs(a-h),abs(b-h))
    outer=(abs(x)>=13)&(abs(x)<46.4)&(d>75.)
    blink=np.load(WORK/'probe/0-89.npy')
    blink_n=vnorm(blink,data['t'])
    ref=np.load(WORK/'window-track.npy')[89-FIRST,4]
    blink=(blink-ref[:3,3])@ref[:3,:3]
    blink_n=blink_n@ref[:3,:3]
    n=data['n']@np.load(SOURCE/'bind.npy')[4,:3,:3]
    v=load(BIND[0])
    orbit=outer*ease(margin,5.1,.9)
    lip=np.clip(v['Lip mask']*1.9,0,1)
    near=ease(d,15.,77.)*ease(h,145.,97.)*ease(h,-65.,0.)
    importance=(1.+.87*near+1.7*lip+3.6*orbit)
    levels=[]
    for step in [4,2]:
        split=[]
        for loc in ids(step):
            g=net[loc]
            err=np.maximum(deviation(p,n,g),deviation(blink,blink_n,g))
            vtx=g[:,1,1]
            score=err*importance[vtx]
            rim=outer[vtx]&(margin[vtx]<(.44 if step==4 else .11))
            punctum=(abs(abs(x[vtx])-18.25)<1.2)&(abs(h[vtx]-16.3)<2.75)&(d[vtx]>86.)
            split.append((score>(.35 if step==4 else .32))|rim|punctum)
        levels.append(np.array(split))
    levels[0][0]|=levels[1].any(0)
    return levels

def face(data):
    net,grain=nets(data)
    levels=decisions(data,net)
    # A conservative diffusion across cells prevents 4:1 T-junctions.
    mark=np.zeros(len(data['p']),bool)
    for flag,loc in zip(levels[1],ids(2)):
        mark[net[loc][flag].ravel()]=True
    levels[0][0]|=mark[net].any((1,2))
    tiles=[]
    for step in (4,2,1):
        for j,loc in enumerate(ids(step)):
            if step==4:take=~levels[0][0]
            elif step==2:take=levels[0][0]&~levels[1][j]
            else:take=levels[1][(j//8)*2+(j%4)//2]
            if not take.any():continue
            tiles.append((net[loc][take],grain[loc][take]))
    # Mark retained points. At a coarse/fine transition fill a fan around
    # the existing sculpt centre. Everywhere else keep the original loops.
    used=np.zeros(len(data['p']),bool)
    for g,_ in tiles:used[g[:,[0,0,-1,-1],[0,-1,-1,0]]]=True
    out=[];st=[];quads=[]
    for g,uv in tiles:
        v,u=[0,0,-1,-1],[0,-1,-1,0]
        cross=np.zeros(len(g),bool) if g.shape[1]==2 else np.any(used[g[:,[0,1,2,1],[1,2,1,0]]],1)
        c=g[~cross][:,v,u]
        quads.append(c)
        a=uv[~cross][:,v,u]
        # Use the shorter diagonal for distorted quads.
        p=data['p'][c]
        turn=length(p[:,0]-p[:,2])>length(p[:,1]-p[:,3])
        # At the tear duct, also require the UV diagonal to stay inside the island.
        uvec=np.roll(a,-1,axis=1)-a
        vvec=np.roll(uvec,-1,axis=1)
        det=uvec[...,0]*vvec[...,1]-uvec[...,1]*vvec[...,0]
        turn[np.min(det[:,[1,3]],axis=1)<=0]=False
        turn[np.min(det[:,[0,2]],axis=1)<=0]=True
        idx=np.array([[0,1,2],[0,2,3]],'i')
        c=c.copy();a=a.copy()
        c[turn]=np.roll(c[turn],1,axis=1);a[turn]=np.roll(a[turn],1,axis=1)
        out.append(c[:,idx].reshape(-1,3));st.append(a[:,idx].reshape(-1,3,2))
        if not cross.any():continue
        g=g[cross];uv=uv[cross]
        for j in range(4):
            first=(v[j],u[j]);last=(v[(j+1)%4],u[(j+1)%4]);mid=([0,1,2,1][j],[1,2,1,0][j])
            h=used[g[:,mid[0],mid[1]]]
            for mask,x,y in [(~h,first,last),(h,first,mid),(h,mid,last)]:
                rows=[x[0],y[0],1];cols=[x[1],y[1],1]
                out.append(g[mask][:,rows,cols]);st.append(uv[mask][:,rows,cols])
    t=np.vstack(out);uv=np.vstack(st)
    np.save(RT/'head-quad-source.npy',np.vstack(quads))
    edges,n=np.unique(np.sort(t[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0,return_counts=True)
    assert np.all(n==2),np.unique(n,return_counts=True)
    log('Face',len(np.unique(t)),'anchors',sum(map(len,quads)),'quads,',len(t),'triangles')
    return t,uv

if __name__=='__main__':
    v=raw(0)
    t,u=face(v)
    a,b,c=u.transpose(1,0,2)
    cross=(b-a)[:,0]*(c-a)[:,1]-(c-a)[:,0]*(b-a)[:,1]
    log('UV',int(np.sum(cross<0)),int(np.sum(cross==0)),cross.sum()/2)
