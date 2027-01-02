// Contact prints are assembled in Chromium from the actual saved takes.
// There are no separate illustrations, crops from the reference or AI renders.
const path=require('node:path'),fs=require('node:fs')
const {chromium}=require('playwright-core'),{buildSync}=require('esbuild')
const {pathToFileURL}=require('node:url')
const {folder,base,listen}=require('./proof.cjs')
const models=process.env.REDLINE_MODELS
const audit=path.join(process.env.REDLINE_PROOFS,'audit')
const url=x=>pathToFileURL(x).href
const font=(n,range,w)=>url(path.join(process.env.REDLINE_MODULES||path.join(process.env.REDLINE_TRANSFER,'node_modules'),'@fontsource',n,'files',n+'-'+range+'-'+w+'-normal.woff2'))
const fontCSS=`
@font-face{font-family:Text;src:url("${font('noto-sans-sc','chinese-simplified',900)}");font-weight:900}
@font-face{font-family:Meta;src:url("${font('ibm-plex-mono','latin',500)}");font-weight:500}
@font-face{font-family:Deck;src:url("${font('anton','latin',400)}");font-weight:400}`
const ink=buildSync({entryPoints:[path.join(__dirname,'letters.js')],bundle:true,format:'iife',globalName:'Ink',write:false}).outputFiles[0].text
const styles=`
${fontCSS}
*{box-sizing:border-box}
:root{--black:#100f0f;--font:#fff4e2;--red:#ff3822;background:var(--black);color:var(--font);font:900 24px/1.15 Text,sans-serif}
body{width:2048px;margin:0;padding:0 46px 28px}
header{height:142px;display:flex;align-items:center;gap:42px}
[data-type]{width:290px;height:62px;transform:skewX(-10deg);margin-left:6px;color:var(--red)}
header b{font-size:40px;letter-spacing:.03em;transform:skewX(-8deg)}
header .rule{flex:1;height:2px;background:#ffefe244}
.spec{font:500 24px/1 Meta,monospace;letter-spacing:.043em;display:flex;align-items:center;gap:26px}
.spec i{height:30px;width:65px;display:inline-block;transform:skewX(-23deg);background:repeating-linear-gradient(90deg,var(--red) 0 15px,transparent 15px 23px)}
img{display:block;width:100%;height:auto}
main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}
figure{margin:0;position:relative}
figcaption{display:flex;align-items:center;gap:21px;height:78px;padding:3px 0 0 3px;white-space:nowrap}
figcaption i,.number{font:400 35px/1 Deck;transform:skewX(-10deg);color:var(--red)}
figcaption strong{font-size:30px;letter-spacing:.03em}
figcaption small{color:#e4ddcf;font:500 23px/1.3 "Microsoft YaHei UI","Microsoft YaHei",sans-serif;letter-spacing:.03em}
figcaption em{height:22px;width:2px;background:#fff3e571;margin:1px 3px 0}
.crew{display:grid;grid-template-columns:1.3fr 1fr;gap:18px}
.crew img{height:696px;object-fit:cover}
.crew,.orbit,.inserts{margin-bottom:18px}
.big,.orbit figure{position:relative;isolation:isolate;background:radial-gradient(ellipse 92% 53% at 53% 64%,#680d0c,transparent 94%),linear-gradient(#140207,#260407 44%,#2c0b0a 66%,#120708 100%)}
.orbit,.inserts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.orbit figure{background:radial-gradient(ellipse 82% 36% at 49% 72%,#5f1713,transparent 95%),linear-gradient(#160204,#380909 53%,#260909 71%,#12090a)}
.angle{position:absolute;bottom:16px;left:23px;letter-spacing:.025em;font:500 20px/1 Meta,monospace}
.title{height:87px;display:flex;align-items:center;gap:28px;font-size:29px}
.title i{height:1px;flex:1;background:#ffffff50}
.title span{font:500 22px Meta;letter-spacing:.07em}
.inserts img{height:390px;object-fit:cover}
.inserts figcaption{height:68px}.inserts figcaption strong{font-size:26px}
.inserts figcaption small{font:500 21px Meta;letter-spacing:.09em}
`
const captions=[
 ['驶入','点击开远光，滚动推近车头'],
 ['破镜','点击画面，裂纹从指针落点向外扩散'],
 ['回眸','车手回头，点击切换眼神特写'],
 ['指间','左手依次敲击门沿，右手稳握方向盘'],
 ['换挡','点选仪表、挡杆、方向盘或踏板查看细节'],
 ['驶离','点击加速驶离，尾灯拖出红色光轨']
]
function top(name,meta){
 return '<header><div data-type="REDLINE"></div><b>'+name+'</b><div class="rule"></div><div class="spec">'+meta+'<i></i></div></header>'
}
function caption(i,label,text){
 return '<figcaption><i>'+i+'</i><strong>'+label+'</strong><em></em><small>'+text+'</small></figcaption>'
}
function sequence(){
 return top('破镜　/　互动网页分镜','06 CUTS　 ·　 25.75 S')+'<main>'+captions.map(([name,note],i)=>{
   const n='0'+(i+1)
   return '<figure><img src="'+url(path.join(base,'frames',n+'.jpg'))+'">'+caption(n,name,note)+'</figure>'
 }).join('')+'</main>'
}
function drawing(level){
 const asset=k=>'<img src="'+url(path.join(audit,level+'-'+k+'.png'))+'">'
 const data=JSON.parse(fs.readFileSync(path.join(models,'manifest.json'),'utf8'))[level.toLowerCase()]
 const stats=data.triangles.toLocaleString('en-US')+' TRI　 /　 '+(data.files[level+'.html'].size/1e6).toFixed(2)+' MB HTML'
 const hero='<section class="crew"><div class="big">'+asset('focus-131')+'</div><div class="big">'+asset('actor-131')+'</div></section>'
 const views=['030','090','150','210','270','330'].map(a=>'<figure>'+asset('orbit-'+a+'-131')+'<div class="angle">'+a+'°</div></figure>').join('')
 const closeups=[['ivory-163','搭门手','FRAME 163'],['controls-131','中控与挡杆','FRAME 131'],['pedals-131','踏板与脚位','FRAME 131']].map(([k,title,meta])=>'<figure>'+asset(k)+caption('',title,meta)+'</figure>').join('')
 return top(level==='Tour'?'人车低模　/　轻量版':'人车低模　/　近景版',stats)+hero+'<div class="title">环车六视图<i></i><span>B2　 /　 FRAME 131</span></div><section class="orbit">'+views+'</section><section class="inserts">'+closeups+'</section>'
}
async function save(b,html,output){
 fs.mkdirSync(folder,{recursive:true})
 const source=path.join(folder,'layout.html')
 fs.writeFileSync(source,'<!doctype html><html lang="zh"><meta charset="utf-8"><style>'+styles+'</style><body>'+html+'<script>'+ink+'; Ink.typeset();</script></body></html>')
 const p=await b.newPage({viewport:{width:2048,height:1148},deviceScaleFactor:1})
 listen(p);await p.goto(url(source))
 await p.evaluate(()=>document.fonts.ready)
 const ready=await p.evaluate(()=>[Array.from(document.images).every(i=>i.complete&&i.naturalWidth!==0),document.body.scrollWidth,document.body.scrollHeight])
 if(!ready[0]||ready[1]!==2048)throw Error('Layout check failed: '+ready)
 await p.screenshot({fullPage:true,path:output,type:'jpeg',quality:93})
 console.log(path.basename(output),ready.slice(1),fs.statSync(output).size)
 await p.close()
}
async function main(){
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--allow-file-access-from-files','--disable-background-networking']})
 try{
   if(!process.argv[2]||process.argv[2]==='model')await save(b,drawing('Tour'),path.join(models,'Low.jpg'))
   if(!process.argv[2]||process.argv[2]==='story')await save(b,sequence(),path.join(base,'Storyboard.jpg'))
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
