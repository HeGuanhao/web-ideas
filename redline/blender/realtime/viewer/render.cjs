const {chromium}=require('playwright-core')
const {pathToFileURL}=require('node:url')
const path=require('node:path'),fs=require('node:fs')
const {dir,out}=require('./build.cjs')
const data=JSON.parse(fs.readFileSync(path.join(out,'cameras.json')))
async function launch(){
  return await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--allow-file-access-from-files','--enable-unsafe-swiftshader']})
}
function watch(page){
 page.on('pageerror',e=>console.error('ERROR',e.stack))
 page.on('console',m=>{if(!m.text().includes('GPU stall'))console.log(m.type(),m.text().slice(0,1250))})
}
async function run(level,shots){
 const b=await launch()
 try{
  const page=await b.newPage({viewport:{width:1280,height:800}})
  watch(page)
  await page.goto(pathToFileURL(path.join(dir,'check-'+level+'.html')).href+(process.env.RLECO?'?eco':''),{waitUntil:'domcontentloaded'})
  await page.waitForFunction(()=>window.ready,null,{timeout:35000})
  const dest=path.join(dir,level)
  fs.mkdirSync(dest,{recursive:true})
  for(const key of shots){
   const [id,frame]=key.split('~')
   const w=Number(process.env.RLW||1330), h=Math.round(w/data[id].aspect)
   await page.setViewportSize({width:w,height:h})
   const perf=await page.evaluate(({id,frame,w,h})=>{
    window.red.resize(w,h,1.)
    return window.paint(id,{frame:Number(frame||131)})
   },{id,frame,w,h})
   await page.screenshot({path:path.join(dest,key+'.png')})
   console.log(key,perf.triangles,perf.calls)
  }
 }finally{await b.close()}
}
if(require.main===module)run(process.argv[2],process.argv.slice(3)).catch(e=>{console.error(e.stack);process.exitCode=1})
module.exports={launch,watch}
