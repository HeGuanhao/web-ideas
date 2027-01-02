// Continuous air and pointer parallax, independent of the scroll edition.
// Native mode only reads coordinates/choices forwarded by our own WebView.
import {boot} from '../viewer/stage'
import {portrait} from './portrait'
import {plan,imprint} from './camera'
import {printing} from './press'
import {performer} from './idle'
import {transmission} from './drive'
import {install} from './hero'

const root=document.body,screen=document.getElementById('screen')
const cover=document.getElementById('cover'),reel=document.getElementById('reel')
const host=window.chrome?.webview
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const test=new URLSearchParams(location.search).has('test')
const stops=[1.9,9.47,16.41,6.59,11.31,23.51,17.356,13.03,17.91,18.64]
const clamp=(x,m=1)=>Math.max(-m,Math.min(m,x))
const config={frame:1,layout:0,profile:1,preview:!host,paused:false,strength:.82,x:0,y:0}
const moving=()=>!config.paused&&!reduced.matches
let engine,pose,hero,light,frameId=0,last=-1,air=0,x=0,y=0,draws=0,aspect=1,dirty=true,prev
const request=()=>{if(!frameId&&!document.hidden)frameId=requestAnimationFrame(tick)}
function resize(){
 const w=innerWidth||1,h=innerHeight||1
 aspect=w/h
 const pr=config.profile
 const budget=[891000,1970000,3900000][pr]
 engine.resize(w,h,Math.min([1,1.35,1.8][pr]*devicePixelRatio,Math.sqrt(budget/(w*h))))
 dirty=true
 request()
}
function layout(t,xi,yi){
 const s=plan(engine.data,{t,a:aspect,x:xi,y:yi,calm:reduced.matches})
 Object.assign(s,{pose,air,live:!reduced.matches,lookX:xi,lookY:yi,blink:100,mark:0})
 return s
}
function render(){
 const k=config.frame
 const s=layout(stops[k],x,y)
 if(k===1){
   // Window portrait with the steering hand and the wrist on the door.
   s.action=0
   s.range=.38
   const shot=engine.data.window
   const slim=Math.max(0,Math.min(1,(1.35-aspect)*1.32))
   const dx=shot.position[0]-shot.target[0],dz=shot.position[2]-shot.target[2]
   const az=.087*x+.0026*Math.sin(air*1.13)
   const pos=[shot.target[0]+dx*Math.cos(az)+dz*Math.sin(az),
     shot.position[1]-.159*y,shot.target[2]+dz*Math.cos(az)-dx*Math.sin(az)]
   s.shot={...shot,position:pos,target:[...shot.target],zoom:.999+.32*slim+.01*x,
      dx:-.065*(1-slim),dy:.019,roll:.014+.006*x}
   s.focus=Math.hypot(pos[0]+.366,pos[1]-1.299,pos[2]-.539)
 }
 if(k===3){
   if(!engine.film.imprinted){
     const stamp={...layout(imprint,0,0),capture:true,hits:-1,live:false,air:0}
     light(stamp,true);hero(stamp);engine.draw(stamp)
   }
   s.hits+=.03*x-.016*y
 }
 if(k===7)s.frame=150+Math.min(80,(air%6.734)*28)*(1-Math.min(1,Math.max(0,(air%6.734-5.91)/.81)))
 // Direct, reversible feedback. At rest, let the driver keep the selected pose.
 const pull=.5+.5*clamp(y*1.3-x*.43)
 if(k===8)s.driveTime=17.91+.435*pull
 if(k===9)s.driveTime=18.64+.373*pull
 if(k===6)s.blip=.58+.53*y
 if(k===5)s.stop+=.39*Math.sin(air*.85)
 if(k===0)s.glow+=.038*Math.sin(air*1.12)
 if(config.layout){
   s.shot.dx=(s.shot.dx||0)-.131*config.layout
   s.shot.zoom=(s.shot.zoom||1)*1.155
 }
 light({...s,clock:air},reduced.matches)
 hero(s)
 engine.draw(s);prev=s;draws++
}
function tick(stamp){
 frameId=0
 if(document.hidden)return
 const live=moving(),dt=last<0?.034:(stamp-last)*.001
 if(!dirty&&dt<(config.profile===0?.047:.0305)){request();return}
 last=stamp
 if(live){
    const delta=Math.min(.092,dt)
    air+=delta
    x+=(config.strength*config.x-x)*(1-Math.exp(-6.1*delta))
    y+=(config.strength*config.y-y)*(1-Math.exp(-6.1*delta))
 }
 render();dirty=false
 const near=Math.abs(config.strength*config.x-x)+Math.abs(config.strength*config.y-y)<.0011
 if(live&&(!near||[0,1,3,4,5,7].includes(config.frame)))request()
 else last=-1
}
function update(data){
 const before=config.profile
 const changed=['frame','layout','profile','strength','paused'].some(k=>k in data&&config[k]!==data[k])
 for(const k of ['x','y','layout','profile','strength','frame']){
   if(Number.isFinite(data[k]))config[k]=data[k]
 }
 for(const k of ['preview','paused'])if(typeof data[k]==='boolean')config[k]=data[k]
 if(!Number.isInteger(config.frame)||!stops[config.frame])config.frame=1
 if(![0,1,2].includes(config.profile))config.profile=1
 if(before!==config.profile)resize()
 if(changed||data.verifyFrame){dirty=true;request()}
 else if(moving()&&config.strength)request()
 if(data.verifyFrame)requestAnimationFrame(()=>host?.postMessage('drawn'))
}
function choose(i){
 if(host)host.postMessage('frame'+((i+1)%10))
 else update({frame:i})
}
async function start(){
 root.classList.add('poster')
 document.title='REDLINE · 动态壁纸'
 screen.setAttribute('aria-label','REDLINE 动态壁纸，移动鼠标改变视角，数字键切换镜头')
 screen.removeAttribute('aria-describedby')
 document.getElementById('tools').remove()
 screen.style.cursor='default'
 engine=await boot(screen,{eco:navigator.hardwareConcurrency<6,composite:printing})
 hero=await install(engine)
 pose=performer(engine,transmission(engine))
 light=portrait(engine);engine.film.follow(engine.names)
 await engine.film.warm(engine.scene,engine.main)
 resize()
 render()
 reel.setAttribute('aria-busy','false')
 root.classList.remove('loading')
 cover.hidden=true
 if(host){
   host.addEventListener('message',e=>update(e.data))
   host.postMessage('ready')
 }else{
   addEventListener('pointermove',e=>update({x:e.clientX/innerWidth*2-1,y:e.clientY/innerHeight*2-1}))
   screen.addEventListener('pointerleave',()=>update({x:0,y:0}))
 }
 addEventListener('click',()=>{if(config.preview)choose((config.frame+1)%10)})
 addEventListener('contextmenu',e=>{e.preventDefault();if(config.preview)host?.postMessage('menu')})
 addEventListener('keydown',e=>{
   if(!config.preview||e.ctrlKey||e.altKey||e.metaKey)return
   const k=e.key.toLowerCase()
   if(/^[0-9]$/.test(k))choose((Number(k)+9)%10)
   else if(k==='v'||k==='arrowright'||k==='arrowleft')choose((config.frame+(k==='arrowleft'?9:1))%10)
   else if(k===' ')host?host.postMessage('pause'):update({paused:!config.paused})
   else if(['l','r','c'].includes(k)){
     if(host)host.postMessage({l:'left',r:'right',c:'center'}[k])
     else update({layout:{l:1,r:-1,c:0}[k]})
   }else return
   e.preventDefault()
 })
 addEventListener('resize',resize)
 document.addEventListener('visibilitychange',()=>{last=-1;dirty=true;request()})
 reduced.addEventListener('change',()=>{if(reduced.matches)x=y=0;engine.film.invalidate();dirty=true;request()})
 screen.addEventListener('webglcontextlost',e=>e.preventDefault())
 screen.addEventListener('webglcontextrestored',()=>location.reload())
 if(test)window.wall={update,get state(){return {draws,air,x,y,config,shot:prev.shot,gas:prev.pedals.throttle,gear:prev.gear.amount}}}
 window.filmReady=true
}
start().catch(e=>{
 console.error(e);root.classList.add('broken');cover.hidden=false
 const notice=document.getElementById('notice')
 notice.textContent='请启用硬件加速，并检查 WebGL 2 支持。';notice.hidden=false
 host?.postMessage('failed')
})
