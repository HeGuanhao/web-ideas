import {boot} from './stage'
const aspect=innerWidth/innerHeight,canvas=document.getElementById('screen')
const p=new URLSearchParams(location.search)
boot(canvas,{eco:p.has('eco')}).then(stage=>{
  window.red=stage
  stage.resize(innerWidth,innerHeight,1.)
  window.paint=(shot,opts={})=>{
    if(typeof shot==='string'){
      const d=stage.data[shot]
      const a=d.aspect/aspect
      shot={...d,dx:d.dx*a,dy:d.dy}
    }
    stage.draw({shot,...opts})
    return {...stage.r.info.render}
  }
  window.paint(p.get('s')||'focus')
  window.ready=true
  console.log('ready',stage.device)
}).catch(e=>{console.error(e.stack)})
