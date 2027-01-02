"""The approved assembly -> shared, material-batched LODs in the original rig space.
Distances here are driver-local mm. Final glTF and the camera list use metres, Y up.
"""
from surfaces import Reduce, separate
from common import *
from occlusion import cast, TriangleMesh, rtcore_scene
from swatch import SWATCH,grain,solid
from anatomy import W
from collections import defaultdict,Counter
import shutil

HI=RT/'roadster'
CAR=RT/'rolling'
PARTS=read(HI/'parts.json')
ROOT=CODE.parents[1]
def source(i):
    with np.load(HI/f'H{i}.npz',allow_pickle=False) as f:return dict(f)

KIND={
'Obsidian':'polish','Laminated light':'screen','Lacquer':'bakelite','Gasket':'rubber',
'Black chrome':'blacksteel','Gunmetal':'blacksteel','Satin':'satin','Silver':'mirror',
'Veneer':'walnut','Cabin pad':'dash','Chrome':'chrome','Oxblood • pleated':'seat',
'Oxblood • outer hide':'seat','Oxblood • welt':'cord','Horn badge':'enamel',
'Carmine':'enamel','Saddle thread':'stitch','Waxed linen':'stitch','Tread':'rubber',
'Footwell':'carpet','Footwell • Wilton':'carpet','Binding':'dash','Dashboard • black hide':'dash',
'Black rubber':'rubber','Rubber pressings':'rubber','Laced steel':'lace',
'Metallic':'satin','Brushed steel':'satin','Carbon':'carbon','Tyres • cross plies':'tyre',
'Nickel • grille blades':'blade','Bakelite':'bakelite','Burr walnut • console':'walnut',
'Enamel registration':'plate','Printed instrument faces':'dial','Fluted lens':'bulb',
'Reeded optical glass':'lens','Ruby prism':'stop','Amber brass':'amber','Ivory':'bone',
'Enamel • nose badge':'enamel','Courtesy lens':'bulb','Gauge crystal':'crystal',
}
PALETTE={
'blade':solid((.526,.467,.442),.213,.941,two=True),
'lace':solid((.522,.47,.446),.243,.921,two=True),
'tyre':solid((.014,.013,.016),.586,two=True,spec=.62),
'carbon':solid((.007,.005,.007),.49,.21,two=True),
'bakelite':solid((.014,.010,.012),.31,.07,two=True,coat=.21),
'carpet':grain('twill',(.016,.011,.015),.94,.92,two=True,spec=.295),
'plate':solid(rough=.32,metal=.14,map='registration.png',two=True,coat=.19,tile=False),
'dial':solid(rough=.50,map='dial.jpg',light='dial.jpg',emit=[.34]*3,tile=False,two=True,spec=.28),
'bulb':solid((.63,.54,.454),.221,.5,emit=[1.,.715,.427],coat=.315,two=True),
'lens':solid((.407,.39,.352),.125,.108,coat=.74,gloss=.119,alpha=.27,two=True),
'crystal':solid((.21,.206,.208),.173,alpha=.082,spec=.6,two=True),
'stop':solid((.424,.004,.012),.204,.237,emit=[.478,.006,.007],coat=.831,gloss=.118,two=True),
'amber':solid((.51,.302,.121),.27,.746,two=True),
'bone':solid((.862,.782,.63),.38,two=True),
}
PALETTE={k:PALETTE[k] if k in PALETTE else SWATCH[k] for k in set(KIND.values())}
# The shared originals use the same seat tooling and the same axle within each side.
def instances():
    doubles={}; offsets={'Seat':(.778,0.,0.),'FL':(0.,0.,2.71),'FR':(0.,0.,2.71)}
    for i,e in enumerate(PARTS):
        if e['group']==74:
            j=next(o['index'] for o in PARTS if o['group']==70 and o['mat']==e['mat'] and o['name'][4:]==e['name'][9:])
            family='Seat'
        elif e['group']==80 and e['name'].startswith('Rear'):
            j=i-6
            family='FL' if i<739 else 'FR'
        else:continue
        a,b=source(i),source(j)
        assert np.max(np.abs(world(a['p'])-world(b['p'])-offsets[family]))<.000002
        assert (a['t']==b['t']).all() and (a['c']==b['c']).all() and np.max(length(a['n']-b['n']))<.00085
        doubles[j]=(family,i)
    return doubles, offsets

