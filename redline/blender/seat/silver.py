"""V2 B colour proof on the real Cycles groom and the dressed, seated meshes.

Run on a saved grey seat file. Neither the standing nor the grey archive is
modified. All colour layers follow the skin and remain visible in the native
material editor, even when the head turns. Only Blender's NumPy is required.
"""
from pathlib import Path
import sys,os,math
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from surface import Graph
import performance
from studio import gpu
sc=bpy.context.scene
def find(token):
    return next(m for m in bpy.data.materials if m.users and token in m.name)
def color(x):
    return (*x,1.)
def pigment(g,s,tone,label):
    return g.vec(s,tone,label)
def replace(g,socket,rgb,label='Dyed fibres'):
    if socket.is_linked:
        g.link(pigment(g,socket.links[0].from_socket,rgb,label),socket)
    else:
        socket.default_value=color(rgb)
def fixed(g,rgb):
    s=g.p.inputs['Base Color']
    if s.is_linked:g.mat.node_tree.links.remove(s.links[0])
    s.default_value=color(rgb)
    g.mat.diffuse_color=color(rgb)
def ramp(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)
def hill(a):return np.exp(-a*a)

def complexion():
    head=bpy.data.objects['01   /   Visage  •  ears  •  neck']
    m=head.data.materials[0]
    m.name='01  /  Skin   •   window light'
    mesh=head.data
    g=Graph(m);n=g.nodes
    raw=np.empty(len(mesh.vertices)*3,'f')
    mesh.attributes['Portrait space'].data.foreach_get('vector',raw)
    x,d,z=(raw.reshape(-1,3)*[1000.,-1000.,1000.]).T
    a=np.abs(x)
    # All regions are on the undeformed sculpt, in the local portrait frame.
    show=ramp(d,47.,84.)
    ear=hill((a-79.)/14.)*hill((z+16.)/33.)*(1.-ramp(d,28.,56.))
    cheek=hill((a-43.)/21.6)*hill((z+25.)/16.)*ramp(d,41.,77.)
    bridge=hill(a/15.6)*hill((z+37.)/11.8)*show
    upper=hill(a/18.)*hill((z+59.)/4.5)*show
    jaw=hill((z+82.-.0074*a*a)/20.)*ramp(d,9.,61.)
    chin=hill(a/21.)*hill((z+86.)/14.)*show
    shave=np.clip(.76*jaw+.53*chin+.63*upper,0.,1.)
    # Paired orbital washes in bind millimetres. Preserve a narrow
    # crescent of reflected light between the lower lashes and soft roll.
    from reference import entries,load
    U,D,H=load(entries()[0])['p'].astype(float).T
    U=abs(U)
    base=ramp(D,64.,83.)*ramp(U,9.,19.)*ramp(U,56.,43.)
    reach=hill((U-33.4)/18.1)*base
    low=18.91-.0095*(U-30.)**2-2.02*ramp(U,34.,44.)
    top=12.47+.0081*(U-31.)**2+.85*(1.-ramp(U,18.,24.))
    orbit=hill((H-top+3.55)/4.5)*reach
    veil=hill((H-top+1.21)/1.97)*reach
    lid=hill((H-low-2.35)/4.05)*reach
    edge=hill((H-low-.8)/1.36)*reach
    roll=hill((H-low-2.89)/1.16)*hill((U-32.2)/11.67)*base
    corner=hill((U-44.4)/6.3)*hill((H-14.68+.14*(U-43.))/4.15)*base
    brow=hill((U-24.1)/21.3)*hill((H-6.3)/8.6)*base
    uv=np.ones((len(x),4),'f')
    uv[:,:3]=[1.112,.604,.553]
    for mask,c in [(cheek,(.026,-.066,-.039)),(ear,(.147,-.173,-.139)),(bridge,(.076,-.094,-.051)),
                   (orbit,(-.154,-.14,-.108)),(veil,(-.198,-.12,-.083)),
                   (lid,(-.028,-.115,-.077)),(edge,(-.119,-.074,-.048)),
                   (roll,(.061,.047,.038)),(corner,(-.105,-.12,-.081)),(brow,(-.038,-.032,-.025)),
                   (shave,(-.194,-.085,-.052))]:
        uv[:,:3]+=mask[:,None]*c
    name='Capillaries   /   albedo'
    mesh.color_attributes.new(name,'FLOAT_COLOR','POINT').data.foreach_set('color',uv.ravel())
    for name,val in [('Jaw   /   follicles',shave),('Lip   /   volume',ramp(-z,63.,70.))]:
        mesh.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',val.astype('f'))
    # The viewport clay mask has extra pigment in the lip corners.
    # Soften this boundary without reducing the two central lip rolls.
    pigment=np.empty(len(x),'f')
    mask=mesh.attributes['Clay concentration']
    mask.data.foreach_get('value',pigment)
    pigment*=1.-.39*hill((a-23.5)/5.6)*hill((z+66.)/4.26)*ramp(d,79.,95.)
    mask.data.foreach_set('value',pigment)
    dye=g.node('Attribute','Window complexion',attribute_name='Capillaries   /   albedo').outputs['Color']
    albedo=g.p.inputs['Base Color'].links[0].from_socket
    lips=n['Lip mask'].outputs['Fac']
    lip=g.mix(color((1.106,.386,.413)),color((1.342,.453,.468)),g.val('Lip   /   volume'),'Vermilion')
    density=g.val('Jaw   /   follicles')
    f=g.remap(n['Sparse freckles'].outputs[0],.605,.734,.0,.42,'Follicle variation',True,True)
    shadow=g.mul(f,density,'Fine stubble')
    dye=g.mix(dye,lip,g.mul(lips,.887),'Natural lip pigment')
    dye=g.mix(dye,color((.35,.21,.184)),shadow,'Razor shadow')
    dyed=g.vec(albedo,dye,'Living colour')
    # A little warm mottling in the albedo, independent of the normal map.
    fluct=g.remap(n['Slow tonal change'].outputs[0],.28,.72,-.092,.099,'Under the surface')
    skin=g.vec(dyed,g.vec(fluct,(.154,-.05,-.04),'Blood flow'),'Translucent colour','ADD')
    g.shade(**{'Base Color':skin,'Subsurface Weight':.256,'Subsurface Radius':(1.,.448,.276),
               'Subsurface Scale':.00168,'Subsurface Anisotropy':.085,'IOR':1.397})
    g.p.subsurface_method='RANDOM_WALK'
    n['Epidermal relief'].inputs['Strength'].default_value=.652
    n['Fine grain'].inputs[3].default_value=-.023
    n['Fine grain'].inputs[4].default_value=.023
    g.p.inputs['Coat Roughness'].default_value=.31
    g.mat.diffuse_color=(.521,.276,.207,1.)
    g.route()

