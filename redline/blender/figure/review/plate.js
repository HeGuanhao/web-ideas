(() => {
  'use strict'
  const byId = id => document.getElementById(id)
  const {src,items,orbit,car,chest,hands} = JSON.parse(byId('plates').textContent)
  byId('plates').remove()
  const board=byId('board'), stage=byId('stage'), split=byId('split')
  const groups=byId('groups'), takes=byId('takes'), dial=byId('dial')
  const before=byId('before'), ref=byId('ref'), help=byId('help')
  const clamp=(x,lo,hi)=>Math.max(lo,Math.min(x,hi))
  const frameURL=key=>'data:image/webp;base64,'+src[key][2]
  // Crop the approved turnaround in scene millimetres, with one scale
  // for every view. Only the 0 / 90 / 180 degree views have art plates.
  // The anchors follow the orthographic cameras in propose.py.
  const angleKeys={
    facing0:[318,788,433],facing90:[779,788,433],facing180:[1230,788,433],
    line0:[318,805,816],line90:[779,805,816],line180:[1230,805,816],
    jacket0:[318,704,390],jacket90:[769,704,390],jacket180:[1230,704,390],
    rise0:[318,437,818],knee0:[318,502,1187],knee180:[1230,502,1187],
    hem0:[318,527,1636],hem90:[781.5,527,1636]
  }
  const readyArt=key=>!!angleKeys[key]&&!!src.drawing
  const oldKey=key=>'old_'+key
  let group=0, current=0, frames=[], options=[], active=null, fraction=.5, viewing=false
  let width=1,height=1,zoom=1,cx=0,cy=0,ox=0,oy=0
  let spinning=false, index=0, playing=false, moveTime=0, animation=0, seq=0
  const images=new Map(),pointers=new Map()
  if(hands){
    document.title='REDLINE · 车手 B · 拇指与手套'
    byId('category').textContent='V2　/　手部微调'
    byId('help-title').textContent='查看拇指轮廓'
    byId('help-body').textContent='从手背、侧面和掌心观察拇指的粗细变化。点「对照上一版」，拖动红线查看同一位置的轮廓。'
    byId('help-note').textContent='特写来自两版站姿高模。取景时隐藏了腿和远侧手臂。'
    const notes=help.querySelectorAll('dd')
    notes[0].textContent='切换机位'
    notes[4].textContent='临时显示上一版'
    byId('rakeNote').textContent='同角度切换棚光与侧光'
  }
  if(chest){
    document.title='REDLINE · 车手 B · 上胸调整'
    byId('category').textContent='V2　/　上胸调整'
    byId('help-title').textContent='比较夹克前胸的轮廓'
    byId('help-body').textContent='选择侧面看上胸厚度，选择正面和斜前看布料从胸口过渡到袖窿的曲线。两版共用同一组相机。'
    byId('help-note').textContent='原稿按眼线和鞋底统一比例。正面、侧面和背面可对照原稿。部分机位提供侧光对照。'
    const notes=help.querySelectorAll('dd')
    notes[0].textContent='切换机位'
    notes[4].textContent='临时显示对照图'
  }
  if(car){
    document.title='REDLINE · 敞篷车 · 造型与材质'
    byId('subject').textContent='敞篷车'
    byId('kind').textContent='REDLINE　/　ROADSTER'
    byId('category').textContent='造型与材质'
    byId('help-title').textContent='查看车身与座舱'
    byId('help-body').textContent='图像取自 REDLINE 实时网页。外形可拖动分界线，比较同一镜头下的两版车身。'
    byId('help-note').textContent='本页保留网页中原有的驾驶员。新版站姿角色在单独的灰模审阅页中展示。'
    const notes=help.querySelectorAll('dd')
    notes[0].textContent='切换机位'
    notes[4].textContent='临时显示对照图'
    stage.ariaLabel='实时网页截图，滚轮缩放，拖动平移'
  }
  const rake=byId('rake'),lightKey=key=>'rake_'+key
  let oblique=false
  const pairedLighting=()=>frames.every(({key})=>!!src[oldKey(lightKey(key))])
  if(Object.keys(src).some(key=>key.startsWith('rake_')))byId('rakeKey').hidden=byId('rakeNote').hidden=false
  const press=(el,on)=>el.setAttribute('aria-pressed',String(!!on))
  const button=(el,label,action)=>{
    const b=document.createElement('button')
    b.type='button'
    b.textContent=label
    b.onclick=action
    el.append(b)
    return b
  }
  function makeLayer(variant=''){
    const container=document.createElement('div')
    container.className='layer'
    container.ariaHidden=variant?'true':'false'
    for(const frame of frames){
      const {key,title}=frame
      const cell=document.createElement('div')
      cell.className='cell'
      const img=document.createElement('img')
      img.draggable=false
      img.alt=variant?'':title
      if(variant==='ref'){
        const [origin,mm,line]=angleKeys[key]
        const mmH=mm*src[key][1]/src[key][0]
        const unit=1.985
        Object.assign(img.style,{
          width:src.drawing[0]*unit/mm*100+'%',
          left:(.5-origin*unit/mm)*100+'%',
          top:(.5-(line+83.16*unit)/mmH)*100+'%'
        })
        img.src=frameURL('drawing')
      }else img.src=frameURL(variant==='before'?oldKey(oblique?lightKey(key):key):oblique?lightKey(key):key)
      cell.append(img)
      container.append(cell)
    }
    board.append(container)
    return container
  }
  function drawSubject(){
    press(rake,oblique)
    rake.title=oblique?'恢复原棚光（L）':'保持机位，切换到侧光（L）'
    byId('name').textContent=items[group].name+'　/　'+options[current].title+(oblique?'　·　侧光':'')
    board.replaceChildren()
    makeLayer()
  }
  function relight(){
    if(spinning||rake.hidden)return
    if(active!=='before'||!pairedLighting())active=null
    viewing=false
    oblique=!oblique
    drawSubject()
    contrast()
  }
  function contrast(){
    board.lastChild?.classList.contains('comparison')&&board.lastChild.remove()
    press(before,active==='before')
    press(ref,active==='ref')
    split.hidden=!active
    if(active){
      makeLayer(active).classList.add('comparison')
      byId('ltag').textContent=active==='ref'?'原稿':'上一版'
      clip()
    }
    tip()
  }
  function compare(mode){
    if(spinning||byId(mode).hidden)return
    viewing=false
    if(oblique&&(mode!=='before'||!pairedLighting())){oblique=false;drawSubject()}
    active=mode===active?null:mode
    fraction=.5
    contrast()
  }
  function clip(){
    if(!active)return
    const target=board.querySelector('.comparison')
    if(!target)return
    const x=stage.clientWidth*fraction
    const amount=viewing?100:clamp((x-ox)/(width*zoom)*100,0,100)
    target.style.clipPath='inset(0 '+(100-amount)+'% 0 0)'
    split.style.left=x+'px'
    split.style.opacity=viewing?'0':'1'
    split.setAttribute('aria-valuenow',String(Math.round(fraction*100)))
  }
  function tip(){
    byId('hint').textContent=spinning?'拖动环视 · 滚轮缩放':active?'拖动红线 · 按住空格看左图':'滚轮缩放 · 双击看细节'
  }
  function transform(){
    const w=stage.clientWidth,h=stage.clientHeight
    const mx=Math.max(0,(width*zoom-w)*.5)
    const my=Math.max(0,(height*zoom-h)*.5)
    cx=clamp(cx,-mx,mx)
    cy=clamp(cy,-my,my)
    ox=(w-width*zoom)*.5+cx
    oy=(h-height*zoom)*.5+cy
    board.style.transform='translate3d('+ox+'px,'+oy+'px,0) scale('+zoom+')'
    board.style.setProperty('--rule',1/zoom+'px')
    guideZoom()
    clip()
  }
  function guideZoom(){
    byId('fit').textContent=Math.round(zoom*100)+'%'
    byId('zo').disabled=zoom<=1
    byId('zi').disabled=zoom>=9
    stage.style.cursor=zoom>1?'grab':spinning?'ew-resize':'zoom-in'
  }
  function layout(){
    if(!frames.length)return
    const [w,h]=src[frames[0].key],ratio=w*frames.length/h
    const W=stage.clientWidth,H=stage.clientHeight
    height=Math.min(H,W/ratio)
    width=height*ratio
    Object.assign(board.style,{width:width+'px',height:height+'px'})
    transform()
  }
  function zoomTo(z,x=stage.clientWidth*.5,y=stage.clientHeight*.5){
    const next=clamp(z,1,9)
    cx=(x-stage.clientWidth*.5)*(1-next/zoom)+cx*next/zoom
    cy=(y-stage.clientHeight*.5)*(1-next/zoom)+cy*next/zoom
    zoom=next
    transform()
  }
  function home(){
    zoom=1
    cx=cy=0
    transform()
  }
  function take(i,reset=true){
    if(spinning)return
    current=(i+options.length)%options.length
    frames=options[current].frames
    for (const [k,b] of [...takes.children].entries())press(b,k===current)
    before.hidden=!frames.every(({key})=>!!src[oldKey(key)])
    ref.hidden=!frames.every(({key})=>readyArt(key))
    rake.hidden=!frames.every(({key})=>!!src[lightKey(key)])
    if(rake.hidden||(active==='before'&&!pairedLighting()))oblique=false
    byId('toggle').hidden=before.hidden&&ref.hidden&&rake.hidden
    takes.children[current].scrollIntoView({block:'nearest',inline:'nearest'})
    if(active&&byId(active).hidden)active=null
    drawSubject()
    if(reset)home()
    layout()
    contrast()
  }
  function choose(i){
    setPlaying(false)
    spinning=i===items.length
    group=i
    oblique=false
    active=null
    viewing=false
    pointers.clear()
    takes.replaceChildren()
    dial.hidden=!spinning
    byId('az').hidden=!spinning
    takes.hidden=spinning
    for (const [k,b] of [...groups.children].entries())press(b,i===k)
    groups.children[i].scrollIntoView({block:'nearest',inline:'nearest'})
    if(spinning){
      frames=[{key:orbit[index],title:'环视'}]
      byId('toggle').hidden=true
      byId('name').textContent='全身　/　环视'
      board.replaceChildren()
      makeLayer()
      home()
      layout()
      contrast()
      showSpin(index)
      return
    }
    const list=items[i].group
    const studio=list.filter(o=>/^catalog(0|90|180)$/.test(o.key))
    options=list.filter(o=>studio.length!==3||!studio.includes(o)).map(o=>({title:o.title,frames:[o]}))
    if(studio.length===3)options.push({title:'棚拍三视图',frames:studio})
    const trio=list.filter(o=>readyArt(o.key)&&/^(facing|line)/.test(o.key))
    if(trio.length===3)options.unshift({title:'三视图',frames:trio})
    options.forEach((o,k)=>button(takes,o.title,()=>take(k)))
    take(trio.length===3&&innerWidth<630?1:0)
  }

  const spin=byId('spin')
  function preload(i){
    const k=(i+orbit.length)%orbit.length
    if(!images.has(k)){
      const img=new Image()
      img.src=frameURL(orbit[k])
      img.alt='环视'
      img.draggable=false
      images.set(k,img)
      if(images.size>10){
        const dist=j=>Math.min(Math.abs(k-j),orbit.length-Math.abs(k-j))
        const oldest=[...images.keys()].sort((a,b)=>dist(b)-dist(a))[0]
        images.delete(oldest)
      }
    }
    return images.get(k)
  }
  function showSpin(i){
    const turn=++seq
    index=(i+orbit.length)%orbit.length
    spin.value=index
    spin.style.setProperty('--f',index/(orbit.length-1)*100+'%')
    const az=index*360/orbit.length
    byId('az').textContent=Number(az.toFixed(2))+'°'
    spin.setAttribute('aria-valuetext',byId('az').textContent)
    const img=preload(index)
    const show=()=>{
      if(!spinning||turn!==seq)return
      board.querySelector('.cell').replaceChildren(img)
      frames[0].key=orbit[index]
    }
    if(img.complete)show()
    else img.addEventListener('load',show,{once:true})
    preload(index+1)
    preload(index-1)
  }
  function play(now){
    if(!playing)return
    if(now-moveTime>=9000/orbit.length){
      showSpin(index+1)
      moveTime=now
    }
    animation=requestAnimationFrame(play)
  }
  function setPlaying(on){
    playing=on&&spinning
    cancelAnimationFrame(animation)
    byId('playpath').setAttribute('d',playing?'M6 5h4v14H6zM14 5h4v14h-4z':'M7 4l12 8L7 20Z')
    press(byId('play'),playing)
    if(playing){moveTime=performance.now();animation=requestAnimationFrame(play)}
  }
  function move(step){
    setPlaying(false)
    if(spinning)showSpin(index+step)
    else take(current+step)
  }
  function point(e){
    const r=stage.getBoundingClientRect()
    return {x:e.clientX-r.left,y:e.clientY-r.top}
  }
  function dragSplit(e){
    fraction=clamp(point(e).x/stage.clientWidth,.018,.982)
    clip()
  }
  const gap=([a,b])=>Math.hypot(b.x-a.x,b.y-a.y)
  const mid=([a,b])=>({x:(a.x+b.x)*.5,y:(a.y+b.y)*.5})
  let single, lastTap=0, previous={x:0,y:0}
  stage.addEventListener('pointerdown',e=>{
    if(e.target.closest('button,.zoom')||e.button!==0)return
    setPlaying(false)
    if(e.target.closest('#split')){
      split.setPointerCapture(e.pointerId)
      split.focus({preventScroll:true})
      dragSplit(e)
      return
    }
    stage.focus({preventScroll:true})
    stage.setPointerCapture(e.pointerId)
    pointers.set(e.pointerId,point(e))
    const p=point(e)
    single={...p,cx,cy,first:index,dragged:pointers.size>1,at:performance.now()}
    stage.style.cursor=spinning&&zoom===1?'ew-resize':'grabbing'
  })
  stage.addEventListener('pointermove',e=>{
    if(split.hasPointerCapture(e.pointerId)){dragSplit(e);return}
    if(!pointers.has(e.pointerId))return
    const prev=[...pointers.values()]
    const p=point(e)
    pointers.set(e.pointerId,p)
    const all=[...pointers.values()]
    if(all.length===2){
      const a=mid(prev),b=mid(all)
      zoomTo(zoom*gap(all)/Math.max(1,gap(prev)),a.x,a.y)
      cx+=b.x-a.x
      cy+=b.y-a.y
      transform()
      return
    }
    if(all.length>1)return
    const dx=p.x-single.x,dy=p.y-single.y
    if(Math.hypot(dx,dy)>5)single.dragged=true
    if(spinning&&zoom===1){
      const i=(single.first+Math.round(dx/Math.min(900,stage.clientWidth)*orbit.length))%orbit.length
      if(i!==index)showSpin(i)
    }else if(zoom>1){
      cx=single.cx+dx
      cy=single.cy+dy
      transform()
    }
  })
  function finish(e){
    if(!pointers.has(e.pointerId))return
    pointers.delete(e.pointerId)
    if(pointers.size){
      single={...[...pointers.values()][0],cx,cy,first:index,dragged:true}
      return
    }
    guideZoom()
    if(e.type!=='pointerup')return
    const p=point(e)
    if(single.dragged){
      if(e.pointerType==='touch'&&!spinning&&zoom===1&&Math.abs(p.x-single.x)>65&&
         Math.abs(p.y-single.y)<.55*Math.abs(p.x-single.x))move(p.x<single.x?1:-1)
      lastTap=0
      return
    }
    const now=performance.now()
    if(now-lastTap<330&&Math.hypot(previous.x-p.x,previous.y-p.y)<28){
      zoomTo(zoom>1?1:2.5,p.x,p.y)
      lastTap=0
    }else{lastTap=now;previous=p}
  }
  for(const event of ['pointerup','pointercancel','lostpointercapture'])stage.addEventListener(event,finish)
  stage.addEventListener('wheel',e=>{
    e.preventDefault()
    const p=point(e)
    zoomTo(zoom*Math.exp(-clamp(e.deltaY*(e.deltaMode?20:1),-300,300)*.00153),p.x,p.y)
  },{passive:false})
  byId('zi').onclick=()=>zoomTo(zoom*1.35)
  byId('zo').onclick=()=>zoomTo(zoom/1.35)
  byId('fit').onclick=home
  rake.onclick=relight
  before.onclick=()=>compare('before')
  ref.onclick=()=>compare('ref')
  byId('guide').onclick=()=>{setPlaying(false);help.showModal()}
  byId('close').onclick=()=>help.close()
  help.onclick=e=>{if(e.target===help){
    const box=help.getBoundingClientRect()
    if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)help.close()
  }}
  const fs=byId('fs')
  if(!document.fullscreenEnabled)fs.hidden=true
  fs.onclick=async()=>{
    if(document.fullscreenElement)await document.exitFullscreen()
    else await document.documentElement.requestFullscreen()
  }
  document.addEventListener('fullscreenchange',()=>{
    fs.title=document.fullscreenElement?'退出全屏（F）':'全屏（F）'
    fs.ariaLabel=fs.title
  })
  spin.oninput=()=>{setPlaying(false);showSpin(+spin.value)}
  byId('play').onclick=()=>setPlaying(!playing)
  document.addEventListener('keydown',e=>{
    if(help.open||e.altKey||e.ctrlKey||e.metaKey)return
    const k=e.key
    if(k==='ArrowLeft'||k==='ArrowRight'){
      e.preventDefault()
      const delta=k==='ArrowLeft'?-1:1
      if(e.target===split&&active){
        fraction=clamp(fraction+delta*.025,.018,.982)
        clip()
      }else move(delta)
    }else if(k===' '&&(spinning||active)){
      e.preventDefault()
      if(!e.repeat&&spinning)setPlaying(!playing)
      if(active){viewing=true;clip()}
    }else if(k==='0')home()
    else if(k==='+'||k==='=')zoomTo(zoom*1.35)
    else if(k==='-')zoomTo(zoom/1.35)
    else if(k==='Escape'&&active)compare(active)
    else if(k.toLowerCase()==='l')relight()
    else if(k==='?')byId('guide').click()
    else if(k.toLowerCase()==='f'&&!fs.hidden)fs.click()
  })
  function release(){viewing=false;clip()}
  document.addEventListener('keyup',e=>{if(e.key===' ')release()})
  window.addEventListener('blur',()=>{setPlaying(false);release()})
  document.addEventListener('visibilitychange',()=>{if(document.hidden)setPlaying(false)})
  items.forEach((o,i)=>button(groups,o.name,()=>choose(i)))
  if(orbit.length){
    const b=button(groups,'环视',()=>choose(items.length))
    b.dataset.turn='1'
    b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 17c-5-.3-9-2.3-9-5s4.5-5 10-5 10 2.3 10 5c0 2.3-3.3 4.2-7 4.8M8 13.6 11.4 17 8 20.4"/></svg>360° 环视'
    spin.max=orbit.length-1
  }
  for(const row of [takes,groups]){
    row.addEventListener('wheel',e=>{
      if(row.scrollWidth<=row.clientWidth||Math.abs(e.deltaY)<=Math.abs(e.deltaX))return
      e.preventDefault()
      row.scrollLeft+=e.deltaY
    },{passive:false})
  }
  new ResizeObserver(layout).observe(stage)
  function openCamera(){
    const key=location.hash.slice(1)
    if(key==='spin'&&orbit.length)return choose(items.length)
    const index=items.findIndex(row=>row.group.some(o=>o.key===key))
    if(index<0)return choose(0)
    choose(index)
    const single=options.findIndex(o=>o.frames.length===1&&o.frames[0].key===key)
    take(single<0?options.findIndex(o=>o.frames.some(f=>f.key===key)):single)
  }
  window.addEventListener('hashchange',openCamera)
  openCamera()
})()
