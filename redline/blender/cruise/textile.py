"""Stable cloth and hide samples. The original seam UV is left intact.
A second, seated cut is mixed by a native node parameter. Using a corner
attribute keeps every actual UV seam and every unmodified material slot.
"""
from anatomy import *
import bpy
from correctives import weight
GRAIN='49  /  Relaxed UV offset'
SOURCE='01  /  Cut leather'
DRIVE='49  /  Leather pressed'
def attach(m,name,v,domain='POINT'):
    a=m.attributes.new(name,'FLOAT_VECTOR',domain)
    a.data.foreach_set('vector',np.ascontiguousarray(v,dtype='f').ravel())

def reroute(m,source):
    t=m.node_tree
    links=[l for l in t.links if l.from_node.type=='TEX_COORD' and l.from_socket.name==source]
    if not links:return
    original=links[0].from_socket
    sockets=[l.to_socket for l in links]
    xx,yy=original.node.location
    def node(k,label,dx,dy):
        n=t.nodes.new('ShaderNode'+k)
        n.name=n.label=label;n.location=(xx+dx,yy+dy);return n
    def attr(name,y):
        tab=node('Attribute',name,-513,y)
        tab.attribute_name=name
        return tab.outputs['Vector']
    if source=='UV':
        delta=attr(GRAIN,-202)
    else:
        original=attr(SOURCE,36)
        delta=attr(DRIVE,-202)
    mul=node('VectorMath','Seated cut',-276,-165)
    mul.operation='SCALE'
    t.links.new(delta,mul.inputs[0]);weight(mul.inputs['Scale'],'default_value')
    plus=node('VectorMath','Rest + fit',-57,-76)
    plus.operation='ADD'
    t.links.new(original,plus.inputs[0]);t.links.new(mul.outputs[0],plus.inputs[1])
    for s in sockets:t.links.new(plus.outputs[0],s)

def apply(sc):
    surfaces=set()
    leather=set()
    for i,e in enumerate(BIND):
        if e['kind']!='MESH':continue
        ob=sc.objects[e['name']]
        op=ob.data
        if i in (108,109,110,113,123,126,167):
            file=OUT/'weave'/(str(i)+'.npy')
            if not file.exists():raise FileNotFoundError('Run loom.py first')
            v=np.load(file)
            op.calc_loop_triangles()
            face=np.empty((len(op.loop_triangles),3),'i')
            op.loop_triangles.foreach_get('loops',face.ravel())
            a=np.empty((len(op.loops),2),'f')
            op.uv_layers.active.uv.foreach_get('vector',a.ravel())
            b=a.copy();b[face]=v
            dr=np.zeros((len(a),3),'f')
            dr[:,:2]=b-a
            attach(op,GRAIN,dr,'CORNER')
            surfaces.update(m for m in op.materials if m)
        if e['group'] in (11,12):
            p=rest(i)
            r=stage(p)
            # Flatten the global wrist transformation but retain local
            # compression in each finger, without moving texture through
            # the leather. The unbent shoes keep the rest sample.
            q=r
            if e['group']==11:
                n=0 if '.L' in ob.name else 1
                now=np.load(OUT/'panels'/(str(i)+'.npy'))
                q=stage((now-GOAL[n,2])@WRIST[n]+BASE[n,2])
            attach(op,SOURCE,r);attach(op,DRIVE,q-r)
            leather.update(m for m in op.materials if m)
    for m in surfaces:
        if m.node_tree:reroute(m,'UV')
    for m in leather:
        if m.node_tree:reroute(m,'Object')
    sc.frame_set(49)
