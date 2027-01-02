"""Chassis reference data in millimetres. +X is the driver's left, +D the road, +H down."""
from pathlib import Path
import numpy as np
import json,struct

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TMP=HERE.parent/'scratch'/'seat'
BIND=TMP/'bind'
# The original fitting cage defines the steering, sash and bolster contacts.
# The portrait scale and the pivot must travel together on every export.
BLOCK_SCALE=1.043
BLOCK_REST=np.array([53.,-82.,21.])
BLOCK_FACE=np.array([7.,-1.,-34.])+BLOCK_REST
HEAD_SCALE=.989
NEUTRAL=np.array([28.,-102.,-74.])
NECK_RATIO=HEAD_SCALE/BLOCK_SCALE
RELAX=NEUTRAL-NECK_RATIO*np.array([7.,-1.,-34.])
FULCRUM=NEUTRAL+NECK_RATIO*np.array([0.,1.,62.])
ORIGIN=np.array([-322.,1145.,418.])
def neck_weight(q):
    """Twist starts below the jaw and ends before the ribbed vest opening."""
    def fade(u):
        u=np.clip(u,0.,1.)
        return u*u*(3.-2.*u)
    b=(q-RELAX)/NECK_RATIO
    start=57.+39.*fade((b[:,1]-44.)/44.)
    return 1.-fade((b[:,2]-start)/(152.-start))
def to_car(p):return ORIGIN-p[..., [0,2,1]]
def to_driver(p):return (ORIGIN-p)[..., [0,2,1]]
def entries():
    return json.loads((BIND/'index.json').read_text('utf8'))
def load(entry):
    with np.load(BIND/(entry['key']+'.npz')) as raw:return dict(raw)
def reference():
    b=(ROOT/'models'/'driver-web.glb').read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    data=json.loads(b[20:20+n])
    def read(index):
        a=data['accessors'][index];v=data['bufferViews'][a['bufferView']]
        dt={5121:'u1',5123:'u2',5125:'u4',5126:'f4'}[a['componentType']]
        k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        return np.frombuffer(b,dtype=dt,count=a['count']*k,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
    for m in data['meshes']:
        prim=m['primitives'][0]
        a=prim['attributes']
        p=read(a['POSITION'])
        yield m['name'],to_driver(p*1000.),read(prim['indices']).reshape(-1,3)
def bounds(p):
    return ' '.join('%g:%g'%(round(np.min(x)),round(np.max(x))) for x in p.T)
if __name__=='__main__':
    for name,p,t in reference():
        if name not in ['skin','leather','knit','stripe','pants','boot','sclera','pupil','acetate','ivory','gusset','braid','ridge','iris']:continue
        print(name,len(p),bounds(p))
        if name=='leather':
            for r in (p[p[:,0]>0],p[p[:,0]<0]):
                print(' hand',bounds(r))
                for y in range(0,520,25):
                    v=r[(r[:,1]>y)&(r[:,1]<y+24)]
                    if len(v):print(' d',y,bounds(v))
        if name=='knit':
            for y in range(0,570,42):
                v=p[(p[:,1]>y)&(p[:,1]<y+38)&(p[:,0]<-105)]
                if len(v):print(' right sleeve',y,bounds(v))
        if name=='pants':
            for y in range(0,830,80):
                v=p[(p[:,1]>y)&(p[:,1]<y+76)&(p[:,0]>0)]
                if len(v):print(' pants',y,bounds(v))
    for e in entries():
        if e['kind']!='MESH' or e['group'] not in [1,8,11]:continue
        if e['group']>1 and not ('sewn jacket.L' in e['name'] or 'continuous glove.L' in e['name']):continue
        v=load(e);p=v['p']
        print(e['name'],bounds(p))
        if 'Phalanges' in v:
            for k in np.unique(v['Phalanges']):
                r=p[np.unique(v['tri'][v['Phalanges']==k])]
                print(k,bounds(r),'center',r.mean(0).round(1))
        if 'group_Sleeve' in v:
            for h in range(200,750,60):
                r=p[(v['group_Sleeve']>.5)&(abs(p[:,2]-h)<16)]
                if len(r):print('sleeve',h,bounds(r))
        if 'Clay concentration' in v:
            for k in np.unique(v['Sculpt region']):
                r=p[np.unique(v['tri'][v['Sculpt region']==k])]
                print('face',k,bounds(r))
