"""Orthographic, uniformly scaled character studies for art review."""
from pathlib import Path
import bpy,sys,os
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from standing import construct,OUT
from lookbook import camera,shoot
from proportions import head_size,Fit
from studio import cam,pt

def relight(sc):
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.63
    for ob in sc.objects:
        if ob.type!='LIGHT':continue
        if ob.name.startswith('Large silk'):
            ob.location=pt((-1440,1890,1450))
            ob.rotation_euler=(pt((0,0,-461))-ob.location).to_track_quat('-Z','Y').to_euler()
            ob.data.energy=144.
        elif ob.name.startswith('Full length'):ob.data.energy=26.
        elif ob.name.startswith('Top seam'):ob.data.energy=29.
        elif ob.name.startswith('Edge'):ob.data.energy*=.734
    sc.view_settings.exposure=-.16

def shot(c,key):
    if key.startswith('facing'):
        return cam(c,'Driver_'+key,float(key[6:]),.5,(0.,9.,-433.),788.,.636)
    if key.startswith('cuff'):
        return cam(c,'Driver_'+key,float(key[4:]),-5.,(251.,20.,-773.),147.,1.02)
    if key.startswith('knuckle'):
        return cam(c,'Driver_'+key,float(key[7:]),-6.,(224.,29.,-886.),191.,.90)
    if key.startswith('thumb'):
        return cam(c,'Driver_'+key,float(key[5:]),-3.,(208.,73.,-875.),78.,.787)
    if key.startswith('glove'):
        return cam(c,'Driver_'+key,float(key[5:]),-3.,(225.,30.,-866.),212.,.762)
    if key.startswith('pelvis'):
        return cam(c,'Driver_'+key,float(key[6:]),0,(0.,8.,-765.),514.,.947)
    if key.startswith('rise'):
        return cam(c,'Driver_'+key,float(key[4:]),1.,(0.,24.,-818.),437.,1.235)
    if key.startswith('knee'):
        return cam(c,'Driver_'+key,float(key[4:]),1.,(0.,-6.,-1187.),502.,1.18)
    if key.startswith('hem'):
        return cam(c,'Driver_'+key,float(key[3:]),3.,(0.,3.,-1636.),527.,1.493)
    if key.startswith('seat'):
        return cam(c,'Driver_'+key,float(key[4:]),0,(0.,8.,-886.),740.,.762)
    if key.startswith('drape'):
        return cam(c,'Driver_'+key,float(key[5:]),0,(0.,8.,-531.),758.,.892)
    if key.startswith('jacket'):
        return cam(c,'Driver_'+key,float(key[6:]),2,(0.,28.,-390.),704.,1.12)
    if key.startswith('torso'):
        return cam(c,'Driver_'+key,float(key[5:]),0,(0.,8.,-307.),776.,.762)
    if key.startswith('catalog'):
        # Subtle downward inclination to show the shadow under each shoe.
        return cam(c,'Driver_'+key,float(key[7:]),3.12,(0.,8.,-816.),805.,.394)
    if key.startswith('line'):
        return cam(c,'Driver_'+key,float(key[4:]),0,(0.,8.,-816.),805.,.394)
    return camera(c,key)

def run(args):
    folder,w,ss,parts,*takes=args
    sc=bpy.context.scene
    cams=construct(sc,parts)
    sc.cycles.adaptive_threshold=float(os.getenv('LIMIT','.018' if int(ss)<=28 else '.011'))
    root=OUT/folder
    print('BUILT',parts,len(bpy.data.objects),flush=True)
    relight(sc)
    head_size(sc,float(os.getenv('HEAD_SIZE','.946')))
    if 'h' not in parts:
        for name in ('01',):
            for c in sc.collection.children:
                if c.name.startswith(name):c.hide_render=True
    if os.getenv('CLOTH_TEST'):
        from fabriclight import dresslight
        dresslight(sc)
    if os.getenv('HIDE_FAR'):
        for col in sc.collection.children:
            if col.name[:2] not in ('08','11'):continue
            for ob in list(col.all_objects):
                if '.R' in ob.name:ob.hide_render=True
    if os.getenv('NO_DENOISE'):
        sc.cycles.use_denoising=False
    fit=Fit(sc)
    existing={}
    for key in takes:
        label,angle=key.split('_')
        fit.set(label)
        if os.getenv('SEW_TEST') and not sc.get('sewn shell'):
            import sew
            sew.finish(sc)
        if os.getenv('FIBRE_TEST') and not sc.get('short fibres'):
            import nap
            nap.dress(sc)
        if angle not in existing:existing[angle]=shot(cams,angle)
        shoot(sc,existing[angle],int(w),root/(key+'.png'),int(ss))

if __name__=='__main__':run(sys.argv[sys.argv.index('--')+1:])
