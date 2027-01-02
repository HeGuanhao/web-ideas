"""Local neck relief and revised clothing on a copy of the approved head."""
import bpy,sys,os
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'portrait')]
from soft import remodel
from cranium import G,H
from surface import coords,Graph
from forms import add_float
from studio import cam
def shape(head):
    p=coords(head)
    x,d,z=p.copy().T
    h=-z
    a=abs(x)
    zone=H(h,117.,132.)*H(h,190.,172.)*H(d,-5.,21.)*H(d,76.,61.)
    # The superior horns die into the paired oblique surfaces of the
    # thyroid cartilage. A small soft notch before the lower ledge.
    u=x-.44+.024*(h-143.)
    apex=145.84-.305*np.sqrt(u*u+1.7)
    amp=float(os.getenv('LARYNX','1.38'))
    crest=G(u/9.38)*G((h-apex)/np.where(h<apex,8.88,6.87))
    shield=G(u/16.9)*G((h-143.3)/12.)
    shape=3.09*crest+.92*shield-.68*G(u/9.86)*G((h-154.86)/4.11)
    shape+=.59*G(u/10.87)*G((h-161.5)/6.)
    shape-=.72*G(u/2.9)*G((h-138.86)/3.94)
    shape-=.62*G((abs(u)-13.74)/4.17)*G((h-149.3)/17.)
    # Modest sternomastoid relief, traversing the base of the throat.
    k=a-(45.1-.382*(h-116.)+.7*np.sign(x))
    v=1.78*G(k/7.18)-.91*G((k+9.73)/6.78)-.66*G((k-13.6)/8.98)
    v+=.76*G((k-12.-.17*(h-126.))/5.14)*H(h,133.,176.)
    v*=G((h-149.)/43.)
    p[:,0]+=zone*np.sign(x)*.42*v
    p[:,1]+=zone*(amp*shape+.84*v)
    # A few discontinuous transverse impressions. Their low-frequency
    # support is sculpted. The final fine channel lives in the shader.
    def level(x,d,h,num):
        return h-(num-.025*x-.00338*x*x+1.06*np.sin(.094*x+num*.138))
    y0=level(x,d,h,132.74)
    y1=level(x,d,h,159.11)
    y2=level(x,d,h,172.77)
    press=(.149*G(y1/2.18)*G((x-.4)/37.)+.092*G(y2/2.43)*G((x+18.)/17.3)+
          .102*G(y0/1.86)*G((x-26.)/19.))*(1.-.67*G(x/14.))
    p[:,1]-=zone*press
    # Ease into the upper sternum. Only the medial few millimetres of
    # each clavicle are visible underneath the open stand and the tank.
    delta=H(h,158.,174.)*H(h,221.,205.)*H(d,15.,35.)
    ridge=185.66-.188*(a-16.)+1.48*np.sin(.126*a+.29)+.025*x
    headward=G((h-ridge)/5.3)*H(a,1.9,11.6)*H(a,58.,29.)
    hollow=G((h-ridge+6.1)/5.11)*H(a,4.,16.)*H(a,54.,31.)
    root=G((a-14.5)/8.6)*G((h-ridge)/5.37)
    clavicle=3.27*headward+2.47*root-.95*hollow
    clavicle-=1.45*G((h-185.2)/5.73)*G(x/7.5)
    clavicle+=5.59*G((h-196.77)/7.87)*G(a/28.6)
    clavicle+=1.39*G((h-193.4)/8.37)*H(a,43.,22.)
    p[:,1]+=clavicle*delta
    # Lower the head rigidly and absorb the change through the neck.
    # The shoulders, roots of the neck and the collar stay exactly still.
    drop=float(os.getenv('NECK_DROP','9.6'))
    assert np.all(p[h<=117]==coords(head)[h<=117])
    anchor=H(d,-18.,32.)
    start=86.+31.*anchor
    end=142.+31.*anchor
    p[:,2]+=drop*H(h,start,end)
    p[:,0]+=.92*np.sign(x)*H(a,23.,43.)*H(d,4.,33.)*H(h,113.,143.)*H(h,182.,151.)
    sc=bpy.context.scene
    for col in sc.collection.children:
        if col.name[:2] not in ('01','02','03','04','05','06','96'):continue
        for ob in col.all_objects:
            if ob.parent is None:ob.location.z-=drop*.001
    sc['neck drop mm']=drop
    head['scale']='Metres. Eye line moved down %.2f mm. Driver faces -Y.'%drop
    print('NECK shortening in mm',drop,flush=True)
    print('NECK peak forward change in mm',np.max(p[:,1]-d),flush=True)
    head.data.vertices.foreach_set('co',(p*[.001,-.001,.001]).astype('f').ravel())
    head.data.update()
    add_float(head.data,'Neck relief',zone)
    for name,values in [('Subtle transverse A',y0),('Subtle transverse B',y1),('Subtle transverse C',y2)]:
        add_float(head.data,name,values)
    for label,v in [('Pore weight',.29)]:
        a=head.data.attributes[label]
        data=np.empty(len(x),'f')
        a.data.foreach_get('value',data)
        a.data.foreach_set('value',(data+zone*v).astype('f'))
    g=Graph(head.data.materials[0])
    uv=g.nodes['Millimetres'].outputs[0]
    fine=g.vec(uv,(.287,.322,1.19),'Along the collar')
    skin=g.noise(fine,1.24,2.8,.57,.33,'Throat • fine grain').outputs[0]
    delta=g.noise(uv,.097,3.39,.51,.17,'Irregular skin tension').outputs[0]
    wav=g.remap(delta,.19,.81,-.45,.45,'Turn')
    broken=g.remap(delta,.23,.77,.026,1.01,'Broken line')
    lines=g.mul(skin,.553)
    for tag,amp0,width in [('A',.64,.34),('B',1.25,.52),('C',.48,.42)]:
        height=g.add(g.val('Subtle transverse '+tag),wav)
        ridge=g.math('ABSOLUTE',height,0.,'Root '+tag)
        channel=g.remap(ridge,0.,width,1.,0.,'Fold '+tag,smooth=True)
        shoulder=g.remap(ridge,0.,width*2.98,.34,0.,'Fold shoulder '+tag,smooth=True)
        val=g.sub(shoulder,channel,'Shallow skin crease '+tag)
        lines=g.add(lines,g.mul(g.mul(val,amp0),broken))
    old=g.nodes['Epidermal relief'].inputs['Height']
    g.link(g.add(old.links[0].from_socket,g.mul(lines,g.val('Neck relief')),'Neck skin'),old)
    g.route()

