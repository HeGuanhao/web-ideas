"""Sample the actual B2 groom, not a replacement hairstyle.

An optical-density field covers all 90k source splines. Tapered hair strips
follow selected curves through their real 3D bend. A separate thin pass
recovers individual fringe, parting, sideburn and nape ends.
"""
from common import *
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from PIL import Image
from functools import lru_cache

ORIGIN=np.array([-164.,-192.,-187.])
CELL=2.55
SIZE=(132,143,139)
def grid(p):return (p-ORIGIN)/CELL
def texture():
    # Eight independent families of fibres in a single mipmapped atlas.
    rng=np.random.default_rng(53863)
    h=1024
    v=np.linspace(0.,1.,h)[:,None];u=np.linspace(-1.,1.,128)[None,:]
    banks=[]
    for col in range(8):
        c=np.zeros((h,128));total=np.zeros_like(c)
        x0=np.linspace(-.948,.948,49)
        for start in x0:
            lean=rng.uniform(-.09,.09)
            bend=rng.uniform(.009,.096)
            freq=rng.uniform(1.,3.4)
            phi=rng.uniform(0,6.283)
            end=rng.uniform(.86,1.04)-.092*abs(start)
            along=start+lean*v+bend*np.sin(phi+v*freq*3.14)+.0074*np.sin(3.4*phi+v*freq*12.)
            feather=1.-ease(v,end-.171,end)
            feather*=.88+.12*ease(v,.0,.18)
            r=(.014+rng.uniform(.0,.019))*(.92+.08*np.sin(v*22.+phi))*feather
            t=ease(np.abs(u-along),r+.008,np.maximum(.001,r-.014))*feather
            light=rng.uniform(.50,1.)*(.955+.045*np.cos(v*29+phi))
            c+=t*light;total+=t
        c=np.clip(c/np.maximum(total,.035),0.,1.)
        alpha=ease(total,.025,1.45)*ease(abs(u),.995,.887)*ease(v,0.,.034)
        banks.append(np.stack([c,c,c*.993,alpha],axis=-1))
    Image.fromarray(np.clip(np.hstack(banks)*255.,0,255).astype('B')).save(LAB/'veil.png')
    a=np.linspace(0.,1.,512)[:,None]
    b=np.linspace(0.,1.,256)[None,:]
    woven=np.zeros((512,256))
    for freq,gain in [(3,.087),(9,.092),(18,.074),(37,.056),(65,.062),(109,.039)]:
        woven+=gain*np.sin((b+.005*np.sin(a*5.2+b*12.56))*freq*6.283185+rng.uniform(0,6.283))
    woven+=gaussian_filter(rng.normal(0,.24,woven.shape),(.17,.38))*.37
    value=np.clip(woven+.779,.30,1.)
    Image.fromarray(np.rint(255*value).astype('B')).convert('RGB').save(LAB/'undercoat.png')

def density():
    tau=np.zeros(SIZE,'f')
    for i in range(56,81):
        d=raw(i);p=head_frame(d['p']);offset=d['offset']
        width=d['r']
        a=p[:-1];b=p[1:]
        valid=np.ones(len(a),bool);valid[offset[1:-1]-1]=False
        value=length(b-a)*valid*np.minimum(width[:-1]/.054,1.6)
        for step in (.21,.5,.79):
            h=np.rint(grid(a*(1.-step)+b*step)).astype('i')
            ok=(h>=0).all(1)&(h<SIZE).all(1)
            np.add.at(tau,tuple(h[ok].T),value[ok]/(3*CELL**3))
    v=gaussian_filter(tau,2.9)
    np.savez(RT/'groom.npz',a=gaussian_filter(tau,1.05),b=v,c=gaussian_filter(tau,5.1),grad=np.stack(np.gradient(v)))

@lru_cache(None)
def fields():
    with np.load(RT/'groom.npz') as d:return dict(d)
def optical(p):
    g=fields()
    u=grid(p)
    def sample(v,h=0):
        return map_coordinates(v,(u+h).T,order=1,mode='constant',cval=0.,prefilter=False)
    a,b,c=[g[s] for s in 'abc']
    vec=np.column_stack([-sample(v) for v in g['grad']])
    radial=unit((p-[0.,-11.,-9.])*[1.16,.82,1.])
    # A smooth normal over the entire tuft avoids hard edge bands at seams.
    blend=ease(dot(unit(vec),radial),-.15,.46)*ease(length(vec),.01,.21)
    outer=unit(mix(radial,unit(vec),blend*.55))
    ray=np.array([.50,.31,-.82])/CELL
    occlusion=1.44*sample(a)+2.99*sample(b)+3.12*sample(c)
    for field,l,h in [(a,2.,2.33),(b,5.,3.12),(b,9.,3.14),(c,14.,4.23),(c,20.,5.1),(c,28.,3.1)]:
        occlusion+=h*sample(field,ray*l)
    return outer,np.exp(-.0156*occlusion)

