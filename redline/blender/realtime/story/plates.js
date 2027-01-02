import {silver} from '../viewer/silk'
// These offline frames come from the approved B2 motion through the real-time
// low mesh. The interactive design study carries no 3D dependency at runtime.
import {boot} from '../viewer/stage'
import {sample,marks,lens,smooth} from '../viewer/cuts'
import {Vector3} from 'three'
const canvas=document.querySelector('#screen')

function pose(position,target,fov,dx=0,dy=0,roll=0){return {position,target,fov,dx,dy,roll}}
const def={
 title:[0,131],
 hit:[1,84],
 stare:[2,131],
 wink:[2,89],
 touch:[3,163],
 dash:[4,131],
 tail:[5,180],
 iris:[2,131],
 dial:[4,131],
 shift:[4,131],
 rim:[4,131],
 boot:[4,131],
}
async function assemble(){
 const stage=await boot(canvas)
 const table=stage.data
 silver(stage)
 window.drawPlate=({key,width,quality=.965,f=null,format='webp',phase=null})=>{
   const [i,frame]=def[key]||def.touch
   const w=width
   const h=Math.round(w*9/16)
   stage.resize(w,h,1)
   const state=sample(table,marks[i],{aspect:w/h,still:true})
   state.frame=f??frame
   state.hits=-1
   state.grain=.006
   const set=(shot,changes)=>Object.assign(state,{shot},changes)
   if(key==='title'){
     set(pose([-6.99,1.96,-5.29],[.036,.633,-.202],21.3,.0,.074),
       {exposure:.594,beam:1.42,sweep:-.21})
   }
   if(key==='hit'){
     set(pose([-.422,.811,-4.94],[.116,.681,-1.91],24.7,.047,.098,-.102),
       {beam:3.35,exposure:.617,sweep:-.25})
   }
   if(key==='stare'||key==='wink'){
     set({...table.actor,roll:.037,dx:-.169,dy:.029,zoom:.914},
       {sweep:.22,lightBand:.108,lowKey:.558,exposure:1.017,focus:1.797,range:.214})
   }
   if(key==='iris')set({...table.eyes,zoom:1.148,dy:.151,dx:-.011,roll:.015},
     {sweep:.31,lightBand:.023,lowKey:.525,exposure:.902,focus:1.514,range:.255})
   if(i===3){
     set({...table.knock,dx:-.002,dy:-.038,zoom:1.084,roll:.117},{duo:null,sweep:.195,exposure:.979,lowKey:.381,lightBand:-.057,focus:1.396,range:.287})
     if(key==='grip')set(pose([.344,1.271,.206],[-.247,1.115,-.011],18.13,.004,.002,-.123),{focus:.659,range:.218,exposure:1.194})
   }
   if(i===4){
     if(key==='dash')set({...table.controls,roll:-.081,zoom:1.08,dx:.022,dy:-.012},
       {exposure:.858,lowKey:.293,sweep:.43,focus:1.441,range:.56})
     if(key==='dial')set(pose([.156,1.063,.342],[.12,.762,-.183],25.63,.025,.03,.038),
       {exposure:.981,lowKey:.273,sweep:.31,focus:.626,range:.219})
     if(key==='shift')set(pose([.413,.955,.419],[.069,.606,.094],28.2,.022,.072,-.152),
       {exposure:.838,lowKey:.321,sweep:.512,focus:.536,range:.126})
     if(key==='rim')set(pose([.618,1.443,.476],[-.302,.913,-.065],31.3,-.02,.039,-.047),
       {exposure:.846,lowKey:.222,sweep:.193,focus:1.087,range:.341})
     if(key==='boot')set({...table.pedals,roll:.035},{exposure:.95,lowKey:.104,sweep:.12,range:0.})
   }
   if(key==='tail')set(pose([-5.92,1.63,6.18],[.184,.621,.179],21.384,.048,.084),
     {exposure:.79,sweep:.51,stop:4.19,move:.0,ground:true})
   if(phase!=null&&(key==='title'||key==='tail')){
     // The carriage keeps its own roll axes, shadows and the same support
     // points. A short travelling camera hands off to the front insert.
     const t=phase,road=key==='title',end=pose([-.731,.891,-5.86],[.12,.572,-1.36],22.51,.024,.051,-.069)
     const move=road?3.57*t*t:21.37*Math.pow(t,2.262)
     const pan=pose([-5.92,1.49,6.18],[.16,.713,-9.834],21.36,.05,.047,.012)
     state.shot=lens(state.shot,road?end:pan,road?smooth(-.002,1.221,t):Math.pow(t,2.18))
     state.move=move
     state.dz=road?0:-move
     state.frame=road?131+108*smooth(.04,1.,t):180+70*smooth(0,.73,t)
     state.grain=.001
     state.sweep+=t*(road?.46:-.56)
     state.beam=1.42+1.96*t
   }
   stage.draw(state)
   if(phase!=null){
     const xy=[]
     if(key==='title'||key==='tail'){
       const p=key==='title'?[[-.525,.575,-2.265],[.683,.575,-2.265]]:[[-.5326,.482,2.106],[.689,.482,2.106]]
       for(const xyz of p){
         const v=new Vector3(...xyz);v.z+=state.dz||0;v.project(stage.main)
         xy.push(+((v.x+1)*.5).toFixed(5),+((1-v.y)*.5).toFixed(5))
       }
     }
     return {xy,pixels:canvas.toDataURL('image/png').split(',')[1]}
   }
   return canvas.toDataURL('image/'+format,quality).split(',')[1]
 }
 window.ready=true
}
assemble().catch(e=>console.error(e.stack))