def eyes():
    g=Graph(find('stroma and limbus'))
    n=g.nodes
    # The monochrome handover has extra viewport copies on the iris and
    # limbus. Relink every optical zone so the live stroma feeds all of them.
    for eye in (o for o in sc.objects if o.name.startswith('Globe  /')):
        for i in range(1,len(eye.data.materials)):
            eye.data.materials[i]=g.mat
    val=n['Iris value'].outputs['Fac'];spec=n['Sclera'].outputs['Fac']
    ring=n['Iris scatter'].outputs['Fac']
    base=g.vec(val,g.mix(color((.642,.298,.128)),color((.866,.781,.756)),spec,'Scleral dye'),'Chestnut iris')
    glint=g.vec(ring,(1.61,.807,.308),'Amber transmission')
    # A little light reflected by the lower lid reaches the sides of
    # the globe. Scale with scleral opacity, never wash over the pupil.
    fill=g.vec(spec,(.149,.132,.142),'Lid bounce')
    glint=g.vec(glint,fill,'Orbital fill','ADD')
    g.shade(**{'Base Color':base,'Emission Color':glint,'Emission Strength':.293,
               'Subsurface Radius':(1.,.41,.25)})
    g.route()
    for token,rgb in [('Inner lid',(.207,.092,.076)),('Scleral capillary',(.229,.064,.052)),
                      ('Lacrimal fluid',(.191,.074,.066)),('Silk lashes',(.027,.025,.031)),
                      ('lash root',(.042,.034,.037)),('Inlay  /  dark slip',(.41,.011,.018))]:
        q=Graph(find(token));fixed(q,rgb)
        if 'dark slip' in token:q.shade(**{'Metallic':.359,'Roughness':.184,'Coat Weight':.36})
    for token in ['Brow fibres','Lower lashes','Silver clay  /  fibres']:
        g=Graph(find(token));silk='Silver' in token
        rgb=(.679,.616,.685) if silk else (.303,.294,.317) if 'Brow' in token else (.24,.224,.25)
        replace(g,g.p.inputs['Base Color'],rgb,'Fibre colour')
        for node in list(g.nodes):
            if node.bl_idname=='ShaderNodeBsdfHairPrincipled':
                replace(g,node.inputs['Color'],rgb,'Scattered fibre colour')
                if silk:node.inputs['Roughness'].default_value=.304
        if silk:
            g.p.inputs['Emission Strength'].default_value=.012
            g.mat.name='Silver   /   cold pearl'
        g.route()
    for token,rgb in [('Silver clay  /  mass',(.235,.204,.235)),('Silver clay  /  roots',(.127,.102,.12))]:
        g=Graph(find(token));fixed(g,rgb)
    g=Graph(find('Tear coat'))
    next(v for v in g.nodes if v.type=='MIX_SHADER').inputs[0].default_value=.064
    g.p.inputs['Roughness'].default_value=.057
    # A pair of narrow reflection cards. The lid can still cover them, and
    # as the watcher moves the highlights travel across the actual cornea.
    geom=g.node('NewGeometry','Corneal frame')
    incoming=g.vec(geom.outputs['Incoming'],(-1.,-1.,-1.),'Incident')
    ray=g.vec(incoming,geom.outputs['Normal'],'Specular direction','REFLECT')
    def flag(axis,edge,top,power,name):
        q=g.node('VectorMath',name+' direction',operation='DOT_PRODUCT')
        dot=g.set(q,ray,tuple(Vector(axis).normalized())).outputs['Value']
        return g.remap(dot,edge,top,0.,power,name,True,True)
    key=flag((-.822,.51,.221),.9935,.9991,29.3,'Window glint')
    small=flag((-.949,.315,.134),.99709,.99949,10.7,'Strip glint')
    g.shade(**{'Emission Color':(1.,.941,.838,1.),'Emission Strength':g.add(key,small,'Reflections')})
    g.mat.cycles.emission_sampling='NONE'
    g.route()
    g=Graph(bpy.data.materials['Acetate'])
    fixed(g,(.013,.009,.013))
    g.shade(**{'Roughness':.237,'Coat Weight':.23})



