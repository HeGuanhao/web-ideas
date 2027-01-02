"""Spot-check decoded SDR against the rendered sources and analyse loop seams.
These tests complement, rather than replace, reviewing the seven lenses.
"""
from pathlib import Path
import numpy as np
import os,json,subprocess,sys
from editor import ff,movie,KEYS,LABELS,REPORTS,LENGTH,FIRST,FPS,original,check_video,OUTDIR

def samples(key):
    n=check_video(movie(key))
    p=ff(['-threads',2,'-i',movie(key),'-an','-vf','scale=192:108:flags=area:in_color_matrix=bt709,format=rgb24',
          '-threads',2,'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout,dtype=np.uint8).reshape(n,108,192,3)

def frame_stats(key):
    arr=samples(key)
    levels=arr.mean((1,2,3))
    step=np.empty(len(arr))
    for i in range(len(arr)):
        step[i]=np.abs(arr[i].astype(np.int16)-arr[i-1]).mean()
    assert len(arr)==LENGTH and levels.min()>4 and levels.max()<242
    # The repeated keyframe coding introduces a small quantisation jump
    # every 12 frames, even in still areas. Compare like with like. Verify
    # the uncompressed motion seam separately below.
    key_level=float(np.percentile(step[12::12],95))
    assert step.max()>.01 and step[0]<key_level+.25,(key,step[0],key_level)
    return dict(frames=len(arr),levels=[round(float(x),4) for x in (levels.min(),levels.max())],
                gop_boundary_p95_8bit=round(key_level,5),
                mean_loop_delta=round(float(step[0]),5),largest_delta=round(float(step.max()),5),
                largest_delta_at_frame=FIRST+int(step.argmax()))

def source_seam(stage):
    def small(f):
        source=original(stage,f,video=True)
        p=ff(['-threads',2,'-i',source,'-vf','scale=192:108:flags=area,format=rgb24','-threads',2,'-f','rawvideo','-'],stdout=subprocess.PIPE)
        return np.frombuffer(p.stdout,dtype='u1').astype('i2')
    frames=[small(f) for f in [FIRST+LENGTH-3,FIRST+LENGTH-2,FIRST+LENGTH-1,FIRST,FIRST+1,FIRST+2]]
    levels=[round(float(np.abs(x-y).mean()),5) for x,y in zip(frames,frames[1:])]
    assert levels[2]<max(levels[:2]+levels[3:])*1.6+.025,(stage,levels)
    return levels

def compare(stage,key,f):
    """Read each full-resolution RGB source and the decoded browser video.
    Use the declared Rec.709 conversion in both directions.
    """
    source=original(stage,f,video=True)
    m=json.loads(source.with_suffix('.json').read_text('utf8'))
    h,w=m['height'],m['width']
    def rgb(inp,filters):
        raw=ff(inp+['-vf',filters+',format=rgb24','-frames:v',1,'-an','-threads',2,'-f','rawvideo','-'],stdout=subprocess.PIPE).stdout
        return np.frombuffer(raw,dtype='u1').reshape(h,w,3)
    a=rgb(['-threads',2,'-i',source],'null')
    b=rgb(['-ss',f'{(f-FIRST)/FPS-.000005:.7f}','-threads',2,'-i',movie(key)],'scale=in_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int')
    delta=np.abs(a.astype('i2')-b)
    assert delta.mean()<4.5,(stage,f,delta.mean())
    return dict(f=f,mean_absolute_rgb_error_8bit=round(float(delta.mean()),4),
                percentile_99_8bit=int(np.percentile(delta,99)))

def measure(items):
    summary={}
    for key in items:
        entry=frame_stats(key)
        if key not in ('tap','all'):
            stage=LABELS[KEYS.index(key)][2]
            entry['source_loop_delta_8bit']=source_seam(stage)
            entry['source_vs_decoded']=[compare(stage,key,i) for i in (89,106,131,173,202,229)]
        if key=='tap':entry['source_loop_delta_8bit']={t:source_seam(t) for t in ('index','ivory')}
        print(key,entry['frames'],entry['mean_loop_delta'],entry['largest_delta'],entry['largest_delta_at_frame'],
              [row['mean_absolute_rgb_error_8bit'] for row in entry.get('source_vs_decoded',[])],flush=True)
        summary[key]=entry
    if set(items)==set(KEYS):
        check_video(movie('turn-slow'),71,15)
        (REPORTS/'playback.json').write_text(json.dumps(summary,indent=2),encoding='utf8')

if __name__=='__main__':measure(sys.argv[2:] or KEYS)
