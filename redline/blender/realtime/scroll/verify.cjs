// File:// smoke and interaction tests. Exercise the shipping input events.
// ?test exposes instrumentation, but does not change the playback policy.
const fs=require('node:fs'),path=require('node:path')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const {launch,open,out,qa}=require('./study.cjs')
const wait=(p,fn,value)=>p.waitForFunction(fn,value,{timeout:8000})
const read=p=>p.evaluate(()=>projection.info())
const rest=(p,i)=>wait(p,k=>{
 const f=projection.info()
 return !f.moving&&Math.abs(f.position-k)<.0001&&Math.abs(f.raw-k)<.0001
},i)
const key=async(p,key,i)=>{await p.keyboard.press(key);await rest(p,i)}
const snap=(p,name)=>p.screenshot({type:'jpeg',quality:92,path:path.join(qa,'review-'+name+'.jpg')})
const pixels=async p=>{
 await wait(p,()=>Number(getComputedStyle(document.querySelector('#tools')).opacity)===0)
 return p.locator('#screen').screenshot({type:'png'})
}
// Identical repeated GPU draws can round a few channels differently,
// even with no input. Bound the error and the number of affected samples.
async function reversible(p,a,b){
 if(a.equals(b))return true
 const {changed,magnitude,total,size}=await p.evaluate(async images=>{
   const rgb=await Promise.all(images.map(async src=>{
     const img=new Image()
     img.src='data:image/png;base64,'+src
     await img.decode()
     const c=new OffscreenCanvas(img.width,img.height).getContext('2d')
     c.drawImage(img,0,0)
     return c.getImageData(0,0,img.width,img.height).data
   }))
   let changed=0,magnitude=0,total=0
   for(let i=0;i<rgb[0].length;i++){
     const d=Math.abs(rgb[0][i]-rgb[1][i])
     if(d)changed++
     total+=d
     magnitude=Math.max(magnitude,d)
   }
   return {changed,magnitude,total,size:rgb[0].length/4}
 },[a.toString('base64'),b.toString('base64')])
 console.log('round-trip pixel check',{changed,magnitude,total,size})
 return magnitude<=16&&changed<=size*.0008&&total<=size*.001
}
const sleep=(p,n)=>p.waitForTimeout(n)
const goto=async(p,i)=>{
 const t=await p.evaluate(i=>projection.timeAt(i),i)
 await p.evaluate(t=>projection.show(t),t)
 await rest(p,i)
}
const requireHealthy=async p=>{
 assert.equal(await p.evaluate(()=>projection.engine.r.getContext().getError()),0)
 assert.deepEqual(p.errors,[])
 await p.close()
}
async function hands(p,ix,part){
 await goto(p,ix)
 const first=await read(p)
 assert(first.hd.includes(part==='pedals'?'feet':'hand')||first.eco)
 const measure=s=>part==='pedals'?s.pedals.throttle:part==='stick'?s.gear.amount:s.gear.rpm
 await p.mouse.move(595,386)
 await p.mouse.down()
 await wait(p,()=>projection.info().press===1)
 const hold=await read(p)
 assert.equal(hold.t,first.t)
 const value=measure(hold)
 assert(Math.abs(value-measure(first))>(part==='pedals'?.15:.335))
 if(part==='stick'){
   assert(Math.abs(first.gear.cap[2]-hold.gear.cap[2])>.055)
   assert(Math.abs(first.gear.right.actual[2]-hold.gear.right.actual[2])>.042)
 }
 if(part==='pedals')assert(Math.abs(hold.gear.rpm-first.gear.rpm)>1.55)
 await sleep(p,276)
 assert.equal(measure(await read(p)),value)
 await p.mouse.up()
 await wait(p,()=>projection.info().press===0)
 const back=await read(p)
 assert.equal(measure(back),measure(first))
 assert.equal(back.position,first.position)
}
async function desktop(b){
 const p=await open(b,{query:'test&full',w:1344,h:756})
 await wait(p,()=>document.getElementById('cover').hidden)
 await wait(p,()=>document.body.classList.contains('quiet'))
 const first=await read(p)
 assert.equal(first.position,0);assert.equal(first.eco,false)
 assert.equal(await p.locator('#play,#seek,video,audio,input[type=range],footer').count(),0)
 assert.equal(await p.locator('.controls').innerText(),'')
 const still=await pixels(p)
 await sleep(p,347)
 assert.equal(first.frames,(await read(p)).frames)
 await p.mouse.move(702,452)
 await p.mouse.click(702,452)
 await wait(p,()=>projection.info().lamp>.99)
 await wait(p,()=>projection.info().lamp<.3)
 assert.equal((await read(p)).position,0)
 // Both native wheel units and trackpad deltas.
 for(const v of [120,100]){
    await p.mouse.wheel(0,v);await rest(p,1)
    await p.mouse.wheel(0,-v);await rest(p,0)
 }
 await wait(p,()=>document.body.classList.contains('quiet'))
 const again=await pixels(p)
 if(!await reversible(p,still,again)){
   fs.writeFileSync(path.join(qa,'review-start.png'),still)
   fs.writeFileSync(path.join(qa,'review-over.png'),again)
   throw Error('first image changed after reversal')
 }
 console.log('PASS desktop at rest, 100 / 120 px, returned first frame')
 await key(p,'PageDown',4)
 await p.mouse.click(804,310)
 await wait(p,()=>projection.info().hits>.22)
 await wait(p,()=>projection.info().hits===-1)
 assert.equal((await read(p)).raw,4)
 await key(p,'PageDown',6)
 await key(p,'PageDown',8)
 await wait(p,()=>document.body.classList.contains('quiet'))
 const glass=await pixels(p)
 const original=(await read(p)).point
 await key(p,'PageDown',10)
 await key(p,'PageUp',8)
 const recovered=await pixels(p)
 if(!await reversible(p,glass,recovered)){
   fs.writeFileSync(path.join(qa,'review-pre.png'),glass)
   fs.writeFileSync(path.join(qa,'review-post.png'),recovered)
   throw Error('glass failed to reconstruct')
 }
 await p.mouse.click(535,448)
 await wait(p,()=>Math.abs(projection.info().point[0]-535/1344)<.001)
 assert.notDeepEqual((await read(p)).point,original)
 await p.mouse.wheel(0,240);await rest(p,10)
 assert((await read(p)).hits>.7)
 await key(p,'ArrowUp',9)
 await key(p,'ArrowUp',8)
 await key(p,'PageUp',6)
 assert.equal((await read(p)).hits,-1)
 console.log('PASS stamped, selected and reversed fracture')
 await key(p,'PageDown',8);await key(p,'PageDown',10)
 await key(p,'PageDown',13)
 const glance=await read(p)
 await wait(p,a=>projection.info().air>a+.45,glance.air)
 assert.equal((await read(p)).t,glance.t)
 await key(p,'PageDown',16)
 const turn=await read(p)
 assert(turn.hd.includes('head'))
 await wait(p,()=>projection.info().phase>1.21&&projection.info().phase<7.7)
 await wait(p,()=>projection.info().phase===0)
 const blink=await read(p)
 assert.equal(blink.raw,16);assert.equal(blink.t,turn.t)
 assert.notEqual(blink.air,turn.air)
 assert.notEqual(blink.breath,turn.breath)
 assert.deepEqual(blink.view,turn.view)
 await p.mouse.move(200,300);await sleep(p,310)
 const x0=await p.evaluate(()=>projection.state.lookX)
 await p.mouse.move(1180,200);await sleep(p,310)
 assert((await p.evaluate(()=>projection.state.lookX))-x0>.87)
 await p.mouse.click(865,317)
 await wait(p,()=>projection.info().phase>1.22&&projection.info().phase<7.5)
 await wait(p,()=>projection.info().phase===0)
 assert.equal((await read(p)).position,16)
 await key(p,'PageDown',20)
 assert((await read(p)).hd.includes('head'))
 console.log('PASS spontaneous and clicked blinks, breathing, gaze with camera locked')
 await key(p,'PageDown',23)
 assert((await read(p)).hd.includes('hand'))
 await p.mouse.click(350,457)
 await wait(p,()=>projection.info().arm>.23)
 await wait(p,()=>projection.info().frame>204)
 await wait(p,()=>projection.info().arm===0&&projection.info().frame<174)
 assert.equal((await read(p)).position,23)
 await key(p,'PageDown',26);await key(p,'PageDown',28);await key(p,'PageDown',30)
 const initial=await read(p)
 assert.equal(initial.gear.reach,0)
 assert(initial.gear.leftError<1e-5)
 await key(p,'PageDown',32)
 for(const [index,label] of [[32,'tach'],[34,'stick'],[36,'stick'],[37,'pedals'],[39,'pedals']])await hands(p,index,label)
 console.log('PASS door drumming, controls held and released at both ends, hand positions')
 await goto(p,34)
 await p.mouse.down();await wait(p,()=>projection.info().press>.97)
 await p.mouse.wheel(0,100);await p.mouse.up()
 await rest(p,35);await sleep(p,236)
 assert.equal((await read(p)).press,0)
 await key(p,'ArrowUp',34)
 await p.keyboard.press('Enter')
 await wait(p,()=>projection.info().gear.amount>.34)
 await wait(p,()=>projection.info().gear.amount===0)
 await goto(p,16)
 await p.mouse.move(167,334)
 await p.locator('#free').click()
 await wait(p,()=>projection.info().free)
 const pose=()=>p.evaluate(()=>{
   const e=projection.engine
   return [e.main.position.distanceTo(e.control.target),e.main.position.x]
 })
 const [d,x]=await pose()
 await p.mouse.move(880,305);await p.mouse.down();await p.mouse.move(632,353,{steps:7});await p.mouse.up()
 await p.mouse.wheel(0,-105)
 await wait(p,([d,x])=>{
   const e=projection.engine
   return e.main.position.distanceTo(e.control.target)<d-.001&&Math.abs(x-e.main.position.x)>.01
 },[d,x])
 assert.equal((await read(p)).position,16)
 await p.keyboard.press('Escape')
 await wait(p,()=>!projection.info().free)
 await rest(p,16)
 await p.mouse.move(650,519);await p.mouse.down()
 await p.mouse.move(650,215,{steps:5});await p.mouse.up()
 await wait(p,()=>!projection.info().moving&&projection.info().raw>18)
 await p.mouse.down();await p.mouse.move(650,519,{steps:5});await p.mouse.up()
 await rest(p,16)
 await key(p,'End',49)
 const last=await read(p)
 await sleep(p,378)
 assert.equal(last.raw,(await read(p)).raw)
 await key(p,'Home',0)
 console.log('PASS drag, keyboard, interruption, orbit/zoom/return and end stop')
 await requireHealthy(p)
}

