"""Project axial head height, centre of shoulders and centre of hips.
Works with the very same cameras and armature used by proof.py, including
the orbit. Labels use true 3-D distances, not the length of their projection.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
from proof import frames,turn,record,project,STILLS
from inspection import geometry

def measure(sc):
    ob=sc.objects[BIND[0]['name']]
    rig=sc.objects[RIG]
    mods=[m for m in ob.modifiers if m.type in ('SUBSURF','BEVEL','SOLIDIFY') and m.show_viewport]
    for m in mods:m.show_viewport=False
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    p=rest(0)
    q=geometry(ob,dg)
    for m in mods:m.show_viewport=True
    assert len(q)==len(p)
    # A plane through the top of the skull, and one through the lowest
    # point on the anterior chin. Hair and the nape are excluded.
    crown=q[p[:,2].argmin()]
    arch=(p[:,1]>76.)&(abs(p[:,0])<8.)&(p[:,2]<125.)
    chin=q[np.where(arch,p[:,2],-1.e6).argmax()]
    Z=matrix_set(rig)[4,:3,2];Z=unit(Z)
    height=dot(chin-crown,Z)
    limb=np.array([local(np.array(rig.pose.bones[names(i)[0]].head)) for i in range(4)])
    shoulder=limb[:2].mean(0)
    hip=limb[2:].mean(0)
    span=length(shoulder-hip)
    assert 210.<height<213. and 505.<span<534.,(height,span)
    return dict(crown=crown,chin=chin,foot=crown+Z*height,
                shoulder=shoulder,hip=hip,armL=limb[0],armR=limb[1],
                legL=limb[2],legR=limb[3]),dict(height=round(float(height),3),torso=round(float(span),3))

def main(sc,path,count):
    check(sc,sc.objects[RIG])
    reg=dict(positions={},metrics={},orbit=[])
    states={}
    def grab():
        f=sc.frame_current
        if f not in states:
            states[f],reg['metrics'][f]=measure(sc)
        r=record(sc)
        def uv(v):
            pt=project(sc,sc.camera,point(v))
            return [round(pt.x,6),round(1.-pt.y,6)]
        return dict(pose=r['pose'],frame=f,camera=r['camera'],points={k:uv(v) for k,v in states[f].items()})
    for k in frames(sc,1920,STILLS):
        reg['positions'][k]=grab()
    sc.frame_set(SEATED)
    for k in turn(sc,count,1200,[]):
        reg['orbit'].append(grab())
    print('Measured in mm',reg['metrics'],'cameras',len(reg['positions']),len(reg['orbit']))
    Path(path).write_text(json.dumps(reg),encoding='utf8')
if __name__=='__main__':main(bpy.context.scene,sys.argv[-2],int(sys.argv[-1]))
