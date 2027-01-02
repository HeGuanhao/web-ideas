"""Frozen editorial timing, shared by the Blender take and the offline player.
No mesh cache or authoring modules are needed to re-encode the movies.
"""
from pathlib import Path
from functools import lru_cache
import json,os
ACT=Path(__file__).resolve().parent
WORK=Path(os.environ.get('REDLINE_ACTING',ACT.parent/'scratch'/'cues')).resolve()
FPS=30
FIRST=61
LENGTH=192
LAST=FIRST+LENGTH
PERIOD=LENGTH/FPS
STILL=131
ENTRY=2.95
FINGERS=('Little','Ring','Middle','Index')

@lru_cache(None)
def score():
    # Freeze fps, touch and beats from seat/score.cjs. Future edits to the
    # live page must not change the clock when this take is rebuilt.
    return json.loads((ACT/'tapping.json').read_text('utf8'))

def notes():
    return [(FIRST+round((n['t']+ENTRY)*FPS),n['i']) for n in score()['beats']]
