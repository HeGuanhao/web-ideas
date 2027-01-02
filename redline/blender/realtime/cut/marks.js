// Use the printed star and registration stripes instead of a text cursor.
// One fixed layer, no particles or unbounded animation loop when the mouse rests.
export function marks(canvas,active){
  const node=document.createElement('div')
  node.id='registration'
  node.setAttribute('aria-hidden','true')
  node.innerHTML='<i></i><i></i><b></b>'
  document.getElementById('reel').append(node)
  let x=-1,y=-1,time=0,pulse=null,dismiss
  const dots=node.children
  function hide(){
    clearTimeout(dismiss)
    node.classList.remove('track')
    canvas.classList.remove('tracing')
  }
  function move(e){
    if(e.pointerType!=='mouse'||!active())return hide()
    const t=performance.now(),dx=e.clientX-x,dy=e.clientY-y
    const d=Math.hypot(dx,dy)
    const weight=Math.min(1,d/Math.max(1,t-time)*.55)
    const amount=t-time>170?0:weight*20
    clearTimeout(dismiss)
    dismiss=setTimeout(hide,1200)
    time=t;x=e.clientX;y=e.clientY
    canvas.classList.add('tracing')
    node.classList.add('track')
    node.style.transform='translate3d('+x+'px,'+y+'px,0)'
    for(let j=0;j<2;j++){
      const f=(j+1)*amount/Math.max(1,d)
      dots[j].style.transform='translate('+(-dx*f)+'px,'+(-dy*f)+'px) skewX(-20deg) scale('+(1-.22*j)+')'
      dots[j].style.opacity=amount/20
    }
  }
  canvas.addEventListener('pointermove',move)
  canvas.addEventListener('pointerleave',hide)
  canvas.addEventListener('pointerdown',e=>{
    if(!active()||e.button!==0||!e.isPrimary||e.pointerType==='touch')return
    move(e)
    pulse?.cancel()
    pulse=dots[2].animate([
      {transform:'rotate(-27deg) scale(.65)'},
      {transform:'rotate(15deg) scale(1.87)',offset:.25},
      {transform:'rotate(90deg) scale(1)'}
    ],{duration:373,easing:'cubic-bezier(.13,.68,.37,1)'})
  })
  window.addEventListener('blur',hide)
  return hide
}
