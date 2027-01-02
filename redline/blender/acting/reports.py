"""Gather measured data from the reopened Blender projects. Nothing in the
viewer is filled in from a render or a pose name when verification is missing.
"""
from pathlib import Path
import json,sys,shutil
import numpy as np
from beats import WORK,FIRST,LAST,FPS,STILL,LENGTH,FINGERS,notes
from carriage import path

def read(k):
    return json.loads((WORK/(k+'.json')).read_text(encoding='utf8'))

def values(seq,k):
    return np.array([s[k] for s in seq])

def bounds(values,places=6):
    a=np.asarray(values)
    return [round(float(a.min()),places),round(float(a.max()),places)]

def compare():
    a,b=[read(n+'-test') for n in ('window','full')]
    ma,mb=[np.load(WORK/(k+'-track.npy')) for k in ('window','full')]
    for take in (a,b):
        assert [row['f'] for row in take['samples']]==list(range(FIRST,LAST+1))
        assert all(r['components']==320 and r['surface_error_mm']<.06 for r in take['stand'])
        assert take['reference_error_mm']<.02 and take['repeat_error_mm']<.02
        assert take['length_error_mm']<.005 and max(take['goal_error_mm'])<.06
        assert max(take['target_drift_mm'])<.02 and max(take['target_drift_mm'][2:])<.001
        assert max(take['rigid_contact_drift_mm'])<.025
        assert take['samples'][STILL-FIRST]['bones'].startswith('2570d3b78a0a')
        assert take['samples'][0]['bones']==take['samples'][-1]['bones']
    angles=np.asarray([s['flex'] for s in a['samples']])
    shape_diffs=sum(x['surface']!=y['surface'] for x,y in zip(a['samples'],b['samples']))
    bone_diffs=sum(x['bones']!=y['bones'] for x,y in zip(a['samples'],b['samples']))
    assert bone_diffs==shape_diffs==0,(bone_diffs,shape_diffs)
    assert np.max(abs(ma-mb))<1.e-5
    print('Registration',bone_diffs,shape_diffs,'samples',a['sample_count'],'per frame',flush=True)
    health={}
    for f in (89,202):
        closed=np.array(a['eyes'][str(f)])[:,0]
        opened=np.array(a['eyes'][str(STILL)])[:,0]
        health[str(f)]=dict(exposed_rays=closed.tolist(),fraction_of_open=(closed/opened).round(5).tolist())
        assert np.all(opened>200) and np.all(closed/opened<.01),health
    # The loop ends one frame before the duplicate key. Compare the actual
    # last-to-first step with the largest measured angular step.
    angles3d=ma[1:,:,:3,:3]@ma[:-1,:,:3,:3].transpose(0,1,3,2)
    deg=np.rad2deg(np.arccos(np.clip((np.trace(angles3d,axis1=2,axis2=3)-1.)/2.,-1,1)))
    state=path()
    return dict(same_bone_hash=len(a['samples'])-bone_diffs,same_surface_sample_hash=len(a['samples'])-shape_diffs,
                surface_points_per_frame=a['sample_count'],indexed_components=29,stand_and_seated=a['stand'],
                head_yaw_deg=bounds([p['yaw'] for p in state],3),
                elbow_knee_flexion_deg={k:bounds(v,3) for k,v in zip(['door_arm','wheel_arm','left_leg','right_leg'],angles.T)},
                max_bone_length_error_mm=a['length_error_mm'],limb_ik_error_mm=a['goal_error_mm'],
                reference_limb_ik_error_mm=a['baseline_goal_error_mm'],additional_ik_drift_mm=a['target_drift_mm'],
                wheel_and_shoe_drift_mm=a['rigid_contact_drift_mm'],sampled_reference_delta_mm=a['reference_error_mm'],
                sampled_repeat_delta_mm=a['repeat_error_mm'],max_angular_step_deg=round(float(np.max(deg)),5),
                loop_seam_step_deg=round(float(np.max(deg[-1])),5),
                lid_occlusion=health,open_rays_f131=a['eyes'][str(STILL)],cutaway_mm=b['strike'])

