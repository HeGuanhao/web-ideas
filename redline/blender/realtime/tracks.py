"""Sample only vertices the light rig will actually use. Scratch, never shipped."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from source import normals
from fibres import STROKES,ribbon
from armature import bpy, matrix_set, RIG

def capture(sc,which):
    offmesh(sc)
    inventory=read(SOURCE/'inventory.json')
    tracks=np.load(WORK/'window-track.npy')
    parts={}
    for i in list_cages():
        if which and i not in which:continue
        if not (inventory[i]['active'] or 96<=i<167 or 242<=i<251):continue
        p=cage(i)
        a=raw(i)
        diff=length(p['p']-a['p'][p['j']])
        if i not in STROKES and i not in (120,133):assert diff.max()<.001,(i,diff.max())
        obj=sc.objects[BIND[i]['name']]
        path=MOTION/f'{i}.npy'
        buf=np.lib.format.open_memmap(path,mode='w+',dtype='f',shape=(LENGTH,2,len(p['p']),3))
        parts[i]=(p,obj,a['r'] if i in STROKES else None,buf)
    dg=bpy.context.evaluated_depsgraph_get()
    log(len(parts),'tracked sections')
    for k,f in enumerate(range(FIRST,LAST)):
        sc.frame_set(f);bpy.context.view_layer.update()
        assert np.max(abs(matrix_set(sc.objects[RIG])-tracks[k]))<.001
        R=tracks[k,4,:3,:3]
        for i,(p,obj,r,buf) in parts.items():
            g=obj.evaluated_get(dg)
            v=pos(g)
            if i in STROKES:
                vert,n=ribbon(i,p['curve'],r,v,R)
            else:
                vert=v[p['j']]
                n=normals(g)[p['j']]
            buf[k,0]=vert;buf[k,1]=n
            if f==STILL:
                err=length(vert-p['p']).max()
                if i not in (120,133):assert err<.003,(i,err)
        if k%16==0:log('sample',f)
    for p,o,r,buf in parts.values():buf.flush()
    log('Motion sampled',len(parts),'regions,',LENGTH,'frames')
if __name__=='__main__':
    capture(bpy.context.scene,list(map(int,sys.argv[sys.argv.index('--')+1:])))
