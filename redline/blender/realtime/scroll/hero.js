import * as T from 'three'
import {binary} from '../viewer/decode'
import {strands} from './threads'
import {correspondence} from './channels'

// Reconstruct local signed coordinates, normals and unsigned source indices
// from little-endian delta streams. All lengths are validated before use.
async function read(id){
 const bytes=binary(id)
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
 const raw=await new Response(stream).arrayBuffer()
 const offset=new DataView(raw).getUint32(0,true)
 const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(raw,4,offset)))
 let next=offset+4
 const data=new Uint8Array(raw)
 for(const item of doc.surfaces){
   for(const [k,[count,stride,width,scale]] of Object.entries(item.attributes)){
     const n=count*stride
     const quant=scale!==1
     const out=quant?new Float32Array(n):width===4?new Uint32Array(n):width===2?new Uint16Array(n):new Uint8Array(n)
     const shift=32-width*8
     if(next+n*width>data.length)throw Error('Truncated B2 patch')
     for(let j=0;j<stride;j++){
       let accum=0
       for(let i=0,l=j;i<count;i++,l+=stride){
         let val=0
         for(let b=0;b<width;b++)val|=data[next+(width*j+b)*count+i]<<(b*8)
         accum=((accum+val)<<shift)>>shift
         out[l]=quant?accum/scale+(k==='p'?item.mid[j]:0):accum
       }
     }
     item[k]=out
     next+=n*width
   }
 }
 if(next!==data.length)throw Error('Mismatched B2 parts')
 return doc
}
const attr=(v,n)=>new T.BufferAttribute(v,n)
function geometry(o){
 const g=new T.BufferGeometry()
 g.setAttribute('position',attr(o.p,3))
 g.setAttribute('normal',attr(o.n,3))
 if(o.uv)g.setAttribute('uv',attr(o.uv,2))
 g.setIndex(attr(o.tri,1))
 return g
}
function station(engine,kit){
 const groups={}
 const shell=engine.names
 for(const [name,cuts] of Object.entries(kit.cuts)){
   const g=shell[name].geometry,src=g.index.array
   const out=src.slice()
   let head=0,written=0
   for(const [start,length] of cuts){
     const first=3*start
     if(first<head||(start+length)*3>src.length)throw Error('Mismatched cockpit '+name)
     out.set(src.subarray(head,first),written)
     written+=first-head
     head=first+length*3
   }
   out.set(src.subarray(head),written);written+=src.length-head
   if(written)g.setIndex(attr(out.subarray(0,written),1))
   else shell[name].visible=false
 }
 for(const part of kit.surfaces){
   const master=shell[part.name]
   const g=geometry(part)
   if(master.material.vertexColors){
     const col=new Uint8Array(g.attributes.position.count*4).fill(255)
     for(let i=0;i<col.length;i+=4)col[i]=col[i+1]=col[i+2]=226
     g.setAttribute('color',new T.BufferAttribute(col,4,true))
   }
   const obj=new T.Mesh(g,master.material)
   obj.name=part.role+'_'+part.name
   if(!groups[part.role])groups[part.role]=[]
   groups[part.role].push(obj)
   obj.castShadow=master.castShadow
   obj.receiveShadow=master.receiveShadow
   master.parent.add(obj)
   if(g.attributes.uv&&obj.material.normalMap)g.computeTangents()
   g.computeBoundingSphere()
 }
 engine.station=groups
}
// Build once, then leave the skinning and corrective poses entirely on the GPU.
// The GLB retains the sole skeleton and animation channels for all LODs.
function skin(o,g,donor){
 const n=o.p.length/3
 const joints=new Uint8Array(n*4),weights=new Float32Array(n*4)
 const b=o.base,blend=o.blend
 if(o.bone){
   for(let i=0;i<n;i++){joints[4*i]=o.bone[i];weights[4*i]=1}
 }else{
   const index=donor.attributes.skinIndex.array
   const mass=donor.attributes.skinWeight
   const factor=mass.normalized?1/(mass.array.BYTES_PER_ELEMENT===1?255:65535):1
   const w=mass.array,entry=new Float32Array(32)
   for(let i=0;i<n;i++){
     entry.fill(0)
     let sum=0,lost=0
     for(let c=0;c<3;c++){
       const j=4*b[3*i+c]
       if(j<0||j+4>w.length)throw Error('B2 skin identity')
       const part=(c<2?blend[2*i+c]:255-blend[2*i]-blend[2*i+1])/255
       for(let k=j;k<j+4;k++)entry[index[k]]+=part*w[k]*factor
     }
     for(let j=0;j<entry.length;j++){
       if(entry[j]<=.000001)continue
       const k=4*i
       let at=k
       while(at<k+4&&entry[j]<weights[at])at++
       if(at>=k+4)continue
       for(let l=k+3;l>at;l--){joints[l]=joints[l-1];weights[l]=weights[l-1]}
       joints[at]=j;weights[at]=entry[j]
     }
     for(let j=4*i;j<4*i+4;j++)sum+=weights[j]
     if(sum<.9)throw Error('B2 weights')
     for(let j=4*i;j<4*i+4;j++)weights[j]/=sum
   }
 }
 g.setAttribute('skinIndex',attr(joints,4));g.setAttribute('skinWeight',attr(weights,4))
 if(donor.attributes.color){
   const col=donor.attributes.color,count=col.itemSize
   const temp=new Uint8Array(n*count).fill(255)
   for(let i=0;i<n;i++){
      let l=1
      if(b){
        const t=i*2,idx=i*3
        l=(blend[t]*col.getX(b[idx])+blend[t+1]*col.getX(b[idx+1])+
             (255-blend[t]-blend[t+1])*col.getX(b[idx+2]))/255
      }
      temp[i*count]=temp[i*count+1]=temp[i*count+2]=Math.round(255*l)
   }
   g.setAttribute('color',new T.BufferAttribute(temp,count,true))
 }

}
function wardrobe(engine,doc){
 const pairs=[]
 for(const o of doc.surfaces){
   const stitching=o.name==='Driver_cobbler'
   const master=stitching?engine.names.Driver_sole:engine.names[o.name],g=geometry(o)
   skin(o,g,master.geometry)
   if(g.attributes.uv&&master.material.normalMap)g.computeTangents()
   const high=new T.SkinnedMesh(g,stitching?new T.MeshStandardMaterial({color:0x68524b,roughness:.71}):master.material)
   high.name=o.name+'_B2'
   high.bind(master.skeleton,master.bindMatrix)
   // The high and donor meshes have the same bind-space envelope.
   // Avoid Three walking half a million animated vertices just to sort.
   high.boundingSphere=master.boundingSphere.clone()
   high.frustumCulled=false
   high.castShadow=master.castShadow;high.receiveShadow=master.receiveShadow
   if(o.base)correspondence(high,master,o)
   master.parent.add(high)
   pairs.push({master,high,role:o.role})
 }
 return pairs
}
export async function install(engine){
 const hasCloseups=!!document.getElementById('portrait').textContent.trim()
 const [controls,close,groom]=await Promise.all([
   read('station'),hasCloseups&&!engine.eco?read('portrait'):null,strands(engine)])
 station(engine,controls)
 const pairs=close?wardrobe(engine,close):[]
 if(!pairs.length)document.getElementById('portrait')?.remove()
 engine.faces=pairs.map(p=>p.high)
 return state=>{
   groom?.(state)
   const {panel,dash,free}=state
   const view={head:panel===1||free,hand:panel===2||free||panel===3&&dash!==3,feet:free||panel===3&&dash===3}
   for(const pair of pairs){
     pair.high.visible=view[pair.role]
     pair.master.visible=!pair.high.visible
   }
   state.hd=pairs.length?Object.keys(view).filter(k=>view[k]):[]
 }
}
