// Use the very same clock and joint curves as the WebGL viewer.
const fs=require('node:fs'),path=require('node:path');
require('../../src/rhythm.js');
const dir=path.resolve(__dirname,'../scratch/seat');
function fromMesh(){
  const src=fs.readFileSync(path.join(dir,'driver-seated.glb'));
  return JSON.parse(src.toString('utf8',20,20+src.readUInt32LE(12))).extras.hand;
}
// During fitting the ring centres can be checked before the mesh bake.
const hand=process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2],'utf8')):fromMesh();
const rhythm=globalThis.RedlineRhythm(hand);
function stroke(t){
  const {mcp,pip,dip,roll}=rhythm.tap(t);
  return {t,angles:Array.from(mcp,(v,i)=>[v,pip[i],dip[i]]),roll};
}
const fps=60;
const uniform=(duration,fn)=>Array.from({length:Math.round(fps*duration)+1},(_,i)=>fn(i/fps));
const touch=uniform(2.6,stroke);
const beats=rhythm.notes.map(([t,i])=>({...stroke(t),i}));
const glance=uniform(5,t=>({t,...rhythm.glance(t-.92)}));
const blink=uniform(.6,t=>({t,closure:rhythm.blink(t-.25)}));
fs.writeFileSync(path.join(dir,'score.json'),JSON.stringify({fps,hand,touch,beats,glance,blink}));
console.log('Frames',touch.length,glance.length,blink.length,'beats',beats.length);
