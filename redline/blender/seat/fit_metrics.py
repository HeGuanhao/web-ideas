"""Measure the actual sewn pattern after fitting. All dimensions in mm."""
import numpy as np
from pose import entries,load,posed,sign,palm_space,bounds
from gesture import groups_for

def lengths(a,b):
    return np.linalg.norm(a-b,axis=-1)

def edge_scale(v,q):
    p=v['p'].astype(float)
    edges=np.vstack([v['tri'][:,[0,1]],v['tri'][:,[1,2]],v['tri'][:,[2,0]]])
    i,j=np.unique(np.sort(edges,axis=1),axis=0).T
    t=lengths(p[i],p[j])
    mask=(t>.1)&(t<7.)
    return i[mask],j[mask],lengths(q[i[mask]],q[j[mask]])/t[mask]

def report(e,q):
    v=load(e)
    p=v['p'].astype(float)
    i,j,r=edge_scale(v,q)
    print('Glove',e['key'],len(v['tri']),bounds(q))
    ids,s=groups_for(e)
    u,v,h=palm_space(p,sign(e['name']))
    # Measure chords along the three raised welts on the back of the hand:
    # the wire geometry refers to the same pattern in both copies.
    for a,b in ((794,815),(815,845),(845,885),(885,910),(910,946),(946,985)):
        k=(h[i]>=a)&(h[i]<b)
        print(' %d:%d'%(a,b),'P05/50/95',np.percentile(r[k],[5,50,95]).round(2),'outside ±25%',round(100.*np.mean(abs(r[k]-1.)>.25),1),'%')
    e0=int(e['key'])
    strips=[]
    for m in (9,12,15):
        ref=entries()[e0+m]
        if 'tuck' not in ref['name']:continue
        a=load(ref)['p'];b=posed(ref)
        k,l=a[:,2].argmin(),a[:,2].argmax()
        strips.append([round(float(lengths(a[k],a[l])),1),round(float(lengths(b[k],b[l])),1)])
    print('Dorsal tucks, rest/posed',strips)
    for label,a,b in [('Wrist',797,807),('Bridge',836,846),('Knuckle',886,895)]:
        mask=(h>=a)&(h<b)&(abs(v)<11)
        print(label, q[mask].mean(0).round(1))
    for k in range(4):
        m=(ids[i]==k)&(s[i]>901)
        print(k,np.percentile(r[m],[5,50,95]).round(2),bounds(q[ids==k]))
if __name__=='__main__':
    for e in entries():
        if 'continuous glove' in e['name']:report(e,posed(e))
