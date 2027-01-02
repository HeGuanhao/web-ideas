"""Small, human-readable registration record for the two portable draws."""
from pathlib import Path
from common import *
import hashlib,platform

def fileinfo(file):
    with file.open('rb') as source:
        return dict(size=file.stat().st_size,sha256=hashlib.file_digest(source,'sha256').hexdigest())

def main():
    stage=Path(os.environ['REDLINE_MODELS'])
    src=RT/'release';master=CODE.parents[1]/'masters'
    lock=read(master/'ensemble-v2.lock.json')
    registration=read(RT/'roadster'/'registration.json')
    assert registration['approved']==fileinfo(master/lock['source'])['sha256']==lock['sha256']
    base=dict(approved=lock['sha256'],source=lock['filename'],pose=lock['pose'],frame=131,driver_parts=len(registration['driver']),
        car_parts=len(read(RT/'roadster'/'parts.json')),
        source_drift_mm=max(e[2] for e in registration['driver']),
        actor_triangles_excluding_curves=sum(e['tri'] for e in read(SOURCE/'inventory.json')),
        car_triangles=sum(e['faces'] for e in read(RT/'roadster'/'parts.json')))
    log('Source',base['actor_triangles_excluding_curves'],base['car_triangles'])
    package=dict(phase=4,status='review',reference=base,range=[61,252],fps=FPS,duration=LENGTH/FPS,joints=31)
    for level in ('tour','detail'):
        data=read(src/f'{level}.json')
        test=read(src/(level+'-metrics.json'))
        valid=read(src/('Redline-'+level+'.glb.check.json'))
        native=read(src/f'{level}-blender.json')
        perf=read(RT/'proofs/audit'/(level.capitalize()+'.json'))
        assert valid['numErrors']==valid['numWarnings']==0
        t=data['drawn'];driver=data['driver']['triangles']
        files={name:fileinfo(stage/name) for name in [f'Redline-{level}.blend',f'Redline-{level}.glb',level.capitalize()+'.html']}
        for ext in ['.glb','.blend']:
            f='Redline-'+level+ext
            assert fileinfo(src/f)==files[f]
        bmax=max(a[2] for d in native.values() for a in d.values())
        log(level,t,driver,len(test['frames']),bmax)
        package[level]=dict(files=files,packedModel=(src/f'{level}.r4').stat().st_size,triangles=t,driver=driver,roadster=t-driver,
            unique=data['triangles'],shared=data['instances'],vertices=data['vertices'],textures=data['images'],correctives=data['correctives'],
            validator={k:valid[k] for k in ('numErrors','numWarnings','numInfos','generator')},
            reopenFrames=list(native),reopenMaxMillimetres=bmax,previews=dict(resolution=perf['viewport'],gpu=perf['device'],frameIntervalsMs={k:round(perf[k]['p95'],2) for k in ('eye','whole')},method='180 requestAnimationFrame intervals per shot in headless Chrome; test-machine cadence, not an end-user FPS promise.'),
            highToLow=test)
    write(stage/'manifest.json',package,True)
if __name__=='__main__':main()
