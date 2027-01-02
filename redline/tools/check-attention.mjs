import assert from 'node:assert/strict';
import '../src/attention.js';
const rad=Math.PI/180;
const sample=(a,az=0,el=0,dt=1/60,active=true,d=2)=>
  ({...a.sample(-Math.sin(az*rad)*Math.cos(el*rad)*d,d*Math.sin(el*rad),
    -Math.cos(az*rad)*Math.cos(el*rad)*d,dt,active)});
const pose=(theta,elev=0)=>sample(RedlineAttention(),theta,elev);
const near=(a,b,e=1e-6)=>assert.ok(Math.abs(a-b)<e,[a,b]);
const home=pose(0),look=pose(90),back=pose(180);
assert.ok(look.yaw-home.yaw>.67);
assert.ok(look.eyes>.17);
near(back.eyes,0);near(back.yaw,6*rad);
near(pose(180).yaw,pose(-180).yaw);
near(pose(-115).yaw,pose(159).yaw);
assert.ok(pose(45,25).pitch<0&&pose(45,-25).pitch>0);
let count=0,last=pose(0);
const a=RedlineAttention();
for(let k=0;k<4320;k++){
  const current=sample(a,k*.25);
  assert.ok(Object.values(current).every(Number.isFinite));
  assert.ok(Math.abs(current.yaw-last.yaw)<.025);
  assert.ok(Math.abs(current.eyes-last.eyes)<.025);
  if(current.blink>0&&last.blink===0)count++;
  last=current;
}
assert.ok(count<7, 'Too many triggered blinks');
const actor=RedlineAttention();
sample(actor,0);
const catchUp=sample(actor,90,0,1/30);
assert.ok(catchUp.eyes/ look.eyes>(catchUp.yaw-home.yaw)/(look.yaw-home.yaw));
assert.deepEqual(sample(actor,10,0,0),catchUp);
assert.ok(Object.values(sample(actor,90,0,1/30,false)).every(x=>x===0));
const run=hz=>{
  const a=RedlineAttention();sample(a,0);
  let p;
  for(let i=0;i<hz/2;i++)p=sample(a,90,5,1/hz);
  return p;
};
near(run(20).yaw,run(120).yaw);
near(run(30).pitch,run(144).pitch);
const follow=RedlineAttention();
sample(follow,82);
let lastEye;
for(let i=0;i<60;i++)lastEye=sample(follow,179);
assert.ok(Math.abs(lastEye.yaw-back.yaw)<.002);
assert.ok(Math.abs(lastEye.eyes)<.001);
assert.ok(Object.values(sample(follow,0,0,1/24,true,0)).every(Number.isFinite));
console.log('Orbit response OK • eyes lead head • rear release • 3 continuous laps • 20–144 Hz • reset and hold');
