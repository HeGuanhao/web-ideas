const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path')
const {file,folder,listen}=require('./proof.cjs')
const args=process.argv.slice(2).map(Number)
const moments=args.length?args:[.636,.86,.991,1.493,2.14,2.33,3.35,5.64,5.87]
async function check(){
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--disable-background-networking','--allow-file-access-from-files']})
 try{
   const page=await b.newPage({viewport:{width:1140,height:642}})
   listen(page);await page.goto(file)
   await page.waitForFunction(()=>window.filmReady&&Array.from(document.querySelectorAll('video')).every(v=>v.readyState>=1),null,{timeout:11000})
   await page.evaluate(()=>{document.getAnimations().forEach(a=>a.finish());document.body.classList.add('snap')})
   for(const [k,t] of moments.entries()){
      const dt=await page.evaluate(async t=>{
        const input=document.getElementById('seek')
        input.value=t*1000;input.dispatchEvent(new Event('input'))
        const live=document.querySelector('.active video')
        for(let j=0;j<50;j++){
          await new Promise(resolve=>requestAnimationFrame(resolve))
          if(j<3||live&&(live.seeking||live.readyState<2||!live.parentElement.classList.contains('running')))continue
          break
        }
        const s=document.querySelector('.shot.active')
        return [s.className,live?.currentTime?.toFixed(2),!!s.querySelector('.running'),s.querySelector('.matte')?.width]
      },t)
      console.log(t,dt.join(' '))
      await page.screenshot({path:path.join(folder,'m'+k+'.jpg'),type:'jpeg',quality:89})
   }
 }finally{await b.close()}
}
check().catch(e=>{console.error(e.stack);process.exitCode=1})