def budget(i,k,light):
    e=PARTS[i];g=e['group'];N=e['faces']
    def frac(a,b,base=0):return max(base,int(N*(b if light else a)))
    # Touching surfaces, main highlight paths and UV displays retain priority.
    if i in (215,230,255,272,287,312):return N
    if i==7:return 1410 if light else 4280
    if i<=15:return frac(.39,.16,43)
    if i in (20,21,26,27):return {20:2590,21:2010,26:1780,27:1430}[i] if light else {20:7100,21:5310,26:4720,27:3150}[i]
    if k=='stitch':return frac(.16,.046,54)
    if i<28:return frac(.273,.122)
    if g==70:return frac(.081,.035,16) if not 80<=i<=96 else frac(.29,.105,33)
    if g==73:return frac(.196,.072,34)
    if k in ('dial','plate'):return N
    if k in ('screen','mirror','walnut'):return frac(.95,.54,110)
    if g==75:
        if i in (212,269,326,328,447,488):return frac(.64,.344)
        if k in ('enamel','lens','stop','bulb'):return frac(.48,.22,36)
        if k=='polish':return frac(.32,.152,30)
        if k in ('carbon','rubber'):return frac(.187,.082,16)
        return frac(.325,.148,27)
    if g==80:
        if k=='tyre':return frac(.355,.145)
        if k=='lace':return frac(.92,.575)
        return frac(.397,.154,38)
    if g in (76,77):return frac(.233,.084,20)
    return frac(.27,.114,19)

def points(a,kind):
    t=a['t'];ids=t.ravel();n=a['n'][ids];p=a['p'][a['c'][ids]]
    keys=[np.rint(p*950.).astype('i'),np.rint(n*4050.).astype('i')]
    if kind in ('dial','plate','walnut'):keys.append(np.rint(a['uv'][ids]*131072.).astype('i'))
    _,j,m=np.unique(np.column_stack(keys),axis=0,return_index=True,return_inverse=True)
    o=dict(p=p[j],n=n[j],t=m.reshape(-1,3).astype('i'))
    if len(keys)==3:o['uv']=a['uv'][ids[j]]
    return o

def stitch(i):
    # A thread covers less than a pixel even in the portrait. Flatten the high
    # tube to a 0.9 mm strip on its outer plane; retain the exact dash lengths.
    a=source(i)
    seat=i<28
    rings=a['p'].reshape(-1,2,6 if seat else 5,3)[:,:,:6 if seat else 4]
    line=rings.mean(2);mid=line.mean(1)
    tangent=unit(line[:,1]-line[:,0])
    axis=np.zeros_like(mid)
    if seat:axis[:,0]=np.sign(mid[:,0])
    elif i==726:axis[:,1]=-1.
    elif i in (686,697):axis[:,0]=-np.sign(mid[:,0]+400.)
    else:axis[:,2]=-1.
    bad=abs(dot(axis,tangent))>.964
    axis[bad]=np.eye(3)[np.argmin(abs(tangent[bad]),1)]
    width=unit(np.cross(tangent,axis))
    n=np.cross(width,tangent)
    r=length(rings-line[:,:,None,:]).mean((1,2))[:,None]
    s=.44*r*n
    edge=.96*r*width
    p=(line[:,:,None,:]+s[:,None,None,:]+edge[:,None,None,:]*np.array([-1.,1.])[None,None,:,None]).reshape(-1,3)
    t=(np.arange(len(line))[:,None,None]*4+np.array([[0,1,2],[2,1,3]])).reshape(-1,3).astype('i')
    return dict(p=p,n=np.repeat(n,4,0),t=t)

