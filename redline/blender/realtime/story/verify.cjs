const {chromium}=require('playwright-core')
const {file,folder,listen,base}=require('./proof.cjs')
const fs=require('node:fs'),path=require('node:path')
const assert=require('node:assert/strict')
const {fileURLToPath}=require('node:url')
const run=(p,fn)=>p.evaluate(fn)
const near=(a,b)=>Math.abs(a-b)<.0001
const target=(p,i)=>p.waitForFunction(t=>Number(document.body.dataset.take)===t,i,{timeout:3500})
async function get(p){
 return p.evaluate(()=>[+document.body.dataset.take,+document.getElementById('seek').value/1000,document.querySelector('#hint').innerText,document.getElementById('orbit').href.split('#')[1]])
}
async function prepare(b,settings){
 const p=await b.newPage(settings)
 listen(p)
 p.setDefaultTimeout(4300)
 await p.goto(file,{timeout:28000})
 await p.waitForFunction(()=>window.filmReady,null,{timeout:12000})
 await p.evaluate(()=>document.fonts.ready)
 assert.equal(await p.locator('#screen img').count(),12)
 assert.ok(await p.evaluate(()=>Array.from(document.images).every(m=>m.complete&&m.naturalWidth)))
 const orbit=await p.locator('#orbit').evaluate(a=>a.href)
 assert.ok(fs.existsSync(fileURLToPath(orbit)),orbit)
 return p
}
async function journey(b){
 const p=await prepare(b,{viewport:{width:1440,height:810},hasTouch:false})
 await p.evaluate(()=>document.getAnimations().forEach(a=>a.finish()))
 await p.mouse.click(660,540)
 assert.equal((await get(p))[2],'关远光')
 await p.locator('#interact').click()
 assert.equal((await get(p))[2],'开远光')
 await p.mouse.move(690,240)
 await p.mouse.wheel(0,132)
 await p.waitForFunction(()=>+document.getElementById('seek').value>350)
 await p.mouse.wheel(0,-134)
 await p.waitForFunction(()=>document.getElementById('seek').value==='0')
 assert.equal((await get(p))[0],0)
 await p.locator('[data-cut="1"]').first().click()
 await target(p,1);await p.mouse.click(1060,473)
 await p.waitForFunction(()=>document.querySelector('#fracture').width>1000)
 await p.waitForTimeout(373)
 assert.ok(await p.evaluate(()=>document.querySelector('#fracture').getContext('2d').getImageData(1058,471,4,4).data.some((value,k)=>k%4===3&&value>0)))
 await p.keyboard.press('ArrowRight');await target(p,2)
 await p.waitForSelector('.actor.running .matte')
 await p.locator('#interact').click()
 assert.ok((await get(p))[3].includes('eyes'))
 await p.locator('#interact').click()
 assert.ok((await get(p))[3].includes('actor'))
 await p.locator('#chapters').click()
 assert.equal(await p.locator('#drawer[open] button[data-cut]').count(),6)
 await p.keyboard.press('Escape')
 assert.equal(await p.locator('#drawer[open]').count(),0)
 await p.locator('#chapters').click();await p.locator('#list button[data-cut="3"]').click()
 await target(p,3)
 await p.waitForSelector('.knockFilm.running video')
 await p.waitForFunction(()=>document.querySelector('.knockFilm video').currentTime>.5)
 await p.mouse.click(689,354)
 assert.ok(await p.evaluate(()=>document.querySelector('.knockFilm video').currentTime<.35))
 await p.keyboard.press('5');await target(p,4)
 const rect=await p.locator('.detail').boundingBox()
 const x=rect.x+rect.width*.495,y=rect.y+rect.height*.708
 await p.mouse.move(x,y)
 assert.equal(await p.locator('#locator:not([hidden]) span').innerText(),'挡杆')
 await p.mouse.click(x,y)
 assert.equal(await p.locator('#station').innerText(),'挡杆')
 for(const label of ['仪表','挡杆','方向盘','踏板','全景']){
    await p.locator('#select button').getByText(label,{exact:true}).or(p.locator('#select button').filter({hasText:label})).first().click()
    assert.equal(await p.locator('#station').innerText(),label==='全景'?'中控台':label)
 }
 await p.locator('#select button').filter({hasText:'踏板'}).click()
 assert.ok((await get(p))[3].includes('pedals'))
 await p.keyboard.press('6');await target(p,5);await p.locator('#interact').click()
 await p.waitForFunction(()=>document.body.classList.contains('finished'))
 await p.locator('#interact').click()
 await p.waitForFunction(()=>document.body.dataset.take==='0'&&document.querySelector('#play span').textContent==='暂停')
 await p.locator('#play').click()
 const paused=(await get(p))[1]
 await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
 assert.ok(near(paused,(await get(p))[1]))
 const bar=await p.locator('#seek').boundingBox()
 assert.equal(await p.evaluate(r=>document.elementFromPoint(r.x+r.width*.82,r.y+r.height*.5)?.id,bar),'seek')
 await p.mouse.click(bar.x+bar.width*.82,bar.y+bar.height*.5)

 await target(p,4)
 await p.keyboard.press('Home');await target(p,0)
 console.log('Desktop buttons, hit point, transport, links, direction, seek and keyboard pass.')
 await p.close()
}
async function smartphone(b){
 const p=await prepare(b,{viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true,hasTouch:true})
 await p.touchscreen.tap(253,431)
 assert.equal((await get(p))[2],'关远光')
 const touch=await p.context().newCDPSession(p)
 for(let j=0;j<=10;j++){
   await touch.send('Input.dispatchTouchEvent',{type:j===0?'touchStart':'touchMove',touchPoints:[{x:197,y:655-j*54}]})
 }
 await touch.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
 await target(p,1)
 await p.locator('#chapters').tap()
 await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
 assert.equal(await p.locator('#drawer[open]').count(),1)
 await p.locator('#list button[data-cut="5"]').tap()
 await target(p,5)
 await p.locator('#stops [data-cut="2"]').tap();await target(p,2)
 await p.locator('#interact').tap()
 assert.ok((await get(p))[3].includes('eyes'))
 for(const [width,height] of [[320,568],[428,926],[820,1180],[844,390],[1024,765],[1450,940],[2144,872]]){
   await p.setViewportSize({width,height})
   await p.evaluate(()=>document.getAnimations().forEach(a=>a.finish()))
   const outside=await p.evaluate(()=>{
     const o=[]
     for(const el of document.querySelectorAll('header,#assist,#rail,#play,#stops button,#interact,#chapters,#orbit')){
        const {x,y,width,height}=el.getBoundingClientRect()
        if(width&&(x<-.3||y<-.3||x+width>innerWidth+.3||y+height>innerHeight+.3))o.push(el.id||el.innerText)
     }
     return o
   })
   assert.deepEqual(outside,[],width+' controls clipped')
 }
 await p.close()
 console.log('Touch gestures and six camera marks across portrait/landscape viewports pass.')
}
async function playtest(b){
 const p=await prepare(b,{viewport:{width:1440,height:810},hasTouch:false,deviceScaleFactor:1})
 await p.evaluate(()=>{
    document.getAnimations().forEach(a=>a.finish())
    const s=window.measures={clips:{},cuts:[],tick:[[],[],[],[],[],[]],long:[],tasks:[]}
    new PerformanceObserver(l=>{for(const e of l.getEntries())s.tasks.push([Math.round(e.startTime),Math.round(e.duration)])}).observe({entryTypes:['longtask']})
    let last=0
    const monitor=t=>{
      const i=Number(document.body.dataset.take)
      if(!s.cuts.includes(i))s.cuts.push(i)
      if(last)s.tick[i].push(t-last)
      if(last&&t-last>35)s.long.push([Math.round(t),Math.round(t-last),document.getElementById('seek').value])
      last=t
      if(!document.body.classList.contains('finished'))requestAnimationFrame(monitor)
    }
    requestAnimationFrame(monitor)
    for(const v of document.querySelectorAll('video')){
      const key=v.closest('.shot').classList[1]
      const entry=s.clips[key]={times:0,live:0,seek:0}
      v.addEventListener('timeupdate',()=>{entry.times++;if(v.parentNode.classList.contains('running'))entry.live++})
      v.addEventListener('seeking',()=>entry.seek++)
    }
    document.getElementById('play').click()
 })
 await p.waitForFunction(()=>document.body.classList.contains('finished'),undefined,{timeout:44000})
 const out=await p.evaluate(()=>{
    const s=structuredClone(window.measures)
    s.perShot=s.tick.map(d=>{d.sort((a,b)=>a-b);const n=d.length;return [n,Math.round(d[n>>1]),Math.round(d[Math.floor(n*.95)]),Math.round(d[n-1])]})
    delete s.tick
    for(const v of document.querySelectorAll('video')){
       const entry=s.clips[v.closest('.shot').classList[1]],q=v.getVideoPlaybackQuality()
       entry.decoded=q.totalVideoFrames;entry.skipped=q.droppedVideoFrames
    }
    return s
 })
 console.log('Play-through:',JSON.stringify(out))
 fs.writeFileSync(path.join(folder,'performance.json'),JSON.stringify(out,null,2))
 assert.deepEqual(out.cuts,[0,1,2,3,4,5])
 for(const [,item] of Object.entries(out.clips)){assert.ok(item.times>1&&item.live&&item.decoded>5,'A plate failed to play')}
 await p.close()
}
async function main(){
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--disable-background-networking','--allow-file-access-from-files']})
 try{
   fs.mkdirSync(folder,{recursive:true})
   const tests={journey,smartphone,playtest}
   for(const name of process.argv[2]?process.argv.slice(2):Object.keys(tests)){
      await tests[name](b)
   }
 }finally{await b.close()}
}
main().catch(e=>{console.error(e.stack);process.exitCode=1})
