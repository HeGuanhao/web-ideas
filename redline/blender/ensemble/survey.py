"""Inspect B2 world and its permanent fitted parts without editing the source file."""
import bpy
s=bpy.context.scene
for c in s.collection.children:
 print('COL',c.name,len(c.all_objects),c.hide_render)
print('ROOT',[(o.name,o.type) for o in s.collection.objects])
for o in s.objects:
 if o.type=='LIGHT':
  print('LIGHT',o.name,round(o.data.energy,2),[round(a,2) for a in o.location],o.visible_glossy)
print('MATS',[m.name for m in bpy.data.materials if m.name.startswith(('Studio','Cabin set'))])
print('EXTRAS',[o.name for o in s.objects if o.name.startswith(('Cap ','Dash ','Column ','Gauge hood ','Study '))])
print('SC',s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.cycles.max_bounces,s.cycles.glossy_bounces,s.cycles.transparent_max_bounces,s.render.film_transparent,s.use_nodes)
print('IMAGES',[(i.name, len(i.packed_files)) for i in bpy.data.images if i.source=='FILE' and not i.packed_file])
print('TEXT',[t.name for t in bpy.data.texts])
print('TIMELINE',[(m.name,m.frame,m.camera.name if m.camera else '') for m in s.timeline_markers])
