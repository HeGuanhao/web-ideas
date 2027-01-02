const {chromium}=require('playwright-core')
const {resolve,join}=require('node:path')
const {mkdirSync}=require('node:fs')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const [source,output,variant]=process.argv.slice(2)
async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-default-apps']})
 const failures=[]
 try{
  mkdirSync(output,{recursive:true})
  const p=await browser.newPage({offline:true,viewport:{width:1440,height:930},hasTouch:true})
  p.setDefaultTimeout(13000)
  p.on('requestfailed',r=>{if(!String(r.failure()?.errorText).includes('ERR_ABORTED'))failures.push('missing '+r.url())})
  p.on('request',r=>{if(!r.url().startsWith('file:'))failures.push(r.url())})
  p.on('pageerror',e=>{failures.push(String(e));console.log(e)})
  // Stub the clipboard. Automated review must leave the workstation unchanged.
  await p.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{
   writeText:async text=>{window.markedText=text}
  }}))
  await p.goto(pathToFileURL(resolve(source)).href)
  const view=async(label='')=>{
   // Spin commits the newly decoded frame asynchronously. Await the exact
   // target before decoding visible images, including the final drag event.
   await p.waitForFunction(()=>{
    if(document.body.dataset.view!=='orbit')return true
    const path='orbit/'+String(document.getElementById('angle').value).padStart(3,'0')+'.jpg'
    const im=document.getElementById('picture')
    return im.getAttribute('src')===path&&im.complete&&im.naturalWidth>0
   })
   const o=await p.evaluate(async()=>{
    const pics=[...document.querySelectorAll('img')].filter(n=>n.offsetWidth>0)
    for(const pic of pics)if(pic.loading!=='lazy'||pic.complete)await pic.decode()
    await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
    const box=id=>document.getElementById(id).getBoundingClientRect().toJSON()
    return [document.documentElement.scrollWidth,innerWidth,document.documentElement.scrollHeight,innerHeight,box('stage').width,box('stage').height,box('plane').width,box('plane').height]
   })
   assert.ok(o[0]<=o[1],JSON.stringify(o))
   assert.ok(o[4]>200&&o[5]>150&&o[6]>100&&o[7]>100,JSON.stringify(o))
   if(label){console.log(label,o.join(' '));await p.screenshot({path:join(output,label+'.png')})}
  }
  const click=sel=>p.locator(sel).click()
  const data=await p.evaluate(()=>[Object.keys(PROOF.stills),PROOF.orbit.length,PROOF.clay])
  console.log('loaded',...data)
  await view('desktop')
  const markBox=async(u,v,a,b)=>{
    const r=await p.locator('#plane').boundingBox()
    await p.mouse.move(r.x+r.width*u,r.y+r.height*v)
    await p.mouse.down()
    await p.mouse.move(r.x+r.width*a,r.y+r.height*b,{steps:5})
    await p.mouse.up()
  }
  await click('#mark')
  await markBox(.76,.24,.88,.43)
  await view('marks')
  assert.equal(await p.locator('#marks rect').count(),1)
  await click('[data-key=profile]')
  assert.equal(await p.locator('#marks rect').count(),0)
  await markBox(.7,.31,.84,.44)
  await click('#copyMark')
  await p.waitForFunction(()=>window.markedText?.includes('2. 正侧面'))
  await click('#undoMark')
  await click('[data-key=door]')
  await click('#plus')
  assert.equal(await p.locator('#marks rect').count(),1)
  if(data[2]){
    await click('[data-look=clay]')
    assert.equal(await p.locator('#marks rect').count(),1)
    await click('[data-look=color]')
  }
  await click('#home')
  await click('#undoMark')
  await click('#finishMark')
  await click('#bones'); await view('lines')
  assert.equal(await p.locator('#rig path').count(),38)
  if(await p.locator('#overlayModes').isVisible()){
   await click('[data-overlay=size]');await view('measures')
   assert.deepEqual(await p.locator('#rig text').allTextContents(),['21.2 cm','50.9 cm'])
   await click('[data-key=profile]');await view('sideSize')
   assert.equal(await p.locator('#rig').getAttribute('viewBox'),'0 0 '+await p.evaluate(()=>[PROOF.stills.profile.width,PROOF.stills.profile.height].join(' ')))
   if(data[0].includes('rest')){
    await click('[data-key=rest]');await view('standing')
    assert.deepEqual(await p.locator('#rig text').allTextContents(),['21.2 cm','53.1 cm'])
   }
   await click('[data-key=door]')
   await click('[data-overlay=rig]')
  }
  await click('[data-mode=compare]')
  await view('pair')
  for (const key of ['profile','pedals','coach','door']){await click('[data-key='+key+']');await view()}
  if(data[0].includes('road')){
    await click('#bones')
    await click('[data-key=road]');await view('cab')
    assert.equal(await p.locator('#look').isVisible(),false)
    if(data[0].includes('gaze')){await click('[data-key=gaze]');await view('head')}
    if(data[0].includes('still')){await click('[data-key=still]');await view('detail')}
    await click('#bones')
    await click('[data-key=door]')
  }
  if(await p.locator('[data-source=before]').isVisible()){
   await click('[data-source=before]');await view('compareB')
   for(const k of await p.evaluate(()=>Object.keys(PROOF.before))){
    await click('[data-key='+k+']');await view(k==='sleeve'?'beforeSleeve':'')
    assert.equal(await p.locator('#reference').getAttribute('src'),'before/'+k+'.png')
   }
   await click('[data-source=concept]')
   await click('[data-key=door]')
  }
  await click('[data-mode=shots]')
  await click('#bones'); await click('#plus')
  assert.equal(await p.locator('#ratio').textContent(),'132%')
  await click('#home')
  if(data[2]){
    await click('[data-look=clay]');await view('clay')
    assert.match(await p.locator('#picture').getAttribute('src'),/^clay\//)
    await click('[data-look=color]')
  }
  if(await p.locator('#test').isVisible()){
   await click('#test')
   await p.waitForFunction(()=>document.getElementById('release').currentTime>.04)
   const movie=await p.locator('#release').evaluate(v=>{
     v.pause()
     return [v.videoWidth,v.videoHeight,v.duration]
   })
   console.log('video',movie)
   assert.ok(movie[0]>1152&&movie[1]>440&&Math.abs(movie[2]-94/24)<.05)
   for (const [n,val] of [[0,'21.0 mm'],[1.222,'12.5 mm'],[3,'0.0 mm']]){
    await p.locator('#release').evaluate((v,t)=>v.currentTime=t,n)
    await p.waitForFunction(s=>document.getElementById('wristTravel').textContent===s,val)
    if(n===1.222)await p.screenshot({path:join(output,'support.png')})
   }
   await p.keyboard.press('Escape')
   await p.waitForFunction(()=>!document.getElementById('motion').open)
   await click('#test');await click('#closeTest')
  }
  if(data[1]){
   await click('[data-mode=orbit]');await p.waitForFunction(()=>picture.getAttribute('src').startsWith('orbit/'))
   await view('orbit')
   const start=await p.locator('#picture').getAttribute('src')
   await p.keyboard.press('ArrowRight')
   await p.waitForFunction(s=>picture.getAttribute('src')!==s,start)
   await p.mouse.move(320,360);await p.mouse.down();await p.mouse.move(584,360,{steps:12});await p.mouse.up()
   await view()
   await click('#play');await p.waitForTimeout(380);await click('#play')
   await click('#home')
   await p.keyboard.press('b');await view('orbones')
   await p.keyboard.press('b')
   await click('[data-mode=shots]')
   // The pane owns pointer events. The render and bone layer are passive.
   const pane=p.locator('#render')
   await pane.hover();await p.mouse.wheel(0,-260)
   await p.waitForFunction(()=>document.getElementById('ratio').textContent!=='100%')
   await click('#home')
   if(variant==='final'){
    await p.evaluate(async()=>{
      const d=window.PROOF
      const names=Object.keys(d.stills)
      const files=[...names.flatMap(k=>['color/'+k+'.png','mini/'+k+'.jpg',...(d.stills[k].lightStudy?[]:['clay/'+k+'.png'])]),...Object.values(d.refs),...Object.values(d.before||{})]
      for(let j=0;j<d.orbit.length;j++)files.push('orbit/'+String(j).padStart(3,'0')+'.jpg')
      for(const name of files){
       const img=new Image()
       img.src=name;await img.decode()
       if(!(img.naturalWidth>128))throw new Error(name)
       img.removeAttribute('src')
      }
    })
   }
  }
  if(variant==='final'){
   for(const k of data[0]){await click('[data-key='+k+']');await view()}
   await click('[data-key=door]')
  }
  for(const [width,height,tag] of [[1170,675,'laptop'],[390,844,'phone'],[320,627,'narrow'],[810,391,'landscape']]){
   await p.setViewportSize({width,height});await p.evaluate(()=>scrollTo(0,0))
   await view(tag)
   const toolbar=await p.evaluate(()=>{
    const rect=sel=>document.querySelector(sel).getBoundingClientRect()
    const a=rect('.identity'),b=rect('.tools'),c=rect('nav')
    return a.right<=b.left&&(!(a.bottom>c.top&&a.top<c.bottom)||(a.right<=c.left&&b.left>=c.right))
   })
   assert.ok(toolbar,'header overlap '+tag)
   if((tag==='phone'||tag==='landscape')&&await p.locator('#test').isVisible()){
    await click('#test');await p.waitForFunction(()=>document.getElementById('release').currentTime>.01)
    await p.screenshot({path:join(output,'support-'+tag+'.png')})
    await click('#closeTest')
   }
   await click('[data-mode=compare]');await view(tag==='phone'?'pairmobile':'')
   await click('[data-mode=shots]')
  }
  console.log('failures',failures)
  assert.deepEqual(failures,[])
 } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