def cards():
    rng=np.random.default_rng(83167)
    R=np.load(SOURCE/'bind.npy')[4,:3,:3]
    bodies={};hue=np.array([.514,.482,.518])
    for i in range(41,56):
        d=cage(i)
        q=head_frame(d['p'])
        outer,light=optical(q)
        along=d['uv'][:,1] if i>41 else np.zeros(len(q))
        ratio=.205+.795*light**1.45
        ratio*=.62+.45*ease(along,.025,.65)
        if i==41:ratio*=.38
        tint=hue*ratio[:,None]
        n=unit(.31*d['n']+.69*(outer@R.T))
        save(LAB/f'locks-{i}.npz',n=n,tint=tint)
    for which in (0,1):
        groups=[];cnt=0
        for i in range(56,81):
            d=raw(i)
            off=d['offset'];n=len(off)-1
            fine=i in (70,71,72,73,74,76,77,78,79,80)
            part=i in (62,63,64,65,69,70,77,80)
            amount=(.014 if not fine else .009) if not which else (.009 if not fine else .029)
            if part:amount*=1.45
            if not which:amount*=1.23 if not fine else .78
            count=max(12,int(amount*n))
            steps=15 if not which else 11
            if i in (62,80):steps=7
            if i in (59,63,64,65,69,70,77):steps+=3
            idx=np.sort(rng.choice(n,count,replace=False))
            t=np.linspace(0.,1.,steps)
            x=np.linspace(off[idx],off[idx+1]-1,steps).T
            a=x.astype(int);b=np.minimum(a+1,len(d['p'])-1)
            p=mix(d['p'][a],d['p'][b],x-a)
            v=unit(np.gradient(p,axis=1))
            outer,light=optical(head_frame(p.reshape(-1,3)))
            N=(outer@R.T).reshape(p.shape)
            across=unit(np.cross(v,N))
            # Parallel transport sign around the part, even if normal and
            # tangent come close to alignment on an upturned tip.
            for j in range(1,steps):
                flip=dot(across[:,j-1],across[:,j])<0
                across[flip,j]*=-1.
            across=unit(gaussian_filter1d(across,.67,axis=1,mode='nearest'))
            bank=rng.uniform(-.37,.37,(count,1,1))
            side=unit(across+bank*unit(np.cross(across,v)))
            lum=.23+.81*light.reshape(count,steps)**1.18
            if not which:
                # Narrow individual outliers toward wisps. They should never
                # project as a wide blade beyond the recognized silhouette.
                width=(1.155 if not fine else .237)
                if i in (59,66,69,71,73,75,76,77,78,79):width*=.54
                if i in (60,61,62,80):width*=.52
                width*=rng.uniform(.64,1.21,(count,1))
                width=width*(.52+.48*ease(t,0,.27))*(1.-.91*ease(t,.62,.992))
                width*=np.clip((1.-light.reshape(count,steps))*8.5,.159,1.)
                lum*=1.04
            else:
                width=(.11 if not fine else .092)*rng.uniform(.67,1.27,(count,1))
                width=width*(.78+.22*ease(t,.01,.24))*(1.-.982*ease(t,.62,1.))
                lum*=.81
            roots=1.-.42*(1.-ease(t,.0,.4))
            var=d['light'][idx] if 'light' in d else np.ones(count)
            lum*=roots[None,:]*(.68+.49*np.clip(var,.18,1.18))[:,None]
            lum*=rng.uniform(.82,1.19,(count,1))
            # Place only drawing strands a hair above the underlying guides.
            p=p+N*(.32 if which==0 else .64)
            edges=np.stack([p-side*width[...,None],p+side*width[...,None]],axis=2).reshape(-1,3)
            tint=np.repeat(hue*lum.reshape(-1,1),2,axis=0)
            n=np.repeat(N.reshape(-1,3),2,axis=0)
            cols=rng.integers(0,8,count)
            u=(cols[:,None,None]+np.array([.018,.982])[None,None,:])/8
            uv=np.stack(np.broadcast_arrays(u,t[None,:,None]),axis=-1).reshape(-1,2)
            s=cnt+2*np.arange(count*steps).reshape(count,-1)[:,:-1].reshape(-1,1)
            tri=np.vstack([s+[0,1,2],s+[2,1,3]])
            groups.append(dict(p=edges,n=n,t=tri.astype('i'),uv=uv,tint=tint))
            cnt+=len(edges)
        out={k:np.concatenate([m[k] for m in groups]) for k in groups[0]}
        log('Hair',which,len(out['t']),'triangles',np.percentile(out['tint'],[10,50,90]).round(3))
        save(LAB/f'cards-{which}.npz',**out)

if __name__=='__main__':
    texture();density();cards()
