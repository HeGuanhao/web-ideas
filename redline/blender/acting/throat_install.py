"""Native pose-dependent submental fairing, additive in the rest frame."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import offset,linear,save,motion_graph
from stage3 import *
from cuesheet import FIRST,LAST,STILL
import bpy

def fit(scene):
    assert 'neck revision' not in scene
    data=np.load(WORK/'neckB/fairing.npz')
    ob=scene.objects[BIND[0]['name']]
    ids=data['ids']
    fields=[];tracks=[]
    for j,(axis,y) in enumerate(zip(data['axes'],data['rates'].T)):
        tag='B2 / Neck plane '+str(j+1).zfill(2)
        samples=[(1,0.),(49,float(y[STILL-FIRST]))]+[(int(f),float(v)) for f,v in enumerate(y,FIRST)]
        tracks.append((tag,samples))
        vec=np.zeros_like(rest(0),dtype='f')
        vec[ids]=axis*AXIS*.001
        fields.append((tag,vec))
    g=motion_graph('03E   /   Throat slide',tracks)
    linear(g,FIRST)
    offset(ob,g,fields)
    scene['neck revision']='02 / continuous jaw-to-chest transition / 49 = 131'
    scene.frame_set(STILL)
    bpy.context.view_layer.update()
    scene['neck support']=len(ids)
    for note in bpy.data.texts:
        if note.name.startswith('00   /'):
            note.cursor_set(len(note.lines)-1,character=len(note.lines[-1].body))
            note.write('\n03E    颈前滑动校形 · 仅影响下颌以下至背心领口的皮肤。49 与 131 使用同一修正。\n')
            note.cursor_set(0)
    print('Throat curvature •',len(fields),'modes •',len(ids),'vertices',flush=True)

if __name__=='__main__':
    fit(bpy.context.scene)
    save(sys.argv[sys.argv.index('--')+1])
