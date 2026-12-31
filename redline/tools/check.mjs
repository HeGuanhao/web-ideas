// Validate a checkout outside the author's original workspace.
import assert from 'node:assert/strict';
import {open, readFile, readdir, stat} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve, dirname, relative, isAbsolute} from 'node:path';
import {Box3, Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {gunzipSync} from 'node:zlib';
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
      if(!['node_modules','.git','scratch','dist','renders'].includes(item.name)) await inspect(path);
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
  const pilot=file==='driver-web.glb';
  const bytes=await readFile(resolve(base,'models',file));
  assert.equal(bytes.toString('ascii',0,4),'glTF');
  assert.equal(bytes.readUInt32LE(4),2);
  assert.equal(bytes.readUInt32LE(8),bytes.length);
  const json=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString());
  assert(json.buffers.every(b=>!b.uri)&&!json.images?.length,'Unexpected external resources');
  const names=new Set(json.nodes.map(n=>n.name));
  if(pilot){
    const inline=await readFile(resolve(base,'models/driver-web.js'),'ascii');
    assert(inline.startsWith('globalThis.RedlineArchive="'));
    assert(bytes.equals(gunzipSync(Buffer.from(inline.split('"')[1],'base64'))),'Offline model differs from GLB');
    assert.equal(json.animations.length,1);
    assert.equal(json.animations[0].samplers.length,3);
    assert.equal(json.animations[0].channels.length,11);
    for(const [name,n] of Object.entries({Jersey:2,Breeze:3,Blink:6})){
      const moving=json.meshes.filter(m=>m.extras?.wind===name);
      assert.equal(moving.length,n);
      for(const m of moving){
        const prim=m.primitives[0],count=json.accessors[prim.attributes.POSITION].count;
        assert.equal(prim.targets.length,name==='Blink'?1:7);
        assert.equal(m.weights.length,prim.targets.length);
        if(name!=='Blink')assert.equal(json.accessors[prim.attributes.TEXCOORD_0].count,count);
        for(const target of prim.targets){
          assert.equal(json.accessors[target.POSITION].count,count);
          assert.equal(json.accessors[target.NORMAL].count,count);
        }
      }
    }
    for(const name of ['skin','brow','iris','sclera','acetate','lens','mouth','ivory','silk','leather','thread','knit','stripe','boot','pants'])
      assert(names.has('Driver / '+name),'Missing driver material '+name);
    for(const mesh of json.meshes){
      assert.equal(mesh.primitives.length,1);
      const a=mesh.primitives[0].attributes;
      const light=json.accessors[a._LIGHT];
      assert.equal(light.type,'VEC4');
      assert.equal(light.componentType,5121);
      assert.equal(light.normalized,true);
      assert.equal(light.count,json.accessors[a.POSITION].count);
      assert.equal(light.count,json.accessors[a.NORMAL].count);
    }
  }else for(const label of ['Pilot','Head','Face','Eyeglasses','Swept hair','Jacket',...(car?['Coachwork','Front left','Rear right']:[])])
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
  if(pilot){
    assert.equal(gltf.animations.length,1);
    assert.equal(gltf.animations[0].tracks.length,11);
    assert(Math.abs(gltf.animations[0].duration-89/42)<.0001);
    for(const track of gltf.animations[0].tracks){
      assert.equal(track.times.length,90);
      assert(track.values.every(n=>isFinite(n)&&Math.abs(n)<=1.00001));
    }
    const {min,max}=new Box3().setFromObject(scene,true);
    assert(Math.abs(min.x+.883)<.025&&Math.abs(min.y-.243)<.025&&Math.abs(min.z+.421)<.025,'Driver no longer seated');
    assert(Math.abs(max.x+.0596)<.025&&Math.abs(max.y-1.295)<.025&&Math.abs(max.z-.632)<.025,'Driver no longer seated');
  }
  assert(dim.x>0&&dim.y>0&&dim.z>0);
  assert(car?(dim.z>4.2&&dim.z<4.9&&dim.y>1.2&&dim.y<1.4):pilot?(dim.y>1.02&&dim.y<1.09):(dim.y>.42&&dim.y<.7));
  console.log(file,count,'meshes,',triangles,'triangles, XYZ metres',dim.toArray().map(x=>x.toFixed(3)).join(' × '));
}
await checkModel('redline-blockout.glb',true);
await checkModel('driver-blockout.glb',false);
await checkModel('driver-web.glb',false);

// The image names in the review strip are data, not literal HTML src links.
const board=resolve(base,'blender','review');
const texts=await readFile(resolve(board,'review.js'),'utf8');
const live=[...texts.matchAll(/'(live\/[\w-]+\.webp)'/g)].map(m=>m[1]);
assert.equal(new Set(live).size,18);
for(const [,name] of texts.matchAll(/'((?:studio|seated|live)\/[\w-]+\.(?:png|webp))'/g))
  await verifyFile(resolve(board,name));
for(let n=0;n<360;n+=5)await verifyFile(resolve(board,'turn','turn'+String(n).padStart(3,'0')+'.webp'));
for(const file of live){
  const img=await readFile(resolve(board,file));
  assert.equal(img.toString('ascii',0,4),'RIFF');
  assert.equal(img.toString('ascii',8,12),'WEBP');
  assert.equal(img.readUInt32LE(4)+8,img.length);
}
console.log('Review strip: 72 grey angles and',live.length,'colour stills');
await import('../wallpaper/thumbnails.js');
assert.equal(RedlineThumbs.length,10);
assert.equal(new Set(RedlineThumbs).size,10);
for(const thumb of RedlineThumbs){
  const img=Buffer.from(thumb,'base64');
  assert.equal(img.toString('ascii',0,4),'RIFF');
  assert.equal(img.toString('ascii',8,12),'WEBP');
  assert.equal(img.readUInt32LE(4)+8,img.length);
  assert(img.length<35000,'Use a thumbnail for the selection grid');
}
console.log('Wallpaper: ten distinct WebP previews');
// Re-encoded PNGs can look identical while losing the camera record.
await import('../src/postcard.js');
const photos=new Set();
for(const name of ['Roadster','Driver','Cockpit','Impact','Gaze','Departure','Overhead','Glove','Nape','Footwell']){
  const file=await open(resolve(base,'media/views','REDLINE-'+name+'.png'));
  const prefix=Buffer.alloc(320);
  try {
    const {bytesRead}=await file.read(prefix,0,prefix.length,0);
    assert.equal(bytesRead,prefix.length);
  } finally {await file.close();}
  assert.equal(prefix.readUInt32BE(16),3840);
  assert.equal(prefix.readUInt32BE(20),2160);
  const pose=RedlinePostcard.unpack(prefix);
  assert(pose,'Missing camera data in '+name);
  photos.add(RedlinePostcard.encode(pose));
}
assert.equal(photos.size,RedlineThumbs.length,'Each wallpaper requires a unique camera');
console.log('Media: ten distinct 4K views with valid camera data');
await import('./check-cinema.mjs');
await import('./check-framing.mjs');
await import('./check-aperture.mjs');