def cloth():
    for m in list(bpy.data.materials):
        if not m.users or not m.node_tree or not m.name[:2] in ('07','08','10','11','12'):continue
        name=m.name.lower()
        if 'press stud' in name or 'wrist skin' in name:continue
        g=Graph(m)
        coef=(.337,.274,.305)
        if 'ivory' in name or 'interlock' in name or 'folded crew' in name:coef=(1.01,.948,.985)
        elif 'glove' in name or 'palm' in name:coef=(.548,.46,.525)
        elif 'grosgrain' in name:coef=(2.37,.084,.116)
        elif 'rim' in name:coef=(.239,.221,.226)
        t=g.p.inputs['Base Color']
        if t.is_linked:replace(g,t,coef,'Textile dye')
        else:fixed(g,tuple(np.array(t.default_value[:3])*coef))
        g.route()
    g=Graph(find('cut staple'))
    replace(g,g.p.inputs['Base Color'],(.026,.024,.028))
    g.route()

def vehicle():
    # The original project leather and wood are packed into this file.
    images={}
    def image(name):
        if name not in images:
            tex=bpy.data.images.load(str(HERE.parents[1]/'textures'/(name+'.jpg')),check_existing=True)
            tex.colorspace_settings.name='Non-Color' if not name.endswith('Diffuse') else 'sRGB'
            if not tex.packed_file:tex.pack()
            images[name]=tex
        return images[name]
    for m in list(bpy.data.materials):
        if not m.users or not m.node_tree or not m.name.startswith(('Shell','Cabin')):continue
        g=Graph(m);n=m.name.lower()
        if 'windscreen' in n:
            from pane import glazing
            glazing(m,True)
            continue
        if 'walnut' in n:
            p=g.node('TexCoord','Trim space').outputs['Object']
            if 'handwheel' in n:p=g.node('TexCoord','Hoop').outputs['UV']
            u=g.vec(p,(1.07,1.76,2.28),'Veneer scale')
            oak=g.set(g.node('TexImage','Walnut veneer',image=image('dark_wood_Diffuse'),projection='BOX',projection_blend=.167),u).outputs[0]
            g.shade(**{'Base Color':g.vec(oak,(1.34,.88,.794),'Honey polish'),'Coat Weight':.528,
                       'Coat Roughness':.169,'Roughness':.356})
        elif any(s in n for s in ['oxblood','woven facing','piping','binding','black hide','horn pad']):
            uv=g.node('TexCoord','Upholstery').outputs['Object']
            uv=g.vec(uv,(4.7,)*3,'Leather scale')
            warm=('oxblood' in n or 'woven' in n or 'piping' in n)
            dye=(.086,.005,.009) if warm else (.021,.008,.009)
            if 'woven' in n:dye=(.107,.014,.021)
            tex=g.set(g.node('TexImage','Nappa',image=image('brown_leather_Diffuse'),projection='BOX',projection_blend=.2),uv).outputs[0]
            mask=g.set(g.node('TexImage','Roughness',image=image('brown_leather_arm'),projection='BOX',projection_blend=.2),uv).outputs[0]
            gain=g.remap(tex,.011,.143,.692,1.24,'Nappa value')
            albedo=g.vec(gain,dye,'Oxblood')
            normal=g.bump(mask,.43,.192,label='Nappa grain')
            rough=g.remap(mask,.12,.83,.442,.76,'Supple wax')
            g.shade(**{'Base Color':albedo,'Normal':normal,'Roughness':rough,'Specular IOR Level':.155})
        elif any(s in n for s in ['vermilion','ruby','nose badge']):fixed(g,(.463,.006,.012))
        elif 'obsidian' in n:fixed(g,(.009,.007,.011))
        elif 'saddle thread' in n:fixed(g,(.369,.155,.095))
        elif 'printed' in n:
            tex=next(v for v in g.nodes if v.type=='TEX_IMAGE')
            g.shade(**{'Base Color':tex.outputs[0],'Emission Color':tex.outputs[0]})
        else:continue
        g.route()

