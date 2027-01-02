"""Refit the courses to the final sleeve and trouser lengths.
Never cut faces on the pose. UV seams stay right where they were on B."""
from anatomy import *
from weft import relax
def generate():
    folder=OUT/'weave'
    folder.mkdir(exist_ok=True)
    for i in [108,109,110,113,123,126,167]:
        e=BIND[i]
        v=load(e)
        q=np.load(OUT/'panels'/(str(i)+'.npy')).astype(float)
        print('Grain on',e['name'],flush=True)
        fit=relax(q,v['tri'],v['uv'],180.)
        assert np.isfinite(fit).all()
        np.save(folder/(str(i)+'.npy'),fit)
if __name__=='__main__':generate()
