"""Native, editable gestures. Geometry Nodes keep the same motion on the
leather, seam meshes, spline stitches, eyelid margins and tapered lashes.
All animation keys are in the saved document. No Python drivers at playback.
"""
import bpy
import numpy as np
from reference import entries,load,TMP,NEUTRAL,HEAD_SCALE,NECK_RATIO
from gesture import groups_for,flex,constants,smooth,attachment
from acting import FIRST,FPS,cues,score,blink_keys,breathe,shoulder,tendon

def motion_graph(name,channels):
    tree=bpy.data.node_groups.new(name,'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(kind,tag,x,y):
        n=tree.nodes.new(kind)
        n.name=n.label=tag
        n.location=(x,y)
        return n
    geo=node('NodeGroupInput','Rest',-920,170).outputs[0]
    link=tree.links.new
    displacement=None
    for j,(tag,keys) in enumerate(channels):
        x=j*490
        field=node('GeometryNodeInputNamedAttribute',tag,x-775,-90)
        field.data_type='FLOAT_VECTOR'
        field.inputs['Name'].default_value=tag
        v=node('ShaderNodeValue','Weight / '+tag,x-775,-327)
        s=v.outputs[0]
        v.width=183
        for frame,value in keys:
            s.default_value=float(value)
            s.keyframe_insert('default_value',frame=frame)
        scale=node('ShaderNodeVectorMath','Delta / '+tag,x-566,-114)
        scale.operation='SCALE'
        link(field.outputs['Attribute'],scale.inputs[0])
        link(s,scale.inputs['Scale'])
        if displacement is not None:
            add=node('ShaderNodeVectorMath','Sum / '+tag,x-326,62)
            add.operation='ADD'
            link(displacement,add.inputs[0])
            link(scale.outputs[0],add.inputs[1])
            displacement=add.outputs[0]
        else:displacement=scale.outputs[0]
    end=len(channels)*490-269
    move=node('GeometryNodeSetPosition','Apply offsets once',end-262,170)
    link(geo,move.inputs[0])
    link(displacement,move.inputs['Offset'])
    link(move.outputs[0],node('NodeGroupOutput','Fitted',end,170).inputs[0])
    return tree

def assign(ob,tree,attributes):
    # The meshes still use their original object frames in the resting pose.
    inv=np.linalg.inv(np.array(ob.matrix_basis)[:3,:3])
    for name,d in attributes:
        local=(d*[-.001,.001,-.001])@inv.T
        attr=ob.data.attributes.new(name,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',local.astype('f').ravel())
    mod=ob.modifiers.new('Performance   /   '+tree.name,'NODES')
    mod.node_group=tree
    ob.modifiers.move(len(ob.modifiers)-1,0)


def pose(e):return np.load(TMP/'posed'/(e['key']+'.npy')).astype(float)

def lids(e):
    # The basis contains a curved correction in addition to the closed shape.
    # One shared graph displaces the eyelid, rim, wet line and lash splines.
    from optics import aperture
    from reference import BLOCK_SCALE
    f=load(e)['p'].astype(float)
    _,extended=aperture(f)
    x,d,z=np.abs(f[:,0]),f[:,1],f[:,2]
    owner=e['group']
    upper='Upper' in e['name'];skin=owner==1
    a=12.47+.0081*(x-31.)**2+.85*(1.-smooth((x-18.)/6.))
    b=19.-.0095*(x-30.)**2-2.3*smooth((x-34.)/10.)
    margin=a+.765*(b-a)
    edge=smooth((x-14.)/5.)*(1.-smooth((x-41.)/6.))
    up=1.-smooth((z-a-.8)/np.maximum(.2,b-a-1.2)) if skin else float(upper)
    start=b+(a-b)*up
    if skin:edge*=smooth((d-70.)/16.)
    reach=1.-smooth((np.abs(start-z)-1.75)/7.65) if skin else 1.
    drag=margin-start-.49+1.21*up
    passage=np.zeros_like(f)
    passage[:,2]=drag
    passage[:,1]=1.12-1.79*up
    passage*=(edge*reach)[:,None]
    arc=passage*(np.broadcast_to(-.086+.082*up,len(x))[:,None])
    arc[:,1]+=edge*reach*(.12+.474*up)
    if skin:
        passage[:,1]+=.409*edge*up*np.exp(-((z-a+2.8)/3.41)**2-((x-31.)/11.2)**2)
    if e['kind']=='CURVES' and upper:
        off=load(e)['offset']
        t=np.concatenate([np.linspace(0,1,n) for n in np.diff(off)])
        passage[:,2]+=3.38*t
        passage[:,1]-=.62*t
        arc[:,2]+=.37*t
        arc[:,1]+=.269*t
    if skin or owner==3:
        if owner==3:
            arc[:]=0.;passage[:]=0.
        expression=np.exp(-((x-21.)/15.)**2-((z-1.4)/7.8)**2)*smooth((d-65.)/16.)
        passage[:,2]+=.154*expression
    if skin or owner==2:
        passage[:,2]-=extended*edge*BLOCK_SCALE
    arc+=.016*passage*np.sign(f[:,0])[:,None]
    return [('Lid close',passage*NECK_RATIO),('Corneal arc',arc*NECK_RATIO)]

def glove(items):
    """Project the performed joint rotations onto per-finger shape bases.

    Each entry is learned only from its own articulated vertices. By fitting
    motion including the exact beats, the small contact and recovery shapes
    survive even with the main lift curve muted in the editor. No baked
    frame cache or Python driver is needed in the saved file.
    """
    keys=cues()
    assert keys['hand']==constants(),'The glove was moved. Rebuild the GLB and run score.cjs.'
    samples=sorted(keys['touch']+keys['beats'],key=lambda v:v['t'])
    frames=[FIRST+FPS*k['t'] for k in samples]
    angles=np.array([k['angles'] for k in samples])
    roll=np.array([k['roll'] for k in samples])
    channels=[]
    def envelope(name,y):
        channels.append((name,[(1,0.),(FIRST-1,0.),*zip(frames,y),(FIRST+FPS*2.7,0.),(264,0.)]))
    points=[];sources=[];arcs=[];ranges=[]
    cursor=0
    for e in items:
        q=pose(e)
        ids,s=groups_for(e)
        # The sleeve side of the gauntlet is pinned.
        if np.max(q[:,1])<=256.:continue
        points.append(q);sources.append(ids);arcs.append(s)
        ranges.append((e,slice(cursor,cursor+len(q))))
        cursor+=len(q)
    x=np.vstack(points);ids=np.concatenate(sources);s=np.concatenate(arcs)
    fields={}
    envelope('Rock heel',roll)
    weights=attachment(x,ids)
    fields['Rock heel']=flex(x,ids,s,np.zeros((4,3)),1.,weights)-x
    # Include the additional lever from the wrist roll in each phalanx.
    for i,name in enumerate(('Little','Ring','Middle','Index')):
        # Each ray contributes to the shared MCP web as well as to the
        # free phalanges. Isolate it so the web is not counted twice.
        sel=(weights[:,i]>1.e-5)|(ids==i)
        solo=np.zeros_like(angles)
        solo[:,i]=angles[:,i]
        p=x[sel];ax=ids[sel];r=s[sel];ww=weights[sel]
        D=np.array([(flex(p,ax,r,a,w,ww)-p-w*fields['Rock heel'][sel]).ravel()
                    for a,w in zip(solo,roll)],dtype='f')
        cov=D.astype('d')@D.astype('d').T
        values,U=np.linalg.eigh(cov)
        U=U[:,::-1].copy()
        base=U.T@D
        for count in range(3,9):
            maximum=np.linalg.norm((U[:,:count]@base[:count]-D).reshape(-1,3),axis=1).max()
            if maximum<.014:break
        print('JOINT',name,'basis',count,'error mm',round(float(maximum),5),flush=True)
        for j in range(count):
            channel=name+(' lift' if j==0 else ' curve '+str(j))
            y=U[:,j]
            norm=y[np.argmax(abs(y))]
            fields[channel]=np.zeros_like(x)
            fields[channel][sel]=(norm*base[j]).reshape(-1,3)
            envelope(channel,y/norm)
        del D,base
    tree=motion_graph('B   /   Glove on door',channels)
    for e,r in ranges:
        tracks=[(name,delta[r]) for name,delta in fields.items() if np.max(abs(delta[r]))>.0001]
        if tracks:assign(bpy.data.objects[e['name']],tree,tracks)

def install():
    sc=bpy.context.scene
    if sc.get('seated performance'):return
    action=score(sc['pose yaw'],sc['pose pitch'])
    shuts=blink_keys()
    eyes=motion_graph('B   /   Blink',[('Lid close',shuts),
                     ('Corneal arc',[(f,4.*v*(1.-v)) for f,v in shuts])])
    ribs=motion_graph('B   /   Ribs',[
        ('Rib cage',[(k[0],k[4]) for k in action]),
        ('Rib arc',[(k[0],k[4]**2) for k in action]),
        ('Respiration',[(k[0],breathe(k[0])) for k in action]),
        ('SCM right',[(k[0],max(0,k[1]-.187*k[4])) for k in action]),
        ('SCM left',[(k[0],max(0,-k[1]+.187*k[4])) for k in action])])
    parts=entries()
    for e in parts:
        k=e['group']
        name=e['name'];ob=bpy.data.objects[name]
        if k in (1,3) or name.startswith(('Lash line','Meniscus','Tear film','Tapered lashes')):
            assign(ob,eyes,lids(e))
        if k in (1,7,8):
            p=pose(e)
            tracks=shoulder(p,k==1)
            if k==1:tracks.extend(tendon(p))
            if np.max(abs(tracks[0][1]))>.0001:assign(ob,ribs,tracks)
    glove([e for e in parts if e['group']==11 and '.L' in e['name']])
    for f,title in [(54,'Eyes lead'),(62,'Shoulder follow'),(88,'Blink'),(108,'Look away'),
                    (169,'Reverse'),(243,'Settle')]:
        sc.timeline_markers.new(title,frame=f)
    for k in cues()['beats']:
        sc.timeline_markers.new(('Little','Ring','Middle','Index')[k['i']]+' / touch',
                                frame=round(FIRST+FPS*k['t']))
    sc['seated performance']='B / 2.1 / blink, rib cage, key touch'
    sc.frame_set(1)
    print('PERFORMANCE READY',flush=True)