def studio():
    world=sc.world.node_tree.nodes
    world['Mix (Legacy)'].inputs[1].default_value=(.132,.124,.155,1.)
    a,b=world['Color Ramp'].color_ramp.elements
    a.color=(.326,.047,.063,1.)
    b.color=(.027,.006,.011,1.)
    plaster=Graph(find('plaster'))
    fixed(plaster,(.267,.021,.032))
    plaster.shade(**{'Emission Color':(.047,.005,.008,1.),'Emission Strength':.48})
    # Key through the side window. The frontal silk and iris flags are
    # deliberately held low to preserve the shadow of the glasses.
    target=Vector((-.43,-.46,1.127))
    lamps={
      'Large silk':(31.,(.916,.90,1.)),
      'Full length right':(9.,(1.,.928,.842)),
      'Top seam':(47.,(.922,.92,1.)),
      'Edge   /   left':(28.,(1.,.554,.479)),
      'Edge   /   right':(6.,(.83,.845,1.)),
      'Bounce   /   shoe':(.98,(1.,.73,.588)),
      'Catch light':(.676,(1.,.947,.903)),
      'Low iris strip':(.932,(1.,.864,.74)),
      'Wrist bounce':(3.34,(1.,.86,.82)),
      'Door silk':(92.,(1.,.899,.915)),
      'Back strip':(57.,(.939,.902,1.)),
      'Eye card':(3.7,(1.,.967,.93)),
      'Driver edge':(24.,(1.,.784,.769))}
    for label,(w,rgb) in lamps.items():
        o=sc.objects[label]
        if label=='Door silk':
            o.location=target+Vector((-1.54,.212,1.01))
            o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
            o.data.size=1.23;o.data.size_y=1.4
        if label in ('Eye card','Low iris strip'):
            # Off-axis cards placed by reflecting the portrait camera ray
            # about the evaluated corneal normal, away from the frame rim.
            main=label=='Eye card'
            o.location=(-1.461,.412,1.442) if main else (-1.612,.225,1.273)
            o.rotation_euler=(Vector((-.421,-.438,1.20))-o.location).to_track_quat('-Z','Y').to_euler()
            o.data.size=.073 if main else .032
            o.data.size_y=.043 if main else .03
        o.data.color=rgb;o.data.energy=w
    sc.view_settings.exposure=-.767
    # Keep the local bank from the calibrated chair rig. The car-to-Blender
    # transform in turn.py already accounts for the change of coordinates.
    sc.frame_set(1)
    sc['release']='V2 • B • window light / silver groom'
    sc.name='REDLINE II    /    B • Window light'
    sc.render.filepath='//renders/silver/portrait-'
    sc.cycles.max_bounces=6;sc.cycles.diffuse_bounces=3
    sc.cycles.samples=80
    sc.cycles.adaptive_threshold=.011
    sc.cycles.use_denoising=True
    sc.render.use_simplify=False
    sc.render.use_persistent_data=True

