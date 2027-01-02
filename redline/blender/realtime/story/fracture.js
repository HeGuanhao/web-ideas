// A brittle layer in lens space. Rays share ring vertices, so the tiny
// secondary facets remain seated along the main cracks as the glass opens.
// Draw only on impact and resize. There is no pane in the preceding shot.
const pi=Math.PI,TAU=pi*2
const clamp=x=>Math.max(0,Math.min(1,x))
function source(key){
  return ()=>{key^=key<<13;key^=key>>>17;key^=key<<5;return (key>>>0)/4294967296}
}
const lerp=(p,q,f)=>[p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f]
function shape(points,close=false){
 const p=new Path2D()
 points.forEach(([x,y],i)=>i?p.lineTo(x,y):p.moveTo(x,y))
 if(close)p.closePath()
 return p
}
function fracture(seed,W,H,cx,cy){
 const rand=source(seed),r=()=>rand()-.5
 const dim=Math.max(W,H),n=21,spokes=[],joins=[],shards=[],flakes=[]
 const radii=[.004,.010,.021,.043,.078,.136,.225,.364,.56,.83,1.36]
 const phase=r()*.62
 for(let i=0;i<n;i++){
   const a=TAU*(i+.73*r())/n+phase
   const front=rand()>.25
   const radius=1+r()*.22
   const points=[[0,0]]
   for(let j=0;j<radii.length;j++){
     const d=radii[j]*dim*radius*(1+r()*(j>6?.21:.42))
     const b=a+r()*(j<3?.16:.074)
     points.push([d*Math.cos(b),d*Math.sin(b)])
   }
   const limit=front?dim*1.4:dim*(.1+rand()*.19)
   const main=[]
   let prev=points[0]
   for(const p of points.slice(1)){
     const s=Math.hypot(p[0],p[1])
     if(s<limit){
       let q=lerp(prev,p,.6+.3*r())
       q[0]+=r()*s*.038;q[1]+=r()*s*.038
       main.push(prev,q)
       // Branch faults taper before reaching a neighbouring ray.
       if(rand()<.22&&s>.04*dim){
         const phi=a+(.09+rand()*.32)*(r()>0?1:-1)
         const e=[q[0]+s*.29*Math.cos(phi),q[1]+s*.29*Math.sin(phi)]
         const tip=[e[0]+s*.16*Math.cos(a),e[1]+s*.16*Math.sin(a)]
         joins.push({p:shape([q,e,tip]),w:.52*rand()+.1,weak:true})
       }
     }
     prev=p
   }
   spokes.push({p:shape(main),points,a,front,w:front?.65+rand()*1.07:.32+rand()*.48})
 }
 for(let i=0;i<n;i++){
   const ray=spokes[i],next=spokes[(i+1)%n]
   const a=ray.a+pi/n
   for(let j=1;j<radii.length;j++){
     const p=ray.points[j],q=next.points[j],P=ray.points[j+1],Q=next.points[j+1]
     const dist=radii[j]*dim
     if(j>3&&!ray.front&&!next.front)break
     if(Math.min(p[0],q[0],P[0],Q[0])>W-cx||Math.max(p[0],q[0],P[0],Q[0])<-cx||
        Math.min(p[1],q[1],P[1],Q[1])>H-cy||Math.max(p[1],q[1],P[1],Q[1])<-cy)break
     if(rand()<([1,.93,.92,.85,.69,.62,.43,.34,.23,.16][j]||0)){
       const m=lerp(p,q,.5+r()*.41)
       m[0]+=r()*dist*.09;m[1]+=r()*dist*.09
       joins.push({p:shape([p,m,q]),w:.2+.62*rand(),weak:j>4})
     }
     const shine=(j<=3?.835:.308)*rand()
     const tri=rand()<.46
     if(j<5&&rand()<.21)joins.push({p:shape([p,Q]),weak:true,w:.45})
     const points=tri?[p,q,Q]:[p,q,Q,P]
     const shard=shape(points,true)
     const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),x=Math.min(...xs)-1,y=Math.min(...ys)-1
     const u=dist*(.08+rand()*.52)
     shards.push({p:shard,a,rect:[x,y,Math.max(...xs)-x+1,Math.max(...ys)-y+1],edge:shape([p,tri?Q:P]),sink:r()*9,loss:r()*13,
        u:[p[0]+u*Math.cos(a+1),p[1]+u*Math.sin(a+1)],v:q,shine,
        strength:rand(),distance:dist/dim,power:rand()*.72+.32,spin:r()*2.09})
   }
 }
 // Knife-edged flakes eject from the compression zone. The longest ones
 // inherit the angle of a main fault and show a displaced car reflection.
 for(let i=0;i<92;i++){
    const a=spokes[(i*19)%n].a+r()*.26
    const t=rand(),d=(.004+.32*t*t)*dim
    const l=(.005+.055*rand())*(.55+t)*dim
    const w=l*(.033+.225*rand())
    const vec=a+r()*1.65
    const b=r()*.82
    flakes.push({a,d,vec,l,w,b,k:rand(),delay:.22*rand(),
      edge:shape([[0,0],[l*(.46+b),-w],[l,0],[l*(.23-b*.54),.54*w]],true),
      cut:shape([[0,0],[l*(.46+b),-w],[l,0]])})
 }
 return {spokes,joins,shards,flakes}
}
export class Glass{
 constructor(canvas,photo){
   this.canvas=canvas;this.ctx=canvas.getContext('2d',{willReadFrequently:true});this.photo=photo
   this.x=.439;this.y=.534
   this.seed=130729
 }
 reset(x=.439,y=.534,seed=130729){
   this.x=x;this.y=y;this.seed=seed
   this.w=innerWidth;this.h=innerHeight
   const dpi=Math.min(devicePixelRatio,1.65,1920/Math.max(this.w,this.h))
   this.canvas.width=Math.round(this.w*dpi);this.canvas.height=Math.round(this.h*dpi)
   this.cx=this.w*x;this.cy=this.h*y
   this.frags=fracture(seed,this.w,this.h,this.cx,this.cy)
   this.u=Math.min(this.w/1100,this.h/590)
   this.u=Math.max(.67,Math.min(1.8,this.u))
   this.dpi=dpi;this.saved=null;this.last=''
 }
 release(){
   this.last='';this.saved=null;this.frags=null
 }
 draw(reveal=1,flying=0,wave=0){
    const {canvas,ctx,frags,cx,cy,dpi}=this
    const phase=Math.round(flying*24)+'-'+Math.round(reveal*17)+'-'+Math.round(wave*23)
    if(phase===this.last)return
    this.last=phase
    if(!frags||reveal<=0||flying>=.994){
       ctx.setTransform(1,0,0,1,0,0)
       ctx.clearRect(0,0,canvas.width,canvas.height)
       return
    }
    // Cache once per contact. A wipe of the seated, refracting fragments
    // is considerably cheaper than cloning the whole car on every frame.
    if(!this.saved){
       const buffer=document.createElement('canvas')
       buffer.width=canvas.width;buffer.height=canvas.height
       this.paint(buffer.getContext('2d',{willReadFrequently:true}),0,0,true)
       this.saved=buffer
    }
    if(!flying){
       ctx.setTransform(1,0,0,1,0,0)
       ctx.clearRect(0,0,canvas.width,canvas.height)
       ctx.save()
       if(reveal<1){
         ctx.beginPath();ctx.arc(cx*dpi,cy*dpi,Math.max(canvas.width,canvas.height)*1.2*reveal,0,TAU);ctx.clip()
       }
       ctx.drawImage(this.saved,0,0)
       if(wave>0&&wave<1){
         ctx.setTransform(dpi,0,0,dpi,cx*dpi,cy*dpi)
         this.flakes(ctx,wave,true)
       }
       ctx.restore()
    }else this.paint(ctx,flying,0,false)
 }
 paint(ctx,flying,wave,recording){
   const {canvas,frags,cx,cy,dpi,u}=this
   ctx.setTransform(1,0,0,1,0,0)
   ctx.clearRect(0,0,canvas.width,canvas.height)
   const box=this.photo.getBoundingClientRect()
   const mag=1+flying*flying*2
   ctx.setTransform(dpi*mag,0,0,dpi*mag,cx*dpi,cy*dpi)
   ctx.save()

   ctx.globalAlpha=1-flying*flying
   const line=(p,w,c)=>{ctx.lineWidth=Math.max(.21,w*u);ctx.strokeStyle=c;ctx.stroke(p)}
   const air=flying*flying*Math.max(this.w,this.h)
   for(const bit of frags.shards){
      const {p,a,shine,strength,edge}=bit
      if(!recording&&(strength<.53||bit.distance>1.03))continue
      ctx.save()
      const d=air*bit.power
      ctx.translate(Math.cos(a)*d,Math.sin(a)*d)
      if(flying)ctx.rotate(flying*bit.spin)
      if((this.w>=this.h||bit.distance<.179)&&(strength>.76||bit.distance<.05||flying>.06)&&this.photo.complete&&this.photo.naturalWidth){
        ctx.save()
        ctx.globalAlpha*=Math.min(1,.76+flying)
        ctx.clip(p)
        const [x,y,w,h]=bit.rect
        const rx=this.photo.naturalWidth/box.width,ry=this.photo.naturalHeight/box.height
        ctx.drawImage(this.photo,(x-box.x+cx-u*bit.loss)*rx,(y-box.y+cy-u*bit.sink)*ry,w*rx,h*ry,x,y,w,h)
        ctx.restore()
      }
      const g=ctx.createLinearGradient(...bit.u,...bit.v)
      g.addColorStop(0,'rgba(231,246,255,'+(.71*shine)+')')
      g.addColorStop(.27,'rgba(12,13,26,'+(.24*shine)+')')
      g.addColorStop(.88,'rgba(12,24,34,0)')
      g.addColorStop(1,'rgba(247,255,255,'+(.74*shine)+')')
      ctx.fillStyle=g;ctx.fill(p)
      if(strength>.72||flying>.05)line(edge,.39+strength,'#effaff8d')
      ctx.restore()
   }
   this.flakes(ctx,wave+flying*.97,false)
   if(flying<.38){
      ctx.globalAlpha=1-clamp(flying/.38)
      for(const ray of [...frags.spokes,...frags.joins]){
        const q=ray.weak?.83:1, w=ray.w*q
        ctx.save();ctx.translate(.92*u,.78*u)
        line(ray.p,w*1.25,ray.weak?'#09040666':'#130c116b')
        ctx.restore()
        line(ray.p,w,ray.weak?'#f7ffffb3':'#f5fcffeb')
      }
      const light=ctx.createRadialGradient(0,0,0,0,0,30*u)
      light.addColorStop(0,'#ffffffed');light.addColorStop(.17,'#f0feff8f');light.addColorStop(1,'#f4f7ff00')
      ctx.fillStyle=light;ctx.fillRect(-30*u,-30*u,60*u,60*u)
   }
   ctx.restore()
 }
 flakes(ctx,trail,loose){
   const {frags,u}=this
   const line=(p,w,c)=>{ctx.lineWidth=Math.max(.21,w*u);ctx.strokeStyle=c;ctx.stroke(p)}
   const halo=Math.max(this.w,this.h)
   for(const s of frags.flakes){
     if((loose&&s.k>=.58)||(s.k<.58&&trail<.003))continue
     const t=clamp((trail-s.delay)*1.29)
     const d=s.d+halo*t*(.21+s.k*.87)
     if(d>halo*1.05)continue
     const x=d*Math.cos(s.a),y=d*Math.sin(s.a)+halo*.16*t*t
     ctx.save()
     ctx.globalAlpha*=((s.k<.58)?Math.sin(t*pi):(.59+.22*Math.sin(t*pi)))*(.54+.46*s.k)
     ctx.translate(x,y);ctx.rotate(s.vec+s.b*t*7)
     const sx=.68+1.53*t
     ctx.scale(sx,sx*Math.cos(t*pi*2.6+s.b))
     const reflect=ctx.createLinearGradient(s.l*.39,-s.w,s.l*.56,s.w)
     reflect.addColorStop(0,s.k>.5?'#edffffce':'#f5aa7eb0')
     reflect.addColorStop(.37,'#fffefd1a')
     reflect.addColorStop(.57,'#100f22aa')
     reflect.addColorStop(.94,'#cee2f3c9')
     ctx.fillStyle=reflect
     ctx.fill(s.edge);line(s.cut,.54+s.k,'#feffffcf')
     ctx.restore()
   }
 }
}