async function mobile(b){
 const p=await open(b,{w:390,h:844,mobile:true,query:'test',hash:'#t=1.9'})
 assert((await read(p)).eco)
 await wait(p,()=>document.getElementById('cover').hidden)
 const handle=await p.context().newCDPSession(p)
 const touch=(type,y)=>handle.send('Input.dispatchTouchEvent',{type,touchPoints:y?[{x:160,y}]:[]})
 const swipe=async(a,b)=>{
   await touch('touchStart',a)
   for(let i=1;i<=9;i++)await touch('touchMove',Math.round(a+(b-a)*i/9))
   await touch('touchEnd')
   await wait(p,()=>!projection.info().moving)
 }
 await swipe(716,130)
 assert((await read(p)).raw>4.5)
 await swipe(130,716)
 await rest(p,0)
 await goto(p,37)
 await touch('touchStart',475)
 await wait(p,()=>projection.info().pedals.throttle>.159)
 await touch('touchEnd')
 await wait(p,()=>projection.info().pedals.throttle===0)
 await p.locator('#free').tap();await wait(p,()=>projection.info().free)
 await p.locator('#free').tap();await wait(p,()=>!projection.info().free)
 await goto(p,8)
 await p.setViewportSize({width:844,height:390})
 await wait(p,()=>projection.engine.r.domElement.width===844)
 await rest(p,8)
 await p.setViewportSize({width:390,height:844})
 await wait(p,()=>projection.engine.r.domElement.width===390)
 await rest(p,8)
 await goto(p,16)
 await p.emulateMedia({reducedMotion:'reduce'})
 await wait(p,()=>projection.info().calm)
 await sleep(p,509)
 const before=await read(p)
 await sleep(p,452)
 const after=await read(p)
 assert(before.air===after.air&&after.phase===0&&before.frames===after.frames)
 await key(p,'ArrowDown',17)
 console.log('PASS touch drag, hold, rotation, motion reduction')
 await requireHealthy(p)
}
async function lite(b){
 const p=await open(b,{file:path.join(out,'REDLINE-lite.html'),query:'test',hash:'#t=9.47',w:1280,h:720})
 await rest(p,16)
 assert(!(await read(p)).hd.length)
 await wait(p,()=>projection.info().air>.27)
 await goto(p,34)
 await p.mouse.click(650,413)
 await wait(p,()=>projection.info().gear.amount>.35)
 await wait(p,()=>projection.info().gear.amount===0)
 assert((await read(p)).gear.right.error<1e-5)
 await goto(p,37)
 await p.mouse.click(638,327)
 await wait(p,()=>projection.info().pedals.throttle>.16)
 await wait(p,()=>projection.info().pedals.throttle===0)
 await goto(p,8)
 assert(await p.evaluate(()=>projection.engine.film.screen.geometry.userData.count>200))
 console.log('PASS lite face, lever, pedal, windshield')
 await requireHealthy(p)
}
async function fallback(b){
 const p=await b.newPage()
 await p.addInitScript(()=>{
   const original=HTMLCanvasElement.prototype.getContext
   HTMLCanvasElement.prototype.getContext=function(t,opts){
     return /webgl/.test(t)?null:original.call(this,t,opts)
   }
 })
 await p.goto(pathToFileURL(path.join(out,'REDLINE-lite.html')).href)
 await p.waitForSelector('.broken #notice')
 assert((await p.locator('#notice').innerText()).includes('WebGL'))
 assert(await p.locator('#cover img').isVisible())
 console.log('PASS offline fallback')
 await p.close()
}
async function main(){
 fs.mkdirSync(qa,{recursive:true})
 const b=await launch()
 try{
   const checks=process.argv.slice(2)
   for(const test of [desktop,mobile,lite,fallback]){
     if(checks.length&&!checks.includes(test.name))continue
     try{await test(b)}catch(e){
       const p=b.contexts().flatMap(c=>c.pages()).at(-1)
       if(p){
         const f=await read(p).catch(()=>null)
         if(f)console.error('at',f.t,f.raw,f.position,f.moving,f.clock,f.quality,f.free)
         await snap(p,'error').catch(()=>{})
       }
       throw e
     }
   }
 }finally{await b.close()}
}
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1})
