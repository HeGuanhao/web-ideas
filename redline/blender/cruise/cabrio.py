"""A separate, photographic *upper cockpit* set. No pose keys are edited.
The screen, door skin and passenger trim come from the project GLBs. The
rig, driver, wheel, arm support and chair are the exact fitted study at 49.
"""
from pathlib import Path
import sys,math,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armature import *
from buck import coat
from bind import save
import cyclorama as plate
from cabrio_fit import parts
from proof import record
from pane import glazing
SHOTS={
 'road':(43.3,1.34,1.549,(80.,21.,106.),879.,3340.,10.),
 'frame':(44.6,1.,1.679,(65.,24.,66.),746.,3340.,10.),
 'wide':(50.,2.7,1.935,(75.,137.,155.),1019.,4040.,10.),
 'gaze':(51.,3.1,.81,(16.,-168.,-87.),364.,1710.,10.),
 'nape':(73.,4.8,1.435,(52.,-111.,38.),704.,2180.,10.),
}
def prop_materials():
    def matte(label,rgb,metal,rough,clear=0.):
        m=coat('Cabin set   /   '+label,rgb,metal,rough)
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Coat Weight'].default_value=clear
        bs.inputs['Coat Roughness'].default_value=.146
        return m
    pane=matte('Laminated light',(.77,.73,.74),0.,.06)
    glazing(pane,True)
    tree=pane.node_tree
    layer=next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
    layer.inputs['Base Color'].default_value=(.012,.015,.02,1.)
    layer.inputs['Roughness'].default_value=.116
    tree.nodes['Reflected softbox'].inputs[0].default_value=(.61,.51,.549,1.)
    rubber=matte('Gasket',(.0067,.004,.007),0.,.6)
    shell=matte('Obsidian',(.0104,.0077,.0109),.55,.228,.93)
    bright=matte('Chrome',(.78,.701,.674),.98,.147,.22)
    oxid=matte('Satin',(.264,.222,.206),.812,.289)
    rear=matte('Silver',(.63,.71,.77),1.,.102)
    rug=matte('Carmine',(.209,.005,.009),.12,.238,.66)
    grain=matte('Cabin pad',(.027,.012,.015),0.,.521)
    hides=next(m for m in bpy.data.materials if m.name.startswith('Studio') and 'Oxblood' in m.name)
    fil=matte('Saddle thread',(.34,.15,.083),0.,.598)
    def pick(name):
        name=name.lower()
        if 'windscreen' in name:return pane
        if 'obsidian' in name:return shell
        if 'vermilion' in name:return rug
        if 'silvered' in name:return rear
        if 'satin' in name or 'steel' in name or 'brass' in name:return oxid
        if 'polished' in name or 'mirror' in name:return bright
        if 'saddle thread' in name:return fil
        if any(k in name for k in ('piping','oxblood','woven')):return hides
        if 'walnut' in name:return next(m for m in bpy.data.materials if m.name=='Studio   /   Veneer')
        if 'dashboard' in name:return grain
        return rubber
    return pick

def install(sc,folder):
    col=bpy.data.collections.new('73   /   Cabin • portrait set')
    sc.collection.children.link(col)
    pick=prop_materials()
    for name,v,t,n in parts(folder):
        mesh=bpy.data.meshes.new('Set • '+name)
        mesh.from_pydata(stage(v).tolist(),[],t.tolist())
        mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(t),dtype=bool))
        mesh.normals_split_custom_set_from_vertices(n.tolist())
        mesh.materials.append(pick(name))
        ob=bpy.data.objects.new(mesh.name,mesh)
        col.objects.link(ob)
    # Keep the fitted seat, wheel and actual arm rest. Hide the floor
    # support bars and mount hardware that belong only to the open buck.
    buck=next(c for c in sc.collection.children if c.name.startswith('70 '))
    for ob in list(buck.objects):
        if not ob.name.startswith(('Buck • Cushion','Buck • Backrest','Buck • wheel','Buck • Leather landing','Buck • Steering shaft')):
            buck.objects.unlink(ob)
    # Native foreground trim hugging the lower edge of the original pad.
    def trim(name,pts,r,mat):
        data=bpy.data.curves.new(name,'CURVE')
        data.dimensions='3D'
        data.bevel_depth=r*.001
        data.bevel_resolution=6
        data.resolution_u=10
        curve=data.splines.new('POLY');curve.points.add(len(pts)-1)
        points=np.column_stack((stage(pts),np.ones(len(pts)))).astype('f')
        curve.points.foreach_set('co',points.ravel())
        obj=bpy.data.objects.new(name,data)
        data.materials.append(pick(mat))
        col.objects.link(obj)
    # Two narrow specular lines read the actual edge without touching
    # the fingers. The load-bearing leather and the glove never move.
    d=np.linspace(-583.,701.,156)
    x=357.7-.000033*(d-40.)**2
    h=361.65-.000043*(d-86.)**2
    trim('Cap • welt',xyz(x-15.5,d,h+21.4),24.1,'obsidian')
    trim('Cap • long trim',xyz(x,d,h),5.05,'polished')
    trim('Cap • shadow',xyz(x+2.,d,h+6.4),2.5,'rubber')
    trim('Cap • return',xyz(x-8.9,d,h+23.6),15.8,'obsidian')
    trim('Cap • leather',xyz(x-37.,d,h+19.6),15.75,'dashboard')
    trim('Cap • lining',xyz(x-11.,d,h+10.8),9.28,'obsidian')
    trim('Cap • glint',xyz(x+3.8,d,h+7.2),1.38,'satin')
    dashboard(col,pick)
    return col

