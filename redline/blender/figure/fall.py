"""Ease the opening at the front only. This changes the apparent neck
length from the front without moving the chin, the shoulders or the nape.
"""
import sys,bpy,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from cranium import H

def raise_front(sc,amount=1.):
    assert 'turnback' in sc and 'opening' not in sc
    for c in sc.collection.children:
        if not c.name.startswith(('07   /','08   /')):continue
        for ob in c.all_objects:
            if ob.type=='MESH':data=ob.data.vertices;k='co'
            elif ob.type=='CURVES':data=ob.data.attributes['position'].data;k='vector'
            else:continue
            p=np.empty((len(data),3),'f')
            data.foreach_get(k,p.ravel())
            x,d,h=(p*[1.e3,-1.e3,-1.e3]).T
            a=abs(x)
            move=H(a,82.,49.)*H(d,8.,39.)*H(h,273.,208.)
            # Slightly closer to the base of the throat above the zip.
            up=move*(5.82+2.15*H(h,191.,157.))
            up+=3.28*H(a,51.,26.)*H(d,26.,49.)*H(h,226.,191.)*H(h,138.,171.)
            p[:,2]+=(amount*.001*up).astype('f')
            data.foreach_set(k,p.ravel())
            if ob.type=='MESH':ob.data.update()
            else:ob.data.update_tag()
    sc['opening']=amount
    bpy.context.view_layer.update()
def main(dest,amount):
    sc=bpy.context.scene
    raise_front(sc,amount)
    bpy.data.texts['00   /   请先阅读.txt'].write('缩短正面露颈量，保留头、后颈与双肩的世界坐标。\n')
    assert dest.resolve()!=Path(bpy.data.filepath).resolve()
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True,relative_remap=False)

if __name__=='__main__':main(Path(sys.argv[-2]),float(sys.argv[-1]))
