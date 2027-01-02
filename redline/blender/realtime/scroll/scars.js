import {CanvasTexture,LinearMipmapLinearFilter} from 'three'
import {seeds} from './breakage.mjs'

// Sub-millimetre branches, run-outs and bruised glass attached to the original
// face UV of each fragment. Only the long primary fractures split the mesh.
// Texture channels carry a stress halo, fresh splinters and a dark return.
export function damage(pieces,aspect,contact,eco){
 const rnd=seeds(0x093731),{round,cos,sin,hypot,max,min,PI}=Math
 const px=eco?1176:2220,H=round(px/max(1,aspect)),W=round(px*min(1,aspect))
 const map=document.createElement('canvas')
 map.height=H;map.width=W
 const ctx=map.getContext('2d',{alpha:false})
 ctx.translate(contact[0]*W,contact[1]*H)
 ctx.globalCompositeOperation='lighter'
 const pigment=['#ff0000','#00ff00','#0000ff']
 function line(x,y,X,Y,w,c,a){
   ctx.lineWidth=w;ctx.strokeStyle=pigment[c]
   ctx.globalAlpha=a
   ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(X,Y);ctx.stroke()
 }
 function split(x,y,a,l,k){
   const steps=max(3,round(l*.147)),base=a,d=l/steps
   for(let i=0;i<steps;i++){
     const start=1-i/steps
     a+=rnd(-.27,.27)+.33*(base-a)
     const inc=a+rnd(-.137,.137)
     const X=x+d*cos(inc),Y=y+d*sin(inc)
     const r=.27+.59*start
     line(x,y,X,Y,r*4.,0,.2*start)
     line(x+r,y-r,X+r,Y-r,r*1.32,2,.475*start)
     line(x,y,X,Y,r,1,rnd(.3,.87)*start**.42)
     if(k&&rnd()<.137)split(x,y,a+rnd(-.92,.93),l*rnd(.17,.64)*start,0)
     x=X;y=Y
   }
 }
 for(const c of pieces){
    const rim=c.rim
    for(let j=0;j<rim.length;j++){
      const [u,v]=rim[j],[s,t]=rim[(j+1)%rim.length]
      if(u>s||u===s&&v>=t)continue
      const x=u*H,y=v*H,X=s*H,Y=t*H,dx=X-x,dy=Y-y
      const d=hypot(dx,dy)
      if(d<.21)continue
      const k=c.weight[j],angle=Math.atan2(dy,dx)
      const brightness=k>.677?1.55:1.
      line(x,y,X,Y,5+9*k,0,.072*brightness)
      line(x-dy/d*1.42,y+dx/d*1.42,X-dy/d*1.42,Y+dx/d*1.42,1.66,2,rnd(.34,1.))
      line(x,y,X,Y,(.45+k)*brightness,1,rnd(.25,.78))
      for(let a=rnd(0.,3.);a<d;a+=rnd(1.,5.)){
         const p=x+dx*a/d,q=y+dy*a/d
         if(rnd()<.25+.39*k){
            const f=rnd(-2.,2.),l=rnd(.49,3.2)*brightness
            line(p-f*dy/d,q+f*dx/d,p+(dx*l-f*dy)/d,q+(dy*l+f*dx)/d,rnd(.51,1.48),1,rnd(.1,.92))
         }
         if(rnd()<.027*k+.007)
            split(p,q,angle+rnd(-1.18,1.17)+(rnd()>.5?0:PI),rnd(10.,78.)*brightness,1)
      }
    }
 }
 // Ground glass powder and a few long needle cracks in the crater.
 const size=H*min(1,aspect)**.68
 for(let k=0;k<54;k++){
    const a=rnd(-PI,PI),r=rnd(.003,.068)*size
    split(cos(a)*r,sin(a)*r,a,size*rnd(.011,.167),1)
 }
 for(let k=0;k<(eco?1320:3650);k++){
    const a=rnd(-PI,PI),r=rnd()**2*.119*size
    const f=a+rnd(-.87,.87),d=rnd(.0001,.0041)*size
    const x=r*cos(a),y=r*sin(a)
    line(x,y,x+cos(f)*d,y+sin(f)*d,rnd(.36,1.54),rnd()<.29?0:1,rnd(.13,.94))
 }
 const texture=new CanvasTexture(map)
 texture.flipY=false;texture.minFilter=LinearMipmapLinearFilter
 return texture
}
