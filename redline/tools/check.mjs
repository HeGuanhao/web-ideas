// Validate a checkout outside the author's original workspace.
import assert from 'node:assert/strict';
import {readFile, readdir, stat} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve, dirname, relative, isAbsolute} from 'node:path';
import {Box3, Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {Script} from 'node:vm';
const base = fileURLToPath(new URL('../',import.meta.url));
let links = 0, code = 0;
async function verifyFile(path) {
  const rel = relative(base,path);
  assert(!rel.startsWith('..')&&!isAbsolute(rel), 'Asset outside project: ' + rel);
  const st = await stat(path);
  assert(st.isDirectory()||st.size>0,'Empty file: ' + rel);
  links++;
}
async function inspect(dir) {
  for(const item of await readdir(dir,{withFileTypes:true})) {
    const path=resolve(dir,item.name);
    if(item.isDirectory()) {
      if(!['node_modules','.git'].includes(item.name)) await inspect(path);
      continue;
    }
    if(item.name.endsWith('.js')) {
      new Script(await readFile(path,'utf8'),{filename:item.name});
      code++;
    }
    if(!/\.(html|md)$/.test(item.name))continue;
    const doc=await readFile(path,'utf8');
    const pattern=item.name.endsWith('html')?/(?:href|src)="([^"]+)"/g:/\]\(([^)]+)\)/g;
    for(const [,link] of doc.matchAll(pattern)) {
      if(/^(https?:|#|data:|mailto:)/.test(link))continue;
      await verifyFile(resolve(dirname(path),decodeURIComponent(link.split('#')[0])));
    }
  }
}
await inspect(base);
for(const file of ['00-driver.png','01-redline.png','02-close-up.png','03-departure.png'])
  await verifyFile(resolve(base,'art',file));
console.log('Checked',links,'local file references and',code,'browser scripts');
async function checkModel(file,car) {
  const bytes=await readFile(resolve(base,'models',file));
  assert.equal(bytes.toString('ascii',0,4),'glTF');
  assert.equal(bytes.readUInt32LE(4),2);
  assert.equal(bytes.readUInt32LE(8),bytes.length);
  const json=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString());
  assert(json.buffers.every(b=>!b.uri)&&!json.images?.length,'Unexpected external resources');
  const names=new Set(json.nodes.map(n=>n.name));
  for(const label of ['Pilot','Head','Face','Eyeglasses','Swept hair','Jacket',...(car?['Coachwork','Front left','Rear right']:[])])
    assert(names.has(label), 'Missing '+label);
  const gltf=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
  const scene=gltf.scene;
  scene.updateMatrixWorld(true);
  let count=0,triangles=0;
  scene.traverse(obj=>{
    if(!obj.isMesh)return;
    count++;
    const geo=obj.geometry,pos=geo.attributes.position;
    for(const attr of Object.values(geo.attributes))assert(attr.array.every(Number.isFinite),obj.name);
    const size=geo.index?.count??pos.count;
    assert(size>0&&size%3===0);
    if(geo.index)assert(geo.index.array.every(i=>i<pos.count));
    triangles+=size/3;
  });
  const dim=new Box3().setFromObject(scene,true).getSize(new Vector3());
  assert(dim.x>0&&dim.y>0&&dim.z>0);
  assert(car?(dim.z>4.2&&dim.z<4.9&&dim.y>1.2&&dim.y<1.4):(dim.y>.42&&dim.y<.7));
  console.log(file,count,'meshes,',triangles,'triangles, XYZ metres',dim.toArray().map(x=>x.toFixed(3)).join(' × '));
}
await checkModel('redline-blockout.glb',true);
await checkModel('driver-blockout.glb',false);
