"""Capture the original sliding strip below the jaw, without changing the take."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from cuesheet import FIRST,LAST
import bpy
from armature import matrix_set,RIG

src=WORK/'neckB'
src.mkdir(exist_ok=True,parents=True)
p=rest(0);x,d,h=p.T
ids=np.where((abs(x)<65.)&(d>-.1)&(d<88.)&(h>95.)&(h<232.))[0]
scene=bpy.context.scene
assert 'neck revision' not in scene
offmesh(scene)
ob=scene.objects[BIND[0]['name']]
dg=bpy.context.evaluated_depsgraph_get()
trace=[];matrices=[]
for f in range(FIRST,LAST+1):
    scene.frame_set(f);bpy.context.view_layer.update()
    trace.append(pos(ob.evaluated_get(dg))[ids])
    matrices.append(matrix_set(scene.objects[RIG]))
    if f%48==0:print('throat',f,flush=True)
np.save(src/'matrices.npy',np.stack(matrices))
np.savez(src/'base.npz',q=np.array(trace,dtype='f'),ids=ids)
print('material domain',len(ids),len(trace),flush=True)
