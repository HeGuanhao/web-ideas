/* Open the file:// package in a clean Chrome process; no web server or network. */
const { chromium } = require('playwright-core')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const url = pathToFileURL(path.resolve(process.argv[2])).href
const output = path.resolve(process.argv[3])
fs.mkdirSync(output,{recursive:true})

async function check(){
  const browser=await chromium.launch({channel:process.env.REDLINE_BROWSER || 'chrome',headless:true,args:['--disable-background-networking','--disable-default-apps']})
  const errors=[]
  try {
    const page=await browser.newPage({viewport:{width:1440,height:940},reducedMotion:'reduce'})
    page.setDefaultTimeout(6000)
    page.on('pageerror',err=>errors.push(err.message))
    page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())})
    page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push('External request '+r.url())})
    const snap=async(name,fullPage=false)=>page.screenshot({path:path.join(output,name+'.png'),fullPage,animations:'disabled'})
    const waitFor=async(f,src)=>page.waitForFunction(([target,id])=>{
      const video = document.querySelector('#movie')
      return video.readyState>=2 && video.paused && !video.seeking && Math.floor(video.currentTime*30+0.0001)+61===target &&
        document.querySelector('#seek').value===String(target) && document.querySelector('#stamp').textContent==='F'+String(target).padStart(3,'0') &&
        (!id||video.currentSrc.endsWith(id+'.mp4')) && document.querySelector('#loading').hidden && document.querySelector('#hold').hidden
    },[f,src])
    await page.goto(url+'?f=131')
    await waitFor(131,'window')
    await page.waitForFunction(()=>[...document.querySelectorAll('.lens img')].every(i=>i.naturalWidth>0))
    assert.equal(await page.locator('.lens').count(),7)
    assert.equal(await page.locator('.note').count(),8)
    assert.equal(await page.locator('.still').count(),12)
    await snap('desktop',true)
    await page.keyboard.press('g')
    assert.ok(await page.locator('#overlay').isVisible())
    assert.ok(await page.locator('#overlay').evaluate(el=>el.getContext('2d').getImageData(0,0,el.width,el.height).data.some(x=>x>0)))
    await snap('bones')
    await page.click('#joints')
    assert.ok(!await page.locator('#overlay').isVisible())
    const fields=[]
    for(const [width,height] of [[1440,940],[1280,720],[1024,720],[980,710],[790,1024],[640,900],[390,844],[360,720],[320,600]]){
      await page.setViewportSize({width,height})
      const layout=await page.evaluate(()=>{
        const box=s=>document.querySelector(s).getBoundingClientRect()
        return [innerWidth,document.documentElement.scrollWidth,Math.round(box('#screen').width),Math.round(box('#screen').height),Math.round(box('#transport').bottom),Math.round(box('#fullscreen').right-box('#player').right)]
      })
      fields.push(layout)
      if(width===390)await snap('mobile',true)
      if(width===1024)await snap('laptop')
      if(width===320)await snap('narrow')
    }
    console.log('Layout',JSON.stringify(fields))
    assert.ok(fields.every(([w,scroll,screen,h,b,r])=>w===scroll && screen>240 && h>130 && r<=1),JSON.stringify(fields))
    await page.setViewportSize({width:1440,height:940})
    const tracks=await page.evaluate(()=>window.REDLINE_TAKE.tracks)
    const metadata=[]
    for(let i=0;i<tracks.length;i++){
      await page.locator('.lens').nth(i).click()
      await waitFor(131,tracks[i].id)
      const spec=await page.locator('#movie').evaluate(v=>[v.videoWidth,v.videoHeight,v.duration])
      metadata.push(spec)
      assert.ok(Math.abs(spec[2]-6.4)<.01)
      assert.equal(await page.locator('.lens[aria-pressed=true]').count(),1)
      assert.equal(await page.locator('#save').getAttribute('href'),tracks[i].video)
    }
    console.log('Videos',JSON.stringify(metadata))
    await snap('sync')
    for(const control of await page.locator('.moment,.note').all()){
      const frame=Number(await control.getAttribute('data-frame'))
      await control.click()
      await waitFor(frame,'all')
      assert.ok((await control.getAttribute('class')).includes('current'))
    }
    await page.keyboard.press('3')
    await waitFor(213,'tap')
    await page.keyboard.press('ArrowLeft');await waitFor(212,'tap')
    await page.keyboard.press('Shift+ArrowRight');await waitFor(217,'tap')
    await page.click('#back');await waitFor(216,'tap')
    await page.click('#forward');await waitFor(217,'tap')
    for(const i of [1,7,4,2,3])await page.keyboard.press(String(i))
    await waitFor(217,'tap')
    await page.click('.note[data-frame="173"]')
    await waitFor(173,'tap')
    await snap('fingers')
    await page.click('#joints')
    if(await page.evaluate(()=>!!window.REDLINE_MOTION.tap)){
      assert.ok(await page.locator('#overlay').evaluate(el=>el.getContext('2d').getImageData(0,0,el.width,el.height).data.some(x=>x>0)))
      await snap('knuckles')
      await page.keyboard.press('7')
      await waitFor(173,'all')
      await snap('jointsync')
      await page.keyboard.press('3')
      await waitFor(173,'tap')
    }
    await page.click('#joints')
    await page.click('#zoom')
    const bb=await page.locator('#screen').boundingBox()
    await page.mouse.move(bb.x+bb.width*.5,bb.y+bb.height*.5)
    await page.mouse.down();await page.mouse.move(bb.x+bb.width*.2,bb.y+bb.height*.7,{steps:4});await page.mouse.up()
    assert.ok(await page.locator('#reset').isVisible())
    assert.ok((await page.locator('#movie').getAttribute('style')).includes('scale(2)'))
    await page.click('#reset')
    await page.click('#fullscreen')
    await page.waitForFunction(()=>!!document.fullscreenElement)
    await page.keyboard.press('f')
    await page.waitForFunction(()=>!document.fullscreenElement)
    for(const rate of [.25,.5,1]){
      await page.click('[data-rate="'+String(rate).replace(/^0/,'')+'"]')
      assert.equal(await page.locator('#movie').evaluate(v=>v.playbackRate),rate)
    }
    const bar=await page.locator('#seek').boundingBox()
    await page.mouse.click(bar.x+bar.width-2,bar.y+bar.height/2)
    await waitFor(252,'tap')
    await page.click('#forward');await waitFor(61,'tap')
    await page.click('#back');await waitFor(252,'tap')
    await page.click('#start')
    await page.waitForFunction(()=>{let v=document.querySelector('#movie');return !v.paused && v.currentTime>.08 && v.currentTime<2})
    await page.keyboard.press('2')
    await page.waitForFunction(()=>{let v=document.querySelector('#movie');return !v.paused && v.currentSrc.endsWith('portrait.mp4') && v.readyState>=2})
    await page.keyboard.press('Space')
    await page.waitForFunction(()=>document.querySelector('#movie').paused)
    await page.click('.moment[data-frame="89"]')
    await waitFor(89,'portrait')
    await page.locator('.still').nth(1).click()
    await page.waitForFunction(()=>document.querySelector('#fullImage').naturalWidth>0)
    await snap('photo')
    await page.click('#fullImage')
    assert.ok((await page.locator('#lightbox').getAttribute('class')).includes('native'))
    await page.keyboard.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('#fullImage').naturalWidth>0 && document.querySelector('#stillHead strong').textContent.includes('F131'))
    await page.keyboard.press('Escape')
    assert.ok(!(await page.locator('#large').isVisible()))
    await page.click('#measure summary')
    await page.waitForFunction(()=>[...document.querySelectorAll('.still img')].every(img=>img.naturalWidth>0))
    await snap('report')
    await page.goto(url+'?view=side&f=202')
    await waitFor(202,'side')
    await page.emulateMedia({reducedMotion:'no-preference'})
    await page.goto(url+'?view=portrait')
    await page.waitForFunction(()=>{const v=document.querySelector('video');return v.currentSrc.endsWith('portrait.mp4')&&!v.paused && v.currentTime>.05})
    assert.deepEqual(errors,[])
    console.log('OK • 7 angles, 14 cues, 12 stills, transport, drag, loupe, keyboard, rate, fullscreen, jump, repeat, offline')
  } catch(e) {
    console.error(errors)
    for(const p of browser.contexts().flatMap(c=>c.pages())){
      try{
        await p.screenshot({path:path.join(output,'failed.png')})
        console.log(await p.locator('video').evaluate(v=>[v.currentSrc, v.readyState, v.currentTime, v.seeking, v.paused,v.error?.message, document.querySelector('#stamp').textContent]))
      }catch{}
    }
    throw e
  } finally {await browser.close()}
}
check().catch(e=>{console.error(e);process.exitCode=1})
