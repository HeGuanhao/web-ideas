/* Local, frame-registered takes. Every video contains frames 61…252 at 30 fps. */
(() => {
'use strict'
const $ = selector => document.querySelector(selector)
const $$ = selector => Array.from(document.querySelectorAll(selector))
const { tracks, photos, metrics, impacts } = window.REDLINE_TAKE
const player = $('#player'), display = $('#screen'), v = $('#movie'), seek = $('#seek')
const strip = $('#lenses'), box = $('#large'), light = $('#lightbox')
const hold = $('#hold'), overlay = $('#overlay'), joints = $('#joints'), guide = window.REDLINE_MOTION || {}
if (tracks.length===1) {
  document.body.classList.add('single')
  $('aside').hidden=true
  $('.cues .subhead p').textContent='点选停在对应帧，可用左右键微调。'
  $('footer small').textContent='空格播放或暂停　← → 逐帧　G 关节　F 全屏'
} else if(tracks.length<7){
  strip.style.setProperty('grid-auto-rows','minmax(52px,88px)')
  strip.style.alignContent='start'
}
const first = 61, last = 252, fps = 30
const clamp = (x,l,h) => Math.min(h,Math.max(l,x))
const timeOf = f => (f-first+.12)/fps
const frameOf = t => clamp(first+Math.floor(t*fps+.0001),first,last)
const mark = f => 'F'+String(f).padStart(3,'0')
const params = new URLSearchParams(location.search)
const chapters = [[61,'看向前方'],[89,'第一次眨眼'],[131,'回眸定姿'],[163,'首轮敲指'],[202,'第二次眨眼'],[239,'回到前方']]
const events = [[61,'看向前方'],[84,'视线先行'],[87,'眨眼'],[94,'转头'],[101,'肩膀跟随'],[124,'回眸'],[135,'手腕内转'],[154,'抬指'],[163,'第一组敲指'],[184,'停顿'],[190,'第二组敲指'],[200,'眨眼'],[207,'收回视线'],[219,'腕部放松'],[234,'回到前方']]
let frame = clamp(Number(params.get('f')) || first,first,last)
let lens = -1, rate = 1, loading = false, playing = !params.has('f') && !matchMedia('(prefers-reduced-motion: reduce)').matches
let scrubbing = false, resumeScrub = false, photoIndex = 0, resumePicture = false, resumeVisibility = false
let sequence = 0, pending = 0, anim = 0
let scale = 1, dx = 0, dy = 0, pointer = null, moved = false
const button = (parent,cls,text,callback) => {
  const b = document.createElement('button')
  b.type = 'button'
  b.className = cls
  b.innerHTML = text
  b.addEventListener('click',callback)
  parent.appendChild(b)
  return b
}
function drawJoints() {
  if(overlay.hidden || loading || !v.videoWidth || lens<0)return
  const ctx=overlay.getContext('2d')
  const a=display.clientWidth,b=display.clientHeight
  if(!a||!b)return
  const r=Math.min(2,window.devicePixelRatio||1)
  if(overlay.width!==Math.round(r*a))overlay.width=Math.round(r*a)
  if(overlay.height!==Math.round(r*b))overlay.height=Math.round(r*b)
  ctx.setTransform(r,0,0,r,0,0)
  ctx.clearRect(0,0,a,b)
  const s=Math.min(a/v.videoWidth,b/v.videoHeight)
  const padX=(a-s*v.videoWidth)/2,padY=(b-s*v.videoHeight)/2
  const hit=impacts.find(([k])=>frame===k||frame===k+1)
  const which=hit?['小指','无名指','中指','食指'].indexOf(hit[1]):-1
  function lensLines(id,dx,dy,w,h) {
    const rows=guide[id]?.[frame-first]
    if(!rows)return
    ctx.save()
    ctx.translate(padX+s*dx,padY+s*dy)
    const width=w*s,height=h*s
    ctx.beginPath()
    ctx.rect(0,0,width,height)
    ctx.clip()
    const thin=width<460 ? .72 : 1
    ctx.lineCap='round';ctx.lineJoin='round'
    rows.forEach((row,n)=>{
      const finger=id==='tap'
      const active=finger ? n%4===which : n===2
      const color=active?'#ff595e':finger?'#eee2db':'#ffede4'
      const size=thin*(active?3.8:3)
      ctx.beginPath()
      row.forEach(([x,y],k)=>{
        if(k)ctx.lineTo(x*width,y*height)
        else ctx.moveTo(x*width,y*height)
      })
      ctx.lineWidth=thin*4
      ctx.strokeStyle='rgba(10,8,13,.46)';ctx.stroke()
      ctx.lineWidth=thin*(active?2.35:1.55)
      ctx.strokeStyle=color;ctx.stroke()
      row.forEach(([x,y],j)=>{
        ctx.beginPath()
        const tip=active&&finger&&j===row.length-1
        ctx.arc(x*width,y*height,tip?size*1.65:size,0,Math.PI*2)
        ctx.strokeStyle='#260f10';ctx.lineWidth=1.6
        ctx.stroke()
        ctx.fillStyle=tip?'#ff4146':color;ctx.fill()
      })
    })
    ctx.restore()
  }
  const id=tracks[lens].id
  if(id==='all'){
    lensLines('window',0,0,960,540)
    lensLines('portrait',964,0,676,540)
    lensLines('tap',0,574,960,480)
    lensLines('rig',964,562,676,504)
  }else lensLines(id,0,0,v.videoWidth,v.videoHeight)
}
joints.onclick=()=>{
  overlay.hidden=!overlay.hidden
  joints.setAttribute('aria-pressed',!overlay.hidden)
  joints.title=overlay.hidden?'显示关节参考（G）':'关闭关节参考（G）'
  drawJoints()
}
function renderFrame(f) {
  frame = clamp(Math.round(f), first, last)
  seek.value = frame
  seek.setAttribute('aria-valuetext','第 '+frame+' 帧')
  seek.style.setProperty('--pct',(100*(frame-first)/(last-first))+'%')
  drawJoints()
  $('#now').textContent = ((frame-first)/fps).toFixed(2)
  $('#stamp').textContent = mark(frame)
  const impact = impacts.find(([x]) => frame===x || frame===x+1)
  const phrase = events.filter(([x])=>x<=frame).slice(-1)[0][1]
  $('#state').textContent = impact ? phrase+'  ·  '+impact[1] : phrase
  $$('.moment').forEach(b => b.classList.toggle('current',Number(b.dataset.frame)===frame))
  $$('#notes button').forEach(b => b.classList.toggle('current',!!impact && Number(b.dataset.frame)===impact[0]))
}
function paintStatus() {
  $('#start use').setAttribute('href',playing?'#pause':'#play')
  $('#start').setAttribute('aria-label',playing?'暂停':'播放')
}
// Prefer the timestamp of the *presented* video frame. The audio/media clock
// can lead the compositor by a frame when decoding the two close-ups.
const perFrame = typeof v.requestVideoFrameCallback==='function'
function untick(){
  if(!anim)return
  if(perFrame)v.cancelVideoFrameCallback(anim)
  else cancelAnimationFrame(anim)
  anim=0
}
function tick(now, info) {
  anim=0
  if (!playing || loading || scrubbing) return
  if (!v.seeking && v.readyState>=2) {
    const current = frameOf(info ? info.mediaTime : v.currentTime)
    if (current!==frame) renderFrame(current)
  }
  anim = perFrame?v.requestVideoFrameCallback(tick):requestAnimationFrame(tick)
}
function setPlay(play) {
  playing=!!play
  paintStatus()
  untick()
  if (loading) return
  if (!play) {
    v.pause()
    if(!v.seeking && v.readyState>=2 && frameOf(v.currentTime)!==frame)v.currentTime=timeOf(frame)
    return
  }
  v.playbackRate=rate
  const here=sequence
  v.play().then(()=>{
    if(playing && here===sequence){untick(); tick()}
  }).catch(e=>{
    if (e.name!=='AbortError' && here===sequence){playing=false;paintStatus()}
  })
}
function jump(f, pause=true) {
  if(pause) setPlay(false)
  renderFrame(f)
  if(!loading && v.readyState>=1)v.currentTime=timeOf(frame)
}
function zoom(to,x=0,y=0) {
  const previous=scale
  scale=clamp(to,1,4)
  dx=x-(x-dx)*scale/previous
  dy=y-(y-dy)*scale/previous
  const a=display.clientWidth,b=display.clientHeight
  const fit=Math.min(a/(v.videoWidth||a),b/(v.videoHeight||b))
  const rx=Math.max(0,(scale*(v.videoWidth||a)*fit-a)/2)
  const ry=Math.max(0,(scale*(v.videoHeight||b)*fit-b)/2)
  dx=clamp(dx,-rx,rx);dy=clamp(dy,-ry,ry)
  if (scale===1) dx=dy=0
  v.style.transform='translate('+dx+'px,'+dy+'px) scale('+scale+')'
  overlay.style.transform=v.style.transform
  drawJoints()
  $('#reset').hidden=scale===1
  display.classList.toggle('enlarged',scale>1)
  $('#zoom').setAttribute('aria-label',scale===1?'放大画面':'复位画面')
}
function choose(i) {
  if(i<0 || i>=tracks.length || i===lens)return
  const tag=++sequence, t=tracks[i]
  untick()
  const initial=lens<0
  // Keep the previous shot visible until the selected frame has decoded.
  // This avoids flashing the poster at a different pose or a black screen.
  if(!initial && !loading && !v.seeking && v.readyState>=2 && v.videoWidth){
    hold.width=v.videoWidth;hold.height=v.videoHeight
    hold.getContext('2d').drawImage(v,0,0)
    hold.style.transform=v.style.transform
    hold.hidden=false
  }
  lens=i; loading=true
  if(!overlay.hidden)overlay.getContext('2d').clearRect(0,0,overlay.width,overlay.height)
  v.pause()
  zoom(1)
  clearTimeout(pending)
  $('#loading').hidden=true
  $('#loading').textContent='正在载入镜头'
  pending=setTimeout(()=>{if(loading)$('#loading').hidden=false},450)
  $('#save').href=t.video
  $('#save').download='REDLINE-B2-'+t.id+'.mp4'
  v.setAttribute('aria-label',t.name)
  v.poster=initial?t.thumb:''
  $$('.lens').forEach((b,j)=>b.setAttribute('aria-pressed',j===lens))
  const tile=strip.children[i]
  if(strip.scrollWidth>strip.clientWidth+5){
    const a=tile.getBoundingClientRect(),b=strip.getBoundingClientRect()
    if(a.right>b.right || a.left<b.left)strip.scrollLeft+=a.left-b.left-(b.width-a.width)/2
  }
  $('#lensCount').textContent='0'+(i+1)+' / 0'+tracks.length
  v.onloadedmetadata=()=>{
    if(tag!==sequence)return
    v.currentTime=timeOf(frame)
    v.playbackRate=rate
  }
  v.oncanplay=v.onseeked=()=>{
    if(tag!==sequence || !loading || v.seeking || v.readyState<2)return
    clearTimeout(pending)
    if(Math.abs(v.currentTime-timeOf(frame))>.017){
      v.currentTime=timeOf(frame)
      return
    }
    loading=false
    hold.hidden=true
    $('#loading').hidden=true
    drawJoints()
    setPlay(playing)
  }
  v.onerror=()=>{
    if(tag!==sequence)return
    clearTimeout(pending)
    playing=false
    loading=false
    hold.hidden=true
    paintStatus()
    $('#loading').hidden=false
    $('#loading').textContent='这个镜头没有载入。请先完整解压文件夹，或直接打开 media 目录的视频。'
  }
  v.src=t.video
  v.load()
}
function showPhoto(i) {
  photoIndex=(i+photos.length)%photos.length
  const p=photos[photoIndex]
  light.classList.remove('native')
  $('#fullImage').src=p.url
  $('#fullImage').alt=p.name
  $('#photo').href=p.url
  $('#stillHead strong').textContent=p.name+'  ·  '+mark(p.f)
  light.scrollTop=0; light.scrollLeft=0
}
tracks.forEach((t,i)=>{
  const b=button(strip,'lens','<img src="'+t.thumb+'" alt=""><span><strong>'+t.name+'</strong><small>'+t.info+'</small></span>',()=>choose(i))
  b.title=String(i+1)+'  '+t.name
})
function cue(group,item) {
  const [f,label]=item
  const event=group==='#moments'
  const b=button($(group),event?'moment':'note','<span class="index">'+mark(f)+'</span>'+label,()=>jump(f))
  b.dataset.frame=String(f)
  const k=document.createElement('span')
  if(event)k.className='event'
  k.style.left=(100*(f-first)/(last-first))+'%'
  $('#markers').appendChild(k)
}
chapters.forEach(x=>cue('#moments',x))
impacts.forEach(x=>cue('#notes',x))
photos.forEach((p,i)=>{
  button($('#stills'),'still','<img loading="lazy" src="'+p.thumb+'" alt=""><span>'+p.name+'<span class="index">'+mark(p.f)+'</span></span>',()=>{
    resumePicture=playing
    setPlay(false)
    showPhoto(i)
    box.showModal()
    document.body.style.overflow='hidden'
  })
})
for (const [label,val] of metrics){
  const el=document.createElement('div')
  el.className='number'
  el.textContent=label
  const n=document.createElement('small')
  n.textContent=val;el.appendChild(n);$('#numbers').appendChild(el)
}
$('#start').onclick=()=>setPlay(!playing)
$('#back').onclick=()=>jump(frame===first?last:frame-1)
$('#forward').onclick=()=>jump(frame===last?first:frame+1)
$$('#speed button').forEach(b=>b.onclick=()=>{
  rate=Number(b.dataset.rate)
  v.playbackRate=rate
  $$('#speed button').forEach(k=>k.setAttribute('aria-pressed',b===k))
})
seek.onpointerdown=e=>{
  resumeScrub=playing
  scrubbing=true;setPlay(false)
  seek.setPointerCapture(e.pointerId)
}
seek.oninput=()=>jump(Number(seek.value))
seek.onlostpointercapture=()=>{scrubbing=false;if(resumeScrub)setPlay(true)}
$('#zoom').onclick=()=>zoom(scale===1?2:1)
$('#reset').onclick=()=>zoom(1)
display.onwheel=e=>{
  if (e.ctrlKey || e.metaKey)return
  e.preventDefault()
  const rect=display.getBoundingClientRect()
  zoom(scale*Math.exp(-e.deltaY*.0014),e.clientX-rect.left-rect.width*.5,e.clientY-rect.top-rect.height*.5)
}
display.onpointerdown=e=>{
  if (e.target.closest('button') || e.button!==0)return
  moved=false
  if(scale===1)return
  pointer={id:e.pointerId,x:e.clientX,y:e.clientY,dx,dy}
  display.classList.add('drag')
  display.setPointerCapture(e.pointerId)
}
display.onpointermove=e=>{
  if(!pointer || pointer.id!==e.pointerId)return
  const u=e.clientX-pointer.x, t=e.clientY-pointer.y
  if (Math.abs(u)+Math.abs(t)>3)moved=true
  dx=pointer.dx+u;dy=pointer.dy+t;zoom(scale)
}
display.onlostpointercapture=()=>{pointer=null;display.classList.remove('drag')}
let click
display.onclick=e=>{
  if(e.target.closest('button') || moved)return
  clearTimeout(click)
  click=setTimeout(()=>setPlay(!playing),182)
}
display.ondblclick=e=>{
  if(e.target.closest('button'))return
  clearTimeout(click)
  const rect=display.getBoundingClientRect()
  zoom(scale===1?2.3:1,e.clientX-rect.left-rect.width*.5,e.clientY-rect.top-rect.height*.5)
}
$('#fullscreen').onclick=async()=>{
  if(document.fullscreenElement)await document.exitFullscreen()
  else if(player.requestFullscreen)await player.requestFullscreen()
  else if(v.webkitEnterFullscreen)v.webkitEnterFullscreen()
}
document.onfullscreenchange=()=>{
  $('#fullscreen use').setAttribute('href',document.fullscreenElement?'#fit':'#full')
  zoom(1)
}
window.onresize=()=>zoom(scale)
$('#exit').onclick=()=>box.close()
$('#leftPic').onclick=()=>showPhoto(photoIndex-1)
$('#rightPic').onclick=()=>showPhoto(photoIndex+1)
$('#fullImage').onclick=e=>{
  const r=e.target.getBoundingClientRect()
  const a=(e.clientX-r.left)/r.width,b=(e.clientY-r.top)/r.height
  if(light.classList.toggle('native')){
    light.scrollLeft=a*e.target.naturalWidth-light.clientWidth/2
    light.scrollTop=b*e.target.naturalHeight-light.clientHeight/2
  }
}
box.onclose=()=>{document.body.style.overflow='';if(resumePicture)setPlay(true)}
document.onkeydown=e=>{
  if (e.metaKey || e.ctrlKey || e.altKey)return
  if (box.open){
    if(e.key==='ArrowLeft')showPhoto(photoIndex-1)
    if(e.key==='ArrowRight')showPhoto(photoIndex+1)
    return
  }
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
    e.preventDefault()
    const step=(e.key==='ArrowLeft'?-1:1)*(e.shiftKey?5:1)
    jump(first+(frame-first+step+(last-first+1))%(last-first+1))
  }else if(e.code==='Space'){
    e.preventDefault()
    if(!e.repeat)setPlay(!playing)
  }else if(e.key.toLowerCase()==='f')$('#fullscreen').click()
  else if(e.key.toLowerCase()==='g')joints.click()
  else if(e.key==='Escape')zoom(1)
  else if(/^[1-9]$/.test(e.key))choose(Number(e.key)-1)
}
document.onvisibilitychange=()=>{
  if(document.hidden){resumeVisibility=playing;setPlay(false)}
  else if(resumeVisibility)setPlay(true)
}
renderFrame(frame);paintStatus()
choose(Math.max(0,tracks.findIndex(t=>t.id===params.get('view'))))
})()