def dashboard(col,pick):
    # A leather top roll and a raised instrument hood enclose the universal
    # joint. The centreline always follows the actual wheel assembly.
    def mesh(name,p,mat):
        r,n=p.shape[:2]
        u=np.arange((r-1)*n).reshape(-1,n)
        v=np.roll(u,-1,axis=1)
        faces=np.stack((u,v,v+n,u+n),axis=-1).reshape(-1,4).tolist()
        faces+=[list(range(n))[::-1],list(range((r-1)*n,r*n))]
        data=bpy.data.meshes.new(name)
        data.from_pydata(stage(p.reshape(-1,3)).tolist(),[],faces)
        data.update()
        data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        data.materials.append(mat)
        obj=bpy.data.objects.new(name,data);col.objects.link(obj)
        return obj
    from furniture import closed
    rim=closed([(617.,400.),(609.,370.),(606.,330.),(608.,320.),(617.,315.),(686.,310.),(750.,313.),(819.,321.),(849.,352.),(833.,432.),(646.,439.)])
    X=np.linspace(-1036.,301.,193)[:,None]
    D,H=rim.T
    U=D[None,:]-86.*((X+379.)/747.)**2
    G=H[None,:]-2.*np.cos(X/270.)
    mesh('Dash • top',xyz(X,U,G),pick('dashboard'))
    d=np.array([601.,605.,615.,624.,647.,692.,738.,788.])[:,None]
    t=np.linspace(0.,2.*np.pi,96,endpoint=False)[None,:]
    # Bellmouth around the column, disappearing into the pad at the glass.
    r=np.array([.83,.94,.995,1.,.99,.92,.77,.44])[:,None]
    x=-6.+np.cos(t)*169.*r
    z=288.+np.sin(t)*108.*r+(d-601.)*.238
    mesh('Gauge hood • hand formed',xyz(x,d,z),pick('dashboard'))
    # Double welt along the binnacle shoulder. Keep it tangent to the
    # rolled cover, with the stitching following the arc in leather space.
    for delta,rr,dy in ((0.,2.16,'dashboard'),(6.5,.58,'saddle thread')):
        t0=np.linspace(-np.pi+.098,-.098,157)[:,None]
        circle=np.linspace(0.,2.*np.pi,11,endpoint=False)[None,:]
        proj=np.array([681.+delta])
        r0=np.interp(681.+delta,d[:,0],r[:,0])
        x0=-6.+np.cos(t0)*(169.*r0+rr*.12+rr*np.cos(circle))
        z0=288.+np.sin(t0)*(108.*r0+rr*.12+rr*np.cos(circle))+(proj-601.)*.238
        mesh('Gauge hood • seam',xyz(x0,proj+rr*np.sin(circle),z0),pick(dy))
    for label,sections,c in [('Column • return',[(142,17),(143,19),(178,19),(231,22),(285,25)],'satin'),
                        ('Column • socket',[(169,22),(172,26),(176,28),(180,30),(187,32),(199,44),(234,48)],'obsidian'),
                        ('Column • reveal',[(169,23),(171,25),(174,26),(176,27)],'polished')]:
        a,rad=np.array(sections,float).T[:,:,None]
        base=W[None,None,:]+AXLE[None,None,:]*a[:,:,None]
        mesh(label,base+xyz(rad*np.cos(t),-rad*np.sin(t)*AXLE[2],rad*np.sin(t)*AXLE[1]),pick(c))
