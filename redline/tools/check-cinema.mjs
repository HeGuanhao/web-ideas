// Geometry and timing checks that run without a GPU or a browser.
import assert from 'node:assert/strict';
import {T,rig,studio,car,glass,action} from './scene.mjs';
import '../src/contact.js';
const {abs,hypot}=Math;
function near(a,b,tol=1e-6,label=''){
  assert(abs(a-b)<=tol,label+' expected '+a+' to equal '+b+' within '+tol);
}
function inspect(g){
  const p=g.getAttribute('position');
  assert(p?.count>0);
  for(const [label,a] of Object.entries(g.attributes)){
    assert(a.array.every(Number.isFinite),label);
    assert.equal(a.count,a.isInstancedBufferAttribute?g.instanceCount:p.count,label);
  }
  for(const attrs of Object.values(g.morphAttributes))for(const a of attrs){
    assert.equal(a.count,p.count);
    assert(a.array.every(Number.isFinite));
  }
  if(g.index)assert(g.index.array.every(j=>j<p.count));
  assert.equal((g.index?.count??p.count)%3,0);
}
const parts=new Set(),animated=[];
let batches=0;
car.root.traverse(o=>{
  if(!o.isMesh)return;
  inspect(o.geometry);batches++;
  assert(o.matrixWorld.elements.every(Number.isFinite));
  if(o.isInstancedMesh)assert(o.instanceMatrix.array.every(Number.isFinite));
  if(o.morphTargetInfluences?.length)animated.push(o);
  parts.add(o.material.name);
});
for(const label of ['Printed instrument faces','Oxblood • pleated','Oxblood • facing',
  'Burr walnut • console','Silvered driving mirror','Saddle thread','Binding','Heel pad',
  'Footwell • Wilton','boot','knit','leather','ridge','tuft','iris','limbus','temple'])
  assert(parts.has(label),'Missing material '+label);
