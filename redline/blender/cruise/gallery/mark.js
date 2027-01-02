'use strict'
// All annotations live only in this tab. They are normalized to the
// original capture, so the same box works on both clay and colour.
window.setupMarks=function($,stop,describe){
  const mark=$('mark'), pane=$('render'), image=$('plane'), svg=$('marks')
  const bar=$('markbar'), state=$('paintStatus'), undo=$('undoMark'), copy=$('copyMark'), manual=$('markFallback')
  let boxes=[], mode=false, pen=null, message=0
  const set=(el,t)=>{if(el.textContent!==t)el.textContent=t}
  const local=ev=>{
    const p=image.getBoundingClientRect()
    const x=(ev.clientX-p.left)/p.width
    const y=(ev.clientY-p.top)/p.height
    const clip=v=>Math.min(1,Math.max(0,v))
    return {x:clip(x),y:clip(y),inside:x>=0&&y>=0&&x<=1&&y<=1}
  }
  function draw(){
    const now=describe()
    if(!now||!mode)return
    if(pen&&pen.id!==now.id)pen=null
    const {width:w,height:h}=image.getBoundingClientRect()
    if(w<=0||h<=0)return
    svg.setAttribute('viewBox','0 0 '+w+' '+h)
    svg.setAttribute('preserveAspectRatio','none')
    const marks=pen?[...boxes,pen]:boxes
    let html=''
    marks.forEach((b,i)=>{
      if(b.id!==now.id)return
      const x=Math.min(b.a.x,b.b.x)*w,y=Math.min(b.a.y,b.b.y)*h
      const width=Math.abs(b.a.x-b.b.x)*w,height=Math.abs(b.a.y-b.b.y)*h
      const bx=Math.max(12,Math.min(w-12,x+9)),by=y>=24?y-10:y+11
      html+='<rect x="'+x+'" y="'+y+'" width="'+width+'" height="'+height+'" fill="none" stroke="#ff455a" stroke-width="2.75" rx="2"/>'
      html+='<circle cx="'+bx+'" cy="'+by+'" r="9.75" fill="#d72040"/><text x="'+bx+'" y="'+(by+3.9)+'" text-anchor="middle" fill="white" style="font:700 11px Arial">'+(i+1)+'</text>'
    })
    svg.innerHTML=html
    undo.disabled=!boxes.some(b=>b.id===now.id)
    copy.disabled=!boxes.length
    if(!message)set(state,boxes.length?'共 '+boxes.length+' 处 · 刷新会清空':'在实渲上拖出红框')
  }
  function switchMode(m){
    stop()
    pen=null
    mode=m
    manual.hidden=true
    bar.hidden=!m
    svg.toggleAttribute('hidden',!m)
    $('stage').classList.toggle('marking',m)
    mark.setAttribute('aria-pressed',String(m))
    if(m)draw()
  }
  mark.onclick=()=>switchMode(!mode)
  $('finishMark').onclick=()=>switchMode(false)
  undo.onclick=()=>{
    const now=describe()
    const k=boxes.map(b=>b.id).lastIndexOf(now.id)
    if(k!==-1)boxes.splice(k,1)
    manual.hidden=true
    draw()
  }
  pane.addEventListener('pointerdown',ev=>{
    if(!mode||ev.button!==0||pen||!describe())return
    const a=local(ev)
    if(!a.inside)return
    ev.preventDefault()
    manual.hidden=true
    pane.setPointerCapture(ev.pointerId)
    pen={...describe(),pointer:ev.pointerId,a,b:a}
    draw()
  })
  pane.addEventListener('pointermove',ev=>{
    if(!pen||pen.pointer!==ev.pointerId)return
    pen.b=local(ev)
    draw()
  })
  pane.addEventListener('pointerup',ev=>{
    if(!pen||pen.pointer!==ev.pointerId)return
    pen.b=local(ev)
    const {width:w,height:h}=image.getBoundingClientRect()
    if(Math.abs(pen.b.x-pen.a.x)*w>=4&&Math.abs(pen.b.y-pen.a.y)*h>=4)boxes.push(pen)
    pen=null
    draw()
  })
  const cancel=()=>{if(pen){pen=null;draw()}}
  pane.addEventListener('pointercancel',cancel)
  pane.addEventListener('lostpointercapture',cancel)
  const percent=v=>(v*100).toFixed(1)+'%'
  const coord=(a,b,fn)=>'('+percent(fn(a.x,b.x))+', '+percent(fn(a.y,b.y))+')'
  copy.onclick=async()=>{
    const lines=boxes.map(({id,frame,mode,a,b},i)=>
      (i+1)+'. '+id+' · '+mode+' · F'+frame+'　'+coord(a,b,Math.min)+' 至 '+coord(a,b,Math.max))
    const text=['REDLINE · B　标注范围（以左上角为原点，按画面宽高计）',...lines].join('\n')
    try{
      await navigator.clipboard.writeText(text)
      set(state,'已复制 '+boxes.length+' 处')
      if(message)clearTimeout(message)
      message=setTimeout(()=>{message=0;draw()},1800)
    }catch{
      manual.hidden=false
      manual.value=text
      manual.focus()
      manual.select()
    }
  }
  return {draw,hide:()=>switchMode(false),get active(){return mode}}
}
