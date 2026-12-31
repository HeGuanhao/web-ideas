"""Rebuild REDLINE in a scratch directory. The published files are never changed."""
from pathlib import Path
import argparse
import base64
import gzip
import os
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'blender'
WORK = ART / 'scratch'
CODE = ART / 'performance'
STAGE = 'performance'
JOB = WORK / STAGE


def blender_path():
    if os.environ.get('BLENDER'):
        return os.environ['BLENDER']
    if shutil.which('blender'):
        return 'blender'
    install = Path(os.environ.get('ProgramFiles', r'C:\Program Files'))
    return str(install / 'Blender Foundation' / 'Blender 5.3' / 'blender.exe')


def run(args):
    if not shutil.which(args.blender):
        sys.exit('Set BLENDER to the full path of Blender 5.3 or pass --blender PATH.')
    JOB.mkdir(parents=True, exist_ok=True)

    def render(script, source=None, *options, log=None):
        tag = log or script
        print('Running', tag, flush=True)
        start = time.monotonic()
        command = [args.blender, '-b', source or '--factory-startup', '--python-exit-code',
                   '1', '-P', CODE / (script + '.py'), '--', *options]
        textfile = JOB / (tag + '.log')
        with textfile.open('wb') as f:
            output = subprocess.run(command, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
        lines = textfile.read_text('utf-8', errors='replace').splitlines()
        if output.returncode:
            print(*lines[-30:], sep='\n', file=sys.stderr)
            output.check_returncode()
        if script == 'contacts':
            if (not any(' 0 objects with crossings' in s for s in lines) or
                    any(s.startswith(('QC SELF', 'QC SLEEVE', 'QC CAR')) for s in lines)):
                sys.exit('Review contact diagnostics in ' + str(textfile))
        for line in lines:
            if line.startswith(('QC', 'PACK', 'DONE', 'SAVE', 'WROTE', 'AUDIT')) or 'variance retained' in line:
                print(' ', line, flush=True)
        print('  %.1f seconds' % (time.monotonic() - start), flush=True)

    gray = JOB / 'study.blend'
    rig = JOB / 'rigged.blend'
    live = JOB / 'live.blend'
    if not args.reuse:
        subprocess.run(['node', 'tools/build-cabin.mjs'], cwd=ROOT, check=True)
        render('direction', None, '--stage', 'cockpit', '--tag', STAGE,
               '--views', 'napeview,three,ledge' if args.proofs else 'none',
               '--size', '1040', '--samples', '24', '--save')
        render('contacts', gray)
        render('drape', gray, '--tag', STAGE, '--frames', '110', '--wind', '540')
        render('wind', gray, STAGE)
        render('animate', gray, STAGE, STAGE)
        render('reflex', JOB / 'baked.blend', STAGE)
        render('breeze', gray, 'all')
        render('ambient', rig, 'trial')
        shutil.copyfile(WORK / 'breeze' / 'breeze.js', JOB / 'breeze.js')
        render('broadcast', rig, STAGE)
    if not args.reuse or args.repaint:
        if args.reuse:
            subprocess.run(['node', 'tools/build-cabin.mjs'], cwd=ROOT, check=True)
        subprocess.run(['node', 'tools/build-shell.mjs'], cwd=ROOT, check=True)
        render('finish', rig, STAGE)
    raw = (JOB / 'driver-web.js').read_text('ascii').split('"')[1]
    if gzip.decompress(base64.b64decode(raw, validate=True)) != (JOB / 'driver-web.glb').read_bytes():
        sys.exit('Playback archive does not match the baked GLB')
    render('audit', live)
    if args.verify:
        render('continuity', rig, log='impact')
        render('continuity', rig, 'idle', STAGE, log='idle')
    if args.proofs:
        batches = [
            ('napeview', '12,35', 1450, 60),
            ('portrait', '12,27,35', 1450, 68),
            ('poster,macro,drape,interior,footwell,three,back,car', '12', 1600, 66),
            ('cover', '12', 1215, 68),
            ('eyes,gloveR,topshot,carRear', '12', 1440, 56),
        ]
        for i, (views, frames, width, rate) in enumerate(batches):
            render('reel', live, STAGE + '/live', views, frames, str(width), str(rate),
                   'webp', 'draft', log='proofs' + str(i))
    if args.posters:
        for name, width in [('poster', '3840'), ('cover', '1620')]:
            render('reel', live, STAGE, name, '12', width, '116', 'png', log=name)
    print('Staged in', JOB)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', default=blender_path(), help='Blender executable')
    parser.add_argument('--reuse', action='store_true', help='Use an existing staged bake')
    parser.add_argument('--repaint', action='store_true', help='With --reuse, refresh the shell, trim, lights and colour master')
    parser.add_argument('--verify', action='store_true', help='Check every impact and quiet sample for contact')
    parser.add_argument('--proofs', action='store_true', help='Render 18 colour stills plus 3 greys during rebuild')
    parser.add_argument('--posters', action='store_true', help='Render 3840x2160 and 1620x2880 PNGs')
    run(parser.parse_args())
