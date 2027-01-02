"""Read the landmark heights in the neutral driver frame, in millimetres.
The hair is measured at the outermost .1 percent of strands to discount loose
flyaways. Never use the outstretched elbow span as a shoulder measurement.
"""
from reference import *
def read(folder):
    items=entries()
    def get(i):return np.load(folder/(items[i]['key']+'.npy'))
    raw=load(items[0])
    face=get(0)
    x,d,h=raw['p'].T
    jaw=face[(np.abs(x)<22.)&(d>75.)&(h>103.)&(h<127.)]
    chin=np.max(jaw[:,2])
    hair=np.concatenate([get(i) for i,e in enumerate(items) if e['group']==6])
    crown=np.percentile(hair[:,2],.1)
    span=np.diff(np.percentile(hair[:,0],[.1,99.9]))[0]
    waist=max(np.max(get(i)[:,2]) for i in (97,103))
    neck=np.min(get(94)[:,2])
    seams=[];elbows=[]
    for idx in (108,109):
        v=load(items[idx])
        q=get(idx)
        armhole=q[v['group_Armscye']>.5]
        seams.append(np.median(armhole[armhole[:,2]<armhole[:,2].min()+6.],axis=0))
        arm=q[(v['group_Sleeve']>.5)&(v['group_Armscye']<.5)]
        elbow=arm.reshape(200,-1,3)[91:104].mean(axis=(0,1))
        elbows.append(elbow)
    result={'crown_y':crown,'chin_y':chin,'waist_y':waist,'head_height':chin-crown,
            'hair_span':span,'chin_to_belt':waist-chin,'torso_heads':(waist-chin)/(chin-crown),
            'upper_crew_y':neck,'sleeve_seams':seams[0][0]-seams[1][0],
            'shoulder_to_elbow_L':elbows[0][2]-seams[0][2],
            'shoulder_to_elbow_R':elbows[1][2]-seams[1][2]}
    for i,side in ((4,'R'),(11,'L')):
        upper=get(i);lower=get(i+2)
        u,v=upper[np.abs(upper[:,0]-np.median(upper[:,0]))<1.],lower[np.abs(lower[:,0]-np.median(lower[:,0]))<1.]
        result['lid_gap_'+side]=np.median(v[:,2])-np.median(u[:,2])
    return {k:round(float(v),2) for k,v in result.items()}
def status(folder):
    before=TMP/'before63'/'posed'
    if before.exists():
        for e in entries():
            if e['group']!=11:continue
            name=e['key']+'.npy'
            assert (before/name).read_bytes()==(folder/name).read_bytes(),e['name']
        print('Pinned gloves unchanged')
        print('Previous',read(before))
    print('Current',read(folder))
if __name__=='__main__':status(TMP/'posed')