def light(sc):
    world=sc.world.node_tree
    ramp=next(n for n in world.nodes if n.type=='VALTORGB').color_ramp
    a,b=ramp.elements
    a.position=.055
    a.color=(.178,.027,.049,1.)
    b.position=1.
    b.color=(.032,.0039,.0098,1.)
    world.nodes['Background'].inputs[0].default_value=(.29,.256,.317,1.)
    world.nodes['Background'].inputs[1].default_value=.163
    for group in sc.collection.children:
        if group.name.startswith('71 '):
            for obj in group.objects:
                if obj.type=='MESH':obj.hide_render=True
    main={'Large silk':.573,'Full length right':.49,'Window':.63,'Front bounce':.48,
          'Door • long silk':.52,'Edge   /   left':.64,'Rake':.782,'Silk • cheek':.76}
    for obj in sc.objects:
        if obj.type!='LIGHT':continue
        obj.data.energy*=main.get(obj.name,.705)
        if obj.name in ('Large silk','Full length right','Front bounce','Window'):obj.visible_glossy=False
    def area(label,at,dst,size,watts,tint,gloss=True):
        lamp=bpy.data.lights.new(label,'AREA')
        lamp.shape='RECTANGLE'
        lamp.size,lamp.size_y=size
        lamp.energy=watts;lamp.color=tint
        obj=bpy.data.objects.new(label,lamp)
        sc.collection.objects.link(obj)
        obj.location=point(at)
        obj.visible_glossy=gloss
        obj.rotation_euler=(point(dst)-obj.location).to_track_quat('-Z','Y').to_euler()
    head=[-1.,-134.,-108.]
    area('Window • edge',[866.,-718.,-523.],head,(.356,.937),31.,(1.,.618,.646),False)
    area('Window • eye',[872.,907.,-285.],head,(.078,.107),2.8,(1.,.852,.86))
    area('Window • glint',[1018.,741.,-316.],head,(.090,.038),.856,(1.,.934,.91))
    area('Window • side silk',[1260.,177.,-463.],head,(.932,1.14),22.7,(1.,.925,.934),False)
    area('Window • screen left',[-1495.,1279.,-614.],[271.,619.,17.],(.228,2.52),72.,(.879,.884,1.))
    area('Door reflection',[1557.,-1289.,-714.],[354.,123.,405.],(.138,2.87),15.72,(1.,.923,.89))
    field=sc.objects['Door reflection']
    field.rotation_euler=(point([354.,123.,405.])-field.location).to_track_quat('-Z','X').to_euler()
    field.data.size,field.data.size_y=4.6,.114
    area('Window • ruby',[-771.,-1513.,-141.],[60.,-323.,174.],(.478,1.099),38.,(1.,.209,.21))
    area('Window • ceiling',[1653.,-264.,-1462.],[294.,470.,255.],(2.678,.076),49.7,(1.,.928,.901))
    for label in ('Window • ruby','Window • ceiling','Window • screen left'):
        sc.objects[label].visible_glossy=False
    sc.view_settings.exposure=-1.051
def cameras(sc):
    plate.SHOTS.clear();plate.SHOTS.update(SHOTS)
    plate.camera_set(sc)
    focus=point([18.,-91.,-113.])
    for k in SHOTS:
        cam=sc.objects['Study • '+k]
        lens=cam.data
        lens.dof.use_dof=True
        lens.dof.aperture_fstop=8.2 if k!='gaze' else 9.4
        lens.dof.aperture_blades=9
        lens.dof.focus_distance=(cam.location-focus).dot(cam.rotation_euler.to_matrix()@Vector((0.,0.,1.)))
def main(sc,src,out,w,spp,master,labels):
    sc.frame_set(SEATED)
    install(sc,src)
    light(sc)
    cameras(sc)
    sc.cycles.device=plate.gpu()
    sc.render.use_simplify=True
    sc.render.simplify_subdivision_render=1 if spp>15 else 0
    sc.render.use_persistent_data=True
    sc.cycles.samples=spp
    sc.cycles.use_denoising=True
    sc.cycles.adaptive_threshold=.006 if spp>=24 else .019
    out.mkdir(parents=True,exist_ok=True)
    plate.view(sc,labels[0],w)
    sc.render.filepath='//renders/road.png'
    sc.name='REDLINE    /    Atelier · F49'
    sc.frame_start=49;sc.frame_end=49
    sc.use_preview_range=False
    sc['release']='B • upper-cabin lighting study / pose locked at 49'
    sc['lighting set']='Foreground glass, door shell, upper trim, binnacle and buck. Not a complete vehicle.'
    note=bpy.data.texts['00   /   请先阅读.txt']
    note.clear()
    note.write("""驾驶位试光  /  第 49 帧
本文件是上半车摄影布景。原项目的挡风玻璃、上部门板和部分乘客侧内饰，
按坐姿台架的承托位置试装。相机、车体与灯光独立于站姿和坐姿校验文件。
保留同一套第 49 帧人物、握盘手型、方向盘、承腕面及靠背。此处只有静帧。
只检查摄影机内的构图与反射。未装配完整底盘和脚舱。完整人体请打开坐姿主文件。
""")
    baseline=json.loads((src.parent/'film'/'door.json').read_text())['pose']
    if master!='-':
        assert record(sc)['pose']==baseline
        # Refuse to publish a portrait with a sleeve caught in the chrome.
        from cabrio_audit import test
        test(sc,src)
        save(master)
    for k in labels:
        plate.view(sc,k,min(w,1776) if k=='gaze' else w)
        snap=record(sc)
        assert snap['pose']==baseline
        print('CABRIO',k,sc.camera.data.lens,sc.camera.data.dof.focus_distance,snap['pose'][:16],flush=True)
        sc.render.filepath=str(out/(k+'.png'))
        bpy.ops.render.render(write_still=True)
        (out/(k+'.json')).write_text(json.dumps(snap,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    source,folder,w,s,target,*keys=sys.argv[sys.argv.index('--')+1:]
    main(bpy.context.scene,Path(source).resolve(),Path(folder).resolve(),int(w),int(s),target,keys or ['road'])
