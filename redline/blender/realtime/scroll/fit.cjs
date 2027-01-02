// Scan the articulated meshes in metres, not the immutable bind pose.
// Mirror channels.js as SkinnedMesh.getVertexPosition cannot see GL shader patches.
// Contact distances are to analytic rim/cap/tread proxies, not collision response.
const assert=require('node:assert/strict')
const path=require('node:path')
const {launch,open,out}=require('./study.cjs')
const sample=({start=15.24,step=.02,stop=20.88,stride=6}={})=>{
 const api=projection,e=api.engine, info=[]
 const V=e.main.position.constructor
 const meshes=e.faces.length?e.faces:[e.names.Driver_glace,e.names.Driver_suede,e.names.Driver_sole]
 const v=new V(),d=new V()
 const lists=meshes.filter(m=>/glace|suede|sole/.test(m.name)).map(m=>{
   const {position:p,shares,address}=m.geometry.attributes
   const donor=e.names[m.name.replace('_B2','')]
   const weights=donor.morphTargetInfluences
   const keys=donor.geometry.morphAttributes.position
   const read=(i)=>{
     if(!shares)return m.getVertexPosition(i,v)
     v.fromBufferAttribute(p,i)
     const u=shares.getX(i),w=shares.getY(i)
     for(let k=0;k<weights.length;k++){
       if(!weights[k])continue
       const a=keys[k]
       v.addScaledVector(d.fromBufferAttribute(a,address.getX(i)),u*weights[k])
       v.addScaledVector(d.fromBufferAttribute(a,address.getY(i)),w*weights[k])
       v.addScaledVector(d.fromBufferAttribute(a,address.getZ(i)),(1-u-w)*weights[k])
     }
     return m.applyBoneTransform(i,v)
   }
   return {p,read,foot:m.name.includes('sole')}
 })
 const status=api.state
 const c=Math.cos(.41),sine=Math.sin(.41)
 for(let k=start;k<=stop+.0001;k+=step){
   const t=+k.toFixed(4)
   const s={...status,live:false,frame:230+18*((x)=>x*x*(3-2*x))(Math.min(1,Math.max(0,(t-15.08)/4.26))),t}
   e.anim.setTime((s.frame-61)/30)
   const restore=s.pose(s)
   e.rig.updateMatrixWorld(true)
   const a=s.gear.amount
   const [cx,cy,cz]=s.gear.cap
   let l=1,r=1,g=1,gas=1,clutch=1
   for(const {p,read,foot} of lists){
     for(let i=0;i<p.count;i+=stride){
       read(i)
       if(foot){
         const right=v.x>-.332,x=v.x+(right?.212:.447)
         if(Math.abs(x)>(right?.014:.026))continue
         const theta=right?s.pedals.throttle:s.pedals.clutch
         const dy=v.y-.533,dz=v.z+.719
         const y=dy*Math.cos(theta)+dz*Math.sin(theta)+.533
         const z=dz*Math.cos(theta)-dy*Math.sin(theta)-.719
         const u=y*sine+z*c,h=y*c-z*sine
         if(right&&h>.44265&&h<.55965)gas=Math.min(gas,u+.367361)
         else if(!right&&h>.45682&&h<.52182)clutch=Math.min(clutch,u+.340141)
         continue
       }
       const x=v.x+.317,y=v.y-.9575,z=v.z-.01
       const w=y*.243527+z*.969893
       const h=y*.969893-z*.243527
       const D=Math.hypot(Math.hypot(x,h)-.19,w)-.0155
       if(p.getX(i)<-.48)l=Math.min(l,D)
       else {
         r=Math.min(r,D)
         const y1=v.y-cy,z1=v.z-cz
         const near=(Math.hypot((v.x-cx)/.037,(y1*Math.cos(a)+z1*Math.sin(a))/.04,(z1*Math.cos(a)-y1*Math.sin(a))/.038)-1)*.038
         g=Math.min(g,near)
       }
     }
   }
   const error=Math.max(s.gear.leftError||0,s.gear.right?.error||0,s.pedals?.error||0)
   info.push([t,...[l,r,g,gas,clutch,error].map(x=>+((1000*x).toFixed(3)))])
   restore()
 }
 return info
}
async function fit(b,lite){
 const file=path.join(out,lite?'REDLINE-lite.html':'REDLINE.html')
 const p=await open(b,{file,w:800,h:450})
 const rows=await p.evaluate(sample,{stride:1,start:14.93,stop:21.16})
 const summary=[]
 for(const [i,part] of ['left rim','right rim','gear knob','accelerator','clutch','reach deficit'].entries()){
   const engaged=rows.filter(([t])=>[t>=16.27&&t<=19.54,t<16.51||t>19.84,t>=17.91&&t<18.434,true,t>=17.06&&t<=18.86,true][i])
   const nearest=Math.min(...rows.map(r=>r[i+1]))
   const farthest=Math.max(...engaged.map(r=>r[i+1]))
   summary.push({part,nearest,farthest})
 }
 console.log(lite?'Lite':'HD',rows.length,'samples in mm')
 console.table(summary)
 for(const {part,nearest,farthest} of summary){
   const tolerance=part==='reach deficit'?.002:.65
   assert(nearest>=-tolerance&&farthest<=tolerance,part+' outside tolerance')
 }
 assert.deepEqual(p.errors,[])
 await p.close()
 return summary
}
async function main(){
 const b=await launch()
 try{for(const lite of [false,true])await fit(b,lite)}
 finally{await b.close()}
}
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1})
