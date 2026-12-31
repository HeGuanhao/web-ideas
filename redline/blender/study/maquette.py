"""Small platform-aware launcher for the REDLINE modeling review.
Example from redline: python blender/study/maquette.py --stage look --views front,three,profile
"""
from pathlib import Path
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
def find_blender():
    located=shutil.which("blender")
    if located:
        return located
    if os.name=='nt':
        root=Path(os.environ.get("ProgramFiles","C:/Program Files"))/"Blender Foundation"
        installs=sorted(root.glob('Blender */blender.exe'),reverse=True)
        if installs:
            return str(installs[0])
    if sys.platform=='darwin':
        return "/Applications/Blender.app/Contents/MacOS/Blender"
    raise SystemExit('Put Blender on PATH or run studio.py with Blender directly.')

if __name__=='__main__':
    cmd=[find_blender(),"--background","--factory-startup","--python-exit-code","1",
         "--python",str(HERE/"studio.py"),"--",*sys.argv[1:]]
    sys.exit(subprocess.call(cmd,cwd=str(HERE.parents[1])))
