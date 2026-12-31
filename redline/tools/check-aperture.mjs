// A projection test for the travelling shot and the desktop mouse arc.
// Evaluate airborne cells in the same vehicle coordinates as objects.js.
// Measure distance to the eye line on the driver's focal plane. Chips, the
// first shattering frames, and arbitrary manual orbits are outside this test.
import {T,glass} from './scene.mjs';
import assert from 'node:assert/strict';
const {sin,cos,exp,min,max,hypot,abs}=Math;
const ease=t=>t>=1?1:t<=0?0:t*t*(3-2*t),mix=(a,b,t)=>a+(b-a)*t;
function frame(p,dx=0,dy=0){
 const slide=ease((p+.033)/.88),dolly=ease((p-.49)/.51);
 const az=mix(.197+1.078*slide,1.354,dolly)+dx,el=mix(.036+.105*slide,.054,dolly)+dy;
 const dist=mix(6.728-1.073*slide,2.73,dolly);
 const z0=glass.travel*(1-p),h=new T.Vector3(-.367,1.155,.362+z0);
 const o=new T.Vector3(-sin(az)*cos(el),sin(el),-cos(az)*cos(el)).multiplyScalar(dist);
 o.add(new T.Vector3(-.322*dolly,mix(.814,.922,dolly),mix(-.615-.115*slide,.226,dolly)+z0+.193*RedlineTime.settle(p)));
 const r=h.clone().sub(o),dl=r.length();r.normalize();
 const u=new T.Vector3().crossVectors(r,new T.Vector3(0,1,0)).normalize(),v=new T.Vector3().crossVectors(u,r);
 return {p,o,r,dl,u,v};
}
function nearest(c,f){
 const [vx,vy,vz,delay]=c.velocity,dt=f.p-glass.hit,age=dt-delay,u=max(0,age);
 if(age<0)return 20;
 const span=(1.-exp(-.61*u))/.61;
 const a=new T.Vector3(...c.origin);
 a.x+=vx*span;
 a.y+=vy*u-4.905*u*u;
 if(a.y<.61)return 15;
 const fr=(1-ease((abs(a.x)-.69)/.42))*(1-ease((a.y-.63)/.417));
 a.z+=mix(vz*span,min(vz*span,-5.73*dt+.044),fr*ease(u/.014));a.sub(f.o);
 const dl=a.dot(f.r); if(dl>f.dl||dl<.8)return 15;
 const h1=a.dot(f.u),h2=a.dot(f.v);
 if(hypot(h1,h2)>c.radius+.51)return 15;
 const axis=new T.Vector3(...c.axis),theta=c.axis[3]*u;
 let points=c.outline.map(([x,y])=>{
   const pp=new T.Vector3(x*.986,y*.986,0).applyAxisAngle(axis,theta).add(a);
   const k=f.dl/pp.dot(f.r);
   return [pp.dot(f.u)*k,pp.dot(f.v)*k*1.12];
 });
 let distance=Infinity,L=0,H=0;
 for(let i=0;i<points.length;i++){
  const [x,y]=points[i],[w,h]=points[(i+1)%points.length],X=w-x,Y=h-y;
  const u=max(0,min(1,-(x*X+y*Y)/(X*X+Y*Y)));
  distance=min(distance,hypot(x+X*u,y+Y*u));
  if(x*h-w*y<0)L++;else H++;
 }
 return L&&H?distance:-distance;
}

function verify(name,frames,limit){
  let dist=Infinity,id=-1;
  for(let i=0;i<glass.cells.length;i++){
    const c=glass.cells[i];
    for(const f of frames){
      const value=nearest(c,f);
      if(value<dist){dist=value;id=i}
    }
  }
  assert(dist>limit,name+' cell '+id+' reaches the eye line');
  console.log(name+' closest projected edge, '+Math.round(dist*1000)+' mm in '+frames.length+' views');
}
const path=[];
for(let i=0;i<180;i++){
  const p=.432+i*.0021;
  for(let x=-3;x<=3;x++)for(let y=-2;y<=2;y++)path.push(frame(p,x*.014,y*.012));
}
const held=Array.from({length:441},(_,i)=>frame(RedlineTime.still,(i%21-10)*.0065,(Math.floor(i/21)-10)*.0031));
verify('Film',path,.126);
verify('Desktop',held,.162);
