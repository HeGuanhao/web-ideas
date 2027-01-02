// Captures the same interactive file the user opens. ?proof disables time,
// pointer drift and animation, and exposes the same seek/choose actions.
const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path')
const {pathToFileURL}=require('node:url')
const base=process.env.REDLINE_BOARD
const folder=path.join(process.env.REDLINE_PROOFS,'proof')
const file=pathToFileURL(path.join(base,'REDLINE.html')).href
function listen(page){
 page.on('pageerror',e=>{console.error('ERROR',e.stack);process.exitCode=1})
 page.on('console',m=>{if(['warning','error'].includes(m.type()))console.log(m.type(),m.text().slice(0,210))})
 page.on('request',r=>{if(!/^(blob|data|file):/.test(r.url())){console.error('External request',r.url());process.exitCode=1}})
}
async function inspect(width=1160,height=652,cuts='123456',name='draft'){
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--allow-file-access-from-files']})
 try{
  const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1})
  listen(page)
  await page.goto(file+'?proof')
  await page.waitForFunction(()=>window.filmReady,null,{timeout:14000})
  await page.evaluate(()=>document.fonts.ready)
  const out=name==='final'?path.join(base,'frames'):folder
  fs.mkdirSync(out,{recursive:true})
  for(const c of cuts){
   const label=await page.evaluate(async key=>{
     const v=window.review
     if(key==='d')v.modal()
     else if(key==='i'){v.choose(2);v.action()}
     else if(key==='g'){v.choose(4);v.part(2)}
     else if(key==='l'){v.choose(0);v.action()}
     else if(key==='f')v.at(6)
     else v.choose(Number(key)-1)
     await document.fonts.ready
     await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
     return v.info()
   },c)
   if(label.images!==12)throw Error('Camera plates missing '+label.images)
   const key=name==='final'?'0'+c:name+'-'+c
   await page.screenshot({path:path.join(out,key+'.jpg'),type:'jpeg',quality:name==='final'?94:88,animations:'disabled'})
   if(c==='d')await page.evaluate(()=>window.review.close())
  }
  console.log(name,width,height,cuts,'ready')
 }finally{await browser.close()}
}
if(require.main===module)inspect(Number(process.argv[2])||1160,Number(process.argv[3])||652,process.argv[4],process.argv[5]).catch(e=>{console.error(e);process.exitCode=1})
module.exports={file,folder,listen,base}
