// Four silent motion plates recorded from the B2 scene. No frame dump.
const path=require('node:path'),fs=require('node:fs'),{spawn}=require('node:child_process')
const {once}=require('node:events'),{pathToFileURL}=require('node:url')
const {launch,watch}=require('../viewer/render.cjs')
const {dir,pack}=require('../viewer/build.cjs')
// The top two thirds carry the premultiplied print. The lower third
// carries its matte. One seek, one decoder and no files to synchronise.
const matte='[0:v]split=2[a][b];[a]format=gbrap,premultiply=inplace=1,format=yuv420p[c];[b]alphaextract,scale=iw:ih/2:flags=area,format=yuv420p[d];[c][d]vstack=inputs=2'
const clips=[
 {key:'title',start:1,end:61,width:1280,file:'drive.mp4',crf:21},
 {key:'tail',start:1,end:67,width:1280,file:'leave.mp4',crf:21},
 {key:'stare',start:78,end:131,width:1408,file:'eyes.mp4',crf:21},
 {key:'touch',start:150,end:222,width:1376,file:'fingers.mp4',crf:18}
]
async function main(){
 const work=path.join(dir,'plates'),source=path.join(work,'camera.html')
 fs.mkdirSync(work,{recursive:true})
 pack('../story/plates','detail','','',source)
 const b=await launch()
 try{
   const p=await b.newPage({viewport:{width:800,height:450}});watch(p)
   await p.goto(pathToFileURL(source).href)
   await p.waitForFunction(()=>window.ready,null,{timeout:30000})
   for(const {key,start,end,width,file,crf} of clips){
     if(process.argv[2]&&!process.argv.slice(2).includes(key))continue
     const bright=[],v=[...key==='touch'?[]:['-filter_complex_threads','2','-filter_complex',matte],'-vcodec','libx264','-preset','fast','-crf',String(crf),'-pix_fmt','yuv420p','-movflags','faststart']
     const output=path.join(work,file)
     const encoder=spawn(process.env.FFMPEG||'ffmpeg',['-hide_banner','-loglevel','error','-y','-threads','1','-framerate','30','-f','image2pipe','-vcodec','png','-i','pipe:0','-an',...v,'-threads','3','-g','24',output],{stdio:['pipe','ignore','inherit'],windowsHide:true})
     const done=once(encoder,'close')
     try{
       for(let f=start;f<=end;f++){
         const {xy,pixels:data}=await p.evaluate(o=>window.drawPlate(o),{key,f,width,format:'png',phase:(f-start)/(end-start)})
         if(xy.length)bright.push(xy)
         if(!encoder.stdin.write(Buffer.from(data,'base64')))await once(encoder.stdin,'drain')
       }
     }finally{encoder.stdin.end()}
     if((await done)[0]!==0)throw new Error('Encoding error for '+key)
     if(bright.length)fs.writeFileSync(path.join(work,key+'.json'),JSON.stringify(bright))
     console.log(key,end-start+1,fs.statSync(output).size)
   }
 }finally{await b.close()}
}
main().catch(e=>{console.error(e.stack);process.exitCode=1})
