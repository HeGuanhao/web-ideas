"""Collect only registered, ordered Blender frames. No in-between generation.
Write H.264 and an offline viewer with a shared frame clock and stills.
"""
from pathlib import Path
import json,sys,shutil,subprocess,hashlib,os
from cuesheet import ACT,WORK,FPS,FIRST,LAST,STILL,LENGTH,notes
FF=os.getenv('REDLINE_FFMPEG') or next((ACT.parent/'scratch'/'encoding'/'imageio_ffmpeg'/'binaries').glob('ffmpeg*.exe'),None) or shutil.which('ffmpeg')
if not FF:raise FileNotFoundError('Set REDLINE_FFMPEG or install FFmpeg')
OUTDIR=Path(sys.argv[1]).resolve()
MEDIA=OUTDIR/'media'
PHOTOS=OUTDIR/'stills'
REPORTS=OUTDIR/'reports'
THUMBS=OUTDIR/'thumbs'
for folder in [MEDIA,PHOTOS,REPORTS,THUMBS]:folder.mkdir(exist_ok=True,parents=True)
KEYS=['window','portrait','tap','side','rig','wheel','all']
LABELS=[('车窗主镜头','回眸与落指','cab'),('眼神与头颈','眨眼和转肩','actor'),('搭门手特写','指节双视角','ivory'),
        ('车身侧面','肩肘和支撑点','sidelong'),('全身台架','坐姿和踏板','rig'),('握盘侧','手腕和袖窿','arc'),('四镜同步','同一帧对照','all')]
STILLS=[
 ('actor',61,'看向前方'),('irises',89,'上睑闭合'),('irises',131,'目光停留'),('throat',105,'下颚与领口'),
 ('knit',173,'搭门侧肩袖'),('far',131,'握盘侧肩袖'),
 ('ivory',163,'小指落下'),('index',173,'中指落下'),('bevel',178,'食指触面'),
 ('atlas',131,'全身斜前方'),('rigside',131,'全身正侧面'),('over',131,'从后方看肩背')]
HERO={i:f for i,f in zip(KEYS,[131,131,167,131,131,131,163])}
def ff(args,log='error',stdout=None):
    p=subprocess.run([str(FF),'-hide_banner','-nostdin','-loglevel',log,'-y','-filter_threads','2','-filter_complex_threads','2',*map(str,args)],
                     stderr=subprocess.PIPE,stdout=stdout)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf8','replace')[-2000:])
    return p
def movie(k):return MEDIA/f'{k}.mp4'
def compressed(dest,inputs,filters,crf,count=LENGTH,fps=FPS):
    dest=Path(dest)
    partial=dest.with_name('draft-'+dest.name)
    encode=['-an','-c:v','libx264','-threads','4','-preset','slow','-crf',crf,'-g','12','-keyint_min','1',
            '-sc_threshold','0','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-movflags','+faststart','-frames:v',count,partial]
    ff(inputs+filters+encode)
    check_video(partial,count,fps)
    partial.replace(dest)
    print('Encoded',dest.name,round(dest.stat().st_size/1e6,2),'MB',flush=True)

def check_video(path,count=LENGTH,fps=FPS):
    r=ff(['-threads','2','-xerror','-i',path,'-map','0:v:0','-f','framemd5','-'],stdout=subprocess.PIPE)
    lines=[l.split(',') for l in r.stdout.decode().splitlines() if l and l[0]!='#']
    assert len(lines)==count,(path,len(lines))
    assert all(int(a[2])==n for n,a in enumerate(lines))
    assert f'1/{fps}'.encode() in r.stdout[:400],r.stdout[:400]
    return len(lines)
def original(stage,f,*,video=False):
    for folder in ['cinema','angles','detail','measures'] if video else ['plates','cinema','angles','detail','measures']:
        x=WORK/folder/f'{stage}-{f:03}.png'
        if x.is_file() and x.with_suffix('.json').is_file():return x
    raise FileNotFoundError((stage,f))
