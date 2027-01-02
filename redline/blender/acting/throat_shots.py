"""Small Cycles crops for testing the jaw, strap muscles and collar in motion."""
from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frames import render
root,*frames=sys.argv[sys.argv.index('--')+1:]
sc=bpy.context.scene
r=sc.render
r.use_border=True
r.use_crop_to_border=True
r.border_min_x=.24;r.border_max_x=.8
r.border_min_y=.154;r.border_max_y=.56
render(sc,root,1250,22,0,['actor@'+','.join(frames or ['131','61','102','228'])])