def reduce(worker,i,k,light):
    if k=='stitch' and i!=700:return stitch(i)
    d=points(source(i),k)
    p,n,t=d['p'],d['n'],d['t']
    lock=np.zeros(len(p),'B')
    if i in (212,269):
        # The side flash is only fractionally proud of the wing.
        # Keep the strip's base line intact through the polygon reduction.
        aim=(p[:,0]>277.)&(p[:,1]>-83.)&(p[:,1]<362.)&(p[:,2]<551.)
        lock[t[aim[t].any(1)]]=1
        from scipy.spatial import cKDTree
        trim=np.vstack([source(i+j)['p'] for j in (3,18,43)])
        nearest=cKDTree(p).query(trim,k=2)[1]
        lock[nearest]=1
    attrs=[n*(.027 if k in ('polish','chrome','tyre','seat') else .011)]
    if 'uv'in d:attrs.append(d['uv']*.014)
    flags=['RegularizeLight','PreserveFolds']
    if k not in ('polish','seat','walnut','enamel','screen','mirror','lens','lace','dial','plate','tyre') and i!=212:
        flags+=['Permissive']
        if k=='stitch' or light and PARTS[i]['group'] in (76,77,78,79) and k in ('carbon','satin','rubber','blacksteel','bakelite'):
            flags+=['Prune']
    low=worker(p,t,attrs,budget(i,k,light),lock,flags)
    if not len(low):low=t
    j,t=subset(low)
    out={name:val[j] for name,val in d.items() if name!='t'}
    p=out['p'];out['t']=t
    # Developed leather and wood coordinates in physical units.
    x,y,z=p.T
    if k=='walnut' and i==7:
        q=(p-W)@X(-np.degrees(PITCH))
        uv=np.stack([np.arctan2(q[:,2],q[:,0]),np.arctan2(q[:,1],np.hypot(q[:,2],q[:,0])-190.)],1)[t]/(2.*np.pi)
        for h in range(2):
            m=uv[:,:,h];seam=np.ptp(m,1)>.5
            m[seam]+=(m[seam]<0).astype(float)
        ids,t,uv=separate(t,uv)
        out=dict(p=p[ids],n=out['n'][ids],t=t,uv=uv*[3.0,1.])
    elif k=='seat':
        u=x-np.sign(x)*(y*.707-z*.067) if PARTS[i]['group']==70 else np.where(x>0,1.,-1.)*y
        v=z-.12*y if i in (20,21) else (y-.34*z if i in (26,27) else z+x*.27)
        out['uv']=np.stack([u,v],1)/376.
    elif k=='carpet':out['uv']=np.stack([x,y-z*.62],1)/283.
    elif k=='dash':
        door=PARTS[i]['group'] in (73,78)
        out['uv']=np.stack([y+x*.198 if door else x-y*.21,z+x*.75 if door else z-y*.71],1)/332.
    assert bool(PALETTE[k].get('map'))==('uv'in out)
    return out

def build(level):
    from model import merge
    folder=CAR/level;folder.mkdir(parents=True,exist_ok=True)
    double, offsets=instances()
    omit={e[1] for e in double.values()}
    light=level=='tour'
    groups=defaultdict(list)
    stats={};per=Counter()
    worker=Reduce()
    try:
        for i,e in enumerate(PARTS):
            if i in omit:continue
            key=KIND[e['mat']]
            if i==28:key='dash'
            if light and key=='stitch' and i>=675:continue
            family=double[i][0] if i in double else 'Body'
            obj=reduce(worker,i,key,light)
            obj['t']=unique_triangles(obj['t'])
            if i==212:save(folder/'contact.npz',**obj)
            if i==7:save(folder/'wheel.npz',**obj)
            groups[family,key].append(obj)
            stats[i]=len(obj['t'])
            per[key]+=len(obj['t'])*(2 if i in double else 1)
            if i in (150,447,675):log(i,'processed')
    finally:worker.close()
    log(level,'unique',sum(stats.values()),'total',sum(per.values()),per)
    scene=rtcore_scene.EmbreeScene();refs=[]
    for i,e in enumerate(PARTS):
        if KIND[e['mat']] in ('screen','lens','crystal','stitch'):continue
        d=source(i)
        refs.append(TriangleMesh(scene,d['p'].astype('f'),d['c'][d['t']].astype('i')))
    manifest={}
    for (family,key),seq in groups.items():
        obj=merge(seq)
        tag=family+'_'+key
        if key not in ('screen','lens','bulb','stop','crystal','dial','plate','stitch','mirror'):
            reach=45. if family=='Seat' or key in ('seat','cord','carpet') else 29.
            ao=cast(scene,obj['p'],obj['n'],obj['t'],reach,.65,21 if light else 42)
            strength=.56 if key in ('polish','chrome','lace') else .794
            obj['tint']=np.repeat((1.-strength*(1.-ao))[:,None],3,axis=1)
        save(folder/(tag+'.npz'),**obj)
        manifest[tag]=dict(offset=offsets.get(family),key=key,verts=len(obj['p']),faces=len(obj['t']))
    write(folder/'groups.json',manifest,True)
    write(folder/'stats.json',dict(parts=stats,total=sum(per.values()),unique=sum(stats.values()),byMaterial=per),True)
    from measure import contact
    obj=np.load(folder/'contact.npz')
    gaps=contact(door=(obj['p'],obj['t']))
    distance=[gaps[f][j] for f,j in notes()]
    log('Tap gaps',distance)
    write(folder/'touch.json',gaps,True)
    assert min(distance)>0. and max(distance)<.3
def prepare():
    data=ROOT/'masters'/'vehicle'/'data'
    shutil.copyfile(data/'registration.png',LAB/'registration.png')
    from PIL import Image
    with Image.open(data/'instruments.png') as image:
        image.convert('RGB').save(LAB/'dial.jpg',quality=93,subsampling=0,optimize=True)
if __name__=='__main__':
    prepare()
    for level in sys.argv[1:] or ['detail','tour']:build(level)