def portrait():
    def add(label,az,elev,dist,h,ratio,roll,pos,stop):
        a=math.radians(az);e=math.radians(elev)
        p=Vector(pos)+dist*Vector((-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
        eye=Vector((-.44,-.459,1.2))
        lens=bpy.data.cameras.new(label)
        lens.clip_start=.012
        lens.lens=lens.sensor_width*dist/(h*ratio)
        lens.dof.use_dof=True;lens.dof.focus_distance=(eye-p).length
        lens.dof.aperture_fstop=stop;lens.dof.aperture_blades=9
        ob=bpy.data.objects.new('CAM   /   '+label,lens)
        next(c for c in sc.collection.children if c.name.startswith('91')).objects.link(ob)
        ob.location=p
        ob.rotation_euler=((Vector(pos)-p).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(math.radians(roll),3,'Z')).to_euler()
        ob['ratio']=ratio
        return ob
    for f,row in enumerate([
        ('glass',55.7,2.15,1.61,.359,1.166,-1.94,(-.412,-.417,1.175),23.5),
        ('studio',43.,2.17,1.662,.405,1.066,-1.2,(-.393,-.43,1.167),16.6),
        ('atwheel',57.6,-1.32,3.18,.624,1.75,-.72,(-.483,-.233,1.019),36.4),
        ('iris',54.8,3.08,1.13,.166,1.464,-1.89,(-.414,-.409,1.189),24.8),
        ('silver',55.4,2.01,1.716,.384,.801,-1.91,(-.415,-.428,1.169),19.2)
    ],17):
        cam=add(*row)
        sc.timeline_markers.new(row[0],frame=f).camera=cam
    sc.frame_set(17)
    sc.render.resolution_x=1836;sc.render.resolution_y=1500
    guide=bpy.data.texts.get('00   /   请先阅读.txt')
    text=guide.as_string()
    guide.clear()
    guide.write(text+'\n彩色版还可在 17–21 帧查看车窗、正面、驾驶坐姿、眼神和竖幅人像。'
                'Door silk 是车窗主光，Large silk 用于环境补光。\n')

def main(args):
    output,dest,width,samples,*shots=args
    sc.cycles.device=gpu()
    if 'seat fitting' in sc['release']:
        from assemble import exposed_wrist
        exposed_wrist(next(o for o in sc.objects if 'continuous glove.L' in o.name),True)
        complexion();eyes();cloth();vehicle();studio();portrait();performance.install()
        print('MATERIALS READY',flush=True)
        if output!='-':
            path=Path(output).resolve()
            assert path!=Path(bpy.data.filepath).resolve()
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    sc.cycles.samples=int(samples);sc.cycles.adaptive_threshold=.016 if int(samples)<23 else .008
    if os.getenv('FIT_TEST'):
        sc.render.use_simplify=True
        sc.render.simplify_subdivision_render=0
    for label in shots:
        marker=next(v for v in sc.timeline_markers if v.name==label)
        sc.frame_set(marker.frame)
        ob=sc.camera=marker.camera
        sc.render.resolution_x=int(width)
        sc.render.resolution_y=round(int(width)/ob['ratio'])
        sc.render.filepath=str((Path(dest)/(label+'.png')).resolve())
        print('COLOUR',label,flush=True)
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
