"""A removable driver buck and an optional window set in identical coordinates."""
from surfaces import *
from collections import defaultdict
from occlusion import cast
from anatomy import W

PROP=RT/'set'
PROP.mkdir(exist_ok=True,parents=True)
def room():
    for file in ('window-car','cut-car'):
        for ob in read(SOURCE/(file+'.json')):
            i=ob['key'];num=int(i[1:])
            if i.startswith('C'):
                if not (num in (0,2,3,5,6,8) or 22<=num<=34 or num>=45):continue
                if num==120:continue
                collection='Bench'
            else:collection='Cabin' if num>=27 else 'Stay'
            mat=ob['materials'][0].split('/')[-1].strip()
            kind={
                'Laminated light':'screen','Obsidian':'polish','Lacquer':'polish','Black chrome':'blacksteel',
                'Gunmetal':'blacksteel','Satin':'satin','Silver':'mirror','Veneer':'walnut','Cabin pad':'dash',
                'Chrome':'chrome','Oxblood • pleated':'seat','Oxblood • outer hide':'seat','Oxblood • welt':'cord',
                'Horn badge':'enamel','Carmine':'enamel','Saddle thread':'stitch','Waxed linen':'stitch'
            }.get(mat,'rubber')
            if i=='W26':kind='dash'
            yield i,collection,kind

def simplify(worker,i,k):
    d=raw(i);p,n,t=d['p'],d['n'],d['t']
    nv=len(p)
    lock=np.zeros(nv,'B')
    if i=='W31':
        # Retain the whole touch patch and its one-ring, not an approximate
        # analytic surface. This is the original welded panel seen by Stage 3.
        aim=(p[:,0]>277.)&(p[:,1]>-83.)&(p[:,1]<362.)&(p[:,2]<551.)
        lock[t[aim[t].any(1)]]=1
    budget={'W20':9300,'W25':6350,'W31':13200,'W32':5300,'W27':1300,'W37':600,
            'W7':6160,'W44':1670,'W57':2700,'C162':1484}.get(i,max(52,int(len(t)*(.31 if k!='stitch' else .45))))
    if k in ('walnut','screen') or i.startswith('C') and int(i[1:])<10:budget=len(t)
    low=worker(p,t,[n*.014],budget)
    j,t=subset(low);p=p[j];n=n[j]
    out=dict(p=p,n=n,t=t)
    if i=='W31' or i=='C162':
        save(PROP/f'{i}.npz',**out)
    # Each part uses one consistent planar/developed grain chart. Steering
    # wheel veneer follows the rim instead of slicing through the handgrip.
    x,y,z=p.T
    if k=='walnut' and i=='W7':
        q=(p-W)@X(-np.degrees(PITCH))
        u=np.arctan2(q[:,2],q[:,0])/(2.*np.pi)
        v=np.arctan2(q[:,1],np.hypot(q[:,2],q[:,0])-190.)/(2.*np.pi)
        uv=np.stack([u,v],1)[t]
        for h in range(2):
            m=uv[:,:,h]
            seam=np.ptp(m,1)>.5
            m[seam]+=(m[seam]<0).astype(float)
        ids,t,uv=separate(t,uv)
        out=dict(p=p[ids],n=n[ids],t=t,uv=uv*[3.,1.])
    elif k=='walnut':out['uv']=np.stack([x*.0023,y*.002+z*.008],1)
    elif k=='seat':out['uv']=np.stack([x/324.,(z+.68*y)/324.],1)
    elif k=='dash':out['uv']=np.stack([(x-.21*y)/292.,(z+.57*y)/292.],1)
    return out
def merge(items):
    offset=0
    for it in items:
        it['t']+=offset;offset+=len(it['p'])
    return {k:np.concatenate([item[k] for item in items]) for k in items[0]}

def build():
    worker=Reduce();batches=defaultdict(list)
    try:
        for i,f,k in room():batches[f+'-'+k].append(simplify(worker,i,k))
    finally:worker.close()
    report={}
    for key,items in batches.items():
        out=merge(items)
        save(PROP/f'{key}.npz',**out)
        report[key]=len(out['t'])
    write(PROP/'objects.json',report,True)
    for label in ('Bench','Stay','Cabin'):
        log(label,sum(v for k,v in report.items() if k.startswith(label)))
    from measure import contact
    for name in ['W31','C162']:
        p=np.load(PROP/(name+'.npz'))
        probe=contact(door=(p['p'],p['t']))
        log(name,'mm',[probe[f][j] for f,j in notes()])
if __name__=='__main__':build()
