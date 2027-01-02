// Refresh the first paint from the live scene after a change to the hero.
// A clean build already ships with these WebP frames.
const fs=require('node:fs'),path=require('node:path')
const {launch,open}=require('./study.cjs')
;(async()=>{
 const b=await launch()
 const dir=path.join(__dirname,'covers')
 fs.mkdirSync(dir,{recursive:true})
 try{
   const p=await open(b,{w:1536,h:864})
   for(const [name,width,height] of [['wide',1280,720],['portrait',492,944],['square',767,672]]){
     await p.setViewportSize({width,height})
     const encoded=await p.evaluate(()=>{
        window.projection.size()
        window.projection.show(1.9)
        return document.querySelector('canvas').toDataURL('image/webp',.62).split(',')[1]
     })
     const file=Buffer.from(encoded,'base64')
     fs.writeFileSync(path.join(dir,name+'.webp'),file)
     console.log(name,file.length)
   }
   if(p.errors.length)throw Error(p.errors[0])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
