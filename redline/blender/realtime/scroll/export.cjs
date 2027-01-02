// Print only images actually rendered by the finished pages.
const {launch,open,out}=require('./study.cjs')
const fs=require('node:fs'),path=require('node:path')
async function take(p,name,times,cols,width){
 const data=await p.evaluate(({times,cols,width})=>{
   const canvas=document.createElement('canvas'),h=width*9/16,gap=4
   canvas.width=cols*(width+gap)-gap
   canvas.height=Math.ceil(times.length/cols)*(h+gap)-gap
   const c=canvas.getContext('2d',{alpha:false})
   c.fillStyle='#171213'
   c.fillRect(0,0,canvas.width,canvas.height)
   c.imageSmoothingQuality='high'
   for(let i=0;i<times.length;i++){
      const t=times[i]
      if(t)projection.show(t)
      c.drawImage(document.getElementById('screen'),i%cols*(width+gap),Math.floor(i/cols)*(h+gap),width,h)
   }
   return canvas.toDataURL('image/jpeg',.939).split(',')[1]
 },{times,cols,width})
 if(p.errors.length)throw Error('Failed draw '+name)
 fs.writeFileSync(path.join(out,name+'.jpg'),Buffer.from(data,'base64'))
}
async function main(){
 const b=await launch()
 try{
   const p=await open(b,{w:1280,h:720,query:'proof&clean'})
   await take(p,'Preview',[1.9,6.04,6.558,9.47,11.31,13.03,16.41,17.91,18.43,18.824,21.94,23.51],3,704)
   await take(p,'Shift',[17.91,18.43,18.64,19.013],2,928)
   await p.close()
   const w=await open(b,{w:1600,h:900,file:path.join(out,'REDLINE-Wallpaper/Wallpaper.html'),query:'test'})
   await w.evaluate(()=>wall.update({paused:true}))
   await w.waitForTimeout(224)
   await w.screenshot({path:path.join(out,'Desktop.jpg'),quality:93})
   if(w.errors.length)throw Error('Wallpaper failed')
 }finally{await b.close()}
}
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1})
