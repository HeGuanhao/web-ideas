"""Open one-seat display stand. A section through the cabin keeps all four
limb contacts visible without moving an arm or hiding the knees per shot.
"""
from anatomy import *
from numpy import sin,cos,pi,exp
def closed(points,m=7):
    p=np.array(points,float);a=np.roll(p,1,axis=0);c=np.roll(p,-1,axis=0);d=np.roll(p,-2,axis=0)
    r=np.arange(m)[None,:,None]/m
    q=p[:,None]+.5*r*((c-a)[:,None]+r*((2*a-5*p+4*c-d)[:,None]+r*(3*(p-c)+d-a)[:,None]))
    return q.reshape(-1,p.shape[-1])
def compress_seat(cover):
    """Fit the pleated foam against the actual trouser undersurface.
    Vertical rays cast from below give a unilateral contact envelope.
    The long component travels through the pad. The welt stays independent.
    """
    from quality import make
    pants=np.load(OUT/'panels'/'167.npy')
    tree=make(pants,load(BIND[167])['tri'])
    contact=np.zeros(cover.shape[:2])
    for i,j in zip(*np.where((cover[:,:,2]<681.) & (cover[:,:,1]>-202.))):
        x,d,h=cover[i,j]
        loc=tree.ray_cast((x,d,847.),(0.,0.,-1.),316.)[0]
        if loc is not None:
            contact[i,j]=max(0.,loc.z+1.17-h)
    # Split transverse and longitudinal stiffness as the pattern uses a
    # finer pitch across the seats. Preserve positive separation at peaks.
    q=contact.copy()
    for _ in range(110):
        side=(np.roll(q,1,0)+np.roll(q,-1,0))*.5
        long=(np.roll(q,1,1)+np.roll(q,-1,1))*.5
        q=np.maximum(contact,.994*(.881*side+.119*long))
        q[[0,-1]]*=.9
    cover[:,:,2]+=q
    print('Seat pressure • max mm',round(float(q.max()),2),'loaded vertices',np.count_nonzero(contact),flush=True)

