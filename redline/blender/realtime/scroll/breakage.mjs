// The fracture plane is the viewing port. Units are viewport heights.
// Preserve T junctions and shared fracture knots, including where a curved
// radial fault meets an independent branch from a neighbouring sector.
const {abs,cos,sin,hypot,PI,atan2,min,max,sqrt,ceil,pow}=Math
export function seeds(value){
  return (a=0,b=1)=>{
    value=(Math.imul(value,1664525)+1013904223)>>>0
    return a+(b-a)*value/4294967296
  }
}
const length=(a,b)=>hypot(a[0]-b[0],a[1]-b[1])
const delta=(a,b)=>[b[0]-a[0],b[1]-a[1]]
const point=(a,b,u)=>[a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1])]
const cross=([x,y],[u,v])=>x*v-y*u
const dot=([x,y],[u,v])=>x*u+y*v
const direction=a=>[cos(a),sin(a)]
const sign=([x,y])=>[-y,x]
const midpoint=v=>v.reduce(([x,y],[a,b])=>[x+a/v.length,y+b/v.length],[0,0])
const volume=v=>v.reduce((a,p,i)=>a+cross(p,v[(i+1)%v.length])*.5,0)
const valid=v=>v.length>=3&&volume(v)>1e-9
function slice(p,normal,origin){
 const sides=[[],[]]
 function add(a,k){
   const v=sides[k]
   if(v.length<1||length(a,v.at(-1))>1e-8)v.push(a)
 }
 for(let i=0;i<p.length;i++){
   const a=p[i],b=p[(i+1)%p.length]
   const a1=dot(normal,a)-origin,b1=dot(normal,b)-origin
   if(a1>=-1e-10)add(a,0)
   if(a1<=1e-10)add(a,1)
   if(a1>1e-10&&b1< -1e-10||a1< -1e-10&&b1>1e-10){
     const mid=point(a,b,a1/(a1-b1))
     add(mid,0);add(mid,1)
   }
 }
 for(const s of sides)if(s.length>1&&length(s.at(-1),s[0])<1e-8)s.pop()
 return sides
}
export function fracture(aspect,contact=[.485,.472],seed=2861933){
 const random=seeds(seed)
 const w=aspect,h=1
 const lo=[-contact[0]*w,-contact[1]],hi=[lo[0]+w,lo[1]+h]
 const edge=[[...lo],[hi[0],lo[1]],[...hi],[lo[0],hi[1]]]
 const diameter=min(1,w)**.68, cells=[]
 const rays=[]
 const num=16
 for(let i=0;i<num;i++){
   const a=(i+random(-.21,.36))*PI*2/num
   rays.push(a)
   if(random()<.435)rays.push(a+random(.039,.095))
 }
 rays.sort((a,b)=>a-b)
 // Each crack tips at a different load. There is no shared ring spacing.
 function breakCell(p,angle,depth=0){
    const center=midpoint(p),r=hypot(...center)/diameter
    const area=volume(p)/diameter**2
    const cut=(depth<3&&area>max(.000010,min(.047,.048*r**1.67))*random(.46,1.62))
    if(cut){
       const j=depth===0?PI*.5:random(-1.6,1.6)
       const a=angle+j+random(-.54,.54)
       const n=direction(a)
       const at=point(center,p[Math.floor(random(0,p.length))],random(.03,.51))
       const pair=slice(p,n,dot(n,at))
       if(pair.every(valid)){
          for(const piece of pair)breakCell(piece,angle,depth+1)
          return
       }
    }
    cells.push({v:p,center,area:area*diameter**2,r})
 }
 for(let i=0;i<rays.length;i++){
    const a=rays[i],b=rays[i+1]??rays[0]+PI*2
    const angle=(a+b)*.5,axis=direction(angle)
    let section=slice(edge,sign(direction(a)),0)[0]
    section=slice(section,sign(direction(b)),0)[1]
    let outer=diameter*random(.006,.017)
    for(let j=0;j<23&&valid(section);j++){
      const normal=direction(angle+random(-.62,.63))
      const level=outer*dot(normal,axis)
      const [remain,band]=slice(section,normal,level)
      if(valid(band))breakCell(band,angle)
      section=remain
      outer*=j<4?random(1.4,2.41):random(1.46,2.94)
    }
    if(valid(section))breakCell(section,angle)
 }
 // Nodes split long edges before profiling. A T intersection is a real
 // vertex on both pieces, so opening a fracture doesn't uncover a void.
 const points=[],indices=new Map(),seams=new Map()
 function index(p){
   const key=Math.round(p[0]*1e8)+':'+Math.round(p[1]*1e8)
   if(!indices.has(key)){indices.set(key,points.length);points.push(p)}
   return indices.get(key)
 }
 for(const c of cells)c.ids=c.v.map(index)
 for(const c of cells){
   const ids=[]
   for(let j=0;j<c.ids.length;j++){
     const id=c.ids[j],next=c.ids[(j+1)%c.ids.length]
     const p=points[id],q=points[next],sides=[]
     const [dx,dy]=delta(p,q)
     const square=dx*dx+dy*dy
     for(let k=0;k<points.length;k++){
        if(k===id||k===next)continue
        const x=points[k][0]-p[0],y=points[k][1]-p[1]
        if(abs(dx*y-dy*x)>1e-11)continue
        const f=x*dx+y*dy
        if(f>1e-14&&f<square-1e-14)sides.push([k,f])
     }
     ids.push(id,...sides.sort((a,b)=>a[1]-b[1]).map(a=>a[0]))
   }
   c.links=[]
   for(let j=0;j<ids.length;j++){
      const a=ids[j],b=ids[(j+1)%ids.length]
      const key=min(a,b)*points.length+max(a,b)
      if(!seams.has(key))seams.set(key,{a,b,near:[]})
      const e=seams.get(key)
      if(a===b)continue
      e.near.push(c)
      c.links.push([e,e.a!==a])
   }
 }
 for(const item of seams.values()){
   const a=points[item.a],b=points[item.b]
   const L=length(a,b)
   const d=delta(a,b),normal=[-d[1]/L,d[0]/L]
   const room=min(...item.near.map(c=>abs(dot(normal,delta(a,c.center)))))
   const ray=abs(dot(normal,a))<1e-7
   const k=item.near.length>1?min(14,ceil(sqrt(L/.003)*random(.7,1.85))):1
   const rough=min(room*.074, .048*L,.0052*diameter)
   const arc=random(-1,1)
   const knots=[a]
   for(let j=1;j<k;j++){
      const t=(j+random(-.22,.22))/k
      const v=point(a,b,t)
      const h=(arc*sin(PI*t)+random(-.39,.39))*rough
      knots.push([v[0]+normal[0]*h,v[1]+normal[1]*h])
   }
   knots.push(b)
   // Bound the perturbation so all front and back triangle fans stay positive.
   for(let j=0;j<knots.length-1;j++){
     const left=knots[j],right=knots[j+1]
     let ok=true
     for(const c of item.near){
       const s=cross(delta(left,right),delta(left,c.center))
       if(s*cross(d,delta(a,c.center))<=0)ok=false
     }
     if(!ok){knots.splice(1,knots.length-2);break}
   }
   item.strength=ray?random(.68,1.):random(.13,.67)
   item.knots=knots
 }
 return cells.map(c=>{
    const rim=[],weight=[]
    for(const [e,flipped] of c.links){
      const points=flipped?[...e.knots].reverse():e.knots
      for(let j=0;j<points.length-1;j++){
        rim.push(points[j])
        weight.push(e.strength)
      }
    }
    return {center:c.center,rim,weight,area:volume(rim),r:c.r}
 })
}