def interfaces():
    hits=read('contacts-all')
    panel=read('interfaces-all')
    assert [i['f'] for i in panel]==[49,*range(FIRST,LAST+1)]
    assert [i['frame'] for i in hits]==list(range(FIRST,LAST+1))
    crossings=sum(int(np.sum(values(hits,k))) for k in ['cut','between'])
    collisions={k:int(np.sum(values(panel,k))) for k in panel[0] if '~' in k}
    assert not crossings and not any(collisions.values())
    contact=[]
    proximity=values(hits,'tips')
    for frame,i in notes():
        k=frame-FIRST
        trace=proximity[k-1:k+3,i]
        others=np.delete(proximity[k],i)
        assert .02<trace[1]<.3 and trace[0]>.5 and trace[-1]>.5 and others.min()>2.
        contact.append(dict(f=frame,tip=FINGERS[i],gap_mm=float(trace[1]),others_min_mm=float(others.min())))
    # Two samples per strike are near the lacquer, with a distinct release.
    intervals=np.argwhere(proximity<1.).tolist()
    assert intervals==[[f-FIRST+u,i] for f,i in notes() for u in (0,1)]
    fit={}
    for i in (0,108,109,208):
        strain=np.array(list(read('fit/strain_'+str(i)).values()))
        fit[str(i)]={'samples':len(strain),'p999_peak_before_after_pct':np.max(strain,axis=0)[:,2].round(3).tolist(),
                     'max_before_after_pct':np.max(strain,axis=0)[:,3].round(3).tolist()}
    seams=[values(panel,'offset'+str(i)) for i in (110,113,123,126)]
    result=dict(wrist_separation_mm=bounds(values(hits,'wrist')),elbow_separation_mm=bounds(values(hits,'elbow')),
                door_seat_and_digit_crossings=crossings,garment_crossings=collisions,
                glove_contacts=contact,non_striking_digit_min_mm=min(x['others_min_mm'] for x in contact),
                max_change_stripe_median_mm=round(max(float(np.ptp(z[:,0])) for z in seams),5),
                max_stripe_distance_mm=round(max(float(z[:,2].max()) for z in seams),5),edge_strain=fit)
    print('Cloth and landings',len(contact),result['max_change_stripe_median_mm'])
    return result

def render_check():
    result={}
    for set_name in ('window','full'):
        src=read(set_name+'-polish')
        samples=src['frames']
        watch=sorted({f for f,i in notes()})
        assert set(watch)<={s['f'] for s in samples}
        test='Obsidian coachwork' if set_name=='window' else 'Door contact'
        panel=next(k for k in src['fixed'] if test in k)
        actual={str(s['f']):s['clearance'][panel] for s in samples if s['f'] in watch}
        result[set_name]=dict(frames=len(samples),hits=sum(len(s['hits']) for s in samples),
                              tested_pairs=sum(s['checked'] for s in samples),panel_gap_mm=actual)
        print('Subdivision',set_name,result[set_name])
        assert result[set_name]['hits']==0
    return result

def main(dest):
    folder=Path(dest).resolve()/'reports'
    folder.mkdir(exist_ok=True,parents=True)
    files=['contacts-all','interfaces-all','window-test','full-test','window-polish','full-polish']+['fit/strain_'+str(i) for i in (0,108,109,208)]
    registration=compare()
    contact=interfaces()
    finish=render_check()
    a,b=bounds([k['gap_mm'] for k in contact['glove_contacts']])
    metrics=[
        ['播放区间',f'F{FIRST} – F{LAST-1}'],
        ['两份工程同姿势',f'{LENGTH} / {LENGTH} 帧'],
        ['两次合眼','F089 · F202'],
        ['落指瞬间距漆面',f'{(a+b)*.5:.2f} mm'],
        ['腕部距门沿','{:.2f} – {:.2f} mm'.format(*contact['wrist_separation_mm'])],
        ['四肢最大骨长偏差','< 0.01 mm'],
        ['衣领与袖口相交','0 帧'],
        ['细分抽查',f"每份 {finish['window']['frames']} 帧"]]
    info=dict(title='REDLINE / B2 / 03',fps=FPS,range=[FIRST,LAST-1],last_duplicate=LAST,reference=[49,STILL],metrics=metrics,
              registration=registration,contacts=contact,subdivision_checks=finish,
              units='mm · degrees · percent',
              scope=[
                  '全部 192 个播放帧，另查循环键 253。衣片及四指距离按细分前模型的选区测量。',
                  '落指指尖到车漆保留亚毫米间距，避免皮革和漆面闪烁。另列一级细分抽查。',
                  '眼睑闭合在头部局部坐标用 0.25 mm 间距的正面射线抽查，排除眼镜、睫毛和发丝。',
                  '表面配准比较 29 个部件的采样点，骨骼配准比较矩阵及形态键。动作用同一组世界空间控制。',
                  '衣料边长变化取局部区间的 14 个姿势。颈部、手腕、门侧与握盘侧分别对应 0、208、108、109。',
                  '细分抽查针对指定表面与台架、车窗布景的可见网格。未覆盖发丝、每一条线迹、贴图位移及整车。'])
    for p in files:
        file=WORK/(p+'.json')
        shutil.copyfile(file,folder/file.name)
    (folder/'summary.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    print('Written',folder,flush=True)

if __name__=='__main__':main(sys.argv[1])
