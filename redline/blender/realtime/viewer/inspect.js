import {boot} from './stage'
import {silver} from './silk'
const id=k=>document.getElementById(k),view=id('views'),time=id('seek'),hint=id('loading')
const config=JSON.parse(id('config').textContent)
const list=[['focus','人车'],['orbit-030','全车'],['actor','回眸'],['eyes','眼神'],['ivory','搭门'],['grip','握盘'],['controls','中控'],['cabinet','座舱'],['pedals','踏板'],['orbit-150','车尾']]
const params=new URLSearchParams(location.hash.slice(1))
let f=Math.max(61,Math.min(252,Number(params.get('frame'))||131)),mode=params.get('cam')||'focus'
let playing=false,wire=false,hide=false,live=0,stamp=0,activeUntil=0
async function init(){
 const s=await boot(id('screen'),{})
 silver(s,.54)
 for(const m of s.materials)if(m.name==='Auto_screen'){
    m.userData.env=.83
    m.roughness=.117
    m.opacity=.089
    m.color.setRGB(.16,.115,.128)
 }
 document.title='REDLINE · '+config.title+'低模'
 const other=id('other')
 id('info').textContent=config.title+'   /   '+config.tris.toLocaleString('en-US')+' TRI   /   30 FPS 动作'
 other.textContent=config.level==='tour'?'切换到近景版':'切换到轻量版'
 const redraw=()=>{activeUntil=performance.now()+165;request()}
 const hash=()=>{other.href=config.other+'#cam='+mode+'&frame='+Math.round(f)}
 const pick=key=>{
  mode=s.data[key]&&!s.data[key].ortho?key:'focus'
  const d=s.data[mode],a=innerWidth/innerHeight
  s.camera({...d,zoom:Math.max(.99,Math.min(2.9,d.aspect/a))*(a<.85&&mode==='focus'?.89:1.)})
  s.control.enabled=true;s.control.update()
  for(const b of view.children)b.classList.toggle('active',b.dataset.id===key)
  hash();redraw()
 }
 function setFrame(v,pause=true){
  f=v;if(pause)playing=false
  time.value=Math.floor(f);id('tc').textContent=Math.floor(f)+' / 252'
  id('play').textContent=playing?'暂停':'播放';hash();redraw()
 }
 function request(){if(!live&&!document.hidden)live=requestAnimationFrame(render)}
 function render(now){
  live=0
  if(document.hidden)return
  if(playing&&stamp&&now-stamp<14.33){request();return}
  if(playing&&stamp)f=61+(f-61+Math.min(92,now-stamp)*.03)%192
  stamp=now
  tick()
  if(playing||now<activeUntil)request()
 }
 function tick(){
  let i=Math.min(252,Math.floor(f+.00001));time.value=i;id('tc').textContent=i+' / 252'
  s.draw({frame:f,wire,free:true,ground:!wire,exposure:mode==='actor'||mode==='eyes'?.822:.722,
    cue:['actor','eyes'].includes(mode)?'look':['controls','cabinet','pedals'].includes(mode)?'cabin':mode==='ivory'||mode==='grip'?'hand':'test'})
 }
 for(const [key,label] of list){
   const b=document.createElement('button');b.dataset.id=key;b.textContent=label;b.onclick=()=>pick(key);view.append(b)
 }
 function resize(){
   s.resize(innerWidth,innerHeight,Math.min(devicePixelRatio,Math.sqrt(2420000/(innerWidth*innerHeight)),1.7))
   pick(mode)
 }
 function clean(val){
   hide=val
   document.querySelector('header').hidden=val;document.querySelector('footer').hidden=val
   id('screen').title=val?'双击或按 Esc 显示界面':'拖动环视，滚轮缩放'
 }
 id('grid').onclick=()=>{wire=!wire;id('grid').setAttribute('aria-pressed',wire);redraw()}
 id('home').onclick=()=>pick(mode)
 id('play').onclick=()=>{playing=!playing;stamp=0;setFrame(f,false)}
 id('bind').onclick=()=>setFrame(131)
 id('clean').onclick=()=>clean(true)
 id('screen').ondblclick=()=>clean(!hide)
 other.addEventListener('pointerdown',hash)
 other.addEventListener('click',hash)
 time.oninput=()=>setFrame(time.valueAsNumber)
 addEventListener('resize',resize)
 document.addEventListener('visibilitychange',()=>{stamp=0;redraw()})
 addEventListener('keydown',e=>{
   if(e.key==='Escape')clean(false)
   if(e.code==='Space'&&!/BUTTON|INPUT/.test(e.target.tagName)){e.preventDefault();id('play').click()}
   if(e.key.toLowerCase()==='w')id('grid').click()
   if(e.key.toLowerCase()==='h')clean(!hide)
   if(e.key.toLowerCase()==='r')id('home').click()
 })
 s.control.addEventListener('change',redraw)
 s.control.addEventListener('start',redraw)
 resize();tick();hint.hidden=true
 if(location.search.includes('qa')){
   window.inspect={s,tick,pick,setFrame,clean};window.ready=true
 }
}
init().catch(e=>{hint.textContent='无法打开低模，请用支持 WebGL 2 的 Chrome 或 Edge 浏览器。';console.error(e)})
