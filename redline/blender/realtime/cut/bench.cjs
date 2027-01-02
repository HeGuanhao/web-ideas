const {launch,open,out}=require('./study.cjs')
const path=require('node:path')
async function main(){
 const b=await launch()
 try{
   const start=performance.now()
   const phone=process.argv.includes('phone'),detail=process.argv.includes('detail')
   const pg=await open(b,{w:phone?390:1536,h:phone?844:864,query:'test',mobile:phone,file:path.join(out,detail?'REDLINE-detail.html':'REDLINE.html')})
   const ready=performance.now()
   const result=await pg.evaluate(async()=>{
     const v=window.projection
     const sections={},long=[]
     const init=performance.now()
     let f=0,frame=v.info(),seen=-1,start=init,previous=init
     const gpu=v.engine.device
     while(frame.t<27.999&&performance.now()-init<53000){
       const t=await new Promise(r=>requestAnimationFrame(r))
       frame=v.info()
       const id=frame.shot
       if(frame.t!==seen){
         if(seen>=0){
           const dt=t-previous
           if(dt>50&&long.length<15)long.push([id,+frame.t.toFixed(2),Math.round(dt)])
           ;(sections[id]??=[]).push(dt)
         } else start=t
         previous=t;seen=frame.t;f++
       }
     }
     const summary=Object.entries(sections).map(([k,vals])=>{
       vals.sort((a,b)=>a-b)
       return [k,vals.length,...[.50,.90,.95,.99,1].map(n=>+(vals[Math.ceil(vals.length*n)-1]).toFixed(1))]
     })
     return {gpu:gpu.slice(0,65),sinceNavigation:Math.round(init),startup:Math.round(start),duration:Math.round(previous-start),frames:f,end:frame.t,summary,long}
   })
   if(pg.errors.length||result.end<27.999)throw Error('Incomplete playback: '+JSON.stringify(pg.errors))
   console.log('T',Math.round(ready-start),JSON.stringify(result),pg.errors)
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
