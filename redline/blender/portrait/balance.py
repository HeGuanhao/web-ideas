"""Rebalance just the nape of the approved silver study, in millimetres.
Read the approved .blend and write a separate file. The same smooth field
follows the blocked mass and its fibres, including the fine flyaways.
"""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cranium import H

def balance(pts):
    x,y,z=pts.T.copy()
    # The wind carried tips towards the single hoop. Restrain that edge and
    # open up the opposing perimeter, leaving both ears and the crown clear.
    root=H(-z,18.,67.)
    lip=H(-z,42.,80.)
    left=H(x,12.,63.)
    right=H(-x,6.,51.)
    t=H(-z,90.,103.)
    shift=(left*(3.34*root+1.47*lip)+right*(6.63*root+6.41*lip))*(1.-.21*t)
    # Only the outer layer is affected. Preserve natural split ends.
    shift*=1.-.06*np.sin(.18*y+.076*x)
    pts[:,0]-=shift
    pts[:,2]-=right*lip*1.49*(1.-t)
    pts[:,2]+=left*lip*.56
    pts[:,1]-=right*lip*1.29

def save(path):
    sc=bpy.context.scene
    assert sc['eyebrow hairs']==1107 and sc['hair strands']==92851
    assert 'nape balance' not in sc and path.resolve()!=Path(bpy.data.filepath).resolve()
    count=0
    for obj in bpy.data.collections['06   /   Silver'].all_objects:
        if not obj.name.startswith('Nape  /  '):continue
        raw=obj.data.attributes['position'].data
        p=np.empty(len(raw)*3,dtype=np.float32)
        raw.foreach_get('vector',p)
        q=p.reshape(-1,3)*[1000.,-1000.,1000.]
        original=q.copy()
        balance(q)
        changed=np.linalg.norm(q-original,axis=1)>1.e-7
        p.reshape(-1,3)[changed]=q[changed]*[.001,-.001,.001]
        raw.foreach_set('vector',p)
        obj.data.update_tag()
        count+=1
    assert count>=5
    sc['nape balance']='Draw in below hoop, fan out opposite tips'
    bpy.data.texts['00   /   请先阅读.txt'].write('\n本版微调耳后下缘。左耳环一侧向内收，右耳后碎发稍长。\n')
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    result=bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True,relative_remap=False)
    assert 'FINISHED' in result
    print('BALANCED',count,'objects',path)
if __name__=='__main__':
    save(Path(sys.argv[-1]))
