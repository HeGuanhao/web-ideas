"""Measure native pose before subdivision. Verifies both neutral and seated
coordinates of the garment, including curves, in actual Blender world space."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
import json
def geometry(o,dg):
    g=o.evaluated_get(dg)
    m=np.array(g.matrix_world)
    a=g.data.attributes['position'].data
    v=np.empty((len(a),3),'f')
    a.foreach_get('vector',v.ravel())
    return local(v@m[:3,:3].T+m[:3,3])
def test(sc,final=False,seat_adjustment=None):
    mods=[]
    if final and 'shoulder and glove refit' in sc:
        from second_fit import revised,REFITTED_IDS
    for i,e in enumerate(BIND):
        o=sc.objects[e['name']]
        for m in o.modifiers:
            if m.type in ('SUBSURF','SOLIDIFY','BEVEL','WEIGHTED_NORMAL') and m.show_viewport:
                m.show_viewport=False;mods.append(m)
    rig=sc.objects[RIG]
    result=check(sc,rig,True)
    for f in (1,SEATED):
        sc.frame_set(f);bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        mats=matrix_set(rig)
        errors=[]
        for i,e in enumerate(BIND):
            ob=sc.objects[e['name']]
            if ob.hide_viewport:continue
            q=geometry(ob,dg)
            p=rest(i)
            expect=p if f==1 else (skin(p,weights(p,e['group'],e['name']),mats) if not final else np.load(OUT/'panels'/(str(i)+'.npy')))
            if f==SEATED and final and e['group'] in (1,2):
                from finish import glance
                expect=expect+glance(i)
            if f==SEATED and final and 'shoulder and glove refit' in sc and i in REFITTED_IDS:
                expect=revised(i,expect.astype(float))
            if f==SEATED and final and seat_adjustment is not None:
                expect=seat_adjustment(i,expect)
            err=length(q-expect)
            errors.append((float(err.max()),i))
        print('SURFACE',f,len(errors),'maxima',sorted(errors,reverse=True)[:5],flush=True)
        result[int(f==SEATED)].update(surface_error_mm=max(errors)[0],components=len(errors))
        if final:
            assert len(errors)==len(BIND), (len(errors),len(BIND))
            assert max(errors)[0]<.06, sorted(errors,reverse=True)[:4]
    for m in mods:m.show_viewport=True
    return result
if __name__=='__main__':
    result=test(bpy.context.scene,'--finished' in sys.argv)
    if '--audit' in sys.argv:
        dest=Path(sys.argv[sys.argv.index('--audit')+1])
        dest.mkdir(parents=True,exist_ok=True)
        (dest/'inspection.json').write_text(json.dumps(result,indent=2),encoding='utf8')