def build(sc,surface,box,rod,steel,bright,dark,rubber,apron,black,trim):
    from buck import coat
    hide=coat('Oxblood • pleated',(.101,.0184,.0232),.0,.421,True)
    facing=coat('Oxblood • outer hide',(.089,.010,.017),.0,.45,True)
    piping=coat('Oxblood • welt',(.098,.011,.014),0.,.367)
    thread=coat('Waxed linen',(.22,.087,.056),0.,.57)
    for mat in [hide,facing]:
        # Use the packed nappa ARM texture as a micro-roughness mask. Triplanar
        # object coordinates preserve the grain at rolled ends and bolsters.
        import bpy
        grain=bpy.data.images.get('Nappa   /   arm')
        if grain:
            tree=mat.node_tree
            coord=tree.nodes.new('ShaderNodeTexCoord');coord.location=(-1100,410)
            scale=tree.nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.location=(-878,410)
            scale.inputs['Scale'].default_value=4.7
            tex=tree.nodes.new('ShaderNodeTexImage');tex.image=grain
            tex.projection='BOX';tex.projection_blend=.37;tex.location=(-667,410)
            pick=tree.nodes.new('ShaderNodeSeparateColor');pick.location=(-370,415)
            rng=tree.nodes.new('ShaderNodeMapRange');rng.location=(-200,410)
            rng.inputs[1].default_value=.22;rng.inputs[2].default_value=.95
            rng.inputs[3].default_value=.326;rng.inputs[4].default_value=.521
            tree.links.new(coord.outputs['Object'],scale.inputs[0])
            tree.links.new(scale.outputs[0],tex.inputs[0])
            tree.links.new(tex.outputs[0],pick.inputs[0])
            tree.links.new(pick.outputs[1],rng.inputs[0])
            tree.links.new(rng.outputs[0],tree.nodes.get('Principled BSDF').inputs['Roughness'])
        b=mat.node_tree.nodes.get('Principled BSDF')
        b.inputs['Coat Weight'].default_value=.124
        b.inputs['Coat Roughness'].default_value=.37
        b.inputs['Sheen Weight'].default_value=.085
        b.inputs['Sheen Tint'].default_value=(.293,.096,.08,1.)
    def tube(name,p,r,mat):
        # Closed pipe around a side of the upholstery, in the D/H plane.
        tangent=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0))
        v=unit(np.cross(tangent,[1.,0.,0.]));u=np.cross(v,tangent)
        a=np.arange(10)*2.*pi/10.
        q=p[:,None,:]+r*(u[:,None,:]*cos(a)[None,:,None]+v[:,None,:]*sin(a)[None,:,None])
        ids=np.arange(len(q)*10).reshape(-1,10)
        j=np.roll(ids,-1,axis=1)
        f=np.stack([ids,j,np.roll(j,-1,0),np.roll(ids,-1,0)],-1)
        surface(name,q.reshape(-1,3),f.reshape(-1,4).tolist(),mat)
    def seam(name,pts,s):
        # Small, individually spaced saddle stitches on the raised return.
        # Dashes are instanced within one mesh, following the cut edge.
        p=np.vstack((pts,pts[0]))
        d=np.r_[0.,np.cumsum(length(np.diff(p,axis=0)))]
        n=int(d[-1]/7.1)
        t=(np.arange(n)+.5)*d[-1]/n
        def along(a):return np.stack([np.interp(a,d,c) for c in p.T],1)
        A=along(t-2.32);B=along(t+2.32)
        v=unit(np.cross(B-A,[1.,0.,0.]))
        u=unit(np.cross(v,B-A))
        a=np.arange(6)*pi/3.
        g=.49*(u[:,None,:]*cos(a)[None,:,None]+v[:,None,:]*sin(a)[None,:,None])
        q=np.stack([A[:,None,:]+g,B[:,None,:]+g],1)
        m=np.arange(len(A)*12).reshape(-1,2,6);j=np.roll(m,-1,2)
        f=np.stack([m[:,0],j[:,0],j[:,1],m[:,1]],-1)
        surface(name,q.reshape(-1,3),f.reshape(-1,4).tolist(),thread)
    def squab(label,knots,width,front,scale,top):
        # Parallel pinched channels, running the entire length of the
        # cushion and continuing over the rolled leading edge.
        line=closed(knots)
        m=len(line)
        x=np.linspace(-width,width,211)
        angle=np.arange(m)*2.*pi/m
        u=np.arange(m)/7.
        edge=ease(u,0.,1.21)*ease(u,front,front-1.16)
        welt=.5-.5*cos((x+23.)*2.*pi/46.)
        valley=(welt**7)*4.2+welt*3.72
        left=ease(abs(x),width-22.,width-43.)
        t=unit(np.roll(line,-1,0)-np.roll(line,1,0))
        out=np.column_stack([t[:,1],-t[:,0]])
        if top and out[26,1]>0 or not top and out[35,0]<0:out=-out
        surface0=np.broadcast_to(line,(len(x),m,2)).copy()
        surface0-=out[None,:,:]*(valley*left)[:,None,None]*edge[None,:,None]
        surface0-=out[None,:,:]*(ease(abs(x),width-36.,width)*6.3)[:,None,None]
        p=xyz(x[:,None],surface0[:,:,0],surface0[:,:,1])
        if not top:
            p[:,:,1]+=np.minimum(1.,(abs(x)/220.)**2)[:,None]*12.3
            p[:,:,1]+=12.62*bell(x[:,None]/94.)*bell((p[:,:,2]-103.)/118.)*edge
            p[:,:,2]+=27.6*(np.abs(x[:,None])/width)**3.4*ease(p[:,:,2],89.,-25.)
            p[:,:,0]*=.923+.000103*p[:,:,2]
        else:
            p[:,:,2]-=2.1*(abs(x[:,None])/width)**2*edge
            p[:,:,2]-=(1.58*bell((p[:,:,1]-7.)/90.)+2.87*bell((p[:,:,1]-140.)/71.))*edge
            # A rolled thigh bolster takes load beyond the sit bones.
            # The throttle side rises a little further to follow the knee
            # without bearing on the crease behind it.
            advance=ease(p[:,:,1],55.,308.)
            rise=27.5+6.6*ease(-p[:,:,0],-95.,125.)
            p[:,:,2]-=rise*advance*ease(p[:,:,2],793.,636.)*edge
            compress_seat(p)
        for s in (-1,1):
            end=p[-1 if s>0 else 0]
            extra=[]
            # Roll each panel into a coplanar cap. Compressing the
            # profile in its two natural axes prevents concave offsets
            # from folding back through the sloping seat cheeks.
            base=end[:,1:].copy()
            if top:
                shift=np.column_stack([.067*(base[:,0]-73.),.211*(base[:,1]-737.)])
            else:
                dh=.045*(base[:,1]-387.)
                shift=np.column_stack([.205*(base[:,0]+403.-.236*base[:,1])+.236*dh,dh])
            for a in np.linspace(0.,pi*.5,15)[1:]:
                v=end.copy()
                v[:,1:]-=(1.-cos(a))*shift
                k=1. if top else .923+.000103*v[:,2]
                v[:,0]=s*(width*k+scale*sin(a))
                extra.append(v)
            p=np.concatenate([p,np.stack(extra)]) if s>0 else np.concatenate([np.stack(extra[::-1]),p])
            v=end.copy();v[:,0]+=s*4.14;v[:,1:]-=out*.29
            tube(label+' • welt',v,2.42,piping)
            inner=extra[11].copy()
            inner[:,0]+=s*.25
            seam(label+' • saddle stitching',inner,s)
        nr=len(p);grid=np.arange(nr*m).reshape(nr,m)
        g=np.roll(grid,-1,1)
        f=np.stack([grid[:-1],grid[1:],g[1:],g[:-1]],-1).reshape(-1,4)
        fs=f.tolist()+[grid[0].tolist(),grid[-1,::-1].tolist()]
        normal=np.cross(p[56,40]-p[55,40],p[56,41]-p[55,40])
        if dot(normal[1:],out[40])<0:fs=[k[::-1] for k in fs]
        obj=surface(label,p.reshape(-1,3),fs,hide)
        obj.data.materials.append(facing)
        ids=((edge<.02)[None,:]|(abs(np.arange(nr-1)[:,None]-nr*.5)>105.))
        obj.data.polygons.foreach_set('material_index',np.r_[ids.ravel(),1,1].astype('i'))
        # Face caps remain flat, all rolled edges have their own loops.
        for k in (-1,-2):obj.data.polygons[k].use_smooth=False
    squab('Backrest',[
      (-222,779),(-176,753),(-162,689),(-167,619),(-172,534),(-189,460),
      (-215,390),(-254,319),(-290,241),(-322,162),(-341,84),(-348,14),
      (-366,-24),(-400,-39),(-439,-31),(-467,11),(-467,85),(-443,191),
      (-415,314),(-374,461),(-342,598),(-308,719),(-285,763),(-262,778)],222.,15.,19.,False)
    squab('Cushion',[
      (-214,738),(-178,651),(-132,637),(-40,659.),(46,658.5),
      (129,646.9),(228,634.),(304,631.),(342,645.),(362,689.),
      (361,760.),(337,801.),(293,817.),(196,820.),(-31,817.),
      (-147,815.),(-193,798.)],223.,12.1,17.,True)
    box('Lower carriage',[9.,308.,925.],[590.,1635.,23.],dark,10.7)
    box('Bound carpet',[9.,308.,912.4],[586.,1630.,10.],apron,4.77)
    box('Heel mat',[39.,741.,906.915],[496.,441.,3.6],rubber,1.64)
    for i in range(-16,17):
        box('Heel rib',[39.+i*14.1,737.,905.69],[7.1,398.,1.3],rubber,.56)
    for s in (-1,1):
        # Recessed runners, cast support pedestals, polished pin caps.
        box('Lower channel',[215.*s,27.,893.],[57.,525.,27.],dark,8.4)
        box('Return',[215.*s,27.,878.],[54.,508.,6.],bright,2.8)
        box('Slide',[215.*s,27.,860.],[29.,479.,32.],dark,7.)
        box('Rail',[215.*s,27.,838.],[25.,468.,26.],steel,6.)
        for y in (-161.,209.):
            wall=np.array([(-56,871),(-56,862),(-19,782),(-14,777),(-7,775),(7,775),
                           (14,777),(19,782),(56,862),(56,872)],float)
            z=wall[:,1];x0=238.*s
            q=np.vstack([xyz(x0+xi,wall[:,0]+y,z) for xi in [-8.,8.]])
            k=len(wall)
            f=[(j,(j+1)%k,(j+1)%k+k,j+k) for j in range(k)]
            f+=[tuple(range(k-1,-1,-1)),tuple(range(k,k*2))]
            surface('Pedestal',q,f,bright,False,3.68)
            for j in (-1,1):rod('Flange bolt',[x0+s*7.,y+40*j,862.],[x0+s*11.,y+40*j,862.],5.12,steel)
            for offset,r,mat in ((0.,14.,dark),(4.,10.5,bright),(8.,6.,steel)):
                rod('Pivot',[x0+s*offset,y,793.],[x0+s*(offset+6.),y,793.],r,mat)
            box('Seat foot',[0.,y,821.],[473.,51.,23.],dark,7.)
    # Low door section, narrow enough to expose relaxed fingertips.
    extra=RAIL-395.32
    box('Black enamel sill',[318.,-76.,414.+extra],[112.,505.,36.],black,16.2)
    box('Sill brightwork',[318.,-76.,419.+extra],[114.,507.,8.4],bright,4.08)
    box('Sill return',[318.,-76.,426.+extra],[109.,502.,8.5],black,4.)
    box('Leather landing',[315.3,-76.,401.12+extra],[108.,500.,11.6],apron,5.61)
    box('Sill brace',[314.,-286.,581.+extra*.5],[25.,49.,319.-extra],dark,8.4)
    box('Sill brace return',[327.,-286.,581.+extra*.5],[2.8,21.,298.-extra],bright,1.32)
    box('Sill corner',[266.,-286.,729.],[122.,50.,42.],steel,10.)
    box('Sill mount',[220.,-252.,742.],[35.,119.,58.],dark,9.)
    # The three pedal arms pass through the same escutcheons as in the car.
    # Follow the actual rake of the footwell in the vehicle coordinate basis.
    d0=PEDALS[1]
    offset=np.array([0.,d0,0.])
    def front(h):return 930.+(834.-h)*39./164. if h>670. else 969.+(h-670.)*.003/.151
    h=np.array([579.,616.,652.,670.,691.])
    line=np.array([[front(v),v] for v in h]+[[994.,691.],[994.,579.]])
    m=len(line)
    q=np.vstack([xyz(x,line[:,0]+d0,line[:,1]) for x in (-167.,286.)])
    f=[(j,(j+1)%m,m+(j+1)%m,m+j) for j in range(m)]
    f+=[tuple(range(m-1,-1,-1)),tuple(range(m,2*m))]
    surface('Angled bulkhead',q,[o[::-1] for o in f],apron,False,5.8)
    box('Bulkhead top',offset+[59.5,983.,573.],[461.,54.,25.],black,6.)
    box('Upper chrome',offset+[59.5,983.,558.],[464.,58.,5.],steel,2.46)
    box('Backing',offset+[59.5,1002.,634.],[438.,20.,114.],dark,8.)
    # Open rack below the pedal spindles. Two short stays transfer the
    # load into the foot box without hiding the shoe contact from outside.
    for s in (-1,1):
        x=59.5+208.*s
        rod('Rack stay',offset+[x,985.,679.],offset+[x,1024.,895.],13.,dark)
        rod('Seat for stay',offset+[x,1018.,862.],offset+[x,1024.,897.],16.,steel)
        rod('Top for stay',offset+[x,986.,682.],offset+[x,990.,706.],16.,steel)
    box('Kick rail',offset+[59.5,992.,883.],[442.,37.,19.],dark,7.)
    for i,x in enumerate([-110.,3.,125.]):
        box('Pedal mount',offset+[x,1021.,642.],[54.,65.,107.],dark,9.)
        rod('Pedal hinge',offset+[x-33.,1024.,612.],offset+[x+33.,1024.,612.],13.,steel)
        for e in (-1,1):
            rod('Pivot cap',offset+[x+32.*e,1024.,612.],offset+[x+37.*e,1024.,612.],8.,bright)
        for j in (619.,673.):
            rod('Carrier bolt',offset+[x,1048.,j],offset+[x,1056.,j],6.4,steel)
    for s in (-1,1):
        for h in (595.,666.):
            rod('Bulkhead stud',offset+[59.+s*202.,1010.,h],offset+[59.+s*202.,1016.,h],6.8,bright)
        box('Bulkhead edge',offset+[59.+s*207.,1004.5,631.],[6.8,18.,108.],steel,2.84)
    box('Skirt',offset+[59.,987.,899.],[466.,118.,20.],black,6.4)
    box('Heel stop',offset+[59.,1050.,899.],[453.,5.,14.],steel,2.2)
