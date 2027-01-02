"""Fleece, directional twill, individual lockstitches and cloth tension."""
import numpy as np
import bpy
from math import pi,sin,cos
from cranium import G,H
from forms import mesh,grid_faces,norm,ribbon,flat,PALETTE,hermite
from surface import Graph,coords
from studio import ROOT

def stand(t,u):
    # Slight compression at fastening, stand base and the lateral fold.
    a=abs((t+pi)%(2*pi)-pi)
    wave=sin(7.*t+.75*u)+.52*sin(13.*t-1.36*u)
    hem=G((u-.88-.037*sin(4*t))/.076)-.51*G((u-.749)/.115)
    soft=1.04*G((a-1.34-.46*u)/.188)-.91*G((a-1.08-.33*u)/.13)
    pinch=G((a-.401)/.36)*(G((u-.18-.54*(a-.4))/.081)-.8*G((u-.30-.44*(a-.4))/.112))
    r=.38*wave+.74*hem*(.83+.39*sin(11*t))+.87*soft+.58*pinch
    r+=.36*sin(23.*t+u*3.21)*H(u,.48,1.)
    dz=.84*wave+.44*sin(16*t+.34)
    return r,dz

def shoulder(p,t,row):
    x,d,z=p
    s=1. if x>0 else -1.
    h=abs(x);A=row[0]
    f=H(A,77.,96.)*H(A,247.,209.)
    a=((t+pi)%(2*pi)-pi)
    q=h+.41*d+4.8*sin(.032*d)
    ridge=1.42*G((q-148)/7.6)-1.12*G((q-138)/6.8)
    fold=(2.14*G((q-109)/8.6)-1.32*G((q-99.)/6.6))*H(d,-13,46)
    neck=G((A-96.+4.15*sin(5*a)) / 12.1)*(.67*sin(12*a-1.87)-.98*sin(7.3*a+.03*A))
    relief=(ridge+fold)*H(d,-54.,18.)+neck
    relief+=1.46*G((h-63.)/36)*sin(.12*A+.085*h+.22*s)*H(d,13,70)
    relief+=1.23*G((A-117.-.26*d)/9.3)*H(d,-6,-57)-.91*G((A-130.-.21*d)/12.6)*H(d,-6,-51)
    relief+=.20*sin(d*.134+h*.047)*sin(A*.102+a)
    # Raised welt and two small tension channels around the stripe.
    center=row[2]-2.42+H(A,92,207)*12.84
    bias=abs(d-center)-13.52
    relief+=.39*G(bias/5.9)-.28*G((abs(bias)-7.05)/2.18)
    relief*=1.-.37*G((abs(a)-1.10)/.205)
    v=norm(np.array([.48*sin(t),.83*cos(t),.78]))
    return p+f*v*relief

def uv_mm(ob,u,v,repeat=(200.,216.)):
    m=ob.data
    data=np.column_stack([np.ravel(u),np.ravel(v)])
    assert len(m.vertices)==len(data),(ob.name,len(m.vertices),len(data))
    layer=m.uv_layers.new(name='Knit   /   cut')
    indices=np.empty(len(m.loops),dtype=np.int32)
    m.loops.foreach_get('vertex_index',indices)
    layer.data.foreach_set('uv',(data[indices]/repeat).astype('f').ravel())
    m.update()

def fabrics():
    media={}
    for name in ['Diffuse','nor_gl','arm']:
        path=ROOT/'textures'/('knitted_fleece_'+name+'.jpg')
        im=bpy.data.images.load(str(path),check_existing=True)
        im.colorspace_settings.name='Non-Color'
        im.name='Fleece  /  '+name
        im.pack()
        im.filepath_raw='//../textures/'+path.name
        media[name]=im
    return media

