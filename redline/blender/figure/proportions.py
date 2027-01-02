"""Standing fit studies. Raw workshop values are millimetres.
Use a shared head, eye level, centre line and ground for all
measurements. The approved fit B is applied directly to sewn panels.
"""
import bpy
from mathutils import Matrix,Vector
from pattern import xyz,TO,G,H,sample,np

# Vertical station, lateral move of torso, lateral move of outer sleeve.
# Keep the original size at neck, wrist, cuffs and hem.
CURVE=[
(100,0,0),(150,0,0),(164,1.8,1.8),(180,9.4,9.4),(195,17,19.5),
(210,19.8,28.6),(220,21,35.2),(240,21,42.4),(255,20,44.3),
(270,19,43.3),(280,18.6,41.1),(300,17,33.7),(320,16.25,25.1),
(335,15.3,19.55),(355,13,13.6),(370,11.1,10.2),(385,9,7.3),
(405,7.5,5.4),(433,7.4,3.8),(460,7.55,2.3),(490,8.3,1.1),
(535,8.5,0),(590,4,0),(658,.15,0),(690,0,0),(1000,0,0)]

def head_size(sc,factor):
    """Rescale rigidly around the point under the chin. The lower neck
    is pinned inside the collar. All children follow their parent once.
    """
    pivot=Vector((0.,-.018,-.120))
    transf=Matrix.Translation(pivot)@Matrix.Scale(factor,4)@Matrix.Translation(-pivot)
    ob=bpy.data.objects['01   /   Visage  •  ears  •  neck']
    local=np.array(ob.matrix_world.inverted()@pivot)
    seq=ob.data.vertices
    p=np.empty((len(seq),3),'f')
    seq.foreach_get('co',p.ravel())
    h=p[:,2]*-1000+sc.get('neck drop mm',0.)
    p+=(p-local)*((1/factor)-1)*H(h,109.,166.)[:,None]
    seq.foreach_set('co',p.ravel())
    ob.data.update()
    done=set()
    for col in sc.collection.children:
        if col.name[:2] not in ('01','02','03','04','05','06','96'):continue
        for ob in col.all_objects:
            if ob.parent is not None or ob in done:continue
            ob.matrix_world=transf@ob.matrix_world
            done.add(ob)
    sc['Head scale in fit study']=factor
    bpy.context.view_layer.update()

# Old surface -> final yoke seam in the sagittal plane of the tape.
# Both coordinates advance through the cap. This prevents a vertical
# projection from folding the outside of the sleeve into itself.
RIDGE=np.asarray([
    [74.9,161.,74.9,161.],[82.9,165.4,82.9,165.3],
    [94.2,167.3,94.5,168.7],[107.2,168.6,108.2,173.1],
    [121.8,171.2,124.,178.6],[138.,173.4,141.,184.5],
    [155.,175.5,159.5,191.3],[171.6,179.4,178.,198.2],
    [188.,185.2,197.,204.8],[202.,193.1,212.3,210.7],
    [206.2,196.9,217.52,212.8],[211.5,199.4,223.2,215.2],
    [217.3,203.4,229.1,218.4],[223.8,208.7,235.7,224.4],
    [231.4,215.4,242.6,233.1],[239.7,223.6,249.2,243.6],
    [247.5,233.1,254.9,255.4],[255.,243.9,259.8,268.],
    [261.5,255.6,263.9,281.1],[267.,267.5,267.3,294.4],
    [271.2,279.9,269.65,307.],[274.8,293.,271.1,318.7],
    [276.5,307.4,272.3,331.8],[276.4,322.8,273.4,344.],
    [276.9,338.3,274.5,356.5],[274.6,354.9,275.7,370.3],
    [274.7,370.9,276.7,383.6],[275.8,386.6,278.1,396.8],
    [278.1,401.9,279.7,409.5],[280.4,417.2,281.4,422.1],
    [282.1,432.2,282.9,434.],[283.6,448.,283.6,448.],
    [287.,480.,287.,480.]])
SLOPE=np.column_stack((RIDGE[:,0]+.66*RIDGE[:,1],RIDGE[:,2:]-RIDGE[:,:2]))

def tailored(a,d,h):
    active=(a>78.)&(h<484.)
    if not np.any(active):return a,d,h
    x,y,z=a[active],d[active],h[active]
    along=x+.66*z
    dx,dh=sample(SLOPE,along).T
    cover=H(x,76.,95.)*H(z,489.,362.)
    top=H(abs(y+14.),134.,25.)*H(z,361.,222.)*H(x,70.,92.)
    cap=H(x,186.,260.)*H(z,488.,412.)
    support=cover*np.maximum(cap,top)
    # Tailored, higher underarm and a slimmer attached sleeve. The same
    # change runs through the joined edges, underarm stitch and lining.
    inner=H(x,122.,166.)*H(x,226.,182.)*H(z,269.,402.)*H(z,511.,393.)*H(abs(y),124.,61.)
    ease=H(x,117.,181.)*H(z,193.,265.)*H(z,482.,372.)*H(abs(y),131.,76.)
    flush=8.17*G((x-211.)/31.)*H(abs(y+14.),19.,46.)*H(z,308.,223.)
    a[active]=x+support*dx+3.1*inner-flush
    d[active]=y-.103*ease*(y+4.)
    h[active]=z+support*dh-22.4*inner
    return a,d,h

