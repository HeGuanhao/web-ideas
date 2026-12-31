// Project points sampled from the actual car and seated driver. This checks
// the support cage against the mesh even after refinements to the bodywork.
import assert from 'node:assert/strict';
import {createCanvas} from '@napi-rs/canvas';
import {T,car} from './scene.mjs';
import '../src/framing.js';
import '../src/postcard.js';

const {sin,cos,abs,min,max}=Math;
const points=[],v=new T.Vector3(),cam=new T.PerspectiveCamera(32,1,.018,100);
car.root.updateMatrixWorld(true);
car.root.traverse(o=>{
  if(!o.isMesh||o.isInstancedMesh)return;
  const positions=o.geometry.getAttribute('position');
  const jump=max(1,Math.floor(positions.count/207));
  for(let i=0;i<positions.count;i+=jump)
    points.push(v.fromBufferAttribute(positions,i).applyMatrix4(o.matrixWorld).clone());
});

let nearestRail=Infinity;
car.cockpit.root.traverse(o=>{
  if(!o.isMesh||o.isInstancedMesh)return;
  const p=o.geometry.getAttribute('position');
  for(let i=0;i<p.count;i++){
    const {x,y,z}=v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld);
    if(y<.796||z>-.055||z<-.56||abs(x)>.724)continue;
    let u=x/.707,t=0;
    for(let k=0;k<4;k++){
      t=(y-.827-.031*(1-u*u))/.425;
      u=x/(.707-.063*t);
    }
    if(t<=.002||t>1||abs(u)>1)continue;
    const gap=z-(-.373+.219*t+.142*u*u);
    assert(gap>.012,o.material.name+' through windscreen at '+v.toArray());
    nearestRail=min(nearestRail,gap);
  }
});
assert(Number.isFinite(nearestRail));
console.log('Scuttle and glass separated by at least '+Math.floor(nearestRail*1000)+' mm on the longitudinal axis');

const metrics={count:0,left:1,right:-1,top:1,bottom:0};
const {fit}=RedlineFrame;
for(const a of [.45,.5625,.79,1.04,1.3333,16/9,2.39]){
  for(const [az,el,d] of [
    [1.037,.061,8.65],...RedlineShots[0].slice(1).map(x=>x.slice(4)),
    ...Array.from({length:96},(_,i)=>[i%16*Math.PI/8,[-.079,.015,.156,.49,.809,1.404][Math.floor(i/16)],8.21])
  ]){
    for(const desktop of [false,true]){
      const f=fit(az,el,d,a,desktop);
      const target=new T.Vector3(f.x,f.y,f.z);
      target.y=min(1.625,max(.051,target.y));
      cam.aspect=a;cam.fov=2*Math.atan(f.h/(2*d))*180/Math.PI;
      cam.updateProjectionMatrix();
      cam.position.set(-sin(az)*cos(el),sin(el),-cos(az)*cos(el)).multiplyScalar(d).add(target);
      cam.lookAt(target);cam.updateMatrixWorld();
      let left=1,right=-1,upper=1,lower=0;
      const m=new T.Matrix4().multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
      for(const point of points){
        const {x,y}=v.copy(point).applyMatrix4(m);
        left=min(left,x);right=max(right,x);
        upper=min(upper,.5-y*.5);lower=max(lower,.5-y*.5);
      }
      metrics.left=min(metrics.left,left);metrics.right=max(metrics.right,right);
      metrics.top=min(metrics.top,upper);metrics.bottom=max(metrics.bottom,lower);
      metrics.count++;
      const label=JSON.stringify({a,az,el,d,desktop,left,right,upper,lower});
      assert(max(abs(left),abs(right))<.957&&upper>.099&&lower<.902,label);
    }
  }
}
console.log('Exterior: '+metrics.count+' compositions tested against '+points.length+' mesh positions');

const P=RedlinePostcard;
const source=createCanvas(32,24).toBuffer('image/png');
const empty=new Blob([source],{type:'image/png'});
assert.equal(await P.read(empty),null);
const pose={az:2.41,el:.065,roll:-.0376,distance:8.21,height:2.672,aspect:16/9,near:.018,
            x:-.042,y:.689,z:-.226,time:.512};
const saved=await P.stamp(empty,pose);
const packet=new Uint8Array(await saved.arrayBuffer());
const recovered=await P.read(saved);
assert.equal(saved.type,empty.type);
for(const key in pose)assert(abs(pose[key]-recovered[key])<1e-7,key);
assert.equal(P.parse(P.encode({...pose,near:.02,distance:.015})),null);
assert.equal(P.parse(P.encode({...pose,el:1.55})),null);
assert.equal(P.parse('1 0 0'),null);
assert.equal(P.conform(pose,2.12),pose.height);
assert(abs(P.conform(pose,.62)*.62-pose.height*pose.aspect)<1e-6);
const skip=packet.length-source.length;
assert.deepEqual(Buffer.from(packet.slice(0,33)),source.subarray(0,33));
assert.deepEqual(Buffer.from(packet.slice(33+skip)),source.subarray(33));
for(const trunc of [0,33,43,51,57,87,128])assert.equal(P.unpack(packet.slice(0,trunc)),null);
const shifted=new Uint8Array(packet.length+7);shifted.set(packet,7);
assert.deepEqual(P.unpack(shifted.subarray(7)),recovered);
for(const i of [0,11,15,33,36,48,64,82,129]){
  const bad=packet.slice();bad[i]^=1;assert.equal(P.unpack(bad),null);
}
console.log('Photograph: PNG record round trip, original bitmap preserved, malformed records ignored');
