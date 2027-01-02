// Offline WebGL proof. Use Playwright Core with an installed Chromium or Chrome.
// Render actual viewer frames at a deterministic shutter interval. No camera
// or mesh is substituted for the contents of the packaged page.
const {chromium}=require('playwright-core')
const {resolve,join}=require('node:path')
const {mkdirSync,writeFileSync}=require('node:fs')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const [source,output,...actions]=process.argv.slice(2)
const [width,height]=(process.env.SIZE||'1260,798').split(',').map(Number)
const fps=Number(process.env.FPS||30)
const failures=[]
async function run(){
  const browser=await chromium.launch({
    ...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),headless:true,
    args:['--disable-background-networking','--disable-default-apps','--no-first-run','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-webgl']
  })
  mkdirSync(output,{recursive:true})
  try{
    const p=await browser.newPage({offline:true,viewport:{width,height},reducedMotion:process.env.REDUCED?'reduce':'no-preference'})
    p.on('pageerror',e=>{console.error(e);failures.push(String(e))})
    p.on('console',m=>{if(m.type()==='error'){console.error(m.text().slice(0,2600));failures.push(m.text().slice(0,260))}})
    await p.addInitScript(({fps})=>{
      let queue=new Map(),i=0,time=1600,video,stats
      window.requestAnimationFrame=f=>{queue.set(++i,f);return i}
      window.cancelAnimationFrame=k=>queue.delete(k)
      window.advance=(n=1,png=false)=>{
        for(let j=0;j<n;j++){
          time+=1000/fps
          const callbacks=Array.from(queue.values());queue.clear()
          callbacks.forEach(f=>f(time))
        }
        const canvas=document.getElementById('stage')
        return {stats,image:png&&canvas.toDataURL(png==='webp'?'image/webp':'image/png',.935).split(',')[1]}
      }
      Object.defineProperty(window,'RedlineDriver',{configurable:true,get:()=>video,set:v=>{video=(S,root)=>{
        if(globalThis.RedlineMesh){
          const a=globalThis.RedlineMesh
          window.handScript=JSON.parse(new TextDecoder().decode(new Uint8Array(a,20,new DataView(a).getUint32(12,true)))).extras.hand
        }
        const a=v(S,root),update=a.update
        const fx=a.driver?.children.find(o=>o.name==='Driver / skin')?.material.uniforms
        a.update=(...args)=>{
          update(...args)
          if(fx&&window.lock){
            const k=window.lock
            if(k.yaw!=null){
              S.atelier.rig.look.value.set(k.yaw*Math.PI/180,k.pitch*Math.PI/180)
              fx.tilt.value=k.tilt*Math.PI/180
              fx.easeBack.value=k.lean
            }
            if(k.shut!=null)fx.shut.value=k.shut
            if(k.tap)fx.tap.value.fromArray(k.tap)
            if(k.keys){
              const [m,p,d,r]=k.keys
              fx.tap.value.fromArray(m);fx.pip.value.fromArray(p)
              fx.dip.value.fromArray(d);fx.rock.value=r
              S.atelier.contact.fingers(window.handScript,fx)
            }
          }
          stats={p:args[0],t:args[1],yaw:S.atelier.rig.look.value.x,gaze:S.atelier.rig.gaze.value.x,
            shut:fx?.shut?.value,tap:fx?.tap?.value?.toArray?.(),position:root.position.z,
            progress:document.getElementById('spool')?.value,tilt:fx?.tilt?.value,lean:fx?.easeBack?.value}
        }
        return a
      }}})
    },{fps})
    await p.goto(pathToFileURL(resolve(source)).href+(process.env.HASH||''),{waitUntil:'load',timeout:120000})
    await p.waitForFunction(()=>{window.advance();return document.querySelector('#editorial.ready')},null,{polling:80,timeout:120000})
    await p.waitForTimeout(455)
    assert.deepEqual(failures,[])
    assert.ok(await p.isVisible('#stage'))
    const go=(n,png=false)=>p.evaluate(([n,png])=>window.advance(n,png),[n,png])
    const click=async s=>p.evaluate(s=>{
      const button=Array.from(document.querySelectorAll('button')).find(b=>b.textContent.trim()===s||b.id===s)
      if(!button)throw Error('Missing button '+s)
      button.click()
    },s)
    const grab=async(name,n=1,display=false)=>{
      const {image,stats}=await go(n,!display)
      if(display)await p.screenshot({path:join(output,name+'.png')})
      else writeFileSync(join(output,name+'.png'),Buffer.from(image,'base64'))
      return stats
    }
    let number=0
    for(const token of actions){
      let [cmd,option,...rest]=token.split(':')
      if(cmd==='wait'){await go(+option);continue}
      if(cmd==='click'){await click(option);continue}
      if(cmd==='press'){await p.keyboard.press(option);continue}
      if(cmd==='film'){await p.evaluate(x=>{const s=document.getElementById('scrub');s.value=x;s.dispatchEvent(new Event('input'))},option);continue}
      if(cmd==='scene'){await p.evaluate(x=>{const s=document.getElementById('spool');s.value=x;s.dispatchEvent(new Event('input'))},option);continue}
      if(cmd==='wheel'){await p.mouse.wheel(0,+option);continue}
      if(cmd==='rig'){
        await p.evaluate(([yaw,pitch,tilt,lean])=>{window.lock={yaw,pitch,tilt,lean}},[option,...rest].map(Number));continue
      }
      if(cmd==='ivory'){
        await p.evaluate(x=>{
          const k=RedlineRhythm(window.handScript).tap(x)
          window.lock={...window.lock,keys:[k.mcp,k.pip,k.dip,k.roll]}
        },+option);continue
      }
      if(cmd==='lid'){
        await p.evaluate(x=>{window.lock={...window.lock,shut:x}},+option);continue
      }
      if(cmd==='view'){
        await p.evaluate(data=>{
          const group=globalThis.RedlineShots[4]
          group[4]=['车窗',...data]
          document.querySelectorAll('#inserts button')[4].click()
        },[option,...rest].map(Number));continue
      }
      if(cmd==='webp'){
        const {image}=await go(+rest[0]||1,'webp')
        const data=Buffer.from(image,'base64')
        assert.equal(data.toString('ascii',8,12),'WEBP')
        writeFileSync(join(output,option+'.webp'),data)
        continue
      }
      if(cmd==='series'||cmd==='screenSeries'){
        for(let j=0;j<+option;j++){
          const stats=await grab(('00000'+number++).slice(-5),1,cmd==='screenSeries')
          if(j%15===0)console.log('Frame',j,JSON.stringify(stats))
        }
        continue
      }
      if(cmd==='move'){await p.mouse.move(+option,+rest[0]);continue}
      if(cmd==='size'){await p.setViewportSize({width:+option,height:+rest[0]});await p.waitForTimeout(105);continue}
      if(cmd==='ui'){const stats=await grab(option,+rest[0]||1,true);console.log(option,JSON.stringify(stats));continue}
      if(cmd==='shot'){const stats=await grab(option,+rest[0]||1);console.log(option,JSON.stringify(stats));continue}
      if(cmd==='orbit'){
        const duration=+option
        const ease=t=>.5-.5*Math.cos(t*Math.PI)
        await p.mouse.move(.52*width,.5*height);await p.mouse.down()
        for(let i=0;i<duration;i++){
          const x=i/(duration-1)
          const y=x<.25?-.122*ease(x*4):x<.74?-.122+.277*ease((x-.25)/.49):.155*(1-ease((x-.74)/.26))
          await p.mouse.move(width*(.52+y),height*(.5+.052*Math.sin(x*2*Math.PI)))
          const stats=await grab(('00000'+number++).slice(-5))
          if(i%30===0)console.log('Orbit',i,JSON.stringify(stats))
        }
        await p.mouse.up()
        continue
      }
      throw Error('Unknown action '+cmd)
    }
    assert.deepEqual(failures,[])
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
