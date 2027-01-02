"""Add the pre-skin elastic corrections as native shared geometry-node gains."""
from stage3 import *

def apply(sc,states,graph,offset):
    folder=WORK/'fit'
    for i in (0,108,109,208):
        basis=np.load(folder/f'{i}.npz')
        tags=['B2 / '+str(t) for t in basis['names']]
        tree=graph('03D   /   '+str(basis['names'][0]).split(' / ')[0],tags,basis['rates'])
        n=0
        for path in sorted(folder.glob(f'{i}_*.npz')):
            j=int(path.stem.split('_')[1])
            obj=sc.objects[BIND[j]['name']]
            with np.load(path) as fields:
                local=[(str(tag),v*(.001*AXIS)) for tag,v in zip(np.array(tags)[fields['active']],fields['delta'])]
                offset(obj,tree,local)
                n+=1
        print('Surface correction',i,n,'objects',flush=True)