def update(sc):
    assert 'saddle fit' in sc and 'neck sculpt' not in sc
    head=bpy.data.objects['01   /   Visage  •  ears  •  neck']
    shape(head)
    col=bpy.data.collections['07   /   Collar']
    remodel(col,True)
    import shoulder
    shoulder.ease(sc,float(os.getenv('SHOULDER','15.5')))
    sc['neck sculpt']='Soft larynx, angled neck planes, fine broken skin grain'
    sc['yarn ends']=sum(len(o.data.curves) for o in col.all_objects
                         if o.type=='CURVES' and o.name.startswith('Surface'))
    sc['turnback']='Soft rib, folded double neckband and matching cotton tee'
    notes=bpy.data.texts['00   /   请先阅读.txt']
    notes.write('头部由颈部上端整体下移 %.1f 毫米，外领与内搭保持原位，抬高肩峰。前端保留锁骨轻微起伏与浅 U 形背心。\n'%sc['neck drop mm'])
    notes.write('喉结与颈侧轮廓保留在连续网格上。立领前端外翻，后领收薄，白背心另做了双层细罗纹和领下牵拉褶。\n')
    bpy.context.view_layer.update()

def main(path):
    sc=bpy.context.scene
    update(sc)
    assert path.resolve()!=Path(bpy.data.filepath).resolve()
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True,relative_remap=False)

if __name__=='__main__':main(Path(sys.argv[-1]))