assert.equal(animated.length,11);
const byName=key=>car.root.getObjectByName('Driver / '+key);
const stitched=car.root.getObjectByName('Hand stitching');
assert(stitched.isInstancedMesh&&stitched.count>=3600);
assert.equal(byName('leather').material.defines.SURFACE,10);
assert.equal(byName('knit').material.defines.SURFACE,2);
assert.equal(byName('temple').material.defines.SURFACE,14);
const leather=byName('leather').geometry.attributes.position;
const left=new T.Box3(),right=new T.Box3(),point=new T.Vector3();
for(let i=0;i<leather.count;i++){
  point.fromBufferAttribute(leather,i);
  (point.x<-.55?left:right).expandByPoint(point);
}
assert(left.max.x<-.76&&left.min.x<-.87&&left.min.y<.75&&left.max.y<.94,'Check glove over sill');
assert(right.min.x>-.338&&right.max.y>1.05&&right.max.x>-.23,'Check grip');
console.log('Live model',batches,'batches and',stitched.count,'instanced stitches');
// Door reflections must follow the rest pose. Probe the heel of the palm,
// the draped sleeve, the lowest fingertip and two deliberately empty spaces.
{
  const field=RedlineContact(T);
  const count=field.mount(car.root);
  const {sillMap,sillMin,sillSize}=field.uniforms;
  const img=sillMap.value.image;
  function gap(x,y,z){
    const p=new T.Vector3(x,y,z).sub(sillMin.value).divide(sillSize.value);
    const i=Math.floor(p.x*img.width),j=Math.floor(p.y*img.height),k=Math.floor(p.z*img.depth);
    assert(i>=0&&i<img.width&&j>=0&&j<img.height&&k>=0&&k<img.depth);
    return img.data[i+img.width*(j+img.height*k)]*67.2/255;
  }
  assert(count>15000 && img.data.length<=2**21);
  assert(gap(-.844,.813,.14)<3&&gap(-.855,.847,.132)<3);
  assert(gap(-.844,.72,.066)<5&&gap(-.757,.817,.276)<8);
  assert(gap(-.844,.67,.06)>43&&gap(-.84,.729,.03)>15);
  console.log('Sill reflection:',count,'triangles /',img.data.length,'samples');
  sillMap.value.dispose();
}
const {cells,geo,support,areaSum,panelArea,bounds,pane,hit,travel,splints}=glass;
near(areaSum,panelArea,1e-10,'pane coverage');
near(pane,(1-hit)*travel-2.329);
inspect(geo);inspect(splints);
assert.equal(cells.length,1071);
assert.equal(splints.instanceCount,456);
const {data,width,height}=support.image;
assert.equal(height,cells.length);
let v=0;
const [half,bottom,top]=bounds;
for(let i=0;i<cells.length;i++){
  const c=cells[i],n=c.outline.length;
  near(hypot(...c.axis.slice(0,3)),1);
  assert(n>=3&&n<=width*2&&c.area>0&&c.radius>0);
  assert(c.velocity[2]<0&&c.velocity[3]>=0);
  for(let k=0;k<n;k++){
    const p=c.outline[k],q=c.outline[(k+1)%n];
    const x=p[0]+c.x,y=p[1]+c.y;
    assert(abs(x)<=half+1e-6&&y>=bottom-1e-6&&y<=top+1e-6);
    assert(hypot(q[0]-p[0],q[1]-p[1])>1e-8,'Coincident fracture corner');
    assert(p[0]*q[1]-p[1]*q[0]>-1e-11,'Inconsistent printed face');
    near(data[4*width*i+2*k],p[0]);near(data[4*width*i+2*k+1],p[1]);
    for(let j=0;j<18;j++){
      const a=geo.attributes.boundary;
      assert.equal(a.getX(v),i);assert.equal(a.getY(v),n);
      near(a.getZ(v),c.radius);v++;
    }
  }
}
assert.equal(v,geo.attributes.position.count);
for(const [p,on,chips] of [[0,true,false],[hit,true,false],[.43,true,true],[1,false,true],[.2,true,false]]){
  action.update(p,0,null,null,0,0,0,0,0,0);
  assert.equal(action.active(),on);assert.equal(action.root.children[1].visible,chips);
  assert(Number.isFinite(rig.flare.value));
}
let last=-1;
for(let j=0;j<=2000;j++){
  const t=j/2000,s=RedlineTime.elapsed(t);
  assert(s>last);near(RedlineTime.frame(s),t,1e-10);last=s;
}
near(last,5.586,.001);
console.log('Glass',cells.length,'closed cells,',splints.instanceCount,'chips,',areaSum.toFixed(6),'m²,',last.toFixed(3),'s');
const weight=name=>byName(name).morphTargetInfluences;
function checkDriver(){
  assert.deepEqual(weight('ivory'),weight('silver'));
  assert.deepEqual(weight('silver'),weight('ash'));
  assert.deepEqual(weight('knit'),weight('stripe'));
  assert.deepEqual(weight('skin'),weight('wet'));
  assert(animated.every(o=>o.morphTargetInfluences.every(Number.isFinite)));
  assert([...rig.gaze.value.toArray(),...rig.look.value.toArray(),rig.pulse.value,rig.sway.value].every(Number.isFinite));
}
function film(i){
  car.driver.update(i/89,0,0,0,1,false,false);
  car.cockpit.update(i/89);
  checkDriver();
  return [...animated.flatMap(o=>o.morphTargetInfluences),...rig.gaze.value.toArray(),...rig.look.value.toArray()];
}
const forward=Array.from({length:90},(_,i)=>film(i));
for(let i=89;i>=0;i--)assert.deepEqual(film(i),forward[i],'Reversal at '+i);
film(0);near(weight('skin')[0],0);
film(26);near(weight('skin')[0],1);film(27);near(weight('skin')[0],1);
film(44);near(weight('skin')[0],0);
const q=RedlineBreeze;
assert.equal(q.frames,420);assert.equal(q.solverRate,42);
for(const data of [q.Breeze,q.Jersey]){
  assert.equal(data.length,7*q.frames);assert(data.every(Number.isFinite));
  assert(new Set(data).size>500);
}
film(89);
const start=weight('ivory').slice();
car.driver.update(1,0,0,0,1,true,true);
assert.deepEqual(weight('ivory'),start,'The blend should begin on the last impact frame');
const samples=[];
for(let i=0;i<660;i++){
  const t=i/30,x=Math.sin(.89*t),y=Math.cos(t);
  car.driver.update(1,t,x,y,.82,true,true,1/30,x,y);
  checkDriver();
  samples.push([weight('skin')[0],weight('knit')[0],weight('ivory')[0],rig.look.value.x,rig.gaze.value.x]);
}
for(let j=0;j<5;j++){
  const col=samples.map(s=>s[j]);
  assert(Math.max(...col)-Math.min(...col)>.01,'Inactive channel '+j);
}
car.driver.update(1,23,1,1,0,true,true);
near(rig.look.value.length(),0);near(rig.gaze.value.length(),0);
console.log('Motion: 90 frames both directions, 420 quiet samples, 22 seconds of wallpaper');
film(0);
const trace=new T.Raycaster();
const testCamera=new T.PerspectiveCamera(45,16/9,.001,20);
const eligible=[];
car.root.traverse(o=>{
  if (!o.isMesh||o.isInstancedMesh||o.material.transparent)return;
  // Disregard embedded facial detail when testing line of sight to the seats.
  if (o.name.startsWith('Driver / ')&&!['knit','pants','leather','stripe','silver','ivory','skin','acetate','iris','boot'].includes(o.material.name))return;
  eligible.push(o);
});
function hits(shot,dx=0,dy=0,aspect=16/9,points=[[0,0]]){
  const [,x,y,z,az,el,d,gate,width,roll]=shot,a=az+dx,p=el+dy;
  testCamera.position.set(-Math.sin(a)*Math.cos(p),Math.sin(p),-Math.cos(a)*Math.cos(p)).multiplyScalar(d).add(new T.Vector3(x,y,z));
  testCamera.aspect=aspect;
  testCamera.fov=2*Math.atan(Math.max(gate,width/aspect)*.5/d)*180/Math.PI;
  testCamera.updateProjectionMatrix();
  testCamera.lookAt(x,y,z);testCamera.rotateZ(roll);testCamera.updateMatrixWorld();
  return points.map(([u,v])=>{
    trace.setFromCamera({x:u,y:v},testCamera);
    const hit=trace.intersectObjects(eligible,false)[0];
    return [hit?.object.material.name,hit?.distance];
  });
}
for(const [lens,detail,expect] of [[2,1,'Black rubber'],[2,2,'Black rubber'],[2,3,'Oxblood • pleated'],
        [4,1,'skin'],[4,2,'leather'],[4,3,'ivory']]){
  const shot=RedlineShots[lens][detail],result=hits(shot)[0];
  assert.equal(result[0],expect,shot[0]+' centre');
  for(const [az,el] of [[-.041,-.024],[.041,.024]]){
    const d=hits(shot,az,el,390/844)[0][1];
    assert(d>shot[6]*.55,shot[0]+' close obstruction');
  }
}
const visible=(detail,u,v)=>hits(RedlineShots[2][detail],0,0,16/9,[[u,v]])[0][0];
assert.equal(visible(1,.25,0),'Printed instrument faces');
assert.equal(visible(2,0,.15),'Satin nickel');
assert.equal(visible(2,0,-.27),'Heel pad');
console.log('Camera sight lines clear in six inserts');
const wall=RedlineTableau(studio);
wall.resize(1920,1080);
assert.equal(wall.root.children.length,0);
wall.update(1);assert.equal(wall.active(),false);
wall.prime();const original=wall.root;wall.prime();
assert.equal(wall.root,original);
assert.equal(original.children.length,2);
wall.update(RedlineTime.still,1,null,null,0,0,0,0,0,0,true);
assert.equal(wall.active(),true);
const u=original.children[0].material.uniforms;
near(u.pixel.value.x,1/1920);
assert(u.suspension.value.length()>0);
wall.update(1,2,null,null,0,0,0,0,0,0);
assert.equal(wall.active(),false);
near(u.suspension.value.length(),0);
console.log('Desktop: on-demand glass and switch back OK');
