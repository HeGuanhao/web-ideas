"""Collect native render outputs into a network-free, relative-path viewer.
A clean user copy contains no Blender scripts, scratch geometry or machine paths.
"""
from pathlib import Path
import sys,json,shutil,zipfile,struct,os
from anatomy import *
HERE=Path(__file__).resolve().parent
OUT=Path(os.environ.get('CRUISE_STUDY',OUT)).resolve()
ORDER='door profile front rear shoulders wheel back plan coach sleeve arms tap grip pedals heels look jaw rest'.split()
SOURCES={'door':'seated/Door-Study','profile':'seated/Profile-Study','pedals':'seated/Pedals-Study','coach':'REDLINE-V2-Seated-Study'}

def copy(s,t):
    t.parent.mkdir(exist_ok=True,parents=True)
    if not t.is_file() or t.stat().st_size!=s.stat().st_size or t.stat().st_mtime_ns!=s.stat().st_mtime_ns:
        shutil.copy2(s,t)
def read(f):return json.loads(f.read_text(encoding='utf8'))
def check(f,rec):
    if not f.exists():raise FileNotFoundError(f)
    assert f.stat().st_size>4096,f
    if f.suffix=='.png':
        with f.open('rb') as t:w,h=struct.unpack('>II',t.read(24)[16:24])
        assert (w,h)==(rec['width'],rec['height'])
    assert len(rec['axes'])==19 and rec['frame'] in (1,49)
