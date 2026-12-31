def evidence_cameras(st,portrait,fitting,seated):
    """The lower occiput and the grip are intentionally checked from below."""
    from meshkit import collection, V, xyz
    import bpy
    bpy.context.window.scene=portrait
    pc=collection('93   Form checks',portrait.collection)
    for name,az,el,target,scale,aspect in [
        ('nape',180,-13,(0,-76,-26),.223,1.24),
        ('undercut',163,-27,(10,-64,-25),.262,1.15),
        ('crown',195,34,(0,-35,76),.29,1.22),
        ('cape',180,0,(0,-61,19),.278,1.02),
        ('brow',25,-1,(34,92,15),.079,2.35),
        ('arches',4,2,(0,91,8),.162,2.75),
        ('lips',9,-3,(2,100,-68),.076,1.9),
        ('smile',36,-5,(2,99,-69),.076,1.82),
        ('corner',71,-6,(11,98,-66),.081,1.35),
        ('lipProfile',90,0,(0,97,-68),.082,1.08),
        ('reverse',312,4,(0,99,-68),.076,1.82),
        ('eyeLevel',4,1,(33,93,.1),.063,1.74),
        ('gaze',44,8,(34,93,.1),.067,1.6),
        ('lowEye',66,-7,(34,93,.1),.085,1.74),
        ('irismacro',21,-6,(34,94,-.3),.058,1.92),
        ('orbit',30,-9,(36,94,-2),.086,1.53),
        ('chin',33,-9,(7,86,-91),.135,1.6),
        ('angle',65,-15,(7,76,-88),.151,1.43),
        ('pinna',69,-2,(77,-5,-22),.081,.86),
        ('earBack',114,-7,(76,-5,-22),.096,.99)]:
        st.camera(pc,name,az,el,target,scale,aspect)
    bpy.context.window.scene=fitting
    pc=collection('93   Grip checks',fitting.collection)
    for name,az,el,target,scale,aspect in [
        ('grip',69.3,-1.94,(-110,340,-126),.222,1.29),
        ('glove',8,19,(-120,363,-117),.223,1.18),
        ('heel',135,7,(-129,355,-118),.24,1.45),
        ('knuckle',35,27,(172,351,-245),.219,1.36),
        ('four',-32,18,(-112,372,-123),.176,1.22)]:
        st.camera(pc,name,az,el,target,scale,aspect)
    bpy.context.window.scene=seated
    pc=collection('93   Editorial crops',seated.collection)
    c=seated.objects['CAM   /   close']
    for key,fx,fy,fw,ar in [('handcrop',.200,.733,.361,1.58),('facecrop',.608,.342,.423,1.18),('eyecrop',.595,.319,.151,1.61),('chincrop',.576,.559,.174,1.65)]:
        o=c.copy()
        o.data=c.data.copy()
        o.data.name=key
        o.name='CAM   /   '+key
        pc.objects.link(o)
        o.data.lens/=fw
        o.data.shift_x=(fx-.5)/fw
        o.data.shift_y=(.5-fy)/(fw*(16/9))
        o.data['aspect_width_over_height']=ar
        o.hide_set(True)
        st.CAM[key]=(seated,o,ar)
    bpy.context.window.scene=portrait
