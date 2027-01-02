"""Apply the reduced load test as an independent, baked control take.
This operates on a reopened rig, never modifying the inspection master.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
from support import release,check_release,START,FPS,SUBSTEPS
from contact import scene_mesh
from bind import save
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proof import record
import cyclorama as plate

def key_take(sc,take):
    sc.frame_start=1
    sc.frame_end=START+len(take)-1
    sc.render.fps=FPS
    sc.frame_set(SEATED)
    sc.use_preview_range=True
    sc.frame_preview_start=START
    sc.frame_preview_end=sc.frame_end
    for t,sample in enumerate(take):
        for i,(a,b,c,d) in enumerate(sample['joints']):
            pen=unit(c-a)
            e=b-a
            pole=b+unit(e-pen*dot(e,pen))*293.
            for control,target in [('Plant  /  '+names(i)[2],c),('Pole  /  '+names(i)[1],pole)]:
                ob=sc.objects[control]
                ob.location=point(target)
                ob.keyframe_insert(data_path='location',frame=START+t,group=control)
    for label,f in [('Unload',START),('Right foot',START+6),('Left foot',START+9),('Wrist',START+10),('Settle',sc.frame_end)]:
        sc.timeline_markers.new(label,frame=f)
    sc['release']='B  /  Four supports • reduced dynamics test'
    sc['substeps']=SUBSTEPS
    sc['acting fps']=FPS
    note=bpy.data.texts['00   /   请先阅读.txt']
    body=note.as_string()
    note.clear()
    note.write("""独立承托测试      /      61–97 帧
当前预览区间只播放这段测试。第 61 帧已卸力，第 97 帧回稳。
打开叠加层观察骨架。右手保持握盘，右肘受扰后回稳。
左腕、左脚、右脚沿指定方向离开支撑面，再受重力与阻尼回落。
按 240 Hz 积分，24 fps 烘焙到骨架控制器。固定躯干，限制肘膝摆向。
这是简化的局部受力检验，未加入完整的人体动力学与布料模拟。
大幅调整 IK 目标时需重新求解支撑点与衣片校形。

"""+body)

def visible_for_checks(sc):
    # Evaluate only joints and contact-bearing surfaces during the test.
    hidden=[]
    for group in sc.collection.children:
        if group.name[:2] in ('01','02','03','04','05','06','07','09','90','71') and not group.hide_viewport:
            group.hide_viewport=True;hidden.append(group)
    return hidden
TEST={108:'Leather landing',133:'Leather landing',208:'Leather landing',
      242:'wheel • Walnut',293:'pedals',315:'pedals',296:'Heel mat',318:'Heel mat'}
def test(sc,take):
    hidden=visible_for_checks(sc)
    rig=sc.objects[RIG]
    sc.frame_set(SEATED)
    plate.view(sc,'door',1440)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    col=next(c for c in sc.collection.children if c.name.startswith('70 '))
    sections={}
    for k in set(TEST.values()):
        sections[k]=[scene_mesh(o,dg)[-1] for o in col.all_objects if k in o.name]
        assert sections[k],k
    result=dict(fps=FPS,steps=SUBSTEPS,frames=[],hits=[],links=0,endpoint_error_mm=0.,length_error_mm=0.,steering_drift_mm=0.)
    grip=None
    for t,sample in enumerate(take):
        sc.frame_set(START+t)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        p=np.stack([np.stack([local(np.array(rig.pose.bones[n].head)) for n in names(i)]+[local(np.array(rig.pose.bones[names(i)[-1]].tail))]) for i in range(4)])
        bend=np.array([angle(q) for q in p])
        assert np.all((bend>=LIMITS[:,0])&(bend<=LIMITS[:,1])),bend
        reach=length(p-sample['joints']).max()
        err=np.max(abs(length(np.diff(p,axis=1))-length(np.diff(BASE,axis=1))))
        if grip is None:grip=p[1,2:].copy()
        result['endpoint_error_mm']=max(result['endpoint_error_mm'],float(reach))
        result['length_error_mm']=max(result['length_error_mm'],float(err))
        result['steering_drift_mm']=max(result['steering_drift_mm'],float(length(p[1,2:]-grip).max()))
        rec=record(sc)
        rec.update(flexion=bend.round(4).tolist(),lift=sample['lift'].round(4).tolist(),
                   tip_offsets=(p[:,2]-GOAL[:,2]).round(4).tolist())
        result['frames'].append(rec)
        # During release check every frame. Recheck after the elbow comes
        # back from its small overshoot and at the end of the take.
        if t<=13 or t in (16,21,29,36):
            for idx,tag in TEST.items():
                ob=sc.objects[BIND[idx]['name']]
                v,faces,tree=scene_mesh(ob,dg)
                for ref in sections[tag]:
                    hits=tree.overlap(ref)
                    result['links']+=1
                    if hits:result['hits'].append((t+START,idx,tag,len(hits)))
            print('Release',START+t,'error mm',round(reach,5),'angle',bend.round(2),'contacts',len(result['hits']),flush=True)
    for group in hidden:group.hide_viewport=False
    sc.frame_set(SEATED)
    check(sc,rig)
    return result

def main():
    sc=bpy.context.scene
    out,metrics=sys.argv[sys.argv.index('--')+1:]
    take=release()
    check_release(take)
    if out!='-':key_take(sc,take)
    result=test(sc,take)
    print('TAKE', {k:v for k,v in result.items() if k!='frames'},flush=True)
    Path(metrics).write_text(json.dumps(result),encoding='utf8')
    assert result['length_error_mm']<.002 and result['endpoint_error_mm']<.06
    assert result['steering_drift_mm']<.07
    assert len(result['hits'])==0, result['hits']
    if out!='-':
        sc.frame_set(START)
        plate.view(sc,'door',1660)
        sc.render.filepath='//renders/release_'
        sc.name='REDLINE    /    Support test'
        for tab in bpy.data.screens:
            for ar in tab.areas:
                if ar.type=='VIEW_3D':
                    v=ar.spaces.active
                    v.overlay.show_overlays=True
                    v.overlay.show_extras=False
                    v.overlay.show_bones=True
                    v.overlay.show_floor=False
                    v.overlay.show_axis_x=False
                    v.overlay.show_axis_y=False
                    v.overlay.show_relationship_lines=False
                    v.overlay.show_cursor=False
        save(out)
if __name__=='__main__':main()
