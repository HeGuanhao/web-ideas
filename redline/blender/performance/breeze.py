"""Simulate the quiet portrait separately from the impact take.

The two solvers see the same time-varying wind. Let the warm-up die away
and overlap the last second to make a forward-only, cyclic performance.
"""
from pathlib import Path
from types import SimpleNamespace
import sys, numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import drape,wind
KEYS=[
    (1,0.,0.,0.),(17,18.,.11,.08),(27,25.,-.15,.22),(42,31.,-.19,.157),
    (51,36.,-.24,.085),(60,25.,-.14,.067),(75,23.,-.087,.133),(83,31.,-.06,.247),
    (92,37.,.165,.353),(111,43.,.235,.265),(124,51.,.31,.28),(133,39.,.24,.17),
    (144,27.,.06,.08),(165,22.,-.175,.08),(178,18.,-.227,.11),(186,27.,-.145,.218),
    (194,42.,-.16,.345),(207,52.,-.26,.331),(214,61.,-.33,.235),(221,37.,-.24,.092),
    (234,41.,-.116,.159),(246,28.,.123,.24),(264,26.,.179,.11),(281,23.,.111,.063),
    (294,29.,.017,.163),(305,36.,-.105,.195),(312,44.,-.185,.131),(333,35.,.221,.197),
    (347,26.,.175,.21),(365,22.,.05,.106),(376,39.,-.058,.089),(385,46.,-.246,.199),
    (402,31.,-.123,.22),(416,21.,.178,.14),(430,32.,.206,.211),(447,29.,-.12,.236)]
KEYS.extend([(420+t,s,x,y) for t,s,x,y in KEYS if 41<=t<=111])
PERIOD=420
OVERLAP=42
SETTLE=42
N=SETTLE+PERIOD+OVERLAP
if __name__=='__main__':
    which=sys.argv[sys.argv.index('--')+1]
    tag='breeze'
    folder=HERE.parent/'scratch'/tag
    folder.mkdir(parents=True,exist_ok=True)
    if which in ('all','cloth'):
        drape.run(SimpleNamespace(tag=tag,frames=N,wind=540.,keys=KEYS))
    if which in ('all','hair'):
        wind.FLOW=np.array(KEYS)
        out=wind.simulate(frames=N)
        np.savez_compressed(folder/'locks.npz',**out)
        print('HAIR ready',len(out),N,'samples')
