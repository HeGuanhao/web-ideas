// A single, reversible, 6-shot film. Coordinates in metres; one physical
// layout, one driver take. Do not duplicate the subject for the split shot.
export const names=['驶入','破镜','回眸','指间','换挡','驶离']
export const marks=[0,1.386,2.462,3.417,4.39,5.26]
export const length=[4.26,2.65,5.1,4.32,4.7,4.72]
export const cuts=['poster','burst','look','hand','cabin','exit']
export const lang=['Approach','Impact','Glance','Rhythm','Shift','Departure']
export const limits=[0,...length.map((_,i)=>length.slice(0,i+1).reduce((a,b)=>a+b))]
export const clamp=x=>Math.min(1,Math.max(0,x))
export function smooth(a,b,x){
 const t=clamp((x-a)/(b-a))
 return t*t*(3-2*t)
}
export const mix=(a,b,x)=>a+(b-a)*x
export const lerp=(a,b,t)=>a.map((x,i)=>mix(x,b[i],t))
const sq=a=>a*a,{sin,cos,PI,max,min,abs,exp}=Math
export function clock(t){
 const i=Math.max(0,Math.min(5,Math.floor(t)))
 return limits[i]+(t-i)*length[i]
}
export function seconds(s){
 const j=limits.findIndex(e=>s<e)
 if(j<0)return 6
 if(!j)return 0
 return j-1+(s-limits[j-1])/length[j-1]
}
export function lens(a,b,k){
 let v={}
 for(const key of ['fov','dx','dy','roll','zoom'])v[key]=mix(a[key]??(key==='zoom'?1:0),b[key]??(key==='zoom'?1:0),k)
 v.position=lerp(a.position,b.position,k)
 v.target=lerp(a.target,b.target,k)
 return v
}
function pose(position,target,fov,dx=0,dy=0,roll=0){return {position,target,fov,dx,dy,roll}}
export function frameAt(i,u){
 switch(i){
 case 0:return mix(61,79,u)
 case 1:return mix(79,93,u)
 case 2:return mix(93,161,smooth(.0,.89,u))
 case 3:return 155+62*u
 case 4:return 217+23*u
 default:return 240+13*u
 }
}
export function sample(data,t,fx){
 const i=Math.min(5,Math.floor(t)),u=t-i
 const {aspect:a,x=0,y=0,time=0,impulse=0,zoom=0,still=false,detail=0,offset=0}=fx
 const narrow=a<.935,ratio=Math.max(.53,Math.min(a,2.5))
 const wind=still?0:sin(time*.74)*.062
 const out={cue:cuts[i],time,frame:fx.frame??frameAt(i,u),ground:i<2||i===5,exposure:.69,sweep:x*.58+wind}
 let d
 if(i===0){
   // From a lit three-quarter view into the front axis. The wheels have
   // their own hubs and cover the same indicated travel as the carriage.
   const run=smooth(.03,1.13,u)
   const f=ratio<1.64?1.64/ratio:1.
   const start=pose([-7.11,1.91,-5.27],[.084,.656,-.204],2*Math.atan(.185*f)*180/PI,.006,.067)
   if(narrow)Object.assign(start,pose([-5.3,2.23,-6.9],[.095,.66,-.09],2*Math.atan(.244*.96/ratio)*180/PI,-.032,.081))
   const end=pose([-.48,1.01,-6.25],[.066,.57,-1.36],narrow?36.5:23.4,-.002,.031,-.018)
   d=lens(start,end,run)
   out.move=4.76*run
   out.exposure=.625;out.beam=1.24+impulse*3.6+u*1.25
   out.sweep+=run*1.03-.36
 }else if(i===1){
   const push=smooth(-.08,.43,u)
   const recoil=smooth(.367,.62,u)
   const chaos=smooth(.51,1.,u)
   const shake=sin((u-.321)*142.)*exp(-max(0,u-.321)*17.)*smooth(.317,.336,u)
   d=pose([mix(-.48,.042,push)-chaos*1.48,.925-.38*push+.26*chaos+shake*.046,
          mix(-6.25,-3.85,push)-recoil*.64+chaos*.57],[.066,.527,-1.68],narrow?45.+push*13.:23.4+push*7.7,
          .009*shake,.017-.023*recoil,.03*shake-.014-.074*push+.15*chaos)
   out.move=4.76+push*2.4+chaos*.684;out.sweep=push-.35
   out.beam=1.54+push*2.15;out.exposure=.73+max(0,shake)*.63
   out.hits=(u-.311)*.389
   out.point=fx.contact||[.52,.462]
   out.grain=.027
 }else if(i===2){
   const settle=smooth(.00,.42,u),float=smooth(.4,1.,u)
   const a1={...data.focus,dx:narrow?-.156:-.078,dy:narrow?.15:.005,zoom:narrow?1.13:.95}
   const tight={...data.actor,zoom:narrow?1.386:1.046,dx:narrow?-.037:-.168,dy:narrow?-.036:.068,roll:.014}
   d=lens(a1,tight,settle)
   d.position[0]+=.133*float;d.position[2]-=.162*float
   d=lens(d,{...data.eyes,dx:narrow?-.028:-.114,dy:.106,zoom:narrow?1.477:1.127},zoom)
   out.sweep=.7*settle-.46+x*.33+wind
   out.lowKey=.493;out.lightBand=.171+.058*x-.024*y-.09*zoom+.15*(settle-1)
   out.exposure=.925;out.focus=Math.hypot(...d.position.map((p,j)=>p-[-.365,1.29,.557][j]))
   out.range=.399
 }else if(i===3){
   const shift=smooth(.13,.91,u)
   d=lens({...data.knock,dy:-.017,dx:.008,roll:.013,zoom:1.04},{...data.index,roll:-.023,dy:.0,zoom:1.38},shift)
   if(!narrow)d.zoom*=1.28
   if(narrow)d.zoom*=.967
   const other={...data.grip,roll:.091,zoom:narrow?.92:1.55,dx:-.039,dy:-.011}
   out.duo={shot:other,at:narrow?.56:.601,top:narrow}
   out.lowKey=.254;out.lightBand=-.024;out.sweep=.42*x+.36-shift
   out.exposure=.85+impulse*.31
 }else if(i===4){
   const z=smooth(.16,.934,u)
   const shift=pose([.234,1.347,.614],[.079,.576,-.067],29.4,.02,.011,.092)
   const wheel=pose([.617,1.396,.536],[-.34,.896,-.066],36.5,-.012,.045,-.084)
   const gauge=pose([-.019,1.122,.362],[.057,.761,-.179],29.9,-.02,.04,-.065)
   const choices=[{...data.controls,zoom:narrow?1.33:1.04,roll:-.041},gauge,shift,wheel]
   d=lens(choices[0],shift,z*.766)
   if(detail)d=lens(d,choices[detail],zoom)
   d.position[0]+=.046*sin(u*3.1)
   if(narrow)d.zoom=(d.zoom||1.)*1.09
   out.lowKey=.286;out.lightBand=-.055+.09*x;out.sweep=x*.73+z*.99-.18
   out.exposure=.867;out.focus=Math.hypot(...d.position.map((p,j)=>p-d.target[j]))
   out.range=.71
 }else{
   const move=smooth(.241,1.,u)
   const dist=move*move
   const f=ratio<1.64?1.64/ratio:1.
   const base=pose([-5.64,1.592,6.44],[.11,.649,.198],2*Math.atan(.194*f)*180/PI,.037,.088,.0)
   const last=pose([-.95,.654,6.81],[.105,.631,.417],narrow?39.:17.9,.0,.012,.0)
   d=lens(base,last,smooth(0.,.82,u))
   out.dz=-dist*29.;out.move=7.84+dist*29.;out.sweep=.56-1.06*move+.31*x
   out.stop=1.67+1.97*smooth(0,.24,u)+impulse*2.42;out.exposure=.841
 }
 const f=clamp(.14*Math.hypot(...d.position.map((p,j)=>p-d.target[j])))
 d.position[0]+=f*x*.245;d.position[1]-=f*y*.213;d.position[2]-=f*x*.18
 out.shot=d
 return out
}
