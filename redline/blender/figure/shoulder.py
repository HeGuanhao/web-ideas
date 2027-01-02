"""Shoulder slope correction shared by the portrait crop and the jacket.
All seams, tapes and stitches move with their own panels. World heights
of the placket, neckline, collar and shoulder breadth are unchanged.
"""
from pattern import *

def ease(sc,mm):
    for col in sc.collection.children:
        if col.name[:2] not in ('07','08'):continue
        for ob in col.all_objects:
            if ob.type=='MESH':seq,k=ob.data.vertices,'co'
            elif ob.type=='CURVES':seq,k=ob.data.attributes['position'].data,'vector'
            else:continue
            p=np.empty((len(seq),3),'f')
            seq.foreach_get(k,p.ravel())
            x,d,h=(p*[1000,-1000,-1000]).T
            a=abs(x)
            support=H(h,392.,221.)*H(a,76.5,111.)
            shoulder=H(a,79.,191.)
            change=mm*support*(.182+.818*shoulder)
            change*=1.-.14*H(abs(d),66.,130.)
            if ob.name.startswith(('Tab  /','Stand  /','Insert  /','Sewn  /  stand')):continue
            # The bust crop is fixed at its foot.
            if col.name[:2]=='07':change*=H(h,289.,229.)
            p[:,2]+=.001*change
            seq.foreach_set(k,p.ravel())
            if ob.type=='MESH':ob.data.update()
            else:ob.data.update_tag()
    sc['shoulder rise mm']=mm
    bpy.context.view_layer.update()
