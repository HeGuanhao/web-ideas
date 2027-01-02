import {smooth as ease} from '../viewer/cuts'
import {Quaternion,Vector3} from 'three'
const {sin,cos,PI}=Math
// B2 at 30 fps. Separate the eyelid excursion from the long sampled turn.
// A scroll that stops at f89 or f202 must not strand the driver mid-blink.
const windows=[[85,89,96],[198,202,209]]
const cycle=[1.42,5.26,10.52,10.92,15.37,19.04]
export function blinkTime(seconds,manual){
  if(manual>=0&&manual<.47)return manual
  const t=seconds%22.6
  for(const mark of cycle)if(t>=mark&&t<mark+.369)return t-mark
  return -1
}
const up=new Vector3(0,1,0),cross=new Vector3(1,0,0),forward=new Vector3(0,0,1)
const q=new Quaternion()
export function performer(engine,drive){
 const {names,clip}=engine
 const channels=[],taps=[]
 for(const track of clip.tracks){
   const [name,property]=track.name.split('.')
   // Only borrow the approved left finger tracks and glove correctives.
   // The face, torso turn and right grip stay on the scroll pose.
   if(property==='quaternion'&&/^(Little|Ring|Middle|Index)(MCP|PIP|DIP)L$/.test(name))
     taps.push({bone:names[name],sample:track.createInterpolant()})
   if(property!=='morphTargetInfluences')continue
   if(/^Driver_(glace|suede|gusset)$/.test(name)){
     const arr=names[name].morphTargetInfluences
     taps.push({arr,buffer:[...arr],sample:track.createInterpolant()})
   }
   if(!/^Driver_(complexion|iris|cornea|lashline|lashes(_\d+)?|lid|tear|brow)$/.test(name))continue
   const arr=names[name].morphTargetInfluences
   const sample=track.createInterpolant()
   const at=frame=>sample.evaluate((frame-61)/30).slice()
   const lids=windows.map(([a,m,b])=>{
      const lo=at(a),hi=at(b)
      const frames=[]
      for(let k=a;k<=b;k++){
        const w=(k-a)/(b-a)
        frames.push(at(k).map((n,i)=>n-(1-w)*lo[i]-w*hi[i]))
      }
      return {a,m,b,lo,hi,frames}
   })
   channels.push({name,arr,buffer:[...arr],lids,eye:/iris|cornea/.test(name),road:at(70),side:at(179),front:at(131)})
 }
 const saved=Object.values(names).filter(node=>node.isBone).map(b=>[b,b.position.clone(),b.quaternion.clone()])
 if(!channels.length||!saved.length)throw new Error('B2 animation channels not found')
 const corrected=channels.concat(taps.filter(c=>c.arr))
 function fingers(state){
   if(state.t<6.55||state.t>=11.88)return
   const phase=(state.air+.293)%7.613
   const k=ease(0,.45,phase)*(1-ease(2.21,2.77,phase))*ease(6.55,6.764,state.t)*(1-ease(11.06,11.74,state.t))
   if(k<=0)return
   const f=150+phase*28
   state.knock=f
   for(const c of taps){
     const sample=c.sample.evaluate((f-61)/30)
     if(c.bone)c.bone.quaternion.slerp(q.fromArray(sample),k)
     else for(let i=0;i<c.arr.length;i++)c.arr[i]+=(sample[i]-c.arr[i])*k
   }
 }
 function capture(){
    for(const [bone,p,r] of saved){p.copy(bone.position);r.copy(bone.quaternion)}
    for(const c of corrected)for(let i=0;i<c.arr.length;i++)c.buffer[i]=c.arr[i]
 }
 function restore(){
    for(const [bone,p,r] of saved){bone.position.copy(p);bone.quaternion.copy(r)}
    for(const c of corrected)for(let i=0;i<c.arr.length;i++)c.arr[i]=c.buffer[i]
 }
 function lids(state,live){
   const {frame,air,blink=-1}=state
   const age=live?blinkTime(air,blink):-1
   const shown=age<0?0:age<.101?4*age/.101:age<.131?4:4+7*Math.min(1,(age-.131)/.219)
   const open=1-ease(3.7,5.8,shown)
   const check=age>=0?ease(0,4,shown)*open:0
   const n=Math.min(10,Math.floor(shown)),t=shown-n
   const glance=air%7.62
   // A small, quick eye lead, a longer look and a gentler return.
   const shift=(ease(2.73,2.84,glance)-ease(3.4,3.68,glance))
   const answer=(ease(.06,.23,blink)-ease(.52,1.24,blink))
   const gaze=live?ease(89,123,frame):0
   const side=gaze*(.024*sin(air*2.03)+.08*shift+.096*answer+.13*state.lookX)
   const road=gaze*(.011*cos(air*1.77)+.032*shift+.019*answer-.037*state.lookX-.011*state.lookY)
   for(const c of channels){
     const frozen=c.lids.find(k=>frame>=k.a&&frame<=k.b)
     const rate=frozen?(frame-frozen.a)/(frozen.b-frozen.a):0
     const {frames}=c.lids[1]
     for(let i=0;i<c.arr.length;i++){
       let v=frozen&&!c.eye?frozen.lo[i]*(1-rate)+frozen.hi[i]*rate:c.buffer[i]
       if(!c.eye&&age>=0)v+=(1-t)*frames[n][i]+t*frames[n+1][i]
       if(c.eye)v+=(c.road[i]-c.front[i])*road+(c.side[i]-c.front[i])*side
       c.arr[i]=v
     }
   }
   state.blinkPhase=shown
   state.blinkPeak=check
 }
 function breathing(state){
    const t=state.air,f=state.burst
    const breath=sin(t*1.591+.11*sin(.81*t))
    const easeBack=sin(t*.91-.35)*.71+.29*sin(2.27*t)
    const tilt=sin(.83*t)*.68+sin(.37*t)*.32
    const gesture=(ease(.16,.39,state.blink)-ease(.52,1.35,state.blink))
    const scale=state.free?.62:1-.58*f
    // Small compensating movements at the base of the neck. Arm IK
    // re-pins both wrists in world space after moving the ribcage.
    const flex=(b,a,w)=>b.quaternion.multiply(q.setFromAxisAngle(a,w*scale))
    flex(names.Lumbar,cross,-.00235*breath)
    flex(names.Chest,cross,-.00345*breath)
    flex(names.Chest,up,.0027*easeBack)
    flex(names.Neck,forward,.0049*tilt)
    flex(names.Neck,cross,.0059*breath)
    flex(names.Head,up,.014*easeBack+.011*state.lookX+.005*gesture)
    flex(names.Head,cross,.0069*sin(t*1.4-.57)+.006*state.lookY-.0084*gesture)
    flex(names.Head,forward,.0054*tilt)
    state.breath=breath
 }
 return state=>{
    const live=state.live
    capture()
    lids(state,live)
    if(live){drive.pin();breathing(state);fingers(state)}
    drive(state)
    return restore
 }
}
