import * as T from 'three'
import {smooth} from '../viewer/cuts'

// A shallow moulded flange bolted against the bulkhead, three compression
// ribs and a narrower return that wraps the moving nickel arm. Millimetres.
const form=[
 [0,20],[.04,23],[.095,23],[.123,22.9],[.16,20.1],
 [.207,18.7],[.243,18.6],[.28,19.3],[.317,20.3],[.357,20.3],[.395,19.2],
 [.443,16.32],[.47,16.15],[.514,17.1],[.544,18.14],[.59,18.11],[.617,17.25],
 [.666,14.5],[.692,14.3],[.72,15.05],[.75,15.95],[.79,15.95],[.83,14.85],
 [.859,12.7],[.883,12.1],[.91,11.95],[.926,12.8],[.959,12.85],[.986,12.4],[1,11.45],[1,9.58]
]
const segments=32
function collar(housing,mat,x,mount,rod,pitch){
 const g=new T.BufferGeometry(),p=new T.BufferAttribute(new Float32Array(segments*form.length*3),3)
 const indices=[]
 for(let j=0;j<form.length-1;j++){
    for(let i=0;i<segments;i++){
       const m=j*segments+i,k=j*segments+(i+1)%segments
       indices.push(m,k,k+segments,m,k+segments,m+segments)
    }
 }
 g.setAttribute('position',p);g.setIndex(indices)
 const m=new T.Mesh(g,mat)
 m.castShadow=m.receiveShadow=true
 m.frustumCulled=false
 m.name='Gaiter_'+x
 housing.add(m)
 let prev=-1
 const update=w=>{
   if(prev===w)return
   prev=w
   const dy=rod[0]-533,dz=rod[1]+719
   const y=533+dy*Math.cos(w)-dz*Math.sin(w)
   const z=-719+dz*Math.cos(w)+dy*Math.sin(w)
   const [h,d]=mount
   const end=-.99+w
   for(const [j,[t,r]] of form.entries()){
      const phi=pitch+(end-pitch)*smooth(.021,.941,t)
      const mid=3*t*(1-t),offset=mid*(1-t),front=mid*t
      const cy=(1-t)**3*h+offset*(h+2)+front*(y+13)+t**3*y
      const cz=(1-t)**3*d+offset*(d+19)+front*(z-9)+t**3*z
      for(let i=0;i<segments;i++){
         const a=i*2*Math.PI/segments,l=r*Math.sin(a)
         p.setXYZ(j*segments+i,(x+r*Math.cos(a))*.001,(cy+l*Math.cos(phi))*.001,(cz-l*Math.sin(phi))*.001)
      }
   }
   p.needsUpdate=true
   g.computeVertexNormals()
 }
 update(0)
 return update
}
export function bellows(engine){
 const base=engine.names.Body_rubber
 const mat=base.material.clone()
 mat.color.setRGB(.017,.013,.015)
 mat.roughness=.532
 const throttle=collar(base.parent,mat,-212,[430,-646],[400,-601.99],.199)
 const clutch=collar(base.parent,mat,-447,[480,-654],[448,-612.98],.074)
 collar(base.parent,mat,-325,[474,-654],[442,-615.12],.095)
 return (gas,c)=>{throttle(gas);clutch(c)}
}
