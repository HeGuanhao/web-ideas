import bpy,collections
sc=bpy.context.scene
print('engine',sc.render.engine,sc.render.resolution_percentage,sc.cycles.device)
print('denoise',sc.cycles.use_denoising,sc.cycles.denoiser,'shading',sc.cycles.max_bounces,sc.cycles.transparent_max_bounces,sc.cycles.blur_glossy)
total=collections.Counter()
for o in sc.objects:
    if o.type not in ('MESH','CURVES'):continue
    n=len(o.data.attributes['position'].data)
    mods=' '.join(str(m.render_levels) for m in o.modifiers if m.type=='SUBSURF' and m.show_render)
    if n>60000:print(o.name,n,o.type,'subsurf',mods)
    total[(o.type,mods)]+=n
print(total)
