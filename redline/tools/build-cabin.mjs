// Match the new web cabin and the Blender fitting room in real-world metres.
import {createCanvas} from '@napi-rs/canvas';
import * as T from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {mkdir,writeFile} from 'node:fs/promises';
import '../src/studio.js';
import '../src/dials.js';
import '../src/upholstery.js';
import '../src/cockpit.js';
globalThis.FileReader??=class{
  async readAsArrayBuffer(blob){this.result=await blob.arrayBuffer();this.onloadend()}
};
const fitted=process.argv.includes('--ensemble');
const base=new URL(fitted?'../masters/vehicle/data/':'../blender/scratch/',import.meta.url);
await mkdir(base,{recursive:true});
const S=globalThis.RedlineStudio(T),car=new T.Group();
S.trimExport=true;
S.ensembleExport=fitted;
S.dialCanvas=createCanvas(2048,2048);
const cockpit=globalThis.RedlineCockpit(S,car);
await writeFile(new URL('instruments.png',base),S.dialCanvas.toBuffer('image/png'));
const materials=new Map();
let tris=0;
car.traverse(o=>{
  if(!o.isMesh)return;
  const {geometry:g,material:m}=o;
  if(m.name==='Printed instrument faces'){
    // The unattached Blender print atlas is set up after import. Compensate
    // here for the different origins of glTF image coordinates and CanvasTexture.
    const uv=g.attributes.uv;
    for(let i=0;i<uv.count;i++)uv.setY(i,1-uv.getY(i));
  }
  if(!materials.has(m)){
    const {kind,color}=m.userData;
    materials.set(m,new T.MeshStandardMaterial({name:'Cabin • '+m.name,color,metalness:kind===2||kind===20?.88:0,
       roughness:kind===2?.18:kind===17?.42:.58,transparent:m.transparent,opacity:m.transparent?.13:1,side:T.DoubleSide}));
  }
  o.material=materials.get(m);
  o.name='Cabin • '+m.name;
  const n=new T.Vector3(),normal=g.attributes.normal;
  for(let i=0;i<normal.count;i++){
    n.fromBufferAttribute(normal,i);
    if(n.lengthSq()<1e-12)n.set(0,1,0);
    n.normalize();normal.setXYZ(i,n.x,n.y,n.z);
  }
  for(const a of Object.values(g.attributes))if(!a.array.every(Number.isFinite))throw Error(m.name);
  tris+=(g.index?g.index.count:g.attributes.position.count)/3;
});
const bytes=await new GLTFExporter().parseAsync(cockpit.root,{binary:true,trs:true});
await writeFile(new URL('trim.glb',base),new Uint8Array(bytes));
console.log('Wrote trim.glb •',tris,'triangles •',materials.size,'materials • bytes',bytes.byteLength);
