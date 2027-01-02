"""A light, low-contrast surface treatment for the approved nape study.
All measurements in the graph are mm. No displacement or changes to the face.
"""
import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from surface import Graph

def finish():
    sc=bpy.context.scene
    assert 'nape balance' in sc and 'skin finish' not in sc
    face=bpy.data.objects['01   /   Visage  •  ears  •  neck']
    g=Graph(face.data.materials[0])
    n=g.nodes
    def out(name,k=0):return n[name].outputs[k]
    uv=out('Millimetres')
    oil=out('T-zone','Fac')
    weight=out('Pore weight','Fac')
    grain=out('Epidermis')
    folds=out('Small skin folds')
    # Remove the dark round pits and constrain any pigment variation to
    # seamless, low frequency patches. Keep the beauty mark and lips intact.
    g.link(out('Complexion'),n['Subtle pigment'].inputs[0])
    n['Pigment threshold'].inputs[4].default_value=.052
    n['Follicles'].inputs['Scale'].default_value=2.34
    n['Dimple profile'].inputs[2].default_value=.297
    for label,a,b in [('Warm and cool patches',-.018,.018),
                      ('Fine grain',-.011,.012),('Sebum break-up',-.059,.060),
                      ('Micro roughness',.420,.578)]:
        n[label].inputs[3].default_value=a
        n[label].inputs[4].default_value=b

    # Long broken flow and a second oblique grain, warped at different scales.
    # Preserve a small change of sheen rather than colouring individual pits.
    arch=g.noise(uv,.36,2.4,.52,.31,'Dermis • warp').outputs['Color']
    space=g.vec(uv,g.vec(arch,(.87,.64,.81),'Low amplitude'),'Warped dermis','ADD')
    u0=g.vec(space,(.50,.88,1.52),'Following the brow')
    u1=g.vec(space,(1.34,1.13,.63),'Across the cheek')
    transverse=g.noise(u0,.92,2.5,.57,.18,'Fine furrows').outputs[0]
    oblique=g.noise(u1,1.49,1.7,.59,.18,'Cross grain').outputs[0]
    contour=g.add(g.mul(transverse,.59),g.mul(oblique,.41),'Skin lines')
    normal=g.add(g.mul(folds,.37),g.mul(grain,.334))
    normal=g.add(normal,g.mul(weight,g.mul(contour,1.19)),'Supple dermis')
    # A small number of shallow pinholes remain on the nose, without an
    # albedo dot. On the temples they mostly disappear into the grain.
    pore_gain=g.add(.024,g.mul(oil,.083),'Shallow T-zone')
    normal=g.sub(normal,g.mul(out('Follicle relief'),pore_gain),'Microscopic pores')
    g.link(normal,n['Smooth vermilion'].inputs[1])
    n['Epidermal relief'].inputs['Filter Width'].default_value=.84
    mask=g.remap(contour,.33,.67,-.042,.047,'Sheen variation')
    r=n['Inner canthus'].inputs[1]
    g.link(g.add(r.links[0].from_socket,mask,'Surface oils'),r)
    g.route()
    sc['skin finish']='Soft grain • transverse fine lines and sebum breakup'
    bpy.data.texts['00   /   请先阅读.txt'].write('肤质使用双向浅纹与粗糙度变化，镜框附近减弱点状凹陷。\n')

if __name__=='__main__':
    finish()
    from brow import soften_ends
    soften_ends(bpy.data.objects['01   /   Visage  •  ears  •  neck'])
    dest=Path(sys.argv[-1]).resolve()
    assert dest!=Path(bpy.data.filepath).resolve()
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