def inspect(take):
    first=original(take,FIRST,video=True)
    frames=[];info=[]
    for f in range(FIRST,LAST):
        p=first.with_name(f'{take}-{f:03}.png')
        meta=json.loads(p.with_suffix('.json').read_text('utf8'))
        assert meta['frame']==f and meta['camera']=='Study • '+take
        assert p.is_file() and p.stat().st_size>8000,p
        frames.append(meta['pose'])
        info.append(tuple(meta[k] for k in ('width','height','spp','subdivision')))
    assert len(set(info))==1,(take,set(info))
    return first.parent,frames,info[0]
def stream_inputs(stage):
    folder,_,_=inspect(stage)
    return ['-framerate',FPS,'-start_number',FIRST,'-threads',2,'-i',folder/f'{stage}-%03d.png']
COLOR='scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1'
def turn():
    # Short half-speed reading of the uninterrupted turn. No interpolated frames.
    count=STILL-FIRST+1;rate=FPS//2
    base=WORK/'cinema'
    for f in range(FIRST,STILL+1):
        d=json.loads((base/f'cab-{f:03}.json').read_text('utf8'))
        assert d['frame']==f and d['camera']=='Study • cab' and d['width']==1920
    compressed(movie('turn-slow'),['-framerate',rate,'-start_number',FIRST,'-threads',2,'-i',base/'cab-%03d.png'],
               ['-vf',COLOR],14,count,rate)
def encode(k):
    t=LABELS[KEYS.index(k)][2]
    if k=='all':
        args=[]
        for n in ['window','portrait','tap','rig']:args+=['-threads',2,'-i',movie(n)]
        graph=[]
        for i,(w,h) in enumerate([(960,540),(676,540),(960,540),(676,540)]):
            graph.append(f'[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x100f10,setsar=1[s{i}]')
        graph+=['[s0][s1][s2][s3]xstack=inputs=4:layout=0_0|964_0|0_544|964_544:fill=0x100f10[v]']
        compressed(movie(k),args,['-filter_complex',';'.join(graph),'-map','[v]'],14)
    elif k=='tap':
        fields=[]
        for j,key in enumerate(('ivory','index')):
            assert inspect(key)[2][1]>=900
            # Keep the full vertical extent of each square camera crop.
            fields.append(f'[{j}:v]scale=-2:960:flags=lanczos,crop=960:960:(iw-960)/2:0,setsar=1[t{j}]')
        fields+=['[t0][t1]hstack,drawbox=x=959:y=0:w=2:h=ih:color=0x121113:t=fill,'+COLOR+'[out]']
        compressed(movie(k),stream_inputs('ivory')+stream_inputs('index'),
                   ['-filter_complex',';'.join(fields),'-map','[out]'],14)
    else:
        compressed(movie(k),stream_inputs(t),['-vf',COLOR],14 if k in ('window','portrait') else 15)
    thumb(movie(k),THUMBS/(k+'.jpg'),HERO[k])

def thumb(path,dest,f=None):
    inp=[] if f is None else ['-ss',f'{(f-FIRST)/FPS-.00001:.6f}']
    ff(inp+['-threads',2,'-i',path,'-an','-vf','scale=520:-2:flags=lanczos','-q:v',3,'-frames:v',1,dest])
def digest(takes):
    # All tracks must come from exactly the same actor pose at each frame.
    hero=None;out={}
    for key in takes:
        folder,seq,spec=inspect(key)
        if hero is None:hero=seq
        assert seq==hero,key
        out[key]=dict(width=spec[0],height=spec[1],samples=spec[2],subdivision=spec[3])
    assert len(hero)==LENGTH
    return {'settings':out,'motion':hashlib.sha256(''.join(hero).encode('ascii')).hexdigest()}
def pictures():
    items=[]
    for key,f,caption in STILLS:
        name=f'{key}-{f:03}'
        src=original(key,f)
        dest=PHOTOS/(name+'.png')
        shutil.copyfile(src,dest)
        thumb(dest,THUMBS/(name+'.jpg'))
        items.append(dict(f=f,url='stills/'+name+'.png',thumb='thumbs/'+name+'.jpg',name=caption))
    for f in [80,131]:
        shutil.copyfile(original('cab',f),PHOTOS/f'b2-{f:03}.png')
    return items
