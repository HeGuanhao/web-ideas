const {launch,watch}=require('./render.cjs')
const {dir}=require('./build.cjs')
const path=require('node:path'),fs=require('node:fs')
const {pathToFileURL}=require('node:url')
async function probe(level,args){
 const b=await launch()
 try{
  const page=await b.newPage({viewport:{width:1040,height:820}})
  watch(page)
  await page.goto(pathToFileURL(path.join(dir,'check-'+level+'.html')).href)
  await page.waitForFunction(()=>window.ready)
  const dst=path.join(dir,level)
  fs.mkdirSync(dst,{recursive:true})
  for(const group of args){
   const [tag,action]=group.split('::')
   await page.evaluate(({method})=>{
      const s=window.red,m=Object.fromEntries(Array.from(s.materials).map(m=>[m.name,m]))
      return new Function('s','m','paint',method)(s,m,window.paint)
   },{method:action})
   await page.screenshot({path:path.join(dst,'variant-'+tag+'.png')})
  }
 }finally{await b.close()}
}
if(require.main===module)probe(process.argv[2],process.argv.slice(3)).catch(e=>{console.error(e.stack);process.exitCode=1})
module.exports=probe