ARM_FALL=[
    (255.,.0),(288.,-.28),(305.,-.72),(321.,-2.3),(333.,-5.91),
    (346.,-9.31),(369.,-10.54),(401.,-10.54),(439.,-9.61),
    (469.,-8.25),(490.,-6.24),(512.,-4.2),(555.,-1.22),
    (594.,0.),(731.,0.)]

def shape(p):
    x,d,h=(p/TO).T
    a=abs(x)
    u=H(a,60.,185.)
    sleeve=H(a,154.,224.)
    mid,out=sample(CURVE,h).T
    broad=u*((1.-sleeve)*mid+sleeve*out)
    drop=6.35*H(a,80.,194.)*H(h,325.,196.)
    # Sternum and zip are fixed. Let a shallow convexity turn past
    # each pec into the arm, with the back fuller over the scapula.
    volume=H(a,28.,76.)*H(a,179.,106.)*G((h-315.)/87.)
    depth=H(d,27.,93.)*2.2*volume-2.14*H(d,-28.,-95.)*volume
    depth+=1.9*H(a,152.,202.)*G((h-295.)/117.)*np.tanh(d/78.)
    # Ease the chest back from its round standing-block profile. Carry
    # the same displacement through both sides of the zipper and pockets.
    grade=H(a,205.,124.)
    lift=H(h,193.,283.)*(1.-.32*H(h,421.,531.))*H(h,666.,553.)
    depth-=grade*H(d,32.,104.)*(14.23*lift+1.39*G((h-365.)/66.))
    depth+=grade*H(d,-43.,-106.)*(7.18+7.09*H(h,152.,225.))*H(h,565.,296.)
    # Lower seat in the sleeve head. The outside line no longer has a
    # sudden horizontal bulge at the end of the shoulder stripe.
    peak=H(a,98.,175.)*H(h,267.,203.)
    drop-=peak*5.5
    x1=a+broad
    broad+=G((h-195.)/24.)*H(a,126.,183.)*4.15
    # Redistribute the cap volume toward the front, keeping the elbow.
    outer=H(x1,191.,264.)
    broad+=outer*(-5.55*G((h-264.)/39.)+2.55*G((h-325.)/32.))
    depth+=H(x1,144.,224.)*H(h,169.,284.)*H(h,539.,358.)*6.4
    u,v,w=tailored(a+broad,d+depth,h+drop)
    # Smooth the lateral head of the upper arm into its narrower shaft.
    # This acts below the shoulder line, so the shoulder width is locked.
    change=sample(ARM_FALL,w)[...,0]
    u+=change*H(u,149.,239.)
    # A softer join under the anterior deltoid. Keep the front relaxed
    # between the armhole and the beginning of the elbow crease.
    v-=H(u,182.,246.)*H(v,-35.,27.)*G((w-347.)/51.)*4.7
    return (xyz(np.sign(x)*u,v,w)*TO).astype('f')

def chest_ease(position):
    """Add room over the upper ribcage in final pattern coordinates (mm).

    The two front panels span the sternum. Their lower transition rises
    towards the anterior axillary fold. A shared field carries the vest,
    seam allowance, teeth and stitching before sewing and grain relaxation.
    """
    x,d,h=(position/TO).T
    a=abs(x)
    active=(h>210.)&(h<453.)&(a<189.)&(d>17.)
    if not np.any(active):return position
    u,v,w=a[active],d[active],h[active]
    front=H(v,17.,77.)*H(u,189.,126.)
    # The central tape and metal pull move together on a flat landing.
    bridge=6.3*H(w,210.,271.)*H(w,453.,366.)
    # Blend through the top of the open placket before the pull. Holding
    # the crest high avoids a second swell at the bottom of the V.
    bridge+=3.0*H(w,226.,282.)*H(w,334.,282.)
    # Bias fullness towards the outside of the chest, not the zipper.
    sweep=H(u,56.,171.)
    top=H(w,212.,302.-18.*sweep)
    lower=H(w,428.-42.*sweep,320.-22.*sweep)
    panel=(4.5+1.35*H(w,284.,329.))*H(u,12.,82.)*H(u,180.,107.)*top*lower
    result=position.copy()
    result[active,1]+=TO[1]*front*(bridge+panel)
    return result

class Fit:
    def __init__(self,sc,chest=False):
        self.chest=chest
        self.parts=[]
        self.sc=sc
        self.version=None
        for col in sc.collection.children:
            lining=chest and col.name.startswith('07 ')
            if not (lining or col.name.startswith('08 ')):continue
            done=set()
            for ob in col.all_objects:
                if lining and not ob.name.startswith(('Insert  /  crew','Sewn  /  crew','Sewn  /  interlock')):continue
                if ob.data in done:continue
                if ob.type=='MESH':seq,k=ob.data.vertices,'co'
                elif ob.type=='CURVES':seq,k=ob.data.attributes['position'].data,'vector'
                else:continue
                p=np.empty((len(seq),3),'f')
                seq.foreach_get(k,p.ravel())
                self.parts.append((ob,seq,k,p,lining))
                done.add(ob.data)
    def set(self,label):
        if self.version==label:return
        for ob,seq,k,p,lining in self.parts:
            if label!='B':raise ValueError('Use fitted proportions B')
            q=p if lining else shape(p)
            if self.chest:q=chest_ease(q)
            seq.foreach_set(k,q.ravel())
            if ob.type=='MESH':
                import grain
                if not lining:grain.grid_mesh(ob,q)
                ob.data.update()
            else:ob.data.update_tag()
        self.sc['Fit']=self.version=label
        bpy.context.view_layer.update()
