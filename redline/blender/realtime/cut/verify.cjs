// Exercises the actual standalone file in a clean browser. No test server.
const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path')
const {launch,open,out,qa}=require('./study.cjs')
const snap=(p,file)=>p.screenshot({path:path.join(qa,'check-'+file+'.jpg'),type:'jpeg',quality:92})
const wait=(p,fn,v)=>p.waitForFunction(fn,v,{timeout:4400})
const info=p=>p.evaluate(()=>window.projection.info())
async function seek(p,t){
  await p.evaluate(t=>{
    const s=document.querySelector('#seek')
    s.value=Math.round(t*100);s.dispatchEvent(new Event('input'))
  },t)
  await wait(p,t=>Math.abs(window.projection.info().t-t)<.01,t)
  await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
}
async function desktop(b){
 const p=await open(b,{query:'test',w:1366,h:768})
 assert.equal((await info(p)).running,true)
 assert.equal((await info(p)).eco,false)
 await p.waitForSelector('#cover',{state:'hidden'})
 await wait(p,()=>document.body.classList.contains('quiet'))
 await p.mouse.move(621,280)
 await p.keyboard.press('Space')
 let f=await info(p)
 assert(!f.running&&f.t>1.8)
 assert.equal(await p.evaluate(()=>document.body.classList.contains('quiet')),false)
 assert.equal(await p.locator('.controls').allTextContents().then(a=>a.join('').trim()),'')
 await p.mouse.wheel(0,110)
 await wait(p,t=>window.projection.info().t>t+.5,f.t)
 await p.mouse.wheel(0,-110)
 await wait(p,t=>Math.abs(window.projection.info().t-t)<.03,f.t)
 await seek(p,1.84)
 await p.mouse.move(213,438)
 await p.mouse.click(213,438)
 await wait(p,()=>window.projection.info().lamp>.98)
 await snap(p,'rev')
 // Drag the film in both dimensions.
 await p.mouse.move(250,341);await p.mouse.down();await p.mouse.move(878,342,{steps:5});await p.mouse.up()
 f=await info(p)
 assert(f.t>4.8&&f.t<5.1)
 await p.mouse.down();await p.mouse.move(877,478,{steps:4});await p.mouse.up()
 assert((await info(p)).t<4)
 await seek(p,5.42)
 assert((await info(p)).hits<0)
 await p.mouse.click(908,282)
 await wait(p,()=>window.projection.info().hits>.021)
 f=await info(p)
 assert(Math.abs(f.point[0]-908/1366)<.003&&Math.abs(f.point[1]-1+282/768)<.003)
 await snap(p,'impact')
 await wait(p,()=>window.projection.info().hits===-1)
 assert.equal((await info(p)).t,5.42)
 await seek(p,6.05);assert((await info(p)).hits>0)
 await p.mouse.click(434,464)
 await wait(p,()=>window.projection.info().hits>.017)
 assert.equal((await info(p)).t,6.05)
 await wait(p,()=>window.projection.info().hits===-1)
 await seek(p,9.32)
 await p.mouse.click(857,370)
 await wait(p,()=>window.projection.info().view.fov<5)
 await snap(p,'eye')
 await wait(p,()=>window.projection.info().view.fov>7)
 await seek(p,13.56)
 await p.mouse.click(386,451)
 await wait(p,()=>window.projection.info().arm>.32)
 await wait(p,()=>window.projection.info().lamp>.75)
 await snap(p,'beat')
 await wait(p,()=>window.projection.info().frame>194)
 await seek(p,15.59)
 for(const type of [1,2,3,0]){
   await p.mouse.click(819,324)
   await wait(p,k=>window.projection.info().dash===k,type)
 }
 await seek(p,22.55)
 await p.mouse.click(734,310)
 await wait(p,()=>window.projection.info().t>=23.45)
 await p.keyboard.press('k')
 assert(!(await info(p)).running)
 const before=(await info(p)).t
 await p.mouse.move(746,317)
 await p.locator('#free').click()
 await wait(p,()=>window.projection.info().free)
 const position=()=>p.evaluate(()=>{
   const {main,control}=window.projection.engine
   return [main.position.distanceTo(control.target),main.position.x]
 })
 const [r,x]=await position()
 await p.mouse.move(846,306);await p.mouse.down();await p.mouse.move(528,313,{steps:8});await p.mouse.up()
 await p.mouse.wheel(0,-154)
 await wait(p,([r,x])=>{
    const {main,control}=window.projection.engine
    return Math.abs(main.position.x-x)>.1&&main.position.distanceTo(control.target)<r-.01
 },[r,x])
 await p.keyboard.press('Space')
 const base=(await info(p)).frame
 await wait(p,f=>window.projection.info().frame>f+5,base)
 await p.keyboard.press('Escape')
 assert(!(await info(p)).free)
 assert.equal((await info(p)).t,before)
 await p.keyboard.press('Home');assert.equal((await info(p)).t,1.9)
 await p.keyboard.press('End')
 await wait(p,()=>document.body.classList.contains('ended'))
 await p.locator('#play').click()
 await wait(p,()=>window.projection.info().t<1&&window.projection.info().running)
 await p.keyboard.press('k')
 if(await p.evaluate(()=>document.fullscreenEnabled)){
   await p.locator('#expand').click()
   await wait(p,()=>!!document.fullscreenElement)
   await p.keyboard.press('f')
   await wait(p,()=>!document.fullscreenElement)
 }
 for(const [width,height] of [[384,844],[812,374],[1024,768],[1920,768],[1280,720]]){
   await p.setViewportSize({width,height})
   await seek(p,1.93);await snap(p,'screen'+width)
   assert(await p.evaluate(()=>[...document.querySelectorAll('button:not([hidden]),#rail')].every(o=>{
     const a=o.getBoundingClientRect()
     return a.x>=0&&a.y>=0&&a.right<=innerWidth&&a.bottom<=innerHeight
   })))
 }
 assert.deepEqual(p.errors,[])
 console.log('desktop OK',f.device.slice(0,60))
 await p.close()
}
async function mobile(b){
 const p=await open(b,{query:'test',hash:'#t=1.84',mobile:true,w:390,h:844})
 const f=await info(p)
 assert(!f.running&&f.eco)
 await p.waitForSelector('#cover',{state:'hidden'})
 await p.touchscreen.tap(166,540)
 await wait(p,()=>window.projection.info().lamp>.78)
 const session=await p.context().newCDPSession(p)
 // A real touch sequence, with the same pointer capture as a finger swipe.
 await session.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:190,y:651}]})
 for(let y=605;y>=112;y-=32)await session.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:190,y}]})
 await session.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
 await wait(p,()=>window.projection.info().t>5.68)
 await snap(p,'touch')
 await seek(p,13.18);await p.touchscreen.tap(126,219)
 await wait(p,()=>window.projection.info().arm>.16)
 await snap(p,'portraitGesture')
 await p.locator('#free').tap()
 assert((await info(p)).free)
 await p.locator('#free').tap()
 assert(!(await info(p)).free)
 await p.locator('#play').tap()
 assert((await info(p)).running)
 await p.emulateMedia({reducedMotion:'reduce'})
 await wait(p,()=>!window.projection.info().running)
 assert.deepEqual(p.errors,[])
 console.log('touch OK')
 await p.close()
}
async function reduced(b){
 const p=await open(b,{query:'test',reduce:true,w:860,h:946})
 const f=await info(p)
 assert(!f.running&&f.t===1.9)
 await p.mouse.click(380,460)
 await wait(p,()=>window.projection.info().t>3)
 assert(!(await info(p)).running)
 await p.keyboard.press('End');await p.mouse.click(111,520)
 await wait(p,()=>window.projection.info().t===1.9)
 await p.keyboard.press('r')
 assert((await info(p)).running)
 assert.deepEqual(p.errors,[])
 console.log('reduced motion OK')
 await p.close()
}
async function fallback(b){
 const p=await b.newPage({viewport:{width:1024,height:630}})
 await p.addInitScript(()=>{const a=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...rest){return k.includes('webgl')?null:a.apply(this,[k,...rest])}})
 await p.goto(require('node:url').pathToFileURL(path.join(out,'REDLINE.html')).href)
 await p.waitForSelector('#notice:not([hidden])')
 assert(await p.evaluate(()=>document.body.classList.contains('broken')&&!!document.querySelector('#notice').textContent))
 await snap(p,'fallback')
 await p.close()
 console.log('no-WebGL notice OK')
}
async function model(){
 const carrier=fs.readFileSync(path.join(out,'REDLINE.html'),'utf8')
 const encoded=carrier.split('id="geometry">')[1].split('</script>')[0]
 const js=fs.readFileSync(path.join(__dirname,'../viewer/decode.js'))
 const {decode}=await import('data:text/javascript;base64,'+js.toString('base64'))
 const glb=Buffer.from(await decode(Buffer.from(encoded,'base64')))
 const doc=JSON.parse(glb.toString('utf8',20,20+glb.readUInt32LE(12)))
 const report=await require('gltf-validator').validateBytes(glb,{maxIssues:5000})
 const {numErrors,numWarnings,messages}=report.issues
 if(numErrors||numWarnings)console.error(messages.slice(0,3))
 assert.equal(numErrors+numWarnings,0)
 const distinct=doc.meshes.flatMap(m=>m.primitives)
 const dr=doc.nodes.filter(n=>n.mesh!==undefined).flatMap(n=>doc.meshes[n.mesh].primitives)
 const count=dr.reduce((n,a)=>n+doc.accessors[a.indices].count/3,0)
 const shapes=distinct.reduce((n,p)=>n+(p.targets?.length||0),0)
 assert.equal(doc.skins[0].joints.length,31)
 assert.equal(shapes,203)
 assert.equal(doc.animations[0].channels.length,59)
 console.log('Embedded GLB OK',count,'triangles,',shapes,'shape targets,',numErrors,'errors,',numWarnings,'warnings')
}
async function main(){
 fs.mkdirSync(qa,{recursive:true})
 const b=await launch()
 const checks={model,desktop,mobile,reduced,fallback}
 try{
   for(const [k,fn] of Object.entries(checks)){
     if(process.argv.length>2&&!process.argv.slice(2).includes(k))continue
     try{await fn(b)}catch(err){
       const page=b.contexts()[b.contexts().length-1]?.pages().at(-1)
       if(page){console.error('failed at',k,await info(page).catch(()=>false));await snap(page,'error')}
       throw err
     }
   }
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