def knit(label,media,value,sheen=0.32,scale=1.,cord=False):
    g=Graph(flat(label,value,.72,.255))
    uv=g.node('TexCoord','Piece coordinates').outputs['UV']
    uv=g.vec(uv,(scale,scale,1.),'Gauge')
    def sample(key):
        n=g.node('TexImage',key,image=media[key],interpolation='Linear',extension='REPEAT')
        return g.set(n,Vector=uv).outputs[0]
    diffuse=sample('Diffuse')
    normal=sample('nor_gl')
    data=sample('arm')
    rgb=g.set(g.node('SeparateColor','AO and roughness'),data)
    ao,rough=rgb.outputs[0],rgb.outputs[1]
    grain=g.noise(uv,58,3.7,.59,.29,'Tufting').outputs[0]
    fleece=g.remap(diffuse,.18,.43,.41,1.69,'Knit reflectance')
    fibre=g.remap(grain,.18,.82,.83,1.16,'Fibre tint')
    depth=g.remap(ao,.74,.998,.68,1.06,'Valleys between loops')
    height=g.add(g.mul(grain,.32),g.mul(diffuse,1.83))
    yarn=g.mul(g.mul(g.mul(fleece,fibre),depth),value,'Thread tone')
    if cord:
        # Fine double-rib backing on the stand and underlayer.
        rib=g.set(g.node('TexWave','Vertical ribs',wave_type='BANDS',bands_direction='X'),
                  Vector=uv,Scale=28.3,Distortion=.46,Detail=2.21).outputs['Fac']
        yarn=g.mul(yarn,g.remap(rib,0.,1.,.83,1.12,'Rib tint'))
        height=g.add(height,g.mul(rib,.32))
    nn=g.set(g.node('NormalMap','Warp and weft',space='TANGENT'),1.08,normal).outputs[0]
    b=g.bump(height,.64,.119,nn,'Loop profile')
    g.shade(**{'Base Color':yarn,'Roughness':g.remap(rough,.453,.78,.494,.887,'Fibre roughness'),
               'Normal':b,'Sheen Weight':sheen,'Sheen Tint':(.36,.36,.36,1),
               'Sheen Roughness':.697,'Specular IOR Level':.27,'IOR':1.46})
    return g.route()

def stitches(col,control,normal,mat,pitch=2.67,width=.136,height=.13,label='Topstitch'):
    # Short individual raised lengths of spun thread, grouped into one mesh.
    p=np.asarray(control)
    d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    feeds=np.arange(.7,d[-1]-pitch,pitch)
    t=np.array([0,.09,.26,.53,.74,.915,1.])
    u=feeds[:,None]+t[None,:]*(pitch-.285)
    ts=np.interp(u,d,np.linspace(0,1,len(d)))
    P=hermite(p,ts)
    T=norm(np.gradient(P,axis=1))
    L=norm(np.cross(T,np.asarray(normal)))
    N=np.cross(L,T)
    P+=N*(height*(.26-.94*(2*t-1)**4))[None,:,None]
    val=(np.sin(pi*t)*.58+.59)[None,:,None,None]
    a=np.arange(7)*2*pi/7
    v=P[:,:,None,:]+val*(L[:,:,None,:]*(width*np.cos(a))[None,None,:,None]
                   +N[:,:,None,:]*(height*np.sin(a))[None,None,:,None])
    f=grid_faces(len(t),len(a),True,True)
    faces=[[k*len(a)*len(t)+i for i in q] for k in range(len(feeds)) for q in f]
    return mesh(label,col,v.reshape(-1,3),faces,mat,0)

def dress(col):
    from collar import collar_point,yoke_point,YOKE
    media=fabrics()
    standmat=knit('07  /  Ribbed stand',media,.048,.24,1.0,True)
    bodice=knit('07  /  Double jersey',media,.036,.246,1.0)
    tape=knit('07  /  Ivory twill',media,.46,.17,1.6)
    sweat=knit('07  /  Crew knit',media,.419,.22,1.19,True)
    tab=knit('07  /  Woven tab',media,.123,.16,1.07)
    PALETTE['Topstitch']=flat('07  /  Warm thread',.259,.68,.26)
    PALETTE['Seam']=flat('07  /  Dark thread',.072,.65,.25)
    PALETTE['Welt']=flat('07  /  Cord edge',.036,.657,.21)
    # In millimetres on each piece, before subdivision.
    for ob in list(col.objects):
        p=coords(ob)
        count=len(p)
        k=ob.name
        if k.startswith('Stand  /  rolled'):
            grid=p.reshape(-1,21,3)
            u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(grid[:,9],axis=0),axis=1))]
            v=np.column_stack([np.zeros(len(u)),np.cumsum(np.linalg.norm(np.diff(grid,axis=1),axis=-1),axis=1)])
            uv_mm(ob,np.repeat(u,21),-v,(226.,218.))
            ob.data.materials[0]=standmat
        elif k.startswith('Cut  /  raglan'):
            x,d,z=p.T
            # Vertical stitches in front. Continue the grain over each shoulder.
            u=x*1.021
            v=d-.59*(z+166.)*np.tanh((d+17.)/45.)+.136*abs(x)
            uv_mm(ob,u,v,(172.,183.))
            ob.data.materials[0]=bodice
        elif k.startswith('Cut  /  twin'):
            grid=p.reshape(-1,11,3)
            u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(grid[:,4],axis=0),axis=1))]
            v=np.array([-6.22,-6.02,-5.43,-3.52,0,3.59,5.45,5.98,6.2,5.22,-5.18])
            uv_mm(ob,np.repeat(u,11),np.tile(v,len(u)),(176.,168.))
            ob.data.materials[0]=tape
            for a in [2,6]:
                P=grid[1:-1,a]
                stitches(col,P,(0,0,1),'Topstitch',2.25,.108,.108,'Sewn  /  stripe')
        elif k.startswith('Tab  /  left'):
            x,d,z=p.T
            uv_mm(ob,.82*x-.59*d,z,(213.,208.))
            ob.data.materials[0]=tab
        elif k.startswith('Insert  /  crew'):
            x,d,z=p.T
            uv_mm(ob,x,z,(178.,184.))
            ob.data.materials[0]=sweat
    for h in (.079,.911):
        # Two continuous rails of separate stitches, following the lip.
        gap=(.542 if h<.5 else .503)-.072*h
        for s in (-1,1):
            t=np.linspace(gap,pi,124)
            c=np.array([collar_point(a if s>0 else 2*pi-a,h,.147 if h<.3 else .486) for a in t])
            stitches(col,c,(s*.89,.41,.13),'Seam',2.62,.163,.151,'Sewn  /  stand')
    for h in (.305,.609):
        q=np.array([collar_point(a,h,2.17) for a in np.linspace(.57,.90,32)])
        stitches(col,q,(.6,.84,.12),'Seam',1.89,.119,.123,'Sewn  /  snap tab')
    for s in (-1,1):
        # The raglan seam turns on to the edge of the upper chest.
        P=[];Q=[]
        for f in np.linspace(0,1,155):
            row=hermite(YOKE,.036+.79*f)
            t=s*(1.087-.18*f+.084*np.sin(4.02*f))
            P.append(yoke_point(row,t,.146))
            Q.append(yoke_point(row,t-s*1.49/row[1],.119))
        q=np.array(P)
        ribbon('Shoulder  /  welt',col,q,.552,.428,'Welt',(s,.35,1),10,1)
        stitches(col,Q,(s*.56,.58,.65),'Seam',2.61,.153,.145,'Sewn  /  shoulder')

