"""Blender build entry. All artwork is reconstructed in world space."""
import sys,os,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from forms import *
ROOT2=Path(__file__).resolve().parent
RUN=ROOT2.parent/'scratch'/'portrait2'
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=setup(bpy.context.scene)
    sc.name='REDLINE II   /   Head'
    palette()
    c=collection('01   /   Head')
    from planes import refine
    head=refine(skin(c))
    if DETAIL:
        from surface import complexion
        complexion(head)
    eyes=collection('02   /   Gaze')
    import eyes as look
    sf=Surface(head)
    look.build_eyes(eyes,sf)
    if DETAIL:
        from anatomy import fit_gaze
        fit_gaze(head,eyes)
        del sf
        sf=Surface(head)
        look.lower_lashes(eyes,sf)
    brows=collection('03   /   Brow')
    for s in (-1,1):look.eyebrow(brows,s,sf)
    look.mole(c,sf)
    import hardware
    hw=collection('04   /   Optics')
    ears=collection('05   /   Hoop')
    hardware.fittings(hw,ears)
    from groom import Groom
    comb=Groom(collection('06   /   Silver'),detail=float(os.getenv('HAIR','1')))
    comb.cap(sf);comb.cascade();comb.sides();comb.sweep();comb.fall();comb.brush();comb.fringe();comb.accents();comb.whispers();comb.cowlick()
    if DETAIL:
        from wind import lace,slips
        lace(comb);slips(comb)
        from hairline import wire
        wire(comb,sf)
    from collar import support
    support(collection('07   /   Collar'))
    sc.render.hair_type='STRIP'
    l=collection('90   /   Studio')
    light_rig(l)
    cams=collection('91   /   View')
    return sc,cams,head

def frame(cams,shot):
    study=DETAIL or bpy.context.scene.get('material study',False)
    if shot=='stand':return cam(cams,shot,0.,1.,(0,18,-158),264.,2.22)
    if shot=='edging':return cam(cams,shot,24.,12.,(78,10,-157),106.,1.38,1500)
    if shot=='twobrows':return cam(cams,shot,0.,0.,(0,94,7),136.,2.74)
    if shot=='bridge':return cam(cams,shot,90.,0.,(0,106,-9),68.,1.13,10500)
    if shot=='saddle':return cam(cams,shot,56.,-9.,(10,106,-6),81,1.21,775)
    if shot=='temple':return cam(cams,shot,32.,0.,(54,76,-3),59.,1.1,830)
    if shot=='cheek':return cam(cams,shot,22.,0.,(28,85,-37),101.,1.44,830)
    if shot=='part':return cam(cams,shot,10.,1,(9,99,57.),83.,1.63)
    if shot=='part0':return cam(cams,shot,0.,0,(7,99,54.),100.,1.61)
    if shot=='part35':return cam(cams,shot,35.,6,(9,99,56.),104.,1.63)
    if shot=='ridge':return cam(cams,shot,58.,-7.,(30,96,11),61.,1.59,608)
    if shot=='cilium':return cam(cams,shot,69.,13.,(30,97,13.4),57.,1.67,554)
    if shot=='brow':return cam(cams,shot,1,.4,(31,94,7),67,1.84)
    if shot=='lash':return cam(cams,shot,33.,-4.,(35,91,3),72,1.61,575)
    if shot=='lock':return cam(cams,shot,33.,6.,(38,65,59),208,1.35)
    if shot=='gaze':
        c=cam(cams,shot,17.35,1.2,(0,43,-30),94,.8,1050)
        c.rotation_euler.rotate_axis('Z',-.132)
        c.data.shift_x=.231
        c.data.shift_y=.365
        return c
    if shot=='window':
        c=cam(cams,shot,18.0,5.7,(-20,46,-55),256,.8,1193)
        c.rotation_euler.rotate_axis('Z',-.201)
        return c
    if shot=='windoweye':
        # Same rays as the region x=.44..69, y=.524..648 in the cover shot.
        c=cam(cams,shot,17.35,1.2,(0,43,-30),331*.25,.2/.124,1050)
        c.rotation_euler.rotate_axis('Z',-.132)
        c.data.shift_x=.26
        c.data.shift_y=.43
        return c
    if shot=='passenger':
        c=cam(cams,shot,14,4,(0,46,-40),259,.8125,1193)
        c.rotation_euler.rotate_axis('Z',-.176)
        return c
    if shot=='cover':
        c=cam(cams,shot,17.35,1.2,(0,43,-30),331 if study else 309,.8,1050)
        c.rotation_euler.rotate_axis('Z',-.132)
        return c
    if shot=='hero':
        c=cam(cams,shot,26.5,-2.4,(0,40,-29),336 if study else 311,.8,997)
        c.rotation_euler.rotate_axis('Z',-.12)
        return c
    if shot=='cloth':return cam(cams,shot,37,4,(63,46,-175),147,1.38)
    if shot=='weave':return cam(cams,shot,46,6,(78,6,-161),86,1.47)
    if shot=='throat':return cam(cams,shot,13,3,(0,19,-138),283,1.45)
    if shot=='eye':return cam(cams,shot,0,1,(27,90,0),87,1.6)
    if shot=='mouth':return cam(cams,shot,22,0,(0,100,-68),107,1.1)
    if shot=='lower':return cam(cams,shot,25,-19,(0,75,-46),173,.95)
    if shot=='approach':return cam(cams,shot,19,6,(0,53,-36),243,.875,982)
    if shot=='ear':return cam(cams,shot,78,0,(77,0,-19),81,.85)
    if shot=='face':return cam(cams,shot,0,0,(0,55,-38),164,.9)
    if shot=='jaw':return cam(cams,shot,57,-12,(0,42,-80),205,1.4)
    if shot=='crown':return cam(cams,shot,147,47,(0,-18,20),324,.875)
    if shot.startswith('sculpt'):
        return cam(cams,shot,float(shot[6:]),0,(0,14,-20),271,.833)
    if shot=='pair':return cam(cams,shot,8,2.,(0,71,-3.),163,1.82,1140)
    if shot=='nape':return cam(cams,shot,163,1,(0,-45,-32),229,1.2)
    if shot=='tilt':return cam(cams,shot,-30,17,(0,34,-27),336 if study else 298,.8,1050)
    if shot=='lift':return cam(cams,shot,35,-14,(0,28,-33),342 if study else 294,.8,1090)
    if shot=='bust':return cam(cams,shot,21,1.5,(0,10,-81),568,1.12,1567)
    if shot=='direct':return cam(cams,shot,0,1,(0,55,-36),233,.81,1010)
    if shot=='right':return cam(cams,shot,-21,2.,(0,47,-28),332 if study else 294,.8,1250)
    if shot=='calm':return cam(cams,shot,5.3,.45,(0,43,-30),322 if study else 300,.8,1250)
    return cam(cams,shot,float(shot),0,(0,5,-29),344 if study else 308,.8)
def main(args):
    tag,w,ss,*shots=args
    sc,cams,head=build()
    from inspect_mesh import check
    check(head)
    for shot in shots:
        c=frame(cams,shot)
        shoot(sc,c,int(w),RUN/tag/(shot+'.png'),int(ss))
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
