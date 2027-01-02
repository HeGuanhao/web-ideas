"""Rebuild and proof the B study. Run with system Python, not Blender.
All Blender subprocesses are sequential. Camera names and widths below
reproduce the supplied stills. Optional previous plates are external.
"""
import argparse
from pathlib import Path
import os,subprocess,shutil
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
BLEND=BASE.parent/'driver-v2-standing-b-hands.blend'
HEAD=BASE.parent/'driver-head-v2-athlete.blend'
LIGHTS=[
    ('1194 58 catalog0 catalog90 catalog180 catalog25 facing0@1472 facing90@1472 facing180@1472 facing32@1472 hem0@1472 hem22@1472 hem90@1472 hem-42@1472 knee0@1332 knee180@1332 knee54@1332 leg@1086',False),
    ('1208 55 glove64 glove-110 glove6 glove-40 glove124 cuff82@1392 cuff14@1392',True),
    ('1194 58 line0 line90 line180 line32 line-32 line-90 rise0@1332 seat154@1260 twill@1518 jacket0@1620 jacket90@1620 jacket180@1620 jersey@1492 weft@1492 elbow@1492 band@1492 raglan@1696 knit@1492 caplight@1492 selvedge@1492 shoes@1516 sole@1516 vamp@1516 heel@1516 torso34@1644',False)]
RAKE=[
    ('1392 53 hem22 knee54 knee0 elbow jersey caplight band jacket0 jacket180 twill raglan weft hem-42 hem0 knee180 hem90 rise0 leg@1150 seat154 jacket90 knit selvedge shoes sole vamp heel',False),
    ('1392 55 cuff82 glove64 glove-110 glove6 glove-40 glove124 cuff14',True)]
SHEETS={
    'Full':(3,'catalog0 catalog90 catalog180'),
    'Standing':(3,'line0 line90 line180'),
    'Tailored':(3,'facing0 facing90 facing180'),
    'Jacket':(3,'jacket0 jacket90 jacket180'),
    'Gloves':(3,'glove64 glove6 glove-110'),
    'Rib':(2,'cuff14 cuff82'),
    'Tension':(3,'knee0 knee54 knee180'),
    'Shoes':(2,'hem0 hem22 hem-42 hem90')}
SIDE_SHEETS={
    'Fabrics':(2,'jersey twill'),
    'Fold':(2,'hem0 hem22 hem-42 hem90'),
    'Knit':(3,'jacket0 jacket90 jacket180')}

def main():
    cli=argparse.ArgumentParser(description='Proof the REDLINE V2 standing figure B')
    candidate=Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
    cli.add_argument('--blender',default=os.environ.get('BLENDER',str(candidate) if candidate.exists() else 'blender'))
    cli.add_argument('--out',type=Path,default=ROOT/'blender/renders/driver-v2-b')
    cli.add_argument('--rebuild',action='store_true',help='Rebuild the chest and hand study in the review output directory')
    cli.add_argument('--check-only',action='store_true',help='Run geometry, texture and measurement checks only')
    cli.add_argument('--pack-only',action='store_true',help='Use existing camera and turntable plates')
    cli.add_argument('--previous',type=Path,help='Optional same-camera comparison PNGs')
    cli.add_argument('--previous-hands',type=Path)
    cli.add_argument('--resume',action='store_true',help='Keep finished stills newer than the model and renderer')
    cli.add_argument('--no-rake',action='store_true',help='Do not render the extra side-light exposures')
    args=cli.parse_args()
    if args.pack_only and (args.rebuild or args.check_only):cli.error('Choose packaging or geometry checks')
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    env={**os.environ,'REDLINE_STUDY':'1','OPENBLAS_NUM_THREADS':'2','OMP_NUM_THREADS':'2','PYTHONUTF8':'1'}
    for name in ('HIDE_FAR','RAKE_LIGHT','WEAVE','LIMIT','RESUME_TURN','NO_DENOISE','FIBRE_TEST','SEW_TEST'):
        env.pop(name,None)
    review_model=out/'rebuilt-b-hands.blend' if args.rebuild else BLEND
    def run(script,*params,model=review_model,**extra):
        cmd=[args.blender,'-b','--factory-startup','--disable-autoexec']
        if model:cmd+=[str(model)]
        cmd+=['--python-exit-code','1','-P',str(BASE/script),'--',*map(str,params)]
        subprocess.run(cmd,cwd=ROOT,env={**env,**extra},check=True)
    if args.rebuild:
        out.mkdir(exist_ok=True,parents=True)
        temp=review_model.with_suffix('.building.blend')
        run('workshop.py','--chest','--hands',temp,model=HEAD)
        run('proof.py','check',model=temp)
        temp.replace(review_model)
    if not args.pack_only:
        if not args.rebuild:run('proof.py','check')
        run('audit.py',out/'measurements.json')
        if args.check_only:return
        newest=max(p.stat().st_mtime for p in (review_model,BASE/'proof.py',BASE/'fabriclight.py'))
        for name,batch in [('plates',LIGHTS),('raking',[] if args.no_rake else RAKE)]:
            dest=out/name
            for spec,hand in batch:
                width,samples,*shots=spec.split()
                if args.resume:
                    def stale(label):
                        path=dest/(label.split('@')[0]+'.png')
                        return not path.exists() or path.stat().st_mtime<newest or path.stat().st_size<100
                    shots=[label for label in shots if stale(label)]
                    if not shots:continue
                extra={}
                if hand:extra['HIDE_FAR']='1'
                if name=='raking':extra['RAKE_LIGHT']='1'
                run('proof.py',dest,width,samples,*shots,**extra)
        for folder, sheets in [('plates',SHEETS),('raking',{} if args.no_rake else SIDE_SHEETS)]:
            for key,(cols,labels) in sheets.items():
                run('../portrait/sheets.py',out/folder,out/('REDLINE-V2-B-'+key+'.png'),cols,
                    *labels.split(),model=None)
        extra={'RESUME_TURN':'1'} if args.resume else {}
        run('proof.py',out/'turn60',*'692 25 turntable 60'.split(),LIMIT='.018',**extra)
    cmd=[shutil.which('node') or 'node',BASE/'review/pack.mjs','--renders',out/'plates',
         '--orbit',out/'turn60','--output',out/'REDLINE-V2-B-Review.html']
    if not args.no_rake:cmd+=['--rake',out/'raking']
    if args.previous:cmd+=['--previous',args.previous.resolve()]
    if args.previous_hands:cmd+=['--previousHands',args.previous_hands.resolve()]
    subprocess.run(list(map(str,cmd)),cwd=ROOT,check=True)

if __name__=='__main__':main()