def nap(col):
    """Short, sparse, bent ends of spun yarn on the camera side of the cloth."""
    from forms import hair_curves
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    rng=np.random.default_rng(58521)
    P=[];R=[];V=[]
    for ob in list(col.objects):
        tag=ob.name
        if tag.startswith('Stand  /  rolled'): rate=.87;value=.107
        elif tag.startswith('Cut  /  raglan'):rate=.153;value=.083
        elif tag.startswith('Cut  /  twin'):rate=.18;value=.52
        elif tag.startswith('Insert  /  crew'):rate=.161;value=.53
        elif tag.startswith('Tab  /  left'):rate=.69;value=.126
        else:continue
        data=ob.evaluated_get(dg).data
        data.calc_loop_triangles()
        f=np.empty(len(data.loop_triangles)*3,dtype=np.int32)
        data.loop_triangles.foreach_get('vertices',f)
        p=np.empty(len(data.vertices)*3,dtype=np.float32)
        data.vertices.foreach_get('co',p)
        p=p.reshape(-1,3)*1000.
        a,b,c=p[f.reshape(-1,3)].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        area=np.linalg.norm(n,axis=1)*.5
        n=norm(n)
        center=(a+b+c)/3.
        outside=np.sum(n*((center+[0,-12,263])*[.48,1.,.82]),axis=1)>0
        area*=outside*H(center[:,2],-274.,-238.)
        count=int(rate*area.sum())
        if not count:continue
        pick=rng.choice(len(area),count,p=area/area.sum())
        u=rng.random((count,1))**.5
        v=rng.random((count,1))
        origin=(1-u)*a[pick]+u*((1.-v)*b[pick]+v*c[pick])
        normal=n[pick]
        tangent=norm(np.cross(normal,rng.normal(0,1,(count,3))))
        across=norm(np.cross(normal,tangent))
        length=np.minimum(rng.lognormal(-.21,.39,(count,1)),1.85)
        curl=rng.uniform(.4,1.6,(count,1))
        long=rng.random((count,1))<.13
        t=np.linspace(0.,1.,6)[None,:]
        h=length*(.23*np.sin(np.pi*t*.91)*curl+t*(.38*long-.082))-.018
        move=t*length*.666
        curve=origin[:,None,:]+normal[:,None,:]*h[:,:,None]+tangent[:,None,:]*move[:,:,None]
        curve+=across[:,None,:]*(length*.17*np.sin(pi*1.06*t)*rng.uniform(-1,1,(count,1)))[:,:,None]
        width=rng.uniform(.011,.023,(count,1))*(.89+.11*np.sin(pi*t)-.75*t**2.47)
        P.append((curve*[1,-1,1]).astype('f'))
        R.append(width.astype('f'))
        V.append((value*rng.uniform(.46,1.35,count)).astype('f'))
    if P:
        from eyes import wash
        yarn=wash('07  /  Brushed yarn',.072,'Reflectance',.71,.207)
        ob=hair_curves('Surface  /  raised filaments',col,P,R,yarn,V)
        ob.visible_shadow=False
        ob['description']='Lifted fibre ends sampled on the evaluated knitted panels'
