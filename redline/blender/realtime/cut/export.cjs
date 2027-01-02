// Render from the actual browser camera, without a server or any frame folder.
// The movie and print are review artifacts. Nothing in the experience fetches them.
const fs=require('node:fs'),path=require('node:path')
const {once}=require('node:events')
const {spawn}=require('node:child_process')
const assert=require('node:assert/strict')
const {launch,open,out}=require('./study.cjs')
const width=1536,height=864,fps=30,duration=28
const times=[1.83,5.96,9.08,11.26,13.96,15.78,22.74,24.17]
const decodeImage=s=>Buffer.from(s.slice(s.indexOf(',')+1),'base64')

async function poster(page){
 const result=await page.evaluate(()=>{
   window.projection.show(1.85)
   const sketch=document.querySelector('#screen')
   return sketch.toDataURL('image/webp',.71)
 })
 assert(result.startsWith('data:image/webp'))
 const data=decodeImage(result)
 fs.writeFileSync(path.join(__dirname,'cover.webp'),data)
 console.log('Static fallback',data.length)
}

async function proofs(page){
 const result=await page.evaluate(times=>{
   const w=1024,h=576,space=5
   const sketch=document.querySelector('#screen')
   const sheet=document.createElement('canvas')
   sheet.width=w*2+space;sheet.height=h*(times.length/2)+space*(times.length/2-1)
   const ctx=sheet.getContext('2d',{alpha:false})
   ctx.fillStyle='#0a0708'
   ctx.fillRect(0,0,sheet.width,sheet.height)
   ctx.imageSmoothingEnabled=true
   ctx.imageSmoothingQuality='high'
   for(let i=0;i<times.length;i++){
     window.projection.show(times[i])
     ctx.drawImage(sketch,i%2*(w+space),Math.floor(i/2)*(h+space),w,h)
   }
   return sheet.toDataURL('image/jpeg',.908)
 },times)
 const data=decodeImage(result)
 assert(data.length>100000,'Bad sheet')
 fs.writeFileSync(path.join(out,'Preview.jpg'),data)
 console.log('Proofs',data.length)
}

async function movie(page){
 const file=path.join(out,'REDLINE.mp4')
 const child=spawn(process.env.FFMPEG||'ffmpeg',[
  '-hide_banner','-loglevel','error','-y','-threads','2','-f','image2pipe',
  '-framerate',String(fps),'-vcodec','mjpeg','-i','pipe:0',
  '-vf','scale=1280:720:flags=bicubic:in_color_matrix=bt601:out_color_matrix=bt709:in_range=full:out_range=tv',
  '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
  '-an','-vcodec','libx264','-threads','4','-pix_fmt','yuv420p',
  '-crf','22','-maxrate','3500k','-bufsize','7000k','-preset','medium','-movflags','+faststart',file
 ],{windowsHide:true,stdio:['pipe','ignore','inherit']})
 const close=once(child,'close')
 let error
 child.stdin.on('error',e=>{error=e})
 child.on('error',e=>{error=e})
 const start=performance.now()
 try{
   for(let i=0;i<duration*fps;i++){
     const s=await page.evaluate(t=>{
       window.projection.show(t)
       return document.querySelector('#screen').toDataURL('image/jpeg',.966)
     },i/fps)
     if(error)throw error
     assert(s.startsWith('data:image/jpeg')&&!page.errors.length,'Bad frame '+i)
     if(!child.stdin.write(decodeImage(s)))await once(child.stdin,'drain')
     if((i+1)%210===0)console.log(i+1,'/',duration*fps,Math.round(performance.now()-start),'ms')
   }
 }finally{child.stdin.end()}
 assert.equal((await close)[0],0)
 assert.equal(error,undefined)
 console.log('Movie',fs.statSync(file).size,'bytes')
}
async function main(){
 const cover=process.argv.includes('--cover')
 const b=await launch()
 try{
   const page=await open(b,{w:cover?960:width,h:cover?540:height})
   if(cover)await poster(page)
   else{
     await proofs(page)
     if(!process.argv.includes('--sheet'))await movie(page)
   }
   assert.deepEqual(page.errors,[])
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
