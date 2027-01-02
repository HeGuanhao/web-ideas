const path=require('node:path'),fs=require('node:fs')
const {launch,watch}=require('../viewer/render.cjs')
const {dir,pack}=require('../viewer/build.cjs')
const {pathToFileURL}=require('node:url')
async function plates(w,list){
 const level='detail',work=path.join(dir,'plates')
 fs.mkdirSync(work,{recursive:true})
 const source=path.join(work,'camera.html')
 pack('../story/plates',level,'','',source)
 const b=await launch()
 try{
  const page=await b.newPage({viewport:{width:800,height:450}})
  watch(page)
  await page.goto(pathToFileURL(source).href)
  await page.waitForFunction(()=>window.ready,null,{timeout:30000})
  for(const x of list){
   const [key,f]=x.split('-')
   const width=+w||(['title','stare','tail','hit','dash'].includes(key)?2176:key==='touch'||key==='grip'?1584:key==='iris'?1840:1568)
   const data=await page.evaluate(opts=>window.drawPlate(opts),{key,width,f:f&&Number(f),quality:(+w>0?.905:({dash:.88,stare:.946,iris:.939,dial:.886,touch:.907,grip:.91}[key]??.918))})
   const bytes=Buffer.from(data,'base64')
   fs.writeFileSync(path.join(work,(+w?'sample-':'')+x+'.webp'),bytes)
   console.log(x,width,bytes.length)
  }
 }finally{await b.close()}
}
const args=process.argv.slice(3)
plates(parseInt(process.argv[2]),args.length?args:['title','hit','stare','touch','grip','dash','tail','iris','shift','rim','dial','boot']).catch(e=>{console.error(e.stack);process.exitCode=1})
