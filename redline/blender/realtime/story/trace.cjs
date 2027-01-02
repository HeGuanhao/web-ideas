// Optional short timing diagnostic for the opening, impact and eyeline edit.
const {chromium}=require('playwright-core')
const {file,listen}=require('./proof.cjs')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--disable-background-networking','--allow-file-access-from-files']})
 try{
   const p=await b.newPage({viewport:{width:1440,height:810}})
   listen(p)
   await p.addInitScript(()=>{
     window.delays=[]
     let last=0
     const track=t=>{
        const u=+(document.getElementById('seek')?.value||0)
        if(u>10&&u<2700&&last&&t-last>34)delays.push(['between',u,Math.round(t-last)])
        last=t
        if(u<3100)requestAnimationFrame(track)
     }
     requestAnimationFrame(track)
     if(!PerformanceObserver.supportedEntryTypes.includes('long-animation-frame'))return
     new PerformanceObserver(list=>{
       const u=Number(document.getElementById('seek')?.value||0)
       if(u<3||u>2700)return
       for(const e of list.getEntries()){
          const dt=x=>Math.round(x)
          delays.push(['long',u,dt(e.duration),dt(e.renderStart-e.startTime),dt(e.styleAndLayoutStart-e.renderStart),...e.scripts.map(s=>[s.invoker,s.sourceFunctionName,dt(s.duration),dt(s.forcedStyleAndLayoutDuration)])])
       }
     }).observe({type:'long-animation-frame',buffered:true})
   })
   await p.goto(file)
   await p.waitForFunction(()=>window.filmReady)
   await p.evaluate(()=>{
    document.getAnimations().forEach(a=>a.finish())
    for(const [obj,name] of [[WebGLRenderingContext.prototype,'texImage2D'],[HTMLMediaElement.prototype,'play'],[Element.prototype,'append'],[HTMLElement.prototype,'getBoundingClientRect'],[Element.prototype,'animate'],[HTMLCanvasElement.prototype,'getContext']]){
      const old=obj[name];obj[name]=function(...args){
       const a=performance.now(),v=old.apply(this,args)
       const q=performance.now()-a
       if(q>8)window.delays.push([name,Math.round(q)])
       return v
      }
    }
    document.getElementById('play').click()
   })
   await p.waitForFunction(()=>Number(document.getElementById('seek').value)>2600)
   console.log(JSON.stringify(await p.evaluate(()=>window.delays)))
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1})
