"""Lay the original camera renders edge-to-edge in Blender, with no retouching."""
from pathlib import Path
import bpy,numpy as np,sys
def sheet(root,output,cols,labels):
    assert len(labels)%cols==0
    frames=[bpy.data.images.load(str(root/(key+'.png'))) for key in labels]
    w,h=frames[0].size
    assert all(tuple(f.size)==(w,h) for f in frames),'Use equal size renders in a sheet.'
    rows=len(frames)//cols
    gap=2 if w<=1200 else 4
    dx,dy=w+gap,h+gap
    W=dx*cols-gap;H=dy*rows-gap
    px=np.full((H,W,4),.16,dtype=np.float32)
    px[:,:,3]=1.
    for i,f in enumerate(frames):
        f.colorspace_settings.name='Non-Color'
        x=i%cols*dx;y=(rows-1-i//cols)*dy
        rgba=np.empty(w*h*4,dtype=np.float32)
        f.pixels.foreach_get(rgba)
        px[y:y+h,x:x+w]=rgba.reshape(h,w,4)
        bpy.data.images.remove(f)
    im=bpy.data.images.new('Camera sheet',width=W,height=H,alpha=False)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(px.reshape(-1))
    im.update()
    output.parent.mkdir(parents=True,exist_ok=True)
    im.filepath_raw=str(output)
    im.file_format='PNG'
    im.save()
    bpy.data.images.remove(im)
    read=bpy.data.images.load(str(output))
    read.colorspace_settings.name='Non-Color'
    # Each source must retain its luminance after the trip through Blender.
    if W*H<17000000:
        values=np.empty(W*H*4,dtype=np.float32)
        read.pixels.foreach_get(values)
        assert np.max(np.abs(px[:,:,:3]-values.reshape(H,W,4)[:,:,:3]))<=1.5/255.
    bpy.data.images.remove(read)
    print('SHEET',W,H,output,flush=True)
if __name__=='__main__':
    root,output,n,*labels=sys.argv[sys.argv.index('--')+1:]
    sheet(Path(root).resolve(),Path(output).resolve(),int(n),labels)
