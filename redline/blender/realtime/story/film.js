import {typeset,stock} from './letters'
import {Glass} from './fracture'
import {projector} from './matte'
import {names,lang,marks,length,smooth,clamp} from '../viewer/cuts'
const id=k=>document.getElementById(k),all=k=>Array.from(document.querySelectorAll(k))
const root=document.body,screen=id('screen'),cuts=all('.shot'),range=id('seek'),drawer=id('drawer')
const q=new URLSearchParams(location.search)
const proof=q.has('proof'),pref=matchMedia('(prefers-reduced-motion: reduce)')
const reduce=()=>proof||pref.matches
if(proof)root.classList.add('snap')
const digits=n=>String(n).padStart(2,'0')
const copy=[
 '低机位跟进，车灯扫过片名。点击切换远光。',
 '车头冲向镜头。点击画面，在落点震裂屏幕。',
 '视线先转，肩颈跟上。点击切近眼神，再点退回。',
 '两侧手势切成双画面。点击重放一段指尖敲击。',
 '穿过方向盘看向仪表。点击切换座舱细节。',
 '尾灯留下长曝光。点击让车驶远，再次点击重播。'
]
const actions=['开远光','点击碎屏','眼神特写','轻敲门沿','切换机位','加速驶离']
const stills=['title','hit','stare','touch','dash','tail']
const parts=['中控台','仪表','挡杆','方向盘','踏板']
const videoInfo=[['drive.mp4',0,'.hero'],['eyes.mp4',2,'.actor'],['fingers.mp4',3,'.knockFilm'],['leave.mp4',5,'.rear']]
const paint=projector(),tracking={}
const v={},images={},ready=[]
typeset();stock()
const modelPath=location.pathname.includes('/art/storyboard/')?'../../models/b2/Tour.html':'../REDLINE-V4-Low/Tour.html'
function vantage(){
 const seat=['controls','controls','cabinet','grip','pedals'][current]
 const camera=['orbit-030','orbit-030',zoom?'eyes':'actor','ivory',seat,'orbit-150'][index]
 const frame=[131,84,131,163,131,180][index]
 id('orbit').href=modelPath+'#cam='+camera+'&frame='+frame
}
const glass=new Glass(id('fracture'),document.querySelector('[data-image=hit]'))
const set=(el,key,value)=>el.style.setProperty('--'+key,value)
const time=()=>performance.now()
let index=-1,head=0,target=0,auto=false,raf=0,prev=0,mode='select',current=0
let lights=false,zoom=false,closed=false,jump=null,impact=null,drag=null,depart=0
let mx=0,my=0,x=0,y=0,slate=false
function dataURL(key,src,mime='image/webp'){
 let a
 if(Uint8Array.fromBase64)a=Uint8Array.fromBase64(src)
 else{const raw=atob(src);a=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)a[i]=raw.charCodeAt(i)}
 return URL.createObjectURL(new Blob([a],{type:mime}))
}
function cards(){
 id('stops').innerHTML=names.map((name,i)=>'<button data-cut="'+i+'" aria-label="第 '+(i+1)+' 幕 '+name+'"><span>'+digits(i+1)+'</span>'+name+'</button>').join('')
 id('list').innerHTML=names.map((name,i)=>'<button data-cut="'+i+'"><span class="thumb"><img alt="" data-image="'+stills[i]+'"></span><span class="index"><b>'+digits(i+1)+'</b>'+name+' <small>'+lang[i].toUpperCase()+'</small></span><span class="desc">'+copy[i]+'</span></button>').join('')
 all('[data-cut]').forEach(btn=>btn.onclick=()=>{if(drawer.open)close();choose(+btn.dataset.cut)})
 const photos=JSON.parse(id('photos').textContent)
 tracking[0]=photos.light.title;tracking[5]=photos.light.tail
 id('photos').remove()
 for(const img of all('[data-image]')){
   const key=img.dataset.image
   if(!images[key])images[key]=dataURL(key,photos[key])
   img.src=images[key]
   if(img.closest('#screen'))ready.push(img.decode().catch(()=>null))
 }
 for(const [key,i,sel] of videoInfo){
   const reel=document.createElement('video')
   reel.muted=reel.defaultMuted=true;reel.playsInline=true;reel.preload='metadata'
   reel.disablePictureInPicture=true
   reel.src=dataURL(key,photos[key],'video/mp4')
   const hold=document.querySelector(sel)
   hold.append(reel)
   v[i]=reel
   reel.onplaying=()=>{if(index===i&&!slate&&!document.hidden)project(i);wakeup()}
   reel.onended=reel.onerror=()=>{if(i===2||reel.error)hold.classList.remove('running');wakeup()}
   reel.onseeked=()=>{if(index===i&&reel.dataset.live==='1')project(i)}
   reel.onloadedmetadata=()=>{if(index===i)wakeup()}
 }
 const traces=document.querySelector('.traces')
 for(let i=0;i<31;i++){
   const e=document.createElement('i')
   e.style.cssText='left:'+((17*i)%64-17)+'%;width:'+(38+(i*19)%63)+'%;height:'+(1+(i*11)%7)+'px;top:'+(35+(i*29)%189/4)+'%;opacity:'+(i%5===0?.86:.12+(37*i%11)*.035)
   traces.append(e)
 }
}
function project(i){
 const reel=v[i]
 if(!reel||reel.dataset.live!=='1'||reel.readyState<2||index!==i||slate||document.hidden)return
 const hold=reel.parentElement
 const sec=reel.currentTime
 if(i===3||paint(reel,sec)){
   hold.classList.add('running')
   if(tracking[i]){
     const points=tracking[i],p=points[Math.min(points.length-1,Math.round(sec*30))]
     const list=[hold.querySelector('.near'),hold.querySelector('.far')]
     list.forEach((el,k)=>{
        el.style.left=(p[2*k]*100)+'%';el.style.top=(p[2*k+1]*100)+'%'
        const gain=i===5?1-.55*sec/reel.duration:1-.14*sec/reel.duration
        el.style.scale=String(gain)
     })
   }
 }
}
function motion(i,u,playback){
 const reel=v[i]
 const a=i===0?.485:.416,b=i===0?.999:.909
 if(u<=a||reduce()||closed){
   if(reel.dataset.live==='1')held(i)
   return
 }
 if(!Number.isFinite(reel.duration))return
 const progress=clamp((u-a)/(b-a))
 const cursor=(reel.duration-.03334)*progress
 const rate=reel.duration/(length[i]*(b-a))
 const nowPlaying=playback||i===5&&depart
 if(nowPlaying&&progress<1){
    if(reel.dataset.live!=='1'||reel.paused){
      if(!reel.seeking&&Math.abs(reel.currentTime-cursor)>.04)reel.currentTime=cursor
      reel.playbackRate=depart?Math.min(3,rate*length[i]*(6-depart.from)/1.54):rate
      media(i,false)
    }else if(!reel.seeking&&Math.abs(reel.currentTime-cursor)>.18)reel.currentTime=cursor
 }else{
   if(!reel.paused)reel.pause()
   reel.dataset.live='1'
   if(!reel.seeking&&Math.abs(reel.currentTime-cursor)>.015)reel.currentTime=cursor
 }
 project(i)
}
function media(i,restart=true){
 const reel=v[i]
 if(!reel||reduce()||slate||document.hidden)return
 if(restart)reel.currentTime=0
 reel.dataset.live='1'
 reel.play().catch(()=>{if(reel.paused)reel.parentElement.classList.remove('running')})
}
function held(i){
 const reel=v[i]
 if(!reel)return
 reel.dataset.live='0'
 reel.pause()
 reel.parentElement.classList.remove('running')
 if(i===0||i===5)reel.parentElement.querySelectorAll('.lamp').forEach(el=>{el.style.left=el.style.top=el.style.scale=''})
}
function prompt(){
 let label=actions[index]
 if(index===0&&lights)label='关远光'
 if(index===2&&zoom)label='返回人像'
 vantage()
 if(closed)label='再看一次'
 if(label!==id('hint').textContent)id('hint').textContent=label
 screen.setAttribute('aria-label',label)
 id('play').setAttribute('aria-label',closed?'重播短片':auto?'暂停短片':'播放短片')
 id('play').querySelector('use').setAttribute('href',closed?'#reload':auto?'#stop':'#toggle')
 id('play').querySelector('span').textContent=closed?'重播':auto?'暂停':'播放'
 document.querySelector('.scroll span').textContent=closed?'反向回看':matchMedia('(pointer: coarse)').matches?'上滑推进':'滚动推进'
}
function setPart(n){
 if(index!==4)return
 current=n
 hideTarget()
 vantage()
 id('station').textContent=parts[n]
 cuts[4].dataset.part=String(n)
 all('#select button').forEach(btn=>btn.setAttribute('aria-pressed',String(+btn.dataset.part===n)))
}
function show(i,entry=true){
 if(index===i)return
 hideTarget()
 const old=index
 if(old>=0){
   held(old)
   cuts[old].classList.remove('active')
   if(old===1){glass.release();impact=null}
 }
 index=i;lights=zoom=false
 root.dataset.take=i
 const shot=cuts[i]
 shot.classList.add('active')
 if(!reduce()&&v[i+1]&&v[i+1].preload==='metadata')v[i+1].preload='auto'
 cuts[2].classList.remove('zoom')
 all('[data-cut]').forEach(btn=>{if(+btn.dataset.cut===i)btn.setAttribute('aria-current','step');else btn.removeAttribute('aria-current')})
 id('select').hidden=i!==4;id('interact').hidden=i===4
 if(i===4)setPart(0)
 if(i===1){
   glass.reset()
   if(reduce()||!entry||mode==='drag')glass.draw()
   else{
     impact={time:time(),entry:true}
     if(old===0){
       shot.animate([{filter:'brightness(1.68)'},{filter:'brightness(1)'}],{duration:192,easing:'ease-out'})
     }
   }
 }
 id('status').textContent=digits(i+1)+'  '+names[i]
 if(entry&&mode!=='drag'&&!reduce()){
    if(i===2||i===3)media(i)
    if(old>=0&&old!==1&&i!==1){
      const el=shot.querySelector('.title,.lookType,.tapType,.panel')
      el?.animate([{opacity:0,transform:'translateX('+(i>old?'9':'-10')+'vw)'},{opacity:1}],{duration:460,easing:'cubic-bezier(.16,.74,.23,1)'})
    }
 }
 prompt()
}
function render(p,t,entry=true){
 const i=Math.min(5,Math.floor(p)),u=p-i
 show(i,entry)
 const done=p>=6-.00001
 if(closed!==done){
   closed=done;root.classList.toggle('finished',closed)
   prompt()
 }
 range.value=String(Math.round(p*1000));range.setAttribute('aria-valuetext',digits(i+1)+' '+names[i]+' '+Math.round(u*100)+'%')
 set(id('scrub'),'scroll',(p/6).toFixed(5))
 const shot=cuts[i],beat=auto&&mode==='play',scrub=mode==='drag'
 // The cut holds are deliberate, e.g. a change of controls shouldn't
 // happen while the user is studying a selected gauge.
 const push=[smooth(.37,.999,u),smooth(.40,1,u),smooth(.16,.94,u)*.66,smooth(.071,1,u),smooth(.12,1,u)*.52,smooth(.33,.961,u)][i]
 set(shot,'push',reduce()?0:push)
 if(i===0||i===5)motion(i,u,beat)
 if(!reduce()&&scrub&&(i===2||i===3)){
   const r=v[i];r.dataset.live='1'
   r.pause()
   if(isFinite(r.duration)){
      const frame=clamp(u*(i===2?2.22:1.36))*r.duration
      if(Math.abs(r.currentTime-frame)>.022)r.currentTime=frame
   }
 }
 if(i===0){
    const level=lights?1:Math.min(.603,.317+smooth(.321,.832,u)*.285)
    set(shot,'lights',level)
 }
 if(i===1){
    if(scrub||!impact&&p>1.73)glass.draw(smooth(.02,.245,u),smooth(.76,1,u))
    else if(impact){
      const a=(t-impact.time)/1000
      if(a<0)return
      const base=impact.entry?.115:0,phase=Math.max(0,a-base)
      const jolt=Math.sin(phase*95)*Math.exp(-8*phase)
      set(shot,'jolt',jolt)
      glass.draw(smooth(.0,.145,phase),0,smooth(.015,.55,phase))
      if(phase>.55){impact=null;set(shot,'jolt',0);glass.draw()}
    }
 }
 if((i===2||i===3)&&!v[i].paused)project(i)
 if(i===2&&beat&&!pref.matches){
    const inEyes=u>.666&&u<.93
    if(zoom!==inEyes){zoom=inEyes;shot.classList.toggle('zoom',zoom);prompt()}
 }
 if(i===3){
   const reel=v[i],rt=reel.currentTime
   // Peaks are the actual contact frames in the approved 30 fps take.
   const hits=[163,167,173,178,196,202,207,213]
   const taps=[0,1,2,3,2,1,2,3]
   let j=0
   all('#meter b').forEach((b,k)=>{
      let h=0
      if(!reduce())hits.forEach((f,n)=>{if(taps[n]===k)h+=Math.exp(-Math.pow(((f-150)/30-rt)/.083,2))})
      b.style.transform='scaleY('+(1+h*1.239)+')';j+=h
   })
   set(shot,'jolt',j*.36)
 }
 if(i===4&&(beat||scrub||mode==='wheel')){
    const select=u<.285?0:u<.53?1:u<.81?2:4
    if(select!==current)setPart(select)
 }
 if(i===5){
    const r=shot.querySelector('.traces')
    r.style.translate=(-14*push)+'% 0'
    r.style.opacity=closed?'.06':String(1-push*.81)
    shot.querySelector('.title').style.opacity=String(1-smooth(.646,.935,u))
    shot.querySelector('.rear').style.opacity=String(1-smooth(.78,.941,u))
 }
}
function wakeup(){
 if(!raf&&!slate&&!document.hidden)raf=requestAnimationFrame(tick)
}
function tick(t){
 raf=0
 if(slate||document.hidden)return
 if(prev&&t-prev<14.4){wakeup();return}
 const dt=Math.max(0,Math.min(.069,(t-(prev||t-16))/1000))
 prev=t
 if(auto){
   mode='play'
   const i=Math.min(5,Math.floor(head))
   head=target=Math.min(6,head+dt/length[i])
   if(head>=6)auto=false
 }else if(depart){
   head=target=Math.min(6,depart.from+(6-depart.from)*Math.min(1,Math.max(0,t-depart.time)/1540))
   if(head>=6)depart=0
 }else if(jump){
   if(t>=jump.at){
     head=target=jump.to
     jump=null
   }
 }else if(head!==target){
   head+= (target-head)*(reduce()?1:1-Math.exp(-14*dt))
   if(Math.abs(target-head)<.00045)head=target
 }
 const ease=reduce()?1:1-Math.exp(-8*dt)
 x+=(mx-x)*ease;y+=(my-y)*ease
 set(root,'px',x.toFixed(4));set(root,'py',y.toFixed(4))
 render(head,t)
 if(auto||jump||impact||depart||head!==target||(v[index]&&!v[index].paused)||Math.abs(x-mx)>.001||Math.abs(y-my)>.001)wakeup()
}
function halt(){
 const playing=auto
 jump=null;depart=0;auto=false;target=head
 if(playing)prompt()
}
function shutter(dir=1){
 if(reduce())return
 all('#shutter i').forEach((el,k)=>{
    el.getAnimations().forEach(a=>a.cancel())
    const start=dir===1?'left':'right',end=dir===1?'right':'left'
    el.animate([{transform:'scaleX(0)',transformOrigin:start},
       {offset:.42,transform:'scaleX(1)',transformOrigin:start},
       {offset:.56,transform:'scaleX(1)',transformOrigin:end},
       {transform:'scaleX(0)',transformOrigin:end}],
       {duration:353,delay:(dir===1?k:2-k)*22,easing:'cubic-bezier(.4,0,.65,1)'})
 })
}
function choose(i,pass=false){
 i=Math.min(5,Math.max(0,i))
 const changed=i!==index
 halt();mode='select'
 if(changed&&!reduce()&&!pass&&i!==1){
   shutter(i>index?1:-1)
   jump={at:time()+192,to:marks[i]}
 }else{
   if(!changed){zoom=false;lights=false;cuts[2].classList.remove('zoom');if(i===4)setPart(0);if(i===1)fracture();if(i===2||i===3)media(i)}
   head=target=marks[i];render(head,time(),!pass);prompt()
 }
 wakeup()
}
function play(){
 hideTarget();const was=auto
 halt()
 if(was){
   mode='stop'
   if(v[index])v[index].pause()
 }else{
   if(closed||head>5.95){head=target=0;render(head,time())}
   mode='play';auto=true
   if(index===2||index===3)media(index,v[index].ended)
 }
 prompt();wakeup()
}
function fracture(x=.439,y=.534){
 const xx=Math.max(.046,Math.min(.95,x)),yy=Math.max(.08,Math.min(.87,y))
 const key=130729+Math.round(xx*426)+Math.round(yy*394)
 glass.reset(xx,yy,key)
 if(reduce())glass.draw()
 else{
   impact={time:time(),entry:false}
   const flash=cuts[1]
   flash.animate([{filter:'brightness(1.9)'},{filter:'brightness(1)'}],{duration:230,easing:'ease-out'})
 }
}
// A projection into the master dash plate, independent of CSS cropping.
const stations=[
   {x:.238,y:.176,r:.15,id:3},
   {x:.618,y:.327,r:.169,id:1},
   {x:.495,y:.708,r:.147,id:2}
]
function hideTarget(){id('locator').hidden=true}
function detailAt(e,aim=false){
  if(index!==4||current!==0||auto||!e)return
  const rect=cuts[4].querySelector('.detail').getBoundingClientRect()
  const u=(e.clientX-rect.x)/rect.width,vv=(e.clientY-rect.y)/rect.height
  const item=stations.find(p=>Math.hypot(p.x-u,(p.y-vv)*.66)<p.r)
  if(aim){
    if(!item){hideTarget();return}
    const el=id('locator')
    el.style.left=Math.max(29,Math.min(innerWidth-117,rect.left+rect.width*item.x))+'px'
    el.style.top=Math.max(innerHeight*.183,Math.min(innerHeight*.813,rect.top+rect.height*item.y))+'px'
    el.firstChild.textContent=parts[item.id]
    el.hidden=false
  }
  return item?.id
}
function action(e){
 if(slate)return
 if(closed){play();return}
 halt();mode='action'
 switch(index){
 case 0:
   lights=!lights
   if(!reduce()&&lights)cuts[0].querySelectorAll('.lamp').forEach(el=>el.animate([{opacity:.18},{opacity:1,offset:.16},{opacity:.6,offset:.34},{opacity:1}],{duration:381,fill:'none'}))
   break
 case 1:
   if(e&&e.clientX!=null)fracture(e.clientX/innerWidth,e.clientY/innerHeight)
   else fracture()
   break
 case 2:
   zoom=!zoom;cuts[2].classList.toggle('zoom',zoom)
   if(zoom)held(2)
   break
 case 3:
   if(reduce()&&!proof){
     const clip=v[3];clip.dataset.live='1'
     clip.currentTime=0;clip.play().catch(()=>{})
   }else media(3)
   break
 case 4:setPart(detailAt(e)??(current===0?1:0));break
 case 5:
   if(reduce())head=target=6
   else depart={from:head,time:time()}
   break
 }
 prompt()
 render(head,time());wakeup()
}
function scrub(to){
 hideTarget();halt();mode='drag'
 head=target=Math.min(6,Math.max(0,to));impact=null
 render(head,time());wakeup()
}
function wheel(value){
 if(!value||slate)return
 hideTarget()
 const to=target
 halt();mode='wheel'
 target=Math.min(6,Math.max(0,to+value))
 if(target>5.965)target=6
 if(reduce())head=target
 wakeup()
}
function modal(){
 hideTarget();const was=auto
 halt();mode='stop'
 if(v[index])v[index].pause()
 id('drawer').dataset.playing=String(was)
 slate=true;id('chapters').setAttribute('aria-expanded','true')
 drawer.showModal();id('dismiss').focus({preventScroll:true})
}
function close(resume=false){
 if(drawer.open)drawer.close()
 id('chapters').setAttribute('aria-expanded','false')
 slate=false
 if(resume&&drawer.dataset.playing==='true')play()
 else{mode='select';wakeup()}
}
// After a fast swipe some touch devices suppress the following native
// click. Only handle a stationary, single-finger touch on a button. Leave
// links, sliders, scrolling the sheet, keyboard and assistive clicks native.
function buttonTaps(){
 let pending=null
 document.addEventListener('touchstart',e=>{
    const el=e.target.closest('button')
    pending=el&&e.touches.length===1?{el,x:e.touches[0].clientX,y:e.touches[0].clientY}:null
 },{passive:true})
 document.addEventListener('touchmove',e=>{
    if(pending&&(e.touches.length!==1||Math.hypot(e.touches[0].clientX-pending.x,e.touches[0].clientY-pending.y)>10))pending=null
 },{passive:true})
 document.addEventListener('touchcancel',()=>{pending=null},{passive:true})
 document.addEventListener('touchend',e=>{
    const tap=pending;pending=null
    if(!e.cancelable||e.touches.length||!tap||!tap.el.contains(e.target))return
    e.preventDefault()
    tap.el.click()
 },{passive:false})
}
function bind(){
 buttonTaps()
 id('home').onclick=()=>choose(0)
 id('play').onclick=play
 id('interact').onclick=()=>action()
 id('chapters').onclick=modal
 id('dismiss').onclick=()=>close(true)
 drawer.oncancel=e=>{e.preventDefault();close(true)}
 drawer.onclick=e=>{if(e.target===drawer)close(true)}
 all('#select button').forEach(el=>el.onclick=()=>{
   halt();mode='action';setPart(+el.dataset.part);wakeup()
 })
 range.oninput=()=>scrub(+range.value/1000)
 range.onchange=()=>{mode='hold';wakeup()}
 window.addEventListener('wheel',e=>{
   if(slate||e.ctrlKey||e.metaKey)return
   e.preventDefault()
   const value=Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY
   wheel(Math.max(-.5,Math.min(.5,value*(e.deltaMode===1?.095:e.deltaMode===2?.99:.00345))))
 },{passive:false})
 screen.addEventListener('pointerdown',e=>{
   if(!e.isPrimary||e.button!==0)return
   screen.setPointerCapture(e.pointerId)
   drag={x:e.clientX,y:e.clientY,to:head,shift:false,p:e.pointerId}
 })
 screen.addEventListener('pointermove',e=>{
   if(slate)return
   if(index===4&&e.pointerType==='mouse'&&!drag)detailAt(e,true)
   if(drag&&drag.p===e.pointerId){
      const dx=e.clientX-drag.x,dy=drag.y-e.clientY
      if(Math.max(Math.abs(dx),Math.abs(dy))>7)drag.shift=true
      if(drag.shift)scrub(drag.to+(Math.abs(dx)>Math.abs(dy)?dx/(innerWidth*.56):dy/(innerHeight*.57)))
   }else if(e.pointerType!=='touch'&&!reduce()){
     mx=e.clientX/innerWidth*2-1;my=e.clientY/innerHeight*2-1;wakeup()
   }
 })
 screen.addEventListener('pointerup',e=>{
    if(!drag||drag.p!==e.pointerId)return
    if(!drag.shift)action(e)
    else mode='hold'
    drag=null
 })
 screen.addEventListener('lostpointercapture',()=>{drag=null})
 screen.addEventListener('pointerleave',()=>{hideTarget();if(!drag){mx=my=0;wakeup()}})
 screen.addEventListener('click',e=>{if(e.detail===0)action()})
 window.addEventListener('keydown',e=>{
   if(slate||e.metaKey||e.ctrlKey||e.altKey)return
   const focus=e.target
   if(e.code==='Space'&&!focus.matches('button,a')){e.preventDefault();play();return}
   if(e.key==='Enter'&&focus===screen){e.preventDefault();action();return}
   if(focus===range&&['ArrowRight','ArrowLeft','ArrowDown','ArrowUp'].includes(e.key)){
       e.preventDefault();scrub(head+(['ArrowLeft','ArrowDown'].includes(e.key)?-.05:.05));return
   }
   if(/^[1-6]$/.test(e.key))choose(Number(e.key)-1)
   else if(['ArrowRight','ArrowDown','PageDown'].includes(e.key)){
     if(index===5)action();else choose(index+1)
   }else if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key))choose(closed?5:index-1)
   else if(e.key==='Home')choose(0)
   else if(e.key==='End')choose(5)
   else if(e.key==='Escape'){if(zoom)action();else choose(index)}
   else return
   e.preventDefault()
 })
 window.addEventListener('resize',()=>{
   mx=my=x=y=0;hideTarget()
   if(index===1){glass.reset(glass.x,glass.y,glass.seed);glass.draw()}
   wakeup()
 })
 document.addEventListener('visibilitychange',()=>{
   prev=0
   if(document.hidden){
     if(v[index])v[index].pause()
     if(raf)cancelAnimationFrame(raf)
     raf=0
   }else{if(auto&&(index===2||index===3)&&!v[index].ended)media(index,false);wakeup()}
 })
 pref.addEventListener('change',()=>{mx=my=0;held(index);wakeup()})
}
cards()
function enter(){
 if(reduce()||index!==0)return
 const slide={duration:1210,easing:'cubic-bezier(.14,.71,.16,1)'}
 cuts[0].querySelector('.title').animate([{opacity:.12,transform:'translateX(18vw)'},{opacity:1,transform:'none'}],{...slide,duration:860})
 cuts[0].querySelector('.hero').animate([
   {transform:'translate(56vw,-8vh) scale(.58)',filter:'blur(7px)',opacity:0},
   {opacity:1,offset:.29,filter:'blur(1px)'},
   {transform:'translate(-.9vw,.22vh) scale(1.016)',filter:'blur(0px)',offset:.77},
   {transform:'none'}],slide)
}
render(head,time(),false)
bind()
Promise.all(ready).then(()=>{
 const now=location.hash.match(/^#([1-6])$/)
 if(now)choose(Number(now[1])-1,true)
 else if(index===0)enter()
 if(index===1)glass.draw()
 window.filmReady=true
})
if(proof)window.review={
 choose:i=>choose(i,true),at:scrub,
 modal,close,
 action,part:setPart,
 info:()=>({index,head,auto,closed,zoom,lights,current,images:all('#screen img').filter(img=>img.naturalWidth).length})
}
