// Geometry-only regression checks for the real web car with the seated V1 pilot.
// Distances use the same metre-based world space as the camera and the GLBs.
import assert from 'node:assert/strict';
import {T,car} from './scene.mjs';

const V=(...xyz)=>new T.Vector3(...xyz);
const mm=d=>(d*1000).toFixed(2);
const ray=new T.Raycaster();
function cast(obj,origin,direction,max){
  ray.set(V(...origin),V(...direction));
  ray.far=max;
  return ray.intersectObject(obj);
}
const cab=car.root.getObjectByName('Cabinetry');
const paint=car.body.children.find(o=>o.material.name==='Obsidian coachwork');
const stripe=car.body.children.find(o=>o.material.name==='Vermilion enamel');
const total=new Set();
let batches=0,tris=0,bytes=0;
for(const branch of car.root.children){
  if(branch===car.driver.root)continue;
  branch.traverse(o=>{
    if(!o.isMesh||o.name.startsWith('Driver / '))return;
    const g=o.geometry;
    batches++;
    tris+=(g.index?.count??g.attributes.position.count)*(o.isInstancedMesh?o.count:1)/3;
    if(total.has(g))return;
    total.add(g);
    for(const attr of Object.values(g.attributes)){
      assert(attr.array.every(Number.isFinite),'Invalid '+o.name+' attribute');
      bytes+=attr.array.byteLength;
    }
    if(g.index)bytes+=g.index.array.byteLength;
    if(o.isInstancedMesh)bytes+=o.instanceMatrix.array.byteLength;
  });
}
console.log('Car only:',batches,'batches,',tris,'render triangles,',
            (bytes/1048576).toFixed(2),'MiB of unique vertex, index and instance data');
const box=new T.Box3().setFromObject(car.body,true),size=box.getSize(V());
assert(Math.abs(size.z-4.665)<.009,'Coachwork length outside the camera rig');
assert(size.x>1.8&&size.x<2.02,'Coachwork width outside the camera rig');
for(const side of ['left','right']){
  const wheels=['Front','Rear'].map(axle=>car.root.getObjectByName(axle+' '+side));
  for(const wheel of wheels){
    assert(Math.abs(new T.Box3().setFromObject(wheel,true).min.y)<.0001,'Wheel contact');
  }
  assert.equal(wheels[0].children.length,wheels[1].children.length);
  wheels[0].children.forEach((o,i)=>assert.equal(o.geometry,wheels[1].children[i].geometry));
}
for(const sign of [-1,1]){
  const hits=cast(car.body,[sign*1.02,.62,.604],[-sign,0,0],.3);
  const bow=hits.filter(h=>h.object.name==='Polished nickel');
  const door=hits.find(h=>h.object===paint);
  assert(door&&bow.length>=2,'Missing handle or backing');
  const grip=door.distance-bow.at(-1).distance;
  assert(grip>.036&&grip<.052,'Hand clearance at pull centre');
  const jamb=cast(cab,[sign*.608,.777,-.092],[sign,0,0],.06)[0];
  assert(jamb&&jamb.distance>.008&&jamb.distance<.033,'Air vent to door clearance');
  const vent=cast(cab,[sign*.569,.777,-.05],[0,0,-1],.084);
  assert(vent.some(o=>o.object.name==='Satin nickel'),'Air vent louvres');
  console.log(sign<0?'Left':'Right','pull',mm(grip),'mm, vent to jamb',mm(jamb.distance),'mm');
}

// Sample triangle interiors, avoiding ambiguous edge hits. The 0.48 mm bias
// keeps the thin stripe clear of the paint as the camera pulls back.
const attr=stripe.geometry.attributes.position,indices=stripe.geometry.index;
let tested=0;
for(let k=0;k<indices.count;k+=3*59){
  const centre=V();
  for(let j=0;j<3;j++)centre.add(V().fromBufferAttribute(attr,indices.getX(k+j)));
  centre.multiplyScalar(1/3);
  if(Math.abs(centre.x)<.7)continue;
  const s=Math.sign(centre.x),origin=centre.clone().add(V(.002*s,0,0));
  const [h]=cast(paint,origin.toArray(),[-s,0,0],.009);
  assert(h&&Math.abs(h.distance-.00248)<.00012,'Detached pinstripe at z='+centre.z);
  tested++;
}
assert(tested>=30);
console.log('Enamel-to-panel fit:',tested,'samples');

// Short rays from visible shoe vertices meet the actual rubber relief,
// not the bounding box of a pedal or its underlying stainless plate.
const tread=cab.children.find(o=>o.material.name==='Black rubber');
const boots=[];
for(const key of ['boot','gusset','seam','thread','leather']){
  const part=car.root.getObjectByName('Driver / '+key);
  const a=part.geometry.attributes.position;
  for(let i=0;i<a.count;i++){
    const p=V().fromBufferAttribute(a,i).applyMatrix4(part.matrixWorld);
    if(p.y<.367&&p.z<-.302)boots.push(p);
  }
}
const axis=V(1,0,0),normal=V(0,0,-1).applyAxisAngle(axis,-.41);
for(const [name,x,z] of [['Clutch',-.447,-.40592],['Throttle',-.212,-.4356]]){
  let gap=Infinity;
  for(const p of boots){
    const q=p.clone().sub(V(x,.308,z)).applyAxisAngle(axis,.41);
    if(Math.abs(q.x)>.032||Math.abs(q.y)>.041)continue;
    const origin=p.clone().addScaledVector(normal,-.011);
    const [hit]=cast(tread,origin.toArray(),normal.toArray(),.052);
    if(hit)gap=Math.min(gap,hit.distance-.011);
  }
  assert(Math.abs(gap)<.001,name+' clearance '+mm(gap)+' mm');
  console.log(name,'sampled shoe clearance',mm(gap),'mm');
}
