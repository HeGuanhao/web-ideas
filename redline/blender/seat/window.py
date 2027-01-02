"""Sample the visible solid angle of the side window on the carrier meshes.
Transfer only occlusion. Key and fill radiance, normals and skin response are
still evaluated per pixel at the current head orientation in the browser.
"""
import numpy as np
from reference import neck_weight
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh

def transfer(groups,log):
    scene=rtcore_scene.EmbreeScene()
    keep=[]
    for name in ('skin','eye','lid','acetate','nickel','root','mantle','rib','knit'):
        if name in groups:
            g=groups[name]
            keep.append(TriangleMesh(scene,g['p'].astype('f'),g['t'].astype('i')))
    # Two elevations by eight azimuths span a full orbit, including turns
    # away from the side window. Project into the rest frame of the skull.
    az=np.tile(np.radians(np.arange(6,119,16)),2)
    el=np.repeat(np.radians([17.,50.]),8)
    cards=np.column_stack([np.cos(el)*np.sin(az),np.cos(el)*np.cos(az),-np.sin(el)])
    total=1440
    i=np.arange(total)
    height=.999-(i+.5)/total*1.295
    phi=i*2.399963229728653
    d=np.sqrt(1-height**2)
    directions=np.column_stack([np.sin(phi)*d,np.cos(phi)*d,-height]).astype('f')
    # 20 degree falloff. Normalize against an unoccluded, equally tilted
    # plane so grazing facets do not receive a second cosine factor.
    weight=np.exp((directions@cards.T-1.)*13.76)
    weight[weight<.008]=0
    weight=weight.astype('f')
    for name in ('skin','eye'):
        m=groups[name]
        n=m['n'].astype('f')
        p=(m['p']+n*.108).astype('f')
        ambient=np.zeros((len(p),16),'f')
        dark=np.zeros_like(ambient)
        for a in range(0,total,48):
            rays=directions[a:a+48]
            proj=np.maximum(n@rays.T,0.)
            batch=weight[a:a+48]
            ambient+=proj@batch
            for j,r in enumerate(rays):
                if not np.any(batch[j]):continue
                ids=np.flatnonzero(proj[:,j]>.0)
                # One parallel ray per point, no view dependent screen samples.
                dist=scene.run(p[ids],np.broadcast_to(r,(len(ids),3)).copy(),query='DISTANCE')
                proj[ids,j]*=np.clip(1.-dist/213.,0.,1.)
            dark+=proj@batch
        x=1.-dark/(ambient+.065)
        # Diffuse only across adjacent faces. Keep the two eyelid margins
        # separate so a glint from the lower lid never reaches the upper.
        a=m['t'].ravel()
        b=m['t'][:,[1,2,0]].ravel()
        w=np.maximum(np.sum(n[a]*n[b],axis=1),.0)**5
        w*=np.exp(-np.sum((p[a]-p[b])**2,axis=1)*.127)
        den=np.maximum(.01,np.bincount(a,w,minlength=len(p))+np.bincount(b,w,minlength=len(p)))
        for _ in range(2):
            for j in range(16):
                diff=(x[b,j]-x[a,j])*w
                x[:,j]+=.59*(np.bincount(a,diff,minlength=len(p))-np.bincount(b,diff,minlength=len(p)))/den
        m['window']=np.rint(255.*np.clip(x,0,1)).astype('B')
        log('window',name,len(p),np.percentile(x,[5,25,50,75,95]).round(3))


def jaw_field(groups,pivot,recline,log):
    """Visibility under a moving chin, sampled on the *deforming* throat.

    Four turns and two inclinations, two different incident fields each.
    Skip the upper head. Everything above the ear uses rigid transfer.
    """
    def smooth(x,a,b):
        u=np.clip((x-a)/(b-a),0.,1.)
        return u*u*(3.-2.*u)
    def turn(v,angles):
        c0,c1,c2=np.cos(angles).T
        s0,s1,s2=np.sin(angles).T
        x,y,z=v.T
        y,z=c1*y-s1*z,s1*y+c1*z
        x,z=c2*x+s2*z,c2*z-s2*x
        return np.column_stack([c0*x+s0*y,c0*y-s0*x,z])
    m=groups['skin']
    orig=m['p']
    b=orig-recline
    w=neck_weight(orig)
    indices=np.flatnonzero(b[:,2]>30.)
    count=568
    i=np.arange(count)
    phi=i*2.39996322972865
    level=1.-(i+.5)*(2./count)
    r=np.sqrt(1.-level*level)
    rays=np.column_stack([np.sin(phi)*r,np.cos(phi)*r,-level]).astype('f')
    side=np.array([.961,.135,-.638])
    side/=np.linalg.norm(side)
    window=np.exp((rays@side-1.)*15.)
    sky=.56+.35*level+.16*rays[:,1]
    samples=np.column_stack([window,sky])
    result=np.ones((len(orig),16),'f')
    for i in range(8):
        yaw=np.radians(26.*(i%4)-23.)
        nod=np.radians(-7.8 if i<4 else 9.)
        bank=.12*smooth(yaw,0.,.91)
        angles=w[:,None]*[yaw,nod,bank]
        points=turn(orig-pivot,angles)+pivot
        # The inverse transpose accounts for twist between the collar and ear.
        J=[]
        for axis in np.eye(3):
            v=neck_weight(orig+.0005*axis)
            J.append((turn(orig+.0005*axis-pivot,v[:,None]*[yaw,nod,bank])+pivot-points)*2000.)
        mat=np.stack(J,axis=1)[indices]
        normals=np.linalg.solve(mat,m['n'][indices,:,None])[:,:,0]
        normals/=np.linalg.norm(normals,axis=1,keepdims=True)
        scene=rtcore_scene.EmbreeScene()
        keep=[TriangleMesh(scene,points.astype('f'),m['t'].astype('i'))]
        for name in ('mantle','root','rib','knit'):
            g=groups[name]
            v=g['p']
            if name in ('root','mantle'):v=pivot+turn(v-pivot,np.array([yaw,nod,bank]))
            keep.append(TriangleMesh(scene,v.astype('f'),g['t'].astype('i')))
        origin=(points[indices]+normals*.19).astype('f')
        weights=np.maximum(normals@rays.T,0.)
        total=weights@samples
        for j,d in enumerate(rays):
            ok=np.flatnonzero(weights[:,j]>.0)
            if not len(ok):continue
            dist=scene.run(origin[ok],np.broadcast_to(d,(len(ok),3)).copy(),query='DISTANCE')
            weights[ok,j]*=smooth(dist,10.,196.)
        visibility=(weights@samples+.013)/(total+.013)
        result[indices,i]=visibility[:,0]
        result[indices,i+8]=visibility[:,1]
    a=m['t'].ravel()
    b=m['t'][:,[1,2,0]].ravel()
    wt=np.clip(np.sum(m['n'][a]*m['n'][b],axis=1),0.,1.)**4
    wt*=np.exp(-np.sum((orig[a]-orig[b])**2,axis=1)*.037)
    den=np.maximum(.01,np.bincount(a,wt,minlength=len(orig))+np.bincount(b,wt,minlength=len(orig)))
    for _ in range(2):
        for j in range(16):
            diff=(result[b,j]-result[a,j])*wt
            result[:,j]+=.64*(np.bincount(a,diff,minlength=len(orig))-np.bincount(b,diff,minlength=len(orig)))/den
    m['jaw']=np.rint(255.*np.clip(result,0,1)).astype('B')
    log('jaw field',len(indices),np.percentile(result[indices],[5,50,95]).round(3))
