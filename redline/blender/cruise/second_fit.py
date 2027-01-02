"""Fit the seated sleeve caps and dorsal glove on the evaluated B pose.
Keep the bind shape and every bone channel as delivered. A smooth field in
seat coordinates transports the seam rolls and individual stitches too.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proof import record
from armature import *
from bind import save
from correctives import FIELD
import cyclorama as plate

def drape(p,left):
    x,d,z=p.T
    if left:
        # Shorten the vertical scye and move its lower front quadrant
        # laterally. The pull lives in the shared chest and sleeve panel.
        flank=ease(x,101.,185.)*ease(x,323.,231.)*ease(d,-282.,-161.)
        scye=flank*bell((z-174.)/84.)
        # Flatten the heel of the shoulder tape, let the deltoid roll once.
        rail=ease(x,150.,188.)*ease(x,340.,297.)*ease(z,145.,35.)
        rail*=bell((d+238.-.15*(x-207.))/70.)
        crown=-6.87*bell((x-227.)/29.8)+4.08*bell((x-292.)/38.)
        bicep=bell((x-292.)/78.)*ease(d,-210.,-115.)*bell((z-146.)/89.)
        dx=12.1*scye-6.1*bell((x-331.)/64.)*bell((z-134.)/75.)*ease(d,-267.,-183.)
        dd=-9.3*bicep-3.2*scye+2.25*rail
        dz=-19.36*scye+crown*rail+2.55*bicep
    else:
        u=-x
        cap=ease(u,106.,185.)*ease(u,275.,208.)*ease(z,103.,48.)
        # Carry the shoulder through to the raised sleeve. Lower the
        # isolated crest near mid-biceps without touching the crook.
        cut=cap*(-7.52*bell((d+41.)/36.)+11.46*bell((d-31.)/54.)+1.38*bell((d-97.)/41.))
        under=ease(u,82.,147.)*ease(u,268.,202.)*bell((d+44.)/96.)*bell((z-153.)/68.)
        flank=ease(u,122.,211.)*bell((d-30.)/106.)*bell((z-84.)/89.)
        dz=cut-13.85*under
        dx=-6.5*under+4.4*flank
        dd=5.9*under
    return p+xyz(dx,dd,dz)

def dorsal(p):
    x,y,z=p.T
    # Curve the transverse arch of the metacarpals. Leave the underside
    # untouched, including the narrow support patch at the wrist.
    w=ease(x,394.,430.)*ease(z,306.,339.)*ease(z,405.,364.)
    ridge=bell((y-174.-.31*(z-351.))/39.)
    dorsal=(5.35*ridge+1.12)*bell((z-349.)/39.)
    # Low, offset heads below the knuckle seam, ending before the PIP.
    arch=0.
    for d,h,a in [(145.,369.,2.8),(169.,365.,3.2),(193.,361.,3.45),(216.,354.,2.93)]:
        arch+=a*bell((y-d-.24*(z-h))/9.35)*bell((z-h)/12.25)
    thumb=bell((y-197.)/18.5)*bell((z-341.)/18.2)*ease(x,355.,381.)*ease(x,422.,397.)
    # Roll the ulnar edge inwards a little. The proximal row is
    # crowned, not an aligned bar. The fingertips keep their endpoints.
    roll=ease(z,318.,365.)*ease(z,437.,402.)*ease(x,397.,425.)
    u=(y-183.-.3*(z-369.))/51.
    knuckle=roll*(2.45-5.7*u**2+1.33*u)
    return p+xyz(w*(dorsal*.83+arch*.87)+knuckle,2.45*thumb+.034*w*(y-178.)+.024*roll*(y-179.),-2.65*w*ridge-2.28*thumb+1.83*roll*u)

def revised(i,q):
    if i>=208:return dorsal(q)
    return drape(q,i in (108,*range(123,133)))

REFITTED_IDS=(108,109,*range(110,120),*range(123,133),208,*range(217,242))
def fit(sc):
    sc.frame_set(SEATED);bpy.context.view_layer.update()
    basis=matrix_set(sc.objects[RIG])
    before=record(sc)['pose']
    edits={}
    for i in REFITTED_IDS:
        e=BIND[i];ob=sc.objects[e['name']]
        q=np.load(OUT/'panels'/(str(i)+'.npy')).astype(float)
        target=revised(i,q)
        delta=length(target-q)
        if delta.max()<.002:continue
        edits[i]=round(float(delta.max()),4)
        w=weights(rest(i),e['group'],e['name'])
        mesh=e['kind']=='MESH'
        if mesh:
            w=np.rint(1024.*w)
            w/=w.sum(1,keepdims=True)
        raw=stage(reverse(target,w,basis)).astype('f')
        if mesh:
            key=ob.data.shape_keys.key_blocks['49  /  At wheel']
            key.data.foreach_set('co',raw.ravel())
            ob.data.update()
        else:
            neutral=np.empty_like(raw)
            ob.data.attributes['position'].data.foreach_get('vector',neutral.ravel())
            ob.data.attributes[FIELD].data.foreach_set('vector',(raw-neutral).ravel())
        ob.data.update_tag()
    bpy.context.view_layer.update()
    assert record(sc)['pose']==before
    sc['shoulder and glove refit']='B2 / 49 · armhole lift, cap, biceps and transverse palmar arch'
    print('Refitted',edits,flush=True)
    return before

def study(sc):
    # Narrow, soft card above the door to read the glove as rolled leather.
    g=bpy.data.lights.new('Glove • reflection card','AREA')
    g.shape='RECTANGLE';g.size=.17;g.size_y=.357
    g.energy=3.42;g.color=(.90,.911,1.)
    obj=bpy.data.objects.new(g.name,g)
    sc.collection.objects.link(obj)
    obj.location=point([739.,-73.,199.])
    obj.rotation_euler=(point([429.,178.,352.])-obj.location).to_track_quat('-Z','Y').to_euler()

DETAILS={'edge':(15.,10.,1.39,(409.,176.,365.),248.,1220.,10.),
         'palm':(44.3,6.8,1.32,(404.,175.,363.),244.,1220.,10.),
         'cut':(43.3,1.34,1.646,(79.,42.,133.),724.,3340.,10.),
         'seam':(50.,8.2,1.356,(243.,-144.,129.),509.,1833.,10.)}
def main():
    path,w,spp,master,*labels=sys.argv[sys.argv.index('--')+1:]
    path=Path(path).resolve();path.mkdir(parents=True,exist_ok=True)
    sc=bpy.context.scene
    if master!='orig':fit(sc)
    if master not in ('orig','base'):study(sc)
    if labels and any(k in ('frame','road','wide') for k in labels):
        plate.SHOTS.clear()
        plate.SHOTS.update(DETAILS)
        plate.camera_set(sc)
    if master not in ('-','orig','base'):
        if 'frame' in labels:
            from cabrio_audit import test
            test(sc,path)
        sc['refit controls']='B2 / 49 · same pose as B · revised shoulder, upper sleeve and glove'
        plate.view(sc,labels[0] if labels else 'door',int(w))
        sc.render.filepath='//renders/shoulder.png'
        save(master)
    sc.cycles.device=plate.gpu()
    sc.render.use_simplify=True
    sc.render.simplify_subdivision_render=1 if int(spp)>15 else 0
    sc.render.use_persistent_data=True
    sc.cycles.samples=int(spp)
    sc.cycles.use_denoising=True
    sc.cycles.adaptive_threshold=.009 if int(spp)>=19 else .019
    for k in labels:
        plate.view(sc,k,int(w))
        snap=record(sc)
        sc.render.filepath=str(path/(k+'.png'))
        print('B2',k,snap['pose'][:12],flush=True)
        bpy.ops.render.render(write_still=True)
        (path/(k+'.json')).write_text(json.dumps(snap,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':main()
