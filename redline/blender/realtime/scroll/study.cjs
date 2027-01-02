const {chromium}=require('playwright-core')
const fs=require('node:fs'),path=require('node:path')
const {pathToFileURL}=require('node:url')
const {root,out,build}=require('./build.cjs')
const qa=process.env.CHECK||path.join(root,'dist/v6-check')
async function launch(){
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--disable-background-networking']})
 return b
}
async function open(b,{file=path.join(out,'REDLINE.html'),w=1344,h=756,query='proof&clean',hash='',mobile=false,reduce=false}={}){
 const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:1,...(mobile?{isMobile:true,hasTouch:true}:{}),reducedMotion:reduce?'reduce':'no-preference'})
 const logs=[]
 p.on('pageerror',e=>{console.error(e.stack);logs.push(String(e))})
 p.on('request',r=>{if(!/^(blob|data|file):/.test(r.url()))logs.push('Remote: '+r.url())})
 p.on('console',m=>{if(m.type()==='error'){console.error(m.text().slice(0,1300));logs.push(m.text())}else if(!m.text().includes('GPU stall'))console.log(m.type(),m.text().slice(0,210))})
 await p.goto(pathToFileURL(file).href+'?'+query+hash)
 await p.waitForFunction(()=>window.filmReady||document.body.classList.contains('broken'),null,{timeout:50000})
 if(logs.length||!await p.evaluate(()=>window.filmReady))throw Error('Initialization failed: '+logs.length)
 p.errors=logs
 return p
}
async function shot(p,time,settings={}){
 const info=await p.evaluate(v=>window.projection.show(v.t,v.x,v.y,v.idle),{t:time,idle:settings.idle||0,x:settings.x||0,y:settings.y||0})
 const buffer=await p.screenshot({type:'jpeg',quality:settings.quality||92,path:settings.path,animations:'allow'})
 return {info,buffer}
}
async function proofs(){
 let [w=1152,h=648,name='rough',times='1.8,5,8.8,13,15.7,23.1',extra='clean']=process.argv.slice(2)
 const file=process.env.USE_OLD?path.join(out,'REDLINE.html'):build(extra.includes('lite')?'lite':'print')
 fs.mkdirSync(qa,{recursive:true})
 const b=await launch()
 try{
   const p=await open(b,{file,w:Number(w),h:Number(h),query:'proof&'+extra})
   for(const t of times.split(',')){
     const img=path.join(qa,name+'-'+t+'.jpg')
     const {info}=await shot(p,Number(t),{path:img})
     if(p.errors.length)throw Error(p.errors[0].slice(0,350))
     if(t===times.split(',')[0])console.log(info.device)
     if(process.env.VIEW_LOG)console.log(t,info.shot,info.frame,info.lamp,info.view)
   }
   console.log(name,times,'ready')
 }finally{await b.close()}
}
if(require.main===module)proofs().catch(e=>{console.error(e);process.exitCode=1})
module.exports={qa,launch,open,shot,root,out}
