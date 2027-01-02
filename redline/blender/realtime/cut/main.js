import {boot} from '../viewer/stage'
import {treatment} from './light'
import {plan,length,shots} from './camera'
import {printing} from './press'
import {marks} from './marks'

const id=k=>document.getElementById(k),root=document.body,canvas=id('screen'),seek=id('seek')
const params=new URLSearchParams(location.search),proof=params.has('proof')
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const qa=proof||params.has('test')
let engine,frameID=0,last=-1,alive=0,dpr=0,aspect=1
let t=proof?1.9:0,target=t,clock=0,running=false,free=false,touch=null,aimX=0,aimY=0,x=0,y=0
let pulse=-10,portraitTime=-10,handTime=-10,impact=-10,pointer=[.47,.54],selected=-1,arm=0
let status='idle',prev=null,beforeOrbit=null,freeClock=0,freeFrame=131,hideTimer=0
let speed=1,velocity=0,idle=0,remembered=131
const calm=()=>reduced.matches&&!proof
let previousMotion=calm()
function motionChange(quiet=calm()){
 if(previousMotion===quiet)return
 previousMotion=quiet
 if(quiet){
   stop()
   clearActs()
   hideMarks?.()
 }
 aimX=aimY=0
 disturb()
}
const low=()=>params.has('economy')||(!proof&&!params.has('full')&&(matchMedia('(pointer:coarse)').matches||navigator.hardwareConcurrency<6))
function controls(show=true){
   clearTimeout(hideTimer)
   root.classList.toggle('quiet',!show)
   if(show&&!proof&&!calm()&&!free&&running){
     hideTimer=setTimeout(()=>{
       if(running&&!free&&!document.hidden&&!touch&&!document.querySelector('.controls :focus-visible'))root.classList.add('quiet')
     },2340)
   }
}
function mark(){
   root.classList.toggle('playing',running)
   root.classList.toggle('ended',t>=length&&!running&&!free)
   root.classList.toggle('is-free',free)
   root.classList.toggle('negative',free||t>3.82&&t<26.56)
   id('play').setAttribute('aria-label',running?'暂停':t===length?'重播':'播放')
   id('free').setAttribute('aria-pressed',String(free))
   id('free').setAttribute('aria-label',free?'返回短片':'自由取景')
}
function showTime(){
   let f=Math.round(t*100)
   if(f!==Number(seek.value)){
     seek.value=f
     if(f%10===0||seek.matches(':focus-visible'))seek.setAttribute('aria-valuetext',(f/100).toFixed(1)+' 秒')
   }
   id('rail').style.setProperty('--progress',(t/length).toFixed(6))
   root.classList.toggle('negative',free||t>3.82&&t<26.56)
}
function request(){
 if(frameID||document.hidden||!engine||proof)return
 frameID=requestAnimationFrame(step)
}
function disturb(){
 alive=clock+1.94
 request()
}
function sizing(){
 const w=innerWidth||1,h=innerHeight||1
 const budget=engine.eco?1130000:2430000
 const ratio=proof?1:Math.min(devicePixelRatio||1,1.8,Math.sqrt(budget/(w*h)))*quality
 dpr=ratio;aspect=w/h
 engine.resize(w,h,dpr)
 sampleCount=slowFrames=0
 disturb()
}
const kTime=(born,life)=>{const z=(clock-born)/life;return z>=0&&z<1?Math.sin(Math.PI*Math.pow(z,.61))**1.45:0}
let lastView=null,light,hideMarks
function createState(){
 const kick=calm()?0:kTime(pulse,1.04)
 const reach=arm*kTime(handTime,2.44),delta=clock-impact
 const crack=impact>=0&&!calm()?Math.min(2,delta):-1
 const base={a:aspect,t,seconds:clock,x,y,pulse,portraitTime,handTime,selected,arm:reach,pointer,
  crack,body:remembered+idle*30,hold:idle>0,velocity,kick,calm:calm(),free}
 const options=plan(engine.data,base)
 if(free){
   options.frame=running?freeFrame+freeClock*30:freeFrame
   options.duo=null;options.ground=true
   options.cue='test';options.dz=0;options.move=0;options.exposure=.753
   options.beam=1.2;options.stop=1.4;options.focus=options.range=options.lowKey=0
   options.sweep=0;options.hits=-1
 }
 return options
}
function draw(){
 const data=createState()
 light(data,calm())
 engine.draw(data)
 if(!free){lastView=data;showTime()}
 if(qa)prev=data
}
function exitOrbit(playAgain=false){
 if(!free)return
 engine.control.enabled=false
 engine.main.far=80
 engine.control.enableDamping=false
 engine.control.update();engine.control.enableDamping=true
 free=false;running=playAgain&&beforeOrbit;freeClock=0
 mark();controls();disturb()
}
function orbit(){
 if(free){exitOrbit(true);return}
 if(!engine)return
 hideMarks?.()
 beforeOrbit=running;free=true;freeClock=0
 freeFrame=lastView?.frame??131
 running=false
 engine.control.enabled=true
 const current=lastView||createState()
 const pick=current.panel===4&&current.dz<-.42?{...engine.data['orbit-150'],fit:true}:current.shot
 engine.camera(pick)
 // Keep the original subject even when leaving a macro lens. The zoom-out
 // range needs to recover the whole bodywork from as close as the glasses.
 engine.control.maxDistance=Math.min(100,Math.max(17,86/engine.main.fov/Math.min(1,aspect)))
 engine.main.far=Math.max(80,engine.control.maxDistance+5)
 engine.control.minDistance=Math.min(.148,engine.main.position.distanceTo(engine.control.target))
 engine.control.update()
 mark();controls();disturb()
}
function clearActs(){
 pulse=portraitTime=impact=handTime=-10;arm=0;selected=-1;speed=1;pointer=[.47,.54]
}
function start(from=t){
 if(free){
   if(running)freeFrame+=freeClock*30
   freeClock=0;running=!running
 }else{
   if(from>=length-.025)from=0
   t=target=from;running=true
   clearActs()
 }
 idle=0;status='film';mark();last=-1;controls();disturb()
}
function stop(){
 if(free){if(running)freeFrame+=freeClock*30;freeClock=0}
 target=t;running=false;status='stop';idle=0;mark();controls();disturb()
}
function move(value,direct=false){
 if(free)exitOrbit()
 clearActs();running=false;idle=0;status=direct?'drag':'scroll'
 target=clamp(value,0,length)
 if(direct||calm())t=target
 mark();controls();disturb()
}
function action(u=.47,v=.54){
 if(free||!lastView)return
 if(calm()){stop();move(shots.find(d=>d>t+.05)??1.9,true);return}
 if(t>=27.08){start(0);return}
 const n=lastView.panel
 if(n===0){
   if(t<3.91)pulse=clock
   else{
     pointer=[clamp(u,.026,.974),clamp(v,.025,.975)]
     impact=clock

   }
 }else if(n===1){
   if(running)stop()
   portraitTime=clock
 }else if(n===2){
   stop()
   handTime=clock;arm=((aspect<.86?v:u)<.56?.9:-.9)
 }else if(n===3){
   stop()
   selected=(lastView.dash+1)%4;pulse=clock
 }else if(n===4){
   pulse=clock
   if(!running&&!free){running=true;mark()}
   speed=2.01
 }
 controls();disturb()
}
let quality=1,slowFrames=0,sampleCount=0
function budget(delta){
 // Downshift only after sustained GPU pressure. Do not spend memory on a
 // higher-resolution surface than the measured display area warrants.
 if(proof||last<0||!running||clock<.54||quality<.61||delta>.125)return
 sampleCount++
 if(delta>.029)slowFrames++
 if(sampleCount>=52){
   if(slowFrames>=28){quality=Math.max(.6,quality*.81);sizing()}
   sampleCount=slowFrames=0
 }
}
function step(stamp){
 frameID=0
 if(document.hidden)return
 motionChange()
 const delta=last<0?1/60:(stamp-last)*.001
 const isIdle=!running&&t===target
 const atRest=isIdle&&clock>alive&&!free&&Math.abs(x-aimX)+Math.abs(y-aimY)<.002
 if(last>=0&&delta<(atRest?.04:.01244)){request();return}
 budget(delta)
 const dt=Math.min(.086,delta)
 last=stamp
 clock+=dt
 const old=t
 if(free){if(running)freeClock+=dt}
 else if(running){
   t=target=Math.min(length,t+dt*speed)
   if(t>=length){stop();status='out';remembered=131}
 }else if(t!==target){
   t+=(target-t)*(1-Math.exp(-11.5*dt))
   if(Math.abs(target-t)<.0018){t=target;mark()}
 }else if(status==='out'&&!calm()){
   idle+=dt
 }
 const k=calm()?1:1-Math.exp(-7.63*dt)
 x+=(aimX-x)*k;y+=(aimY-y)*k
 velocity+=((t-old)/Math.max(.0001,dt)-velocity)*k
 draw()
 if(running||t!==target||alive>clock||clock-portraitTime<1.9||clock-handTime<2.94||clock-impact<2.09||
   status==='out'&&idle<13&&!calm()||Math.abs(x-aimX)+Math.abs(y-aimY)>.002)request()
 if(!frameID)last=-1
}
function events(){
 if(!proof&&matchMedia('(hover:hover)').matches)hideMarks=marks(canvas,()=>!calm()&&!free)
 id('free').onclick=orbit
 id('home').onclick=()=>{exitOrbit();start(0)}
 id('play').onclick=()=>running?stop():start()
 id('expand').onclick=async()=>{
   try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
   catch{controls()}
 }
 if(!document.fullscreenEnabled)id('expand').hidden=true
 document.addEventListener('fullscreenchange',()=>{
    root.classList.toggle('expanded',!!document.fullscreenElement)
    id('expand').setAttribute('aria-label',document.fullscreenElement?'退出全屏':'全屏')
    sizing();controls()
 })
 document.addEventListener('visibilitychange',()=>{
    last=-1
    if(document.hidden){if(frameID)cancelAnimationFrame(frameID);frameID=0}
    else disturb()
 })
 window.addEventListener('resize',sizing)
 reduced.addEventListener('change',e=>motionChange(e.matches&&!proof))
 engine.control.addEventListener('change',()=>{if(free)disturb()})
 seek.oninput=()=>move(seek.valueAsNumber/100,true)
 addEventListener('wheel',e=>{
   if(free||e.ctrlKey||e.metaKey)return
   e.preventDefault()
   const v=Math.abs(e.deltaY)>Math.abs(e.deltaX)?e.deltaY:e.deltaX
   const offset=clamp(v*(e.deltaMode===1?.31:e.deltaMode===2?2.75:.0094),-1.71,1.71)
   if(Math.abs(offset)>.001)move(target+offset)
 },{passive:false})
 addEventListener('keydown',e=>{
   if(e.ctrlKey||e.metaKey||e.altKey||e.repeat&&e.code==='Space')return
   controls()
   const k=e.key.toLowerCase(),native=e.target.closest('button,input')
   if(k===' '&&native?.tagName==='BUTTON'||e.target===seek&&['home','end'].includes(k))return
   if(k==='v')orbit()
   else if(k==='f')id('expand').click()
   else if(k==='escape'&&free)exitOrbit(true)
   else if(k===' '||k==='k')running?stop():start()
   else if(k==='r'||k==='home'){exitOrbit();if(k==='r')start(0);else move(1.9,true)}
   else if(k==='end')move(length,true)
   else if(k==='enter'&&!native)action()
   else if(k==='arrowright'||k==='arrowdown'||k==='pagedown')move(target+(k==='pagedown'?2.4:.588))
   else if(k==='arrowleft'||k==='arrowup'||k==='pageup')move(target-(k==='pageup'?2.4:.588))
   else return
   e.preventDefault()
 })
 let ox=-1,oy=-1
 window.addEventListener('pointermove',e=>{
   if(Math.abs(ox-e.clientX)+Math.abs(oy-e.clientY)>1){controls();ox=e.clientX;oy=e.clientY}
   if(!free&&!calm()&&e.pointerType!=='touch'){
     aimX=e.clientX/innerWidth*2-1;aimY=e.clientY/innerHeight*2-1
     disturb()
   }
 })
 window.addEventListener('pointerdown',()=>controls())
 document.addEventListener('focusin',e=>{if(e.target.matches('button,input'))controls()})
 canvas.addEventListener('pointerdown',e=>{
   if(!e.isPrimary||free||e.button!==0)return
   canvas.setPointerCapture(e.pointerId)
   touch={x:e.clientX,y:e.clientY,from:t,id:e.pointerId,drag:false}
 })
 canvas.addEventListener('pointermove',e=>{
   if(!touch||free||touch.id!==e.pointerId)return
   const dx=e.clientX-touch.x,dy=touch.y-e.clientY
   if(Math.max(Math.abs(dx),Math.abs(dy))>8)touch.drag=true
   if(touch.drag)move(touch.from+(Math.abs(dy)>=Math.abs(dx)?dy/innerHeight:dx/innerWidth)*6.76,true)
 })
 canvas.addEventListener('pointerup',e=>{
   if(!touch||touch.id!==e.pointerId||free)return
   if(!touch.drag)action(e.clientX/innerWidth,e.clientY/innerHeight)
   touch=null
   controls()
 })
 canvas.addEventListener('lostpointercapture',()=>{touch=null})
 canvas.addEventListener('pointerleave',()=>{if(!touch&&!free){aimX=aimY=0;disturb()}})
}
function fallback(err){
 console.error(err)
 root.classList.add('broken')
 id('notice').hidden=false;id('notice').textContent='当前无法启动 3D，请使用支持 WebGL 2 的浏览器。'
}
async function init(){
  if(proof)root.classList.add('proof')
  if(proof&&params.has('clean'))root.classList.add('poster')
  engine=await boot(canvas,{eco:low(),composite:printing})
  light=treatment(engine)
  engine.film.follow(engine.names)
  await engine.film.warm(engine.scene,engine.main)
  sizing()
  if(calm())t=target=1.9
  const hash=location.hash.match(/^#t=([.0-9]+)$/)
  if(hash&&isFinite(Number(hash[1])))t=target=clamp(+hash[1],0,length)
  running=!proof&&!calm()&&!hash
  if(!running)clock=t
  draw()
  root.classList.remove('loading')
  if(proof||calm())id('cover').hidden=true
  else id('cover').addEventListener('transitionend',e=>{if(e.propertyName==='clip-path')id('cover').hidden=true})
  events();mark();controls()
  canvas.addEventListener('webglcontextlost',e=>{
    e.preventDefault()
    if(frameID)cancelAnimationFrame(frameID)
    frameID=0;running=false
    id('cover').hidden=false
    root.classList.add('broken')
    id('notice').hidden=false
    id('notice').textContent='显卡连接已中断，正在恢复。'
  })
  canvas.addEventListener('webglcontextrestored',()=>{
    history.replaceState(null,'','#t='+t.toFixed(3))
    location.reload()
  })
  if(qa){
    window.projection={
      info:()=>({t,target,clock,running,quality,free,status,device:engine.device,eco:engine.eco,calm:calm(),shot:prev?.panel,frame:prev?.frame,lamp:prev?.glow,dash:prev?.dash,hits:prev?.hits,point:prev?.point,arm:prev?.arm,calls:engine.r.info.render.calls,ratio:dpr,view:prev?.shot}),
      show(time,dx=0,dy=0){
        t=target=clock=time;x=dx;y=dy;running=false;clearActs();mark();draw()
        return this.info()
      },
      size:sizing,engine
    }
  }
  window.filmReady=true
}
init().catch(fallback)
