"""Transfer short-range ambient occlusion from high geometry, not a beauty pass.
The door, other side of the sill and moving eyelashes never leave a dark shadow
baked into a finger or an eyeball.
"""
from common import *
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh

def cast(scene,p,n,t,reach,push,samples):
    normal=unit(n).astype('f')
    side=unit(np.cross(normal,np.eye(3,dtype='f')[np.argmin(abs(normal),axis=1)]))
    up=np.cross(normal,side)
    start=(p+normal*push).astype('f')
    rng=np.random.default_rng(498)
    phi=rng.random(len(p)).astype('f')*6.283185
    darkness=np.zeros(len(p))
    for i in range(samples):
        h=math.sqrt((i+.5)/samples)
        tangent=np.cos(phi)[:,None]*side+np.sin(phi)[:,None]*up
        rays=normal*h+tangent*math.sqrt(1.-h*h)
        phi+=2.39996323
        dist=scene.run(start,rays.astype('f'),query='DISTANCE')
        darkness+=np.maximum(1.-dist/reach,0.)**1.35
    ao=1.-darkness/samples
    a=t.ravel();b=t[:,[1,2,0]].ravel()
    w=np.maximum(dot(normal[a],normal[b]),.0)**3+.005
    denom=np.bincount(a,weights=w,minlength=len(p))
    for _ in range(2):
        ao=.55*ao+.45*(np.bincount(a,weights=ao[b]*w,minlength=len(p))+.035*ao)/(denom+.035)
    return np.clip(ao,0,1)

def run():
    scene=rtcore_scene.EmbreeScene()
    objects=[]
    ids=list_cages()
    for i in ids:
        if str(cage(i)['kind']) in ('cornea','optics','hoop','lashes','brow','lid','tear','ribbon','links','welt','piping','gusset'):continue
        d=raw(i)
        objects.append(TriangleMesh(scene,d['p'].astype('f'),d['t'].astype('i')))
    for i in ids:
        d=cage(i);k=str(d['kind'])
        p=d['p'];n=d['n']
        if k in ('iris','tear','optics','cornea','lashline','brow','lashes','lid'):ao=np.ones(len(p))
        else:
            length,push,spp=28.,.22,24
            if i==0:length,push,spp=28.,.21,84
            elif k in ('locks','roots'):length,push,spp=18.,1.56,18
            elif k in ('nappa','grip','belt','gusset','welt'):length,push,spp=15.,.23,46
            elif k in ('twill','ribbon','vest','jersey','stand','rib'):length,push,spp=57.,.84,43
            ao=cast(scene,p,n,d['t'],length,push,spp)
        np.save(LAB/f'ao-{i}.npy',ao.astype('f'))
        if i in (0,45,108,208,242):log(i,'AO',np.percentile(ao,[10,35,50,75,90]).round(3))
if __name__=='__main__':run()
