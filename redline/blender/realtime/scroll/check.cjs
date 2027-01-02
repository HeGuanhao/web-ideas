// Geometry, monotonic travel, coverage and transport invariants. No browser/GPU.
const fs=require('node:fs'),path=require('node:path')
const {gunzipSync}=require('node:zlib')
const assert=require('node:assert/strict')
const {root,out}=require('./build.cjs')
const dataModule=file=>import('data:text/javascript;base64,'+fs.readFileSync(path.join(__dirname,file)).toString('base64'))
async function mechanics(){
 const {holds,end,timeAt,positionAt,path:steps,settle,travel,wheelUnits}=await dataModule('travel.js')
 assert.deepEqual(holds,Array.from(new Set(holds)).sort((a,b)=>a-b))
 for(const h of holds)assert.equal(h,settle(h))
 let t=-Infinity,s=-Infinity
 for(let i=0;i<=end*500;i++){
    const x=i/500
    assert(timeAt(x)>t&&settle(x)>=s,'non-monotonic edit at '+x)
    t=timeAt(x);s=settle(x)
    assert(Math.abs(x-positionAt(t))<.00000003)
    const cut=timeAt(s)
    for(const [a,b] of [[11.63,12.116],[14.91,15.25],[17.17,17.219],[17.48,17.51],[18.54,18.58],[19.194,19.502]])
       assert(cut<a||cut>b,'dropped inside a wipe at '+x)
 }
 const r=travel()
 const finish=()=>{for(let i=0;i<78;i++)r.advance(1/120);assert(!r.moving)}
 const wheel=v=>wheelUnits({deltaMode:0,deltaY:v,deltaX:0})
 assert.equal(wheel(100),1);assert.equal(wheel(-120),-1)
 assert.equal(wheelUnits({deltaMode:1,deltaX:0,deltaY:3}),1)
 assert.equal(wheelUnits({deltaMode:2,deltaX:0,deltaY:-1}),-3)
 for(let i=1;i<=end;i++){
    r.by(1);finish();assert.equal(r.t,steps[i])
 }
 for(let i=end-1;i>=0;i--){
    r.by(-1);finish();assert.equal(r.t,steps[i])
 }
 for(const h of holds.slice(1)){r.page(1);finish();assert.equal(r.pos,h)}
 for(const h of holds.slice(0,-1).reverse()){r.page(-1);finish();assert.equal(r.pos,h)}
 r.reset(16)
 for(const x of [1,3,6,9,8,4])r.by(wheel(x))
 assert.equal(r.to,16)
 for(const x of [13,14,32,40,120]){r.advance(.017);r.by(wheel(x))}
 assert(r.to>18)
 for(const x of [120,40,32,14,13,4,8,9,6,3,1]){r.by(wheel(-x));r.advance(.022)}
 finish();assert.equal(r.t,steps[16])
 console.log('PASS input, '+holds.length+' shelves, '+steps.length+' wheel stops, bidirectional arcs')
}
async function glass(){
 const {fracture}=await import('./breakage.mjs')
 let total=0,primary
 for(const a of [16/9,1,9/19.5,21/9,4/3,32/9]){
   for(const hit of [[.485,.472],[.944,.075],[.056,.925],[.93,.409],[.34,.745]]){
     const pieces=fracture(a,hit)
     const covered=pieces.reduce((n,p)=>n+p.area,0)
     assert(pieces.length>100&&Math.abs(covered-a)<1e-7,[covered,a,...hit].join(' '))
     const arcs=new Map(),id=p=>p.map(x=>Math.round(x*1e7)).join(',')
     for(const {center,rim,area,weight} of pieces){
       assert(rim.length>=3&&area>0&&rim.length===weight.length)
       const [x,y]=center
       for(let j=0;j<rim.length;j++){
          const p=rim[j],q=rim[(j+1)%rim.length]
          const cross=(p[0]-x)*(q[1]-y)-(q[0]-x)*(p[1]-y)
          assert(cross>0,'inverted face or bad junction '+cross)
          const key=id(p)+' '+id(q),rev=id(q)+' '+id(p)
          if(arcs.has(rev))arcs.delete(rev)
          else{assert(!arcs.has(key));arcs.set(key,[p,q])}
       }
     }
     // Each interior edge must occur exactly twice in opposite winding.
     for(const [p,q] of arcs.values()){
       const onSheet=[0,1].some(j=>{
         const size=j===0?a:1
         return Math.abs(p[j]-q[j])<1e-7&&Math.min(Math.abs(p[j]+hit[j]*size),Math.abs(p[j]-(1-hit[j])*size))<1e-7
       })
       assert(onSheet,'discontinuous rim '+[...p,...q])
     }
     primary??=pieces.length
     total++
   }
 }
 console.log('PASS sealed and positive glass, '+total+' sheets, '+primary+' primary pieces')
}
function patch(bin,key){
 const raw=gunzipSync(bin),size=raw.readUInt32LE()
 const doc=JSON.parse(raw.toString('utf8',4,size+4))
 let end=4+size
 if(key==='fibres'){
   assert.equal(doc.samples,doc.runs.reduce((q,[n,k])=>q+n*k,0))
   assert.equal(end+8*doc.samples,raw.length)
   return doc.runs.reduce((q,[n,k])=>q+2*n*(k-1),0)
 }
 const lock=JSON.parse(fs.readFileSync(path.join(root,'masters/ensemble-v2.lock.json'),'utf8'))
 assert.equal(doc.sha256,lock.sha256)
 let triangles=0
 for(const o of doc.surfaces){
   const count=o.attributes.p[0]
   assert.equal(o.attributes.n[0],count)
   for(const [k,[n,stride,width]] of Object.entries(o.attributes)){
     if(k!=='tri')assert.equal(n,count)
     else{
       assert.equal(stride,3);triangles+=n
       const mask=width===2?65535:4294967295
       for(let j=0;j<stride;j++){
          let v=0
          for(let i=0;i<n;i++){
            for(let b=0;b<width;b++)v+=raw[end+(j*width+b)*n+i]<<(8*b)
            v=(v&mask)>>>0
            assert(v<count,'out-of-range mesh index')
          }
       }
     }
     end+=n*stride*width
   }
 }
 assert.equal(raw.length,end)
 return triangles
}
async function format(name){
 const file=path.join(out,name+'.html')
 const html=fs.readFileSync(file,'utf8')
 function tag(k){
   const mark='id="'+k+'">',begin=html.indexOf(mark)+mark.length
   assert(begin>=mark.length)
   return Buffer.from(html.slice(begin,html.indexOf('</script>',begin)),'base64')
 }
 assert(!/<(audio|video)\b|type="range"|id="(seek|play|timeline)"/.test(html))
 const hd=name==='REDLINE'
 const faces={}
 for(const [key,label] of [['station','cockpit'],['portrait','portrait'],['fibres','fibres']]){
   const content=tag(key)
   if(hd||key==='station'){
     assert(content.equals(fs.readFileSync(path.join(__dirname,'geometry',label+'.r6'))))
     faces[key]=patch(content,key)
   }else assert(!content.length)
 }
 const {decode}=await dataModule('../viewer/decode.js')
 const bytes=Buffer.from(await decode(tag('geometry')))
 const doc=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)))
 const report=await require('gltf-validator').validateBytes(bytes,{maxIssues:5000})
 const {numErrors,numWarnings,messages}=report.issues
 if(numErrors||numWarnings)console.error(messages.slice(0,3))
 assert.equal(numErrors+numWarnings,0)
 assert.equal(doc.skins[0].joints.length,31);assert.equal(doc.animations[0].channels.length,59)
 console.log('PASS',name,'GLB, geometry and bind,',fs.statSync(file).size,'bytes. Selective triangles',faces)
}
;(async()=>{
 await mechanics()
 await glass()
 if(!process.argv.includes('--pure'))for(const name of ['REDLINE','REDLINE-lite'])await format(name)
})().catch(e=>{console.error(e);process.exitCode=1})