def assemble(dst,preview):
    assert dst.name.startswith('REDLINE-V2-Cruise'),dst
    dst.mkdir(exist_ok=True,parents=True)
    measures=[round(float(x),4) for i in [0,2] for x in length(np.diff(BASE[i,:3],axis=0))]
    res=dict(stills={},orbit=[],refs={},lengths=measures)
    proj=OUT/'audit'/'projections.json'
    reg=read(proj) if proj.exists() else {}
    if reg:res['metrics']=reg['metrics']
    def markers(rec,markers):
        assert rec['frame']==markers['frame'] and rec['pose']==markers['pose']
        assert rec['camera']==markers['camera']
        rec['points']=markers['points']
    for k in ORDER:
        source=OUT/'film'
        meta=source/(k+'.json')
        if not meta.exists() and preview:continue
        d=read(meta)
        check(source/(k+'.png'),d)
        copy(source/(k+'.png'),dst/'color'/(k+'.png'))
        if k in SOURCES:
            location=ROOT/'art'/'driver-v2'/(SOURCES[k]+'.png')
            res['refs'][k]='reference/'+k+'.png'
            copy(location,dst/res['refs'][k])
        clay=OUT/'clay'
        if (clay/(k+'.json')).exists():
            c=read(clay/(k+'.json'))
            check(clay/(k+'.png'),c)
            assert c['frame']==d['frame'] and c['pose']==d['pose']
            assert c['camera']==d['camera']
            # Vertical sensor fit preserves framing in units of image height.
            # Account for aspect rounding when checking off-frame joints, e.g.
            # the feet projected far outside the portrait closeup.
            scale=(c['width']/c['height'])/(d['width']/d['height'])
            error=max(np.abs((np.array(c['axes'][j])-.5)*[scale,1.]-(np.array(d['axes'][j])-.5)).max() for j in d['axes'])
            assert error<.000002,(k,error)
            assert abs(1.-scale)<.001
            d['claySize']=[c['width'],c['height']]
            copy(clay/(k+'.png'),dst/'clay'/(k+'.png'))
        elif not preview:raise FileNotFoundError(k+' clay')
        mini=OUT/'mini'/(k+'.jpg')
        if mini.exists():copy(mini,dst/'mini'/mini.name)
        elif not preview:raise FileNotFoundError(mini)
        if reg:markers(d,reg['positions'][k])
        res['stills'][k]=d
    lightbox=OUT/'portrait'/'press'
    for key,sketch in [('road','REDLINE-V2-AtWheel'),('gaze','REDLINE-V2-Window'),('wide',None)]:
        path=lightbox/(key+'.png')
        meta=path.with_suffix('.json')
        if not path.exists() or not meta.exists():continue
        shot=read(meta)
        assert shot['frame']==49
        check(path,shot)
        copy(path,dst/'color'/path.name)
        mini=lightbox/'mini'/(key+'.jpg')
        if not mini.exists():raise FileNotFoundError(mini)
        copy(mini,dst/'mini'/mini.name)
        shot['lightStudy']=True
        res['stills'][key]=shot
        if sketch:
            res['refs'][key]='reference/'+key+'.png'
            copy(ROOT/'art'/'driver-v2'/(sketch+'.png'),dst/res['refs'][key])
    res['before']={}
    if OUT.name=='select':
        for k in ('door','profile','coach','sleeve'):
            before=OUT.parent/'film'/(k+'.png')
            if not before.exists() or k not in res['stills']:continue
            res['before'][k]='before/'+k+'.png'
            copy(before,dst/res['before'][k])
    res['clay']=all((dst/'clay'/(k+'.png')).is_file() for k,r in res['stills'].items() if not r.get('lightStudy'))
    spin=OUT/'spin'
    # Produce an even angular grid also while the in-between angles render.
    # Frame numbers on disk correspond to indices on the 120-view master.
    have={int(f.stem):f for f in spin.glob('[0-9][0-9][0-9].json') if f.with_suffix('.jpg').exists()}
    stride=next((s for s in (1,2,3,4,6) if all(i in have for i in range(0,120,s))),None)
    files=[] if stride is None else [have[i] for i in range(0,120,stride)]
    for j,f in enumerate(files):
        d=read(f)
        assert d['frame']==49 and int(f.stem)==j*stride
        check(f.with_suffix('.jpg'),d)
        if reg:markers(d,reg['orbit'][int(f.stem)])
        res['orbit'].append(d)
        copy(f.with_suffix('.jpg'),dst/'orbit'/('%03d.jpg'%j))
    if not preview:
        assert len(files) in (60,120)
        assert set(ORDER)<=res['stills'].keys() and len(reg['orbit'])==120 and len(res['refs'])>=4
        assert all(abs(r['azimuth']-i*360./len(files))<.001 for i,r in enumerate(res['orbit']))
    all_views=list(res['stills'].values())+res['orbit']
    hashes={v['pose'] for v in all_views if v['frame']==49}
    assert len(hashes)==1,hashes
    if (OUT/'support-quarter.mp4').exists():
        res['motion']='support-quarter.mp4'
        test=read(OUT/'audit'/'take.json')
        assert test['fps']==24 and len(test['frames'])==37
        assert [f['frame'] for f in test['frames']]==list(range(61,98))
        res['steps']=[f['lift'] for f in test['frames'][:16]]
        copy(OUT/res['motion'],dst/res['motion'])
    if (OUT.parent/'refit'/'project'/'road.json').exists() and OUT.name=='select':
        from review_fit import publish
        publish(OUT.parent/'refit',dst,preview)
        res['refit']=True
    for f in (HERE/'gallery').iterdir():
        if f.name=='refit.html':continue
        if f.suffix in ['.html','.css','.js']:copy(f,dst/f.name)
    (dst/'proof.js').write_text('window.PROOF='+json.dumps(res,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    print('Verified',len(res['stills']),'views',len(res['orbit']),'angles',len(res['refs']),'drawings. Pose',next(iter(hashes))[:12])
    for j in ['contact','inspection','take','projections','portrait','reloaded']:
        s=OUT/'audit'/(j+'.json')
        if s.exists():copy(s,dst/'audit'/s.name)
    revision='''最新肩袖与手套请打开 refit.html 查看 B2。同一机位可比较两次定帧，按左右键换视角。
B2 对掌背和袖窿做了局部校形，增加皮革反光。侧手图在相同补光下对比。
index.html 的站姿、灰模、环看和回落短片记录初版 B，保留作比较基准。
''' if res.get('refit') else ''
    (dst/'请先阅读.txt').write_text(f"""REDLINE   /   驾驶坐姿 B

将整个目录解压至同一个位置。双击 index.html 查看全身坐姿 B，无需联网或安装软件。
{revision}
「定帧」可切换材质和灰模。「站姿 B」是绑定基准，其余图均为同一个坐姿。
车窗取景只提供彩色试光。上半车为单独布景，人物与台架定帧的姿态相同。
「360° 环看」左右拖动或点击播放，视角序列来自 Blender，未逐张修改人物。
「原稿对照」左侧可选概念图或上一轮实渲，右侧为当前模型。手机上为上下排列。
「回落测试」显示独立的局部物理测试节选。左腕和双脚同步慢放，右手固定在轮圈上。
turntable.mp4 是同一坐姿的环绕短片。support-quarter.mp4 为第 61 到 76 帧的四分之一速回放。
在全身定帧或环看中打开「骨架」，可在右侧切换关节或头身比例。
「骨架」显示相机投影的实际关节中心，红色为人物左侧，金色为右侧。
双击放大，滚轮或双指缩放，放大后拖动画面。左右键换图，0 复位，B 切换骨架。
按 F 切换全屏。使用右下角的箭头打开完整分辨率的渲染。
「标注」可在实渲上框选修改处。「复制位置」复制全部红框的镜头名和坐标，方便与截图一起发送。
标注只在当前页面保留，关闭或刷新之前请先复制。
坐姿是模型评审阶段。座椅、方向盘、扶手和脚舱组成专用开放台架。

audit/inspection.json     站姿与坐姿的骨长及表面校验
audit/contact.json        关键网格相对台架的检查，单位为毫米
audit/take.json           独立支撑测试的逐帧记录
audit/reloaded.json       重开动作工程后的复测结果
audit/portrait.json       上半车布景与人物的网格交叠检查
""",encoding='utf-8-sig')

def pack(dst):
    name=dst.with_suffix('.zip')
    with zipfile.ZipFile(name,'w') as z:
        for f in sorted(dst.rglob('*')):
            if not f.is_file():continue
            if f.suffix.lower() not in ('.js','.html','.css','.png','.jpg','.json','.txt','.mp4'):continue
            z.write(f,f.relative_to(dst.parent).as_posix(),zipfile.ZIP_STORED if f.suffix in ('.png','.jpg','.mp4') else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(name) as z:assert z.testzip() is None
    print('Archive',name,name.stat().st_size)

if __name__=='__main__':
    target=Path(sys.argv[1]).resolve()
    assemble(target,'--preview' in sys.argv)
    if '--zip' in sys.argv:pack(target)
