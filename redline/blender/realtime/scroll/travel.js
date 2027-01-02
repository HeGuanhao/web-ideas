// Wheel travel is a coordinate, not a velocity. The same stop belongs to
// the same amount of travel in either direction, even after a long pause.
// Values on the right are coordinates in the photography / grading edit.
export const path=[
  1.9, 2.98, 3.63, 4.26, 4.93, 5.38, 5.65,             // 0–6
  5.83, 6.04, 6.27, 6.558, 6.81, 7.19,                 // 7–12
  7.64, 8.24, 8.87, 9.47, 9.91, 10.34, 10.88, 11.31, // 13–20
  12.37, 12.709, 13.03, 13.43, 13.836, 14.168, 14.66,// 21–27
  15.54, 16.03, 16.41, 17.118, 17.356, 17.71, 17.91,
  18.18, 18.43, 18.64, 18.824, 19.013,               // 28–39
  19.84, 20.5, 21.35, 21.94, 22.79, 23.51, 24.1, 24.64, 25.22, 25.85
]
export const end=path.length-1
// Magnetic shelves. The input coordinate never gets rewritten when the
// image settles, so tiny trackpad deltas can add up and leave a shelf.
export const holds=[0,4,6,8,10,13,16,20,23,26,28,30,32,34,36,37,39,40,43,45,end]
const clamp=x=>Math.min(end,Math.max(0,x))
const tangents=path.map((v,i)=>{
  const a=v-path[i-1],b=path[i+1]-v
  return !i?b:i===end?a:2*a*b/(a+b)
})
export function timeAt(position){
  const w=clamp(position),i=Math.min(end-1,Math.floor(w)),u=w-i
  const z=1-u
  return path[i]+(path[i+1]-path[i])*u*u*(1+2*z)
    +u*z*(z*tangents[i]-u*tangents[i+1])
}
export function positionAt(t){
  if(t<=path[0])return 0
  if(t>=path[end])return end
  if(path.includes(t))return path.indexOf(t)
  let a=0,b=end
  for(let i=0;i<31;i++){
    const mid=(a+b)/2
    if(timeAt(mid)<t)a=mid
    else b=mid
  }
  return (a+b)/2
}
export function settle(x){
  x=clamp(x)
  const detent=Math.round(x),d=Math.abs(x-detent)
  // Never leave the reader looking at the shutter, a printing wipe or
  // the hard cut between two cabin lenses when a gesture ends.
  if([20,27,31,32,36,39].includes(Math.floor(x)))return detent
  if(!holds.includes(detent))return x
  const width=detent===16||detent===20?.39:detent===0?.10:.285
  if(d<=width)return detent
  const a=(d-width)/(.5-width)
  return detent+(x-detent)*a*a*(3-2*a)
}
export function travel(initial=0){
  let raw=clamp(initial),pos=raw,to=raw,from=raw,span=0,age=0
  const trip=(value,duration,drag=false)=>{
    raw=clamp(value)
    const target=drag?raw:settle(raw)
    if(duration&&to===target)return
    from=pos;to=target;age=0;span=duration
    if(!duration)pos=to
  }
  return {
   get pos(){return pos},get raw(){return raw},get to(){return to},
   get moving(){return pos!==to},get t(){return timeAt(pos)},
   advance(dt){
     if(pos===to)return
     age+=dt
     // Finite ease. No momentum timer, no snap that runs across another shot.
     pos=age>=span?to:from+(to-from)*(1-(1-age/span)**2.31)
   },
   by(units,instant){
     const d=Math.max(Math.abs(units),.52*Math.abs(clamp(raw+units)-pos))
     trip(raw+units,instant?0:Math.min(.47,.112+.134*d))
   },
   page(dir,instant){
     const target=dir>0?holds.find(x=>x>to+.02):holds.findLast(x=>x<to-.02)
     trip(target??(dir>0?end:0),instant?0:.545)
   },
   dragTo(value){trip(value,0,true)},
   release(instant){trip(raw,instant?0:.195)},
   reset(value){trip(value,0,true)}
  }
}
export function wheelUnits(event){
  const v=Math.abs(event.deltaY)>=Math.abs(event.deltaX)?event.deltaY:event.deltaX
  let delta=v*(event.deltaMode===1?1/3:event.deltaMode===2?3:1/100)
  // Many physical wheels report 120 px per detent. Keep fractional touchpad input.
  if(!event.deltaMode&&Math.abs(v)>=120&&Math.abs(v)%120===0)delta=v/120
  return Math.max(-3.5,Math.min(3.5,delta))
}