def player(data):
    for p in (ACT/'player').iterdir():
        if p.is_file():shutil.copyfile(p,OUTDIR/p.name)
    (OUTDIR/'take.js').write_text('window.REDLINE_TAKE = '+json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')

def guidance(draft=False,available=KEYS):
    # Keep original camera-space XY; render guides in the viewer, never burn
    # them into the video. Arms and leg segments follow real bone endpoints.
    def segments(cam,body):
        items=[]
        plan=[
            ['Pelvis','Lumbar','Chest','Neck'],
            ['Clavicle.R','Upper arm.R','Forearm.R','Hand.R'],
            ['Clavicle.L','Upper arm.L','Forearm.L','Hand.L']]
        if body:plan.extend([[n+'.'+side for n in ('Thigh','Calf','Foot')] for side in ['R','L']])
        for section in plan:
            items.append([cam[section[0]][0]]+[cam[n][1] for n in section])
        return items
    if draft:
        item=json.loads((WORK/'cinema/cab-061.json').read_text('utf8'))['axes']
        return {k:[segments(item,k in ['rig','wheel'])]*LENGTH for k in KEYS if k not in ('tap','all')}
    data={}
    for key,(_,_,shot) in zip(KEYS,LABELS):
        if key not in available or key in ('tap','all'):continue
        folder=inspect(shot)[0]
        data[key]=[segments(json.loads((folder/f'{shot}-{i:03}.json').read_text('utf8'))['axes'],key in ('rig','wheel'))
                   for i in range(FIRST,LAST)]
    if 'tap' not in available:return data
    guide=json.loads((WORK/'knuckle-guides.json').read_text('utf8'))
    assert len(guide['ivory'])==len(guide['index'])==LENGTH
    for key in ('ivory','index'):
        assert inspect(key)[2][:2]==(1392,960)
    data['tap']=[[[[round((x*1.45-.225+j)*.5,6),y] for x,y in row]
                  for j,angle in enumerate(['ivory','index']) for row in guide[angle][i]] for i in range(LENGTH)]
    return data

def collection(draft=False,partial=False):
    if draft:
        # Internal user-interface test using registered preview renders only.
        thumbs=['prelight/cab-131','prelight/actor-131','views/ivory-163','prelight/sidelong-131','prelight/rig-163','base/arc-131','prelight/cab-173']
        pics=[]
        for n,(stage,f,cap) in enumerate(STILLS):
            sample=WORK/(thumbs[n%len(thumbs)]+'.png')
            key=f'test-{n:02}'
            shutil.copyfile(sample,PHOTOS/(key+'.png'));thumb(sample,THUMBS/(key+'.jpg'))
            pics.append(dict(f=f,url='stills/'+key+'.png',thumb='thumbs/'+key+'.jpg',name=cap))
        for i,k in enumerate(KEYS):
            thumb(WORK/(thumbs[i]+'.png'),THUMBS/(k+'.jpg'))
        metrics=[];j=0
    else:
        pics=pictures()
        summary=json.loads((REPORTS/'summary.json').read_text('utf8'))
        if not partial:
            info=digest([LABELS[i][2] for i in range(len(KEYS)-1)]+['index'])
            summary['registered_cameras']=info
            (REPORTS/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
        metrics=summary['metrics']
        j=1
    views=[]
    for k,(name,detail,t) in zip(KEYS,LABELS):
        if partial and not (movie(k).is_file() and (THUMBS/(k+'.jpg')).is_file()):continue
        if j:check_video(movie(k))
        views.append(dict(id=k,name=name,info=detail,video=f'media/{k}.mp4',thumb=f'thumbs/{k}.jpg'))
    assert views
    guides=guidance(draft,[item['id'] for item in views])
    (OUTDIR/'motion.js').write_text('window.REDLINE_MOTION='+json.dumps(guides,separators=(',',':'))+'\n',encoding='utf8')
    player(dict(tracks=views,photos=pics,metrics=metrics,
                impacts=[[f,['小指','无名指','中指','食指'][i]] for f,i in notes()]))
if __name__=='__main__':
    for a in sys.argv[2:]:
        if a=='build':collection()
        elif a=='open':collection(partial=True)
        elif a=='preview':collection(True)
        elif a=='html':
            for p in (ACT/'player').iterdir():
                if p.is_file():shutil.copyfile(p,OUTDIR/p.name)
        elif a=='stills':pictures()
        elif a=='turn':turn()
        else:encode(a)
