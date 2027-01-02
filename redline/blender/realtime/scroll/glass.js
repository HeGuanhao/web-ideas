import * as T from 'three'
import {fracture,seeds} from './breakage.mjs'
import vertexShader from './drift.glsl'
import clayShader from './clay.glsl'
import shader from './glass.glsl'
import {damage} from './scars'

const {sin,cos,atan2,sqrt,hypot,min,max,abs,PI}=Math
const rand=seeds
function polygon(aspect,point,economy,scars){
 const pieces=fracture(aspect,point),noise=rand(6452347)
 if(scars){scars.value?.dispose();scars.value=damage(pieces,aspect,point,economy)}
 const p=[],layers=[],faces=[],edge=[],hub=[],path=[],twist=[],profile=[]
 // One closed sector of a bevelled prism. Adjacent sectors share two
 // vertices on both caps and the three long facets at the polished edge.
 function emit(layer,points){
   const i=p.length/3
   for(const [r,ab,z] of points){p.push(r,ab,z);layers.push(layer)}
   faces.push(i,i+1,i+2)
   if(points.length===4)faces.push(i,i+2,i+3)
 }
 const a=[1,0,1],b=[1,1,1],c=[1,0,.62],d=[1,1,.62]
 const e=[1,0,-.66],f=[1,1,-.66],g=[1,0,-1],h=[1,1,-1]
 emit(0,[[0,0,1],a,b]);emit(1,[a,c,d,b])
 emit(2,[c,e,f,d]);emit(3,[e,g,h,f]);emit(4,[[0,0,-1],h,g])
 function shard(cell,chip=0){
   const {center:[x,y],rim,weight,area,r}=cell
   const span=sqrt(area),id=noise()
   const angle=atan2(y,x)+noise(-.51,.51)
   const outward=(chip?noise(.31,2.29):noise(.236,.762))*(1.32-.517*min(1,r))
   const v=[cos(angle)*outward,sin(angle)*outward+noise(.058,.226)]
   const lift=chip?noise(.22,1.17):noise(.367,.841)
   const trigger=chip?noise(.04,.43):.366+.329*min(r,1.15)+noise(0.,.121)
   const tumble=noise(0,PI*2)
   const rotation=noise(-.65,.65)
   const rate=(chip?noise(4.,15.):noise(2.213,7.21))*(noise()<.5?-1.:1.)/(1.+span*3.2)
   const thick=chip?span*.31:min(.0041,.0008+.059*span)
   const bevel=chip?.83:1.-min(.161,.00132/max(.0021,span))
   for(let i=0;i<rim.length;i++){
      const a=rim[i],b=rim[(i+1)%rim.length]
      edge.push(a[0]-x,a[1]-y,b[0]-x,b[1]-y)
      hub.push(x,y,id,chip)
      path.push(v[0],v[1],lift,trigger)
      twist.push(cos(tumble),sin(tumble),rotation,rate)
      profile.push(thick,bevel,chip?1.:weight[i],min(.37,span))
   }
 }
 for(const piece of pieces)shard(piece)
 const size=min(1,aspect)**.68
 for(let i=0;i<(economy?435:1120);i++){
   const angle=noise(-PI,PI),dist=noise()**2*size*.213
   const x=cos(angle)*dist,y=sin(angle)*dist,spin=noise(-PI,PI)
   const width=size*(.00066+.0094*noise()**4)
   const across=width*noise(.078,.714)
   const c=cos(spin),s=sin(spin)
   const rim=[[width,0],[-.76*width,across],[-.38*width,-across]].map(([u,v])=>[x+c*u-s*v,y+s*u+c*v])
   shard({center:[x,y],rim,area:width*across,r:dist},1)
 }
 const geom=new T.InstancedBufferGeometry()
 geom.setIndex(faces)
 geom.setAttribute('position',new T.Float32BufferAttribute(p,3))
 geom.setAttribute('layer',new T.Float32BufferAttribute(layers,1))
 for(const [name,values] of Object.entries({edge,hub,path,twist,profile}))
   geom.setAttribute(name,new T.InstancedBufferAttribute(new Float32Array(values),4))
 geom.instanceCount=edge.length/4
 geom.userData={count:pieces.length,area:pieces.reduce((a,b)=>a+b.area,0)}
 return geom
}
export function shatter(uniforms,eco,clay){
 const scars=clay?null:{value:null}
 if(scars)uniforms.scars=scars
 const material=new T.ShaderMaterial({vertexShader,fragmentShader:clay?clayShader:shader,uniforms,
    side:T.FrontSide,depthWrite:true,depthTest:true,transparent:!clay,blending:clay?T.NoBlending:T.NormalBlending})
 const point=[.485,.472]
 let aspect=16/9
 const pane=new T.Mesh(polygon(aspect,point,eco,scars),material)
 pane.frustumCulled=false
 pane.userData.fit=(a,x,y)=>{
   if(abs(a-aspect)<.001&&abs(x-point[0])<.00001&&abs(y-point[1])<.00001)return
   aspect=a;point[0]=x;point[1]=y
   const old=pane.geometry
   pane.geometry=polygon(aspect,point,eco,scars)
   old.dispose()
 }
 return pane
}
