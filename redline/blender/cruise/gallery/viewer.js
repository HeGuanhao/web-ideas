'use strict';
(() => {
const $ = id => document.getElementById(id)
const info = window.PROOF
if(info.refit)$('refit').hidden=false
const shots = {
  door: ['全身', '车门侧全身', '背部靠住座椅，左腕落在门沿。右手扶方向盘，两脚分别接触休息板与油门。'],
  road: ['车窗', '车窗取景', '沿用第 49 帧，在原车玻璃与门板之间检查肩臂和手腕。上半车为单独试光布景。'],
  gaze: ['近景', '窗边近景', '保持人物的视线与头部姿态，单独检查银灰发丝、眼周和眼镜反射。'],
  wide: ['远景', '车窗侧远景', '用更宽的构图看方向盘、挡风玻璃与人物之间的位置关系。'],
  profile: ['正侧', '正侧面', '对照头、胸廓和骨盆的位置。方向盘下缘与裤腿留有间距，脚跟落在底板上。'],
  front: ['正面','正前方','从转向柱一侧检查肩宽、左右手落点和双膝间距。'],
  rear: ['斜后', '车门侧斜后方','这张保留靠背。切到「肩背」可以从同一位置查看肩胛和后腰。'],
  shoulders: ['肩背', '肩背与腰胯','与斜后方使用同一个镜头，隐藏靠背以查看肩线、腰背和坐垫。'],
  wheel: ['另一侧', '握盘侧全身','观察右肩前送、右肘微屈和膝盖与轮圈之间的空间。'],
  back: ['背面', '正后方','沿车身中轴查看左右支撑点的高度和头部转向。'],
  plan: ['俯视', '身体与座椅轴线','俯看两手、双膝和脚尖的位置。两侧肩膀随各自的支撑点自然错开。'],
  coach: ['半身', '车门侧半身','右手握盘，左臂放松。头和胸廓分担转动，目光保持在车门侧。'],
  sleeve: ['左臂', '肩线与肘弯','两条织带顺肩头转到上臂。肘窝内侧堆叠，外侧舒展。'],
  arms: ['右臂', '握盘侧肩臂','从另一边查看前伸的右臂、手肘的弯曲和胸前衣片。'],
  tap: ['搭腕', '腕部承托','门沿支撑前臂与手腕，掌根越过边缘，指尖自然垂落。此处展示静态手型。'],
  grip: ['握盘', '握持与指节','右手固定在木质轮圈上。查看皮手套的指节、拇指和袖口的过渡。'],
  pedals: ['踏板', '驾驶者脚位','从驾驶者方向看，左脚放在休息板上，右脚搭油门。离合和制动踏板留空。'],
  heels: ['脚跟', '鞋跟与底板','从侧面确认两个鞋跟落地，鞋底前部顺着踏板斜面抬起。'],
  look: ['眼神', '回眸近景','目光与头部朝向固定。所有坐姿视角共用这一帧，没有逐镜改变视线。'],
  jaw: ['颈部', '下颌与领口','查看下颌、颈侧、喉结与外翻领口的过渡。'],
  rest: ['站姿 B', '原始站姿 B','同一套骨架回到第 1 帧。关闭坐姿校形并隐藏座舱台，检查原始头身比。']
}
const all = Object.keys(shots).filter(k => info.stills[k])
const references=['door','profile','coach','pedals','road','gaze'].filter(k => info.refs[k] && all.includes(k))
const previous=['door','profile','coach','sleeve'].filter(k=>info.before?.[k]&&all.includes(k))
let source='concept'
const refs=()=>source==='concept'?references:previous
const count = info.orbit.length
const stage=$('stage'), picture=$('picture'), rig=$('rig'), render=$('render'), original=$('original'), reference=$('reference')
let mode='shots', key='door', look='color', index=0, bones=false, zoom=1, panX=0, panY=0
let drag=null, timer=0, pending=0, view=null, current='', lastGrid='', lastHint=''
const annotation=window.setupMarks($,()=>{stop()},()=>view&&({
  id:current.startsWith('orbit/')?'环看 '+view.azimuth+'°':shots[key][1],
  frame:view.frame,
  camera:view.camera,
  mode:current.startsWith('orbit/')?'环看':view.lightStudy?'试光':look==='clay'?'灰模':'材质'
}))
const mod=(n,len) => (n%len+len)%len
const clip=(v,lo,hi) => Math.min(hi,Math.max(lo,v))
const fmt=v=>String(v).padStart(2,'0')
const paths=(k,l)=>l+'/'+k+'.png'
const orbitSrc=j=>'orbit/'+String(j).padStart(3,'0')+'.jpg'
const label=k=>shots[k][1]
const keys=()=>mode==='compare'?refs():all
const set=(el,txt)=>{if(el.textContent!==txt)el.textContent=txt}
const pressed=(b,yes)=>{if(b.getAttribute('aria-pressed')!==String(yes))b.setAttribute('aria-pressed',String(yes))}
const closestIndex=az=>mod(Math.round(az*count/360),count)
function changeMode(next) {
  if(mode===next)return
  stop()
  if(next==='orbit'){
    if(!count)return
    index=closestIndex(info.stills[key].azimuth)
  }
  if(next==='compare'&&!refs().includes(key)){
    if(previous.includes(key))source='before'
    else if(references.includes(key))source='concept'
    else key='door'
  }
  mode=next
  reset();show()
}
function pick(k){
  if(!all.includes(k))return
  stop()
  key=k
  if(mode==='orbit')mode='shots'
  reset();show()
  if(stage.getBoundingClientRect().top<0)window.scrollTo({top:0,behavior:'instant'})
}
function setIndex(j){index=mod(j,count);show()}
function step(d){
  stop()
  if(mode==='orbit')setIndex(index+d)
  else {const ks=keys();pick(ks[mod(ks.indexOf(key)+d,ks.length)])}
}
function makeMenu(){
  const ks=keys()
  const sig=ks.join('-')
  if(sig!==lastGrid){
    lastGrid=sig
    $('grid').replaceChildren(...ks.map(k=>{
      const b=document.createElement('button')
      b.type='button'
      b.className='thumb';b.dataset.key=k
      b.title=label(k)
      const pic=document.createElement('span')
      pic.className='mini'
      const img=new Image()
      img.loading='lazy';img.decoding='async';img.src='mini/'+k+'.jpg'
      img.alt='';img.draggable=false
      pic.append(img)
      b.append(pic,document.createTextNode(shots[k][0]))
      b.onclick=()=>pick(k)
      return b
    }))
  }
  for(const b of $('grid').children)pressed(b,mode!=='orbit'&&b.dataset.key===key)
  set($('total'),fmt(ks.length))
  set($('menuName'),mode==='orbit'?'切换至定帧':'相机')
}
let overlay='rig'
function rulers(data) {
  const w=data.width,h=data.height,m=info.metrics[data.frame],s=w/Math.max(190,$('plane').clientWidth)
  const pos=Object.fromEntries(Object.entries(data.points).map(([k,p])=>[k,[w*p[0],h*p[1]]]))
  let out=''
  const dot=(p,color)=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+3.25*s+'" stroke="#211c20" stroke-width="1" fill="'+color+'"/>'
  const line=(a,b,color,thin=false)=>'<path d="M'+a.join(' ')+'L'+b.join(' ')+'" stroke="'+color+'" stroke-width="'+(thin?1.1:1.9)+'" '+(thin?'stroke-dasharray="3 3"':'')+'/>'
  const txt=(p,v,color)=>{
    const x=clip(p[0],35*s,w-35*s),y=clip(p[1],19*s,h-19*s)
    const result='<g transform="translate('+x+','+y+') scale('+s+')"><rect x="-32" y="-12" rx="4" width="64" height="24" fill="#161416ed"/><text x="0" y="4" text-anchor="middle" fill="'+color+'" style="font:600 12px Consolas,monospace">'+v+'</text></g>'
    return result
  }
  const dim=(a,b,side,num,color)=>{
    const [dx,dy]=[b[0]-a[0],b[1]-a[1]]
    const len=Math.hypot(dx,dy)||1
    const X=-dy/len*s*side,Y=dx/len*s*side
    const pa=[a[0]+X,a[1]+Y],pb=[b[0]+X,b[1]+Y]
    out+=line(a,pa,color,true)+line(b,pb,color,true)+line(pa,pb,color)
    out+=dot(a,color)+dot(b,color)
    out+=txt([(pa[0]+pb[0])/2,(pa[1]+pb[1])/2],(num/10).toFixed(1)+' cm',color)
  }
  const gold='#ffda92',red='#ff8181'
  out+=line(pos.armL,pos.armR,red,true)+line(pos.legL,pos.legR,red,true)
  out+=line(pos.foot,pos.chin,gold,true)+dot(pos.chin,gold)
  const headH=Math.hypot(pos.crown[0]-pos.foot[0],pos.crown[1]-pos.foot[1])/s
  const headX=(pos.crown[0]+pos.foot[0])/(2*s)
  // Put the label outside the silhouette even when switching from a full-size
  // camera to the smaller portrait or orbit images.
  const free=headX>w/s*.45?1:-1
  dim(pos.crown,pos.foot,(.62*headH+35)*free,m.height,gold)
  dim(pos.shoulder,pos.hip,(.58*headH+27)*free,m.torso,red)
  rig.innerHTML=out
}
function drawBones(data){
  rig.hidden=!bones
  rig.toggleAttribute('hidden',!bones)
  if(!bones)return
  const w=data.width,h=data.height
  rig.setAttribute('viewBox','0 0 '+w+' '+h)
  if(overlay==='size'&&data.points&&data.camera!=='Study • plan')return rulers(data)
  let lines='',dots='',seen=new Set()
  for(const [n,ends] of Object.entries(data.axes)){
    const [a,b]=ends.map(v=>[v[0]*w,v[1]*h])
    const color=n.endsWith('.L')?'#ff625b':n.endsWith('.R')?'#ffd683':'#fff'
    const d='M'+a.join(' ')+'L'+b.join(' ')
    lines+='<path d="'+d+'" stroke="#211619cc" stroke-width="4.2"/><path d="'+d+'" stroke="'+color+'" stroke-width="2.35"/>'
    const r=clip(3.4*w/Math.max(190,$('plane').clientWidth),3,24)
    for(const p of [a,b]){
      const id=p.map(Math.round).join(',')
      if(seen.has(id))continue
      seen.add(id)
      dots+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+r+'" fill="'+color+'" stroke="#231619" stroke-width="1.45"/>'
    }
  }
  rig.innerHTML=lines+dots
}
function fit(){
  if(!view)return
  function size(pane,w,h) {
    const layer=pane.firstElementChild
    const f=Math.min(pane.clientWidth/w,pane.clientHeight/h)
    layer.style.width=w*f+'px'
    layer.style.height=h*f+'px'
  }
  size(render,view.width,view.height)
  if(mode==='compare'&&reference.naturalWidth) size(original,reference.naturalWidth/(key==='coach'&&source==='concept'?2:1),reference.naturalHeight)
  transform()
  drawBones(view)
}
function transform(){
  const layer=$('plane')
  const mx=Math.max(0,(layer.clientWidth*zoom-render.clientWidth)/2)
  const my=Math.max(0,(layer.clientHeight*zoom-render.clientHeight)/2)
  panX=clip(panX,-mx,mx);panY=clip(panY,-my,my)
  layer.style.transform='translate('+panX+'px,'+panY+'px) scale('+zoom+')'
  const ref=original.firstElementChild
  ref.style.transform='translate('+panX*ref.clientWidth/(layer.clientWidth||1)+'px,'+panY*ref.clientHeight/(layer.clientHeight||1)+'px) scale('+zoom+')'
  stage.classList.toggle('zoomed',zoom>1)
  annotation.draw()
  set($('ratio'),Math.round(zoom*100)+'%')
  $('minus').disabled=zoom<=1
  $('plus').disabled=zoom>=5
  const hint=zoom>1?'拖动查看细节　·　双击复位':mode==='compare'?'滚轮同步放大　·　双击复位':count?'拖动环看　·　滚轮缩放':'方向键换图　·　滚轮缩放'
  if(hint!==lastHint){lastHint=hint;set($('hint'),hint)}
}
function reset(){zoom=1;panX=panY=0;transform()}
function magnify(k,x=0,y=0){
  const next=clip(zoom*k,1,5)
  panX=x+(panX-x)*next/zoom
  panY=y+(panY-y)*next/zoom
  zoom=next
  transform()
}
function focusPoint(e){
  const rect=(e.target.closest('.pane')||render).getBoundingClientRect()
  return [e.clientX-rect.left-rect.width/2,e.clientY-rect.top-rect.height/2]
}
const cache=new Map()
function warm(j){
  if(!count)return
  const path=orbitSrc(mod(j,count))
  if(cache.has(path))return cache.get(path)
  const img=new Image()
  img.decoding='async'
  img.src=path
  cache.set(path,img)
  if(cache.size>16)cache.delete(cache.keys().next().value)
  return img
}
function activeShot(){
  const shot=info.stills[key]
  if(look!=='clay'||!shot.claySize||shot.lightStudy)return shot
  const [width,height]=shot.claySize
  const scale=(shot.width/shot.height)/(width/height)
  const shift=([x,y])=>[(x-.5)*scale+.5,y]
  const axes=Object.fromEntries(Object.entries(shot.axes).map(([key,pts])=>[key,pts.map(shift)]))
  const points=shot.points&&Object.fromEntries(Object.entries(shot.points).map(([key,p])=>[key,shift(p)]))
  return {...shot,axes,points,width,height}
}
function show(){
  const orbit=mode==='orbit',compare=mode==='compare'
  const data=orbit?info.orbit[index]:activeShot()
  const finish=data.lightStudy?'color':look
  const path=orbit?orbitSrc(index):paths(key,finish)
  document.body.dataset.view=mode
  $('scrub').hidden=!orbit
  $('hint').hidden=orbit
  $('angle').value=index
  $('angle').setAttribute('aria-valuetext',data.azimuth+' 度')
  $('look').hidden=orbit||!info.clay||!!data.lightStudy
  $('note').hidden=!bones
  const allowed=!!data.points&&['door','profile','front','rear','shoulders','wheel','back','rest'].includes(key)||orbit&&!!data.points
  $('overlayModes').hidden=!allowed
  if(!allowed||compare)overlay='rig'
  if(bones)legend(data)
  set($('take'),key==='rest'&&!orbit?'STANDING   /   B':'CRUISE   /   B')
  set($('frameId'),'F '+String(data.frame).padStart(3,'0'))
  set($('title'),orbit?'环绕查看':label(key))
  set($('desc'),orbit?'左右拖动切换角度。人物、手脚支撑点和目光都固定在第 49 帧。':shots[key][2])
  for(const b of document.querySelectorAll('[data-mode]'))pressed(b,mode===b.dataset.mode)
  for(const b of document.querySelectorAll('[data-look]'))pressed(b,look===b.dataset.look)
  pressed($('bones'),bones)
  original.hidden=$('after').hidden=!compare
  if(compare){
    set($('after'),data.lightStudy?'Blender 试光':look==='color'?'Blender 渲染':'Blender 灰模')
    original.classList.toggle('crop',key==='coach'&&source==='concept')
    const url=(source==='concept'?info.refs:info.before)[key]
    for(const opt of document.querySelectorAll('[data-source]')){
      opt.hidden=opt.dataset.source==='before'&&!previous.length
      pressed(opt,opt.dataset.source===source)
    }
    if(reference.getAttribute('src')!==url)reference.src=url
    reference.alt=source==='concept'?'参考效果图':'本轮调整前的 Blender 渲染'
  }
  if(!orbit||!view||!current.startsWith('orbit/'))makeMenu()
  const token=++pending
  function commit(){
    if(token!==pending)return
    $('failed').hidden=true
    view=data;current=path
    if(picture.getAttribute('src')!==path)picture.src=path
    picture.alt=orbit?'第 49 帧 · '+data.azimuth+'°':label(key)
    $('open').href=path
    set($('position'),orbit?String(data.azimuth).padStart(3,'0')+'°':fmt(keys().indexOf(key)+1)+' / '+fmt(keys().length))
    fit()
  }
  if(orbit){
    const img=warm(index)
    if(img.complete&&img.naturalWidth)commit()
    else img.decode().then(commit).catch(()=>{if(token===pending){stop();$('failed').hidden=false}})
    for(const d of [-1,1,2,-2])warm(index+d)
  } else commit()
}
function stop(){
  if(timer)clearInterval(timer)
  timer=0
  $('play').setAttribute('aria-label','自动环看')
  $('play').title='自动环看'
  $('play').firstElementChild.innerHTML='<use href="#playicon"/>'
}
function toggle(){
  if(timer)return stop()
  annotation.hide()
  $('play').setAttribute('aria-label','暂停环看')
  $('play').title='暂停环看'
  $('play').firstElementChild.innerHTML='<use href="#pauseicon"/>'
  timer=setInterval(()=>{if(view===info.orbit[index])setIndex(index+1)},Math.max(65,10800/count))
}
function home(){
  stop();reset()
  if(mode==='orbit')setIndex(closestIndex(55))
}
function screen(){
  if(!document.fullscreenEnabled)return
  const p=document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
  p.catch(()=>{})
}
for(const b of document.querySelectorAll('[data-source]'))b.onclick=()=>{
  source=b.dataset.source
  if(!refs().includes(key))key='door'
  reset();show()
}
$('full').hidden=!document.fullscreenEnabled
$('full').onclick=screen
$('angle').max=count-1
$('angle').oninput=e=>{stop();setIndex(+e.target.value)}
$('play').onclick=toggle
$('bones').onclick=()=>{
  bones=!bones
  if(bones)document.querySelector('aside').scrollTop=0
  show()
}
$('prevBtn').onclick=()=>step(-1)
$('nextBtn').onclick=()=>step(1)
$('plus').onclick=()=>magnify(1.32)
$('minus').onclick=()=>magnify(1/1.32)
$('home').onclick=home
$('ratio').onclick=reset
for(const b of document.querySelectorAll('[data-mode]')){
  if(b.dataset.mode==='orbit'&&!count)b.disabled=true
  b.onclick=()=>changeMode(b.dataset.mode)
}
for(const b of document.querySelectorAll('[data-look]'))b.onclick=()=>{look=b.dataset.look;show()}
picture.onerror=reference.onerror=()=>{$('failed').hidden=false}
reference.onload=fit
stage.addEventListener('wheel',e=>{
  e.preventDefault()
  magnify(Math.exp(clip(-e.deltaY*(e.deltaMode===1?12:1)*.0016,-.5,.5)),...focusPoint(e))
},{passive:false})
stage.ondblclick=e=>{if(!annotation.active&&!e.target.closest('button,textarea,#markbar'))zoom>1?reset():magnify(2,...focusPoint(e))}
const fingers=new Map()
let pinch=0
const span=()=>{const [a,b]=[...fingers.values()];return Math.hypot(a.x-b.x,a.y-b.y)}
stage.onpointerdown=e=>{
  if(e.button!==0||e.target.closest('button,textarea,#markbar')||annotation.active)return
  stop();stage.setPointerCapture(e.pointerId)
  stage.classList.add('dragging')
  fingers.set(e.pointerId,{x:e.clientX,y:e.clientY})
  drag={x:e.clientX,y:e.clientY,l:panX,t:panY,at:mode==='orbit'?index:closestIndex(view.azimuth)}
  if(fingers.size===2)pinch=span()
}
stage.onpointermove=e=>{
  if(!drag||!fingers.has(e.pointerId))return
  fingers.set(e.pointerId,{x:e.clientX,y:e.clientY})
  if(fingers.size===2){
    const d=span()
    if(pinch>2&&d>2)magnify(d/pinch)
    pinch=d
    return
  }
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y
  if(zoom>1){panX=drag.l+dx;panY=drag.t+dy;transform();return}
  if(mode==='compare'||!count||Math.abs(dx)<5&&mode!=='orbit')return
  if(mode!=='orbit')changeMode('orbit')
  const j=mod(drag.at-Math.round(dx*count/Math.max(410,stage.clientWidth*.86)),count)
  if(index!==j)setIndex(j)
}
stage.onlostpointercapture=stage.onpointerup=stage.onpointercancel=e=>{
  fingers.delete(e.pointerId)
  drag=null
  if(!fingers.size)stage.classList.remove('dragging')
}
window.addEventListener('keydown',e=>{
  if(e.target.tagName==='TEXTAREA')return
  if(annotation.active&&e.key==='Escape'){annotation.hide();return}
  if(annotation.active&&e.ctrlKey&&e.key==='z'){e.preventDefault();$('undoMark').click();return}
  if($('motion').open||e.altKey||e.ctrlKey||e.metaKey||e.target.tagName==='INPUT')return
  const action={ArrowLeft:()=>step(-1),ArrowRight:()=>step(1),b:()=>$('bones').click(),f:screen,'0':home,'+':()=>magnify(1.32),'-':()=>magnify(1/1.32),Escape:reset}[e.key]
  if(action){e.preventDefault();action()}
})
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()})
new ResizeObserver(fit).observe(render)
const mm=v=>Number(v).toFixed(1)+' mm'
function legend(data) {
  for (const b of document.querySelectorAll('[data-overlay]'))pressed(b,b.dataset.overlay===overlay)
  const span=overlay==='size'
  const m=info.metrics?.[data.frame]
  const list=span?[['头高（不计头发）',m.height],['两肩中点到两髋中点',m.torso]]:['上臂','前臂','大腿','小腿'].map((n,i)=>[n,info.lengths[i]])
  const html=list.map(([n,v])=>'<dt>'+n+'</dt><dd>'+mm(v)+'</dd>').join('')
  if($('metrics').innerHTML!==html)$('metrics').innerHTML=html
  set($('metricsTitle'),span?'头部与躯干':'骨段长度')
  set($('evidence'),span?'金色按头部自身的竖轴量到下巴。红色为肩、髋中点之间的直线。旋转时投影长度会变，标注取自三维坐标。':'红色为角色左侧，金色为右侧，白色为躯干和头颈。线段由 Blender 的真实关节位置投影。')
}
for(const b of document.querySelectorAll('[data-overlay]'))b.onclick=()=>{overlay=b.dataset.overlay;show()}
if(info.motion && info.steps){
  const modal=$('motion'), film=$('release')
  $('test').hidden=false
  film.src=info.motion
  const showTravel=t=>{
    const i=clip(Math.floor((t-.5)*6+.0001),0,info.steps.length-1)
    const [w,,l,r]=info.steps[i]
    for(const [el,v] of [['wristTravel',w],['footL',l],['footR',r]])set($(el),mm(v))
  }
  let cb=null
  function follow(_,meta){
    if(modal.open){
      showTravel(meta.mediaTime)
      cb=film.requestVideoFrameCallback(follow)
    }
  }
  if(!film.requestVideoFrameCallback)film.ontimeupdate=()=>showTravel(film.currentTime)
  film.onseeked=()=>showTravel(film.currentTime)
  $('test').onclick=()=>{
    stop()
    showTravel(0)
    modal.showModal()
    if(film.requestVideoFrameCallback)cb=film.requestVideoFrameCallback(follow)
    film.currentTime=0
    film.play().catch(()=>{})
  }
  $('closeTest').onclick=()=>modal.close()
  modal.onclose=()=>{
    if(cb!==null)film.cancelVideoFrameCallback(cb)
    cb=null
    film.pause()
  }
  modal.onclick=e=>{if(e.target===modal&&e.clientY<modal.getBoundingClientRect().top)modal.close()}
}
show()
})()
