"""Persist sparse surface trajectories for the next mesh comparison.
All reference positions come from the evaluated high-resolution file.
Nothing is reposed, fitted or reparented during capture.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from beats import *
from gesture import groups_for,PIVOTS

def spaced(indices,count):
    if len(indices)<=count:return indices
    return indices[np.linspace(0,len(indices)-1,count).round().astype(int)]
def choose(i):
    data=load(BIND[i])
    p=data['p']
    count={0:400,108:340,109:340,208:288,242:288,167:170}.get(i,68)
    sel=[spaced(np.arange(len(p)),count)]
    if i==0:
        for key,n in [('Lip mask',85),('Lid margin',180),('Tear trough',84),
                      ('Jaw shade',170),('Lacrimal recess',42)]:
            sel.append(spaced(np.flatnonzero(data[key]>.2),n))
    if i in (4,6,11,13):
        # Preserve a sample from every ring around the eyelid.
        sel.append(np.arange(len(p)).reshape(92,-1)[:,0])
    if i==208:
        group,arc=groups_for(BIND[i])
        for k in range(4):
            same=group==k
            for level in [*PIVOTS[k,:,2],arc[same].max()-1.8]:
                sel.append(spaced(np.flatnonzero(same&(abs(arc-level)<2.3)),15))
    if i in (108,109):
        for name in ('group_Sleeve','group_Armscye'):
            sel.append(spaced(np.flatnonzero(data[name]>.5),84))
    return np.unique(np.concatenate(sel)).astype('i4')

def capture(sc,filename):
    import bpy
    from proof import record
    assert windows(sc)
    offmesh(sc)
    sc.frame_set(49)
    bpy.context.view_layer.update()
    assert record(sc)['pose'].startswith('2570d3b78a0a')
    ids=[*range(19),81,93,94,108,109,110,113,116,120,123,126,129,133,167,208,209,242,293,315]
    columns={i:choose(i) for i in ids}
    objects={i:sc.objects[BIND[i]['name']] for i in ids}
    dg=bpy.context.evaluated_depsgraph_get()
    def sample(f):
        sc.frame_set(int(f))
        bpy.context.view_layer.update()
        return np.vstack([pos(ob.evaluated_get(dg))[columns[i]] for i,ob in objects.items()])
    stand=sample(1).astype('f')
    seated=sample(49).astype('f')
    seq=np.stack([sample(f) for f in FRAMES])
    assert length(seq[0]-seq[-1]).max()<1.e-4
    assert length(seq[STILL-FIRST]-seated).max()<.001
    # Delta-encode AFTER rounding relative to the same basis. Quantisation
    # error is bounded at every sample and never accumulates over the take.
    values=np.rint((seq[:-1]-seated)*100.).astype('i4')
    diff=np.diff(values,axis=0,prepend=np.zeros_like(values[:1]))
    assert np.abs(diff).max()<32767
    target=Path(filename)
    target.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(target,names=[BIND[i]['name'] for i in ids],components=np.array(ids,'i2'),
                        point_index=np.concatenate(list(columns.values())),
                        starts=np.cumsum([0]+[len(v) for v in columns.values()]).astype('i4'),
                        frames=FRAMES[:-1].astype('i2'),standing=stand,seat=seated,
                        quantized_step=diff.astype('i2'),scale_mm=.01,
                        order=['left','forward','down'],fps=FPS,
                        frame49_signature=record_at(sc,49),cues=notes())
    bundle,decoded=readback(target)
    limit=length(decoded-seq[:-1]).max()
    assert limit<.009
    print('Motion correspondence sample',len(ids),'parts',len(seated),'points',len(decoded),'frames',flush=True)
    print('Max distance error {:.6f} mm · {} bytes'.format(limit,target.stat().st_size),flush=True)
    return bundle
def record_at(sc,f):
    from proof import record
    sc.frame_set(f)
    return record(sc)['pose']
def readback(filename):
    with np.load(filename,allow_pickle=False) as src:group=dict(src)
    offsets=np.cumsum(group['quantized_step'],axis=0,dtype='i4')*group['scale_mm']
    return group,group['seat'][None,:,:]+offsets
if __name__=='__main__':
    import bpy
    capture(bpy.context.scene,sys.argv[-1])
