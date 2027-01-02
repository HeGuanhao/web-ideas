const {launch,watch}=require('./render.cjs')
const {dir,out}=require('./build.cjs')
const path=require('node:path'),fs=require('node:fs')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
async function suite(){
 const b=await launch()
 const qa=path.join(dir,'audit')
 fs.mkdirSync(qa,{recursive:true})
 try{
  for(const level of ['Tour','Detail']){
   const page=await b.newPage({viewport:{width:1600,height:900}})
   watch(page)
   let errors=[]
   page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))})
   await page.goto(pathToFileURL(path.join(process.env.REDLINE_MODELS,level+'.html')).href+'?qa')
   await page.waitForFunction(()=>window.ready,null,{timeout:35000})
   await page.screenshot({path:path.join(qa,'cover-'+level+'.png')})
   await page.getByText('播放',{exact:true}).click()
   await page.waitForFunction(()=>Number(document.getElementById('seek').value)>135)
   await page.getByText('定版帧',{exact:true}).click()
   assert.equal(await page.locator('#seek').inputValue(),'131')
   await page.waitForFunction(()=>document.getElementById('play').textContent==='播放')
   const result=await page.evaluate(async()=>{
      const {s}=window.inspect
      const measure=async(id,frames)=>{
        window.inspect.pick(id)
        await new Promise(resolve=>setTimeout(resolve,950))
        const dur=[];let t
        for(let j=0;j<frames+21;j++){
          const now=await new Promise(requestAnimationFrame)
          if(j>20)dur.push(now-t);t=now
          s.draw({free:true,frame:61+(j%192),cue:'test'})
        }
        dur.sort((a,b)=>a-b)
        return {p50:dur[frames>>1],p95:dur[Math.floor(frames*.95)],fps:frames*1000/dur.reduce((a,b)=>a+b),calls:s.r.info.render.calls}
      }
      return {level:document.title,device:s.device,viewport:[s.r.domElement.width,s.r.domElement.height],eye:await measure('actor',180),whole:await measure('orbit-030',180)}
   })
   console.log(level,JSON.stringify(result))
   fs.writeFileSync(path.join(qa,level+'.json'),JSON.stringify(result,null,2))
   await page.getByText('线框',{exact:true}).click()
   await page.getByText('人车',{exact:true}).click()
   await page.waitForTimeout(180)
   await page.screenshot({path:path.join(qa,'wire-'+level+'.png')})
   await page.getByText('线框',{exact:true}).click()
   await page.setViewportSize({width:390,height:844})
   await page.waitForTimeout(300)
   await page.screenshot({path:path.join(qa,'phone-'+level+'.png')})
   await page.evaluate(()=>window.inspect.clean(true))
   for(const [key,frame] of [['actor',131],['eyes',89],['eyes',131],['ivory',163],['focus',61],['focus',131],['throat',202],['pedals',131],['controls',131],...['030','090','150','210','270','330'].map(a=>['orbit-'+a,131])]){
      const shot=await page.evaluate(({key,frame})=>{
        const {s}=window.inspect
        const d=s.data[key]
        const w=key.startsWith('orbit-')?1450:1510,h=Math.round(w/d.aspect)
        s.resize(w,h,1)
        s.draw({shot:key,frame,exposure:key==='actor'||key==='eyes'?.816:.72,cue:['actor','eyes','throat'].includes(key)?'look':key==='controls'?'cabin':'test'})
        return s.r.domElement.toDataURL('image/png').split(',')[1]
      },{key,frame})
      fs.writeFileSync(path.join(qa,level+'-'+key+'-'+frame+'.png'),Buffer.from(shot,'base64'))
   }
   assert.deepEqual(errors,[])
   await page.close()
  }
 }finally{await b.close()}
}
suite().catch(e=>{console.error(e.stack);process.exitCode=1})
