// Transfer the render shell used by the live site. The old scale GLB remains
// in Blender as a muted reference. No driver or cabin is duplicated here.
import {mkdir,writeFile} from 'node:fs/promises';
import {createCanvas} from '@napi-rs/canvas';
import * as T from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import '../src/studio.js';
import '../src/coachwork.js';
import '../src/roadster.js';
globalThis.FileReader??=class{
  async readAsArrayBuffer(blob){this.result=await blob.arrayBuffer();this.onloadend()}
};
const base=new URL('../blender/scratch/',import.meta.url);
await mkdir(base,{recursive:true});
const number=createCanvas(1024,256);
globalThis.document={createElement(name){
  if(name!=='canvas')throw Error('Unexpected element '+name);
  return number;
}};
globalThis.RedlineCockpit=()=>null;
globalThis.RedlineDriver=()=>null;
const studio=RedlineStudio(T);
// Keep body panels separate in Blender. Lacing stays grouped by wheel.
const merge=studio.batch;
studio.batch=group=>group.name==='Coachwork'?group:merge(group);
const {root}=RedlineCar(studio);
await writeFile(new URL('registration.png',base),number.toBuffer('image/png'));
root.updateMatrixWorld(true);
const normal=new T.Vector3(),materials=new Map(),ids=new Map();
let tris=0;
root.traverse(o=>{
  if(!o.isMesh)return;
  const {geometry:g,material:m}=o;
  const ns=g.getAttribute('normal');
  for(let i=0;i<ns.count;i++){
    normal.fromBufferAttribute(ns,i);
    if(normal.lengthSq()<1.e-14)normal.set(0,1,0);
    normal.normalize();ns.setXYZ(i,normal.x,normal.y,normal.z);
  }
  for(const a of Object.values(g.attributes))if(!a.array.every(Number.isFinite))throw Error(m.name);
  if(m.name==='Enamel registration'){
    const uv=g.getAttribute('uv');
    for(let i=0;i<uv.count;i++)uv.setY(i,1-uv.getY(i));
  }
  if(!materials.has(m)){
    const {kind=2,color=0xb09e9e}=m.userData;
    materials.set(m,new T.MeshStandardMaterial({name:'Shell • '+m.name,color,
      metalness:[2,20,22].includes(kind)?.88:0,roughness:kind===1?.13:.27,transparent:m.transparent,opacity:m.transparent?.13:1,side:T.DoubleSide}));
  }
  o.material=materials.get(m);
  const k=(ids.get(m)||0)+1;
  ids.set(m,k);
  o.name=m.name+' / '+String(k).padStart(3,'0');
  tris+=(g.index?.count||g.attributes.position.count)/3;
});
const {min,max}=new T.Box3().setFromObject(root,true);
const length=max.z-min.z;
if(Math.abs(length-4.665)>.009)throw Error('Check shell length '+length);
const bytes=await new GLTFExporter().parseAsync(root,{binary:true,trs:true});
await writeFile(new URL('shell.glb',base),new Uint8Array(bytes));
console.log('Wrote shell.glb',tris,'triangles',length.toFixed(5),'m',bytes.byteLength,'bytes');
console.log(Array.from(materials.keys(),m=>m.name).join(', '));
