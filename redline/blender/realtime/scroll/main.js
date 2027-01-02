import {boot} from '../viewer/stage'
import {portrait} from './portrait'
import {marks} from '../cut/marks'
import {plan,imprint} from './camera'
import {printing} from './press'
import {performer} from './idle'
import {transmission} from './drive'
import {travel,wheelUnits,end,positionAt,holds,timeAt} from './travel'
import {install} from './hero'

const id=k=>document.getElementById(k),root=document.body,canvas=id('screen')
const params=new URLSearchParams(location.search),proof=params.has('proof')
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const calm=()=>reduced.matches&&!proof
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const qa=proof||params.has('test')
const low=()=>params.has('economy')||(!proof&&!params.has('full')&&(matchMedia('(pointer:coarse)').matches||navigator.hardwareConcurrency<6))
const link=location.hash.match(/^#t=([\d.]+)$/)
const reel=travel(positionAt(link&&Number.isFinite(+link[1])?+link[1]:0))
const quietPoint=[.485,.528]
let engine,light,pose,hero,hideMarks,prev,frameID=0,last=-1,aspect=1,dpr=0,free=false
let drag=null,clock=0,air=0,refresh=0,velocity=0,hideTimer,quality=1,slow=0,samples=0
let x=0,y=0,aimX=0,aimY=0,blink=-100,pulse=-100,hand=-100,arm=0,pointer=quietPoint,pointStamp=0
let lost=false,frames=0,press=null,withdraw=null,strike=-100
const interactive=()=>!document.hidden&&!lost&&!proof
const isLive=()=>!calm()&&(free||reel.t>=6.55&&reel.t<11.88)
function controls(){
   clearTimeout(hideTimer)
   root.classList.remove('quiet')
   if(!proof&&!free)hideTimer=setTimeout(()=>{
     if(!drag&&!document.querySelector('.controls :focus-visible'))root.classList.add('quiet')
   },1650)
}
function mark(){
   root.classList.toggle('is-free',free)
   root.classList.toggle('negative',free||reel.t>3.82)
   id('free').setAttribute('aria-pressed',String(free))
   id('free').setAttribute('aria-label',free?'返回滚动视角':'自由取景')
}
function request(){
 if(frameID||!interactive()||!engine)return
 frameID=requestAnimationFrame(step)
}
function disturb(life=.09){
 refresh=Math.max(refresh,clock+life)
 request()
}
function sizing(){
 const w=innerWidth||1,h=innerHeight||1
 const budget=engine.eco?1120000:2600000
 dpr=proof?1:Math.min(devicePixelRatio||1,1.82,Math.sqrt(budget/(w*h)))*quality
 aspect=w/h
 engine.resize(w,h,dpr)
 slow=samples=0
 disturb()
}
const bump=(born,life)=>{const z=(clock-born)/life;return z>=0&&z<1?Math.sin(Math.PI*Math.pow(z,.61))**1.45:0}
// A local stroke works even on an undetented trackpad position. It has
// no authority over the scroll coordinate or the active camera.
function engage(held){
 if(!prev||calm()||free||reel.moving||prev.panel!==3||prev.dash<1)return false
 const t=reel.t
 const lever=prev.dash===2,dial=prev.dash===1
 const goal=lever?(t<18.125?18.374:17.904):dial?t:(t<18.825?19.013:18.636)
 const age=lever?.52:dial?.4:.305
 const from=press?.value??prev.driveTime??t
 withdraw=null
 press={at:clock,age,dash:prev.dash,end:held?Infinity:clock+age+.09,t,goal,from,value:from,dial}
 disturb(held?age+.04:age*2+.22)
 return true
}
function release(){
 if(!press||press.end!==Infinity)return
 press.end=Math.max(clock,press.at+press.age+.096)
 disturb(press.end-clock+press.age+.054)
}
function playLocal(state){
 const soft=p=>p<=0?0:p>=1?1:p*p*(3-2*p)
 if(withdraw){
   const k=soft((clock-withdraw.at)/.17)
   if(k===1||withdraw.dash!==state.dash||state.panel!==3)withdraw=null
   else{
     state.driveTime=withdraw.from+(state.t-withdraw.from)*k
     state.blip=withdraw.blip*(1-k)
   }
 }
 if(!press)return
 const {at,age,end,t,from,goal,dial}=press
 const a=soft((clock-at)/age),b=soft((clock-end)/age)
 press.value=(from+(goal-from)*a)*(1-b)+t*b
 state.driveTime=press.value
 state.squeeze=a*(1-b)
 if(dial)state.blip=state.squeeze
 if(b>=1)press=null
}
function draw(){
 const t=reel.t
 const kick=calm()?0:bump(pulse,.82)
 const reach=arm*bump(hand,2.74)
 // The still composition is exactly reversible. Gaze follows the pointer;
 // motion parallax stays out of the driver's close-up and out of the crash.
 const live=isLive()
 const state=plan(engine.data,{a:aspect,t,x:0,y:0,arm:reach,pointer,tap:clock-hand,
    velocity:calm()?0:velocity,kick,calm:calm(),free})
 if(free){
   Object.assign(state,{duo:null,ground:true,cue:'test',dz:0,move:0,exposure:.781,beam:1.26,
     stop:1.44,focus:0,range:0,lowKey:0,sweep:0,hits:-1})
 }
 playLocal(state)
 const drum=clock-strike
 if(!free&&drum>=0&&drum<.89&&t<5.68&&!calm()){
   const snap=Math.min(1,drum/.31,(.89-drum)/.34)
   state.hits=.32*snap*snap*(3-2*snap)
   state.flash=.171*Math.exp(-19*drum)
 }
 Object.assign(state,{pose,air,live,lookX:x,lookY:y,blink:clock-blink,mark:pointStamp})
 if(!free&&t>imprint&&state.hits>=0&&!engine.film.imprinted){
   // Build the same imprint even when jumping backwards or resizing.
   const stamp=plan(engine.data,{a:aspect,t:imprint,x:0,y:0,calm:calm()})
   Object.assign(stamp,{pose,air:0,live:false,lookX:0,lookY:0,blink:100,capture:true,hits:-1})
   light(stamp,calm());hero(stamp);engine.draw(stamp)
 }
 light({...state,clock:live?air:state.t},calm())
 hero(state)
 engine.draw(state)
 prev=state
 frames++
 mark()
}
function orbit(){
 if(!engine)return
 clearActs()
 if(!free&&reel.moving){reel.release(true);velocity=0;draw()}
 free=!free
 const c=engine.control
 hideMarks?.()
 if(free){
   c.enabled=true
   const d=prev.panel===4&&prev.dz<-.42?{...engine.data['orbit-150'],fit:true}:prev.shot
   engine.camera(d)
   c.maxDistance=Math.min(100,Math.max(17,86/engine.main.fov/Math.min(1,aspect)))
   engine.main.far=Math.max(80,c.maxDistance+5)
   c.minDistance=Math.min(.148,engine.main.position.distanceTo(c.target))
   c.update()
 }else{
   c.enabled=false
   engine.main.far=80
   c.enableDamping=false;c.update();c.enableDamping=true
 }
 mark();controls();disturb(.31)
}
function clearActs(yielding=false){
 if(yielding&&press&&!calm()){
   withdraw={from:press.value,at:clock,dash:press.dash,blip:prev.blip||0}
   disturb(.209)
 }else if(!yielding)withdraw=null
 pulse=hand=strike=-100;arm=0;press=null
}
function move(fn){
 if(free)orbit()
 clearActs(true)
 fn()
 disturb()
}
function reset(to=0){
 clearActs();move(()=>reel.reset(to))
 blink=-100;pointer=quietPoint;velocity=0;air=0;x=y=aimX=aimY=0
 controls()
}
function action(u=.5,v=.51){
 if(free||!prev||engage(false))return
 const t=reel.t
 if(t>=4.13&&t<6.73){
   pointer=[clamp(u,.056,.944),clamp(v,.075,.925)]
   pointStamp++
   if(t<5.68)strike=clock
 }else if(!calm()){
   if(prev.panel===1)blink=clock
   else if(prev.panel===2){hand=clock;arm=((aspect<.86?v:u)<.56?.82:-.82)}
   else pulse=clock
 }
 if(!calm())disturb(prev.panel===2?2.86:1.33)
 else disturb()
}
function budget(delta){
 if(proof||!reel.moving||quality<.61||delta>.118||delta<=0)return
 samples++
 if(delta>.031)slow++
 if(samples>=52){
   if(slow>=30){quality=Math.max(.60,quality*.82);sizing()}
   samples=slow=0
 }
}
function step(stamp){
 frameID=0
 if(!interactive())return
 const delta=last<0?1/60:(stamp-last)*.001
 const atRest=!reel.moving&&clock>refresh&&!drag&&Math.abs(velocity)<.001
 if(last>=0&&delta<(atRest?.031:.0097)){request();return}
 last=stamp
 const dt=Math.min(.096,Math.max(0,delta))
 budget(delta)
 clock+=dt
 const before=reel.t
 if(!free)reel.advance(dt)
 if(!reel.moving)velocity=0
 else velocity+=((reel.t-before)/Math.max(.001,dt)-velocity)*(1-Math.exp(-14*dt))
 if(isLive())air+=dt
 x+=(aimX-x)*(1-Math.exp(-10*dt))
 y+=(aimY-y)*(1-Math.exp(-10*dt))
 draw()
 if(reel.moving&&!free||isLive()||clock<refresh)request()
 if(!frameID)last=-1
}
function events(){
 if(!proof&&matchMedia('(hover:hover)').matches)hideMarks=marks(canvas,()=>!calm()&&!free)
 id('free').onclick=orbit
 id('home').onclick=()=>reset()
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
    if(document.hidden){press=withdraw=drag=null;if(frameID)cancelAnimationFrame(frameID);frameID=0}
    else disturb()
 })
 window.addEventListener('resize',sizing)
 reduced.addEventListener('change',()=>{
    engine.film.invalidate()
    if(calm()){clearActs();hideMarks?.();reel.release(true);refresh=clock;velocity=0}
    aimX=aimY=x=y=0;disturb()
 })
 engine.control.addEventListener('change',()=>{if(free)disturb()})
 addEventListener('wheel',e=>{
   if(free||e.ctrlKey||e.metaKey)return
   e.preventDefault()
   const units=wheelUnits(e)
   if(units)move(()=>reel.by(units,calm()))
 },{passive:false})
 addEventListener('keydown',e=>{
   if(e.ctrlKey||e.metaKey||e.altKey)return
   const k=e.key.toLowerCase(),native=e.target.closest('button')
   if((k===' '||k==='enter')&&native)return
   if(k==='v'&&!e.repeat)orbit()
   else if(k==='f'&&!e.repeat)id('expand').click()
   else if(k==='escape'&&free)orbit()
   else if(k==='home'||k==='r')reset()
   else if(k==='end')reset(end)
   else if(k==='enter'&&!e.repeat)action()
   else if(k==='arrowright'||k==='arrowdown')move(()=>reel.by(1,calm()))
   else if(k==='arrowleft'||k==='arrowup')move(()=>reel.by(-1,calm()))
   else if(k==='pagedown'||k==='pageup')move(()=>reel.page(k==='pageup'?-1:1,calm()))
   else return
   e.preventDefault()
 })
 window.addEventListener('pointermove',e=>{
   if(e.pointerType==='mouse'&&!drag){
     controls()
     if(!free&&!calm()){aimX=e.clientX/innerWidth*2-1;aimY=e.clientY/innerHeight*2-1}
   }
 })
 document.addEventListener('focusin',e=>{if(e.target.matches('button'))controls()})
 canvas.addEventListener('pointerdown',e=>{
   if(!e.isPrimary||free||e.button!==0)return
   canvas.setPointerCapture(e.pointerId)
   controls()
   drag={x:e.clientX,y:e.clientY,from:reel.raw,id:e.pointerId,axis:null,press:engage(true)}
 })
 canvas.addEventListener('pointermove',e=>{
   if(!drag||free||drag.id!==e.pointerId)return
   const dx=e.clientX-drag.x,dy=drag.y-e.clientY
   if(!drag.axis&&Math.max(Math.abs(dx),Math.abs(dy))>7)drag.axis=Math.abs(dx)>Math.abs(dy)?'x':'y'
   if(drag.axis)move(()=>reel.dragTo(drag.from+(drag.axis==='y'?dy/innerHeight:dx/innerWidth)*6.65))
 })
 function finish(e){
    if(!drag||drag.id!==e.pointerId)return
    if(!free){
      if(drag.axis)move(()=>reel.release(calm()))
      else if(drag.press)release()
      else if(e.type==='pointerup')action(e.clientX/innerWidth,e.clientY/innerHeight)
    }
    drag=null
    controls()
 }
 for(const k of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(k,finish)
 canvas.addEventListener('pointerleave',()=>{if(!drag&&!free)aimX=aimY=0})
}
function fallback(err){
 console.error(err);id('reel').setAttribute('aria-busy','false');root.classList.add('broken')
 id('notice').hidden=false;id('notice').textContent='当前无法启动 3D，请使用支持 WebGL 2 的浏览器。'
}
const perf=title=>{if(qa)performance.mark(title)}
async function init(){
  perf('begin')
  if(proof)root.classList.add('proof')
  if(proof&&params.has('clean'))root.classList.add('poster')
  engine=await boot(canvas,{eco:low(),composite:printing,clay:params.has('clay')})
  perf('meshes');hero=await install(engine);perf('transfer')
  pose=performer(engine,transmission(engine))
  light=portrait(engine)
  engine.film.follow(engine.names)
  perf('wiring')
  await engine.film.warm(engine.scene,engine.main)
  perf('programs')
  // Submit the close-up and fracture materials behind the initial cover.
  // In WebGL the first real draw can still link a shadow/skin variant.
  engine.resize(160,90,1)
  const ready=plan(engine.data,{a:16/9,t:5.91,x:0,y:0})
  Object.assign(ready,{pose,air:0,lookX:0,lookY:0,live:false,blink:100})
  light(ready,true);hero({...ready,free:true});engine.draw(ready)
  perf('primed')
  sizing()
  draw()
  perf('open')
  id('reel').setAttribute('aria-busy','false')
  root.classList.remove('loading')
  if(proof||calm())id('cover').hidden=true
  else id('cover').addEventListener('transitionend',e=>{if(e.propertyName==='clip-path')id('cover').hidden=true})
  events();controls()
  canvas.addEventListener('webglcontextlost',e=>{
    e.preventDefault()
    lost=true
    if(frameID)cancelAnimationFrame(frameID)
    frameID=0
    id('cover').hidden=false
    root.classList.add('broken')
    id('notice').hidden=false;id('notice').textContent='显卡连接已中断，正在恢复。'
  })
  canvas.addEventListener('webglcontextrestored',()=>{
    history.replaceState(null,'','#t='+reel.t.toFixed(4));location.reload()
  })
  if(qa)window.projection={
    info:()=>({t:reel.t,raw:reel.raw,position:reel.pos,to:reel.to,moving:reel.moving,clock,air,quality,free,
      frames,device:engine.device,eco:engine.eco,calm:calm(),shot:prev.panel,frame:prev.frame,lamp:prev.glow,dash:prev.dash,
      hits:prev.hits,point:prev.point,arm:prev.arm,press:prev.squeeze??0,drive:prev.driveTime??prev.t,
      knock:prev.knock??0,breath:prev.breath,phase:prev.blinkPhase,gear:prev.gear,pedals:prev.pedals,
      calls:engine.r.info.render.calls,triangles:engine.r.info.render.triangles,ratio:dpr,view:prev.shot,hd:prev.hd}),
    show(time,dx=0,dy=0,idle=0){
      reel.reset(positionAt(time));air=clock=idle;refresh=idle;velocity=0;blink=-100;x=dx;y=dy
      clearActs();draw();if(!proof)disturb();return this.info()
    },get state(){return prev},holds,timeAt,engine,size:sizing
  }
  window.filmReady=true
}
init().catch(fallback)
