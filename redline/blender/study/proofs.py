"""Re-render the review from an existing editable .blend, without rebuilding it.

blender -b blender/driver.blend --python-exit-code 1 -P blender/study/proofs.py -- --set turn --publish
The normal destination is scratch/plates. Only --publish writes to review/.
"""
import sys
import argparse
from pathlib import Path
from types import SimpleNamespace
import bpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import studio as st
from meshkit import clay, collection

def draw_edges(obj,col,width):
    """Draw only the base control edges on the true evaluated limit surface.
    Temporary seam flags propagate through subdivision. They are never saved.
    """
    for e in obj.data.edges:
        e.use_seam=True
    obj.data.update()
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    geo=obj.evaluated_get(dg).data
    edges=[tuple(e.vertices) for e in geo.edges if e.use_seam]
    assert len(edges)==len(obj.data.edges)*4
    paths=bpy.data.curves.new('Topology overlay','CURVE')
    paths.dimensions='3D'
    paths.bevel_depth=width*.001
    paths.bevel_resolution=0
    paths.resolution_u=1
    pp=[v.co+v.normal*(width*.00055) for v in geo.vertices]
    for a,b in edges:
        sp=paths.splines.new('POLY')
        sp.points.add(1)
        sp.points[0].co=(*pp[a],1.)
        sp.points[1].co=(*pp[b],1.)
    paths.materials.append(clay('Graphite',.062,.85))
    ob=bpy.data.objects.new('Cage / '+obj.name,paths)
    col.objects.link(ob)
    ob.matrix_world=obj.matrix_world
    ob.visible_shadow=False
    return ob

def triptych(portrait,root,w,samples):
    """Three orthographic scene strips, using the actual cameras from the study."""
    h=round(w/.855)
    pad=round(.007*w)
    sc=bpy.data.scenes.new('Same-scale camera proof')
    bpy.context.window.scene=sc
    sc.view_settings.view_transform=portrait.view_settings.view_transform
    sc.view_settings.look=portrait.view_settings.look
    sc.view_settings.exposure=portrait.view_settings.exposure
    sc.sequencer_colorspace_settings.name='Linear Rec.709'
    sc.render.resolution_x=3*w+2*pad
    sc.render.resolution_y=h
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=50
    sc.render.filepath=str(root/'portraits.png')
    portrait.render.resolution_x=w
    portrait.render.resolution_y=h
    portrait.render.resolution_percentage=100
    portrait.cycles.samples=samples
    strips=sc.sequence_editor_create().strips
    for i,key in enumerate(('front','three','profile')):
        strip=strips.new_scene(key,portrait,i+1,1)
        strip.scene_camera=next(cam for cam in portrait.objects if cam.type=='CAMERA' and cam.data.name==key)
        strip.scene_input='CAMERA'
        strip.blend_type='ALPHA_OVER'
        strip.transform.offset_x=(i-1)*(w+pad)
    bpy.ops.render.render(write_still=True,scene=sc.name)
    print('WROTE',sc.render.filepath,flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--set',choices=['main','details','turn','cages','plain','sheet','macro','all'],default='all')
    parser.add_argument('--publish',action='store_true')
    parser.add_argument('--cpu',action='store_true')
    opt=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    root=HERE.parent/('review' if opt.publish else 'scratch/plates')
    dev=False if opt.cpu else st.gpu()
    portrait=next(sc for sc in bpy.data.scenes if sc.name.startswith('01 '))
    fitting=next(sc for sc in bpy.data.scenes if sc.name.startswith('03 '))
    for sc in bpy.data.scenes:
        sc.cycles.device='GPU' if dev else 'CPU'
        for ob in sc.objects:
            if ob.type=='CAMERA' and 'aspect_width_over_height' in ob.data:
                st.CAM[ob.data.name]=(sc,ob,ob.data['aspect_width_over_height'])
    def run(folder,views,res,samples,*,webp=True,plain=False):
        out=root/folder
        out.mkdir(parents=True,exist_ok=True)
        opts=SimpleNamespace(views=views,size=res,samples=samples,webp=webp,plain=plain)
        for scene in bpy.data.scenes:
            scene.render.image_settings.file_format='WEBP' if webp else 'PNG'
        st.render_stills(opts,out,portrait)

    if opt.set in ('main','all'):
        run('studio','front,three,profile,hero,bare_front,bare_three,bare_profile',1536,58,webp=False)
        run('seated','seat,close,car,pose',1920,56,webp=False)
    if opt.set in ('sheet','all'):
        root.mkdir(parents=True,exist_ok=True)
        triptych(portrait,root,1140,54)
    if opt.set in ('turn','all'):
        run('turn',','.join(f'turn{angle:03d}' for angle in range(0,360,5)),940,16)
    if opt.set in ('macro','all'):
        run('studio','open_brow,open_irismacro,smile,chin,pinna,nape,crown',1360,53)
        run('seated','facecrop,handcrop,knuckle',1440,50)
    if opt.set in ('details','all'):
        run('studio','open_front,open_three,open_profile,other,rear,high,low,eyes,collar',1536,42)
        run('seated','gloveL,gloveR,driverPOV,poseBack,reach,carRear',1600,42)
    if opt.set in ('plain','all'):
        # One-value clay. Exclude transparent lens proxies from this pass.
        for k,n in [('clear','Lens placeholder'),('glass','Reference windscreen'),('skin','Kaolin')]:
            st.MAT[k]=bpy.data.materials['Study / '+n]
        optical=[o for o in bpy.data.objects if o.type=='MESH' and
                 o.active_material in (st.MAT['clear'],st.MAT['glass'])]
        for key in ('front','three','profile'):
            st.CAM['plain_'+key]=st.CAM[key]
        run('studio','plain_front,plain_three,plain_profile',1536,44,plain=True)
        for sc in bpy.data.scenes:
            sc.view_layers[0].material_override=None
        for o in optical:
            o.hide_render=False
    if opt.set in ('cages','all'):
        bpy.context.window.scene=portrait
        face=next(o for o in portrait.objects if 'orbital + oral loops' in o.name)
        col=collection('Temporary control edges',portrait.collection)
        draw_edges(face,col,.131)
        for key in ('front','three','profile'):
            st.CAM['wire_'+key]=st.CAM[key]
        st.camera(col,'loop',20,0,(0,78,-34),.19,1.2)
        run('studio','bare_wire_front,bare_wire_three,bare_wire_profile,bare_loop',1640,48)
        bpy.context.window.scene=fitting
        col=collection('Temporary glove edges',fitting.collection)
        glove=next(o for o in fitting.objects if 'fitted leather.L' in o.name)
        draw_edges(glove,col,.112)
        st.CAM['wire_glove']=st.CAM['gloveL']
        run('seated','wire_glove',1600,48)

if __name__=='__main__':
    main()
