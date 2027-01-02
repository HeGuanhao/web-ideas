"""Make silent companion movies from actual Blender frames. No interpolation."""
from pathlib import Path
import argparse,json,shutil,subprocess
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent/'scratch'/'encoding'/'imageio_ffmpeg'/'binaries'
def read(p):return json.loads(p.read_text('utf8'))
def run(ff,args,dst):
    subprocess.run([ff,'-hide_banner','-loglevel','error','-y',*args,
                    '-pix_fmt','yuv420p','-vcodec','libx264','-threads','3',
                    '-preset','medium','-crf','15','-movflags','+faststart','-an',str(dst)],check=True)
    subprocess.run([ff,'-v','error','-i',str(dst),'-f','null','-'],check=True)
    print(dst.name,dst.stat().st_size,flush=True)
def make_orbit(ff,folder):
    src=folder/'orbit'
    n=len(list(src.glob('*.jpg')))
    assert n in (60,120)
    # Match remapped frames to the gallery before making the video.
    data=read_gallery(folder/'proof.js')
    assert len(data['orbit'])==n
    assert all(d['frame']==49 and abs(i*360/n-d['azimuth'])<.001 for i,d in enumerate(data['orbit']))
    opts=['-framerate',str(n)+'/8','-i',str(src/'%03d.jpg'),'-frames:v',str(n),
          '-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2:0:0:color=black,setsar=1']
    run(ff,opts,folder/'turntable.mp4')
def read_gallery(f):return json.loads(f.read_text(encoding='utf8').split('=',1)[1].rstrip().rstrip(';'))
def make_support(ff,folder):
    args=[]
    for k in ('tap','heels'):
        src=folder/'motion'/k
        take=read(folder/'audit'/'take.json')
        for i in range(16):
            meta=read(src/('%03d.json'%i))
            assert (src/('%03d.jpg'%i)).exists()
            assert meta['frame']==61+i and meta['pose']==take['frames'][i]['pose']
            assert meta['camera'].endswith(k)
        args+=['-framerate','6','-start_number','0','-i',str(src/'%03d.jpg')]
    # Each captured frame is displayed four times. Hold the initial and
    # resting states for comparison. No tweening or motion estimation.
    graph='[0:v]fps=24[a];[1:v]fps=24[b];[a][b]hstack=inputs=2,setsar=1,tpad=start_mode=clone:start=12:stop_mode=clone:stop=18'
    run(ff,args+['-filter_complex',graph,'-frames:v','94'],folder/'support-quarter.mp4')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('kind',choices=('orbit','support'))
    p.add_argument('folder',type=Path)
    p.add_argument('--ffmpeg',default=next((str(t) for t in TOOLS.glob('ffmpeg*.exe')),None) or shutil.which('ffmpeg'))
    a=p.parse_args()
    if not a.ffmpeg:p.error('ffmpeg must be on PATH or given via --ffmpeg')
    (make_orbit if a.kind=='orbit' else make_support)(a.ffmpeg,a.folder.resolve())
