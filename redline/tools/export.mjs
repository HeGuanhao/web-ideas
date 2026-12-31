// Regenerate only the transfer meshes. Never overwrite the artist's .blend or final GLB.
import { writeFile, mkdir } from 'node:fs/promises';
import * as T from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import '../src/studio.js';
import '../src/portrait.js';
import '../src/driver.js';
import './reference-trim.mjs';
import '../src/roadster.js';

// Three r160 uses FileReader for the binary container, which Node lacks.
class BinaryReader {
  readAsArrayBuffer(blob) {
    blob.arrayBuffer().then(buffer => {
      this.result = buffer;
      this.onloadend?.();
    });
  }
}
globalThis.FileReader ??= BinaryReader;
const dir = new URL('../models/', import.meta.url);
await mkdir(dir, {recursive: true});
const studio = globalThis.RedlineStudio(T);
const merge = studio.batch;
// Keep the face, hair locks, garment and bodywork as separate editable pieces.
// The wheels stay batched by material so each spoke doesn't become an object.
studio.batch = g => /^(Front|Rear) /.test(g.name) ? merge(g) : g;
const {root, driver, body} = globalThis.RedlineCar(studio);
const person = driver.driver;
driver.head.rotation.set(-.041, .583, -.053);
const materials = new Map();
function standard(mat) {
  if (materials.has(mat)) return materials.get(mat);
  const {kind, color} = mat.userData;
  const glass = kind === 8 || kind === 13;
  const converted = new T.MeshStandardMaterial({
    name: mat.name, color, side:T.DoubleSide,
    metalness: kind === 2 ? .88 : kind === 1 ? .48 : .0,
    roughness: glass ? .08 : kind === 2 ? .18 : kind === 1 ? .23 : kind === 12 ? .25 : .63,
    transparent:glass, opacity:kind === 8 ? .19 : kind === 13 ? .058 : 1
  });
  materials.set(mat, converted);
  return converted;
}
const counts = new Map();
root.traverse(obj => {
  if (obj.isGroup && !obj.name) obj.name = obj.parent === body ? 'Interior part' : 'Detail';
  if (!obj.isMesh) return;
  const g = obj.geometry, key = obj.material.name;
  const index = 1 + (counts.get(key) || 0);
  counts.set(key, index);
  obj.name = key + '_' + String(index).padStart(3, '0');
  obj.material = standard(obj.material);
  // Studio shaders use world coordinates and have no texture images to transfer.
  // Omit the placeholder UV channel. A production UV unwrap is still required.
  g.deleteAttribute('uv');
  const normals = g.attributes.normal;
  const n = new T.Vector3();
  for (let i=0; i<normals.count; ++i) {
    n.fromBufferAttribute(normals, i);
    if (n.lengthSq() < 1e-14) n.set(0,1,0);
    n.normalize();
    normals.setXYZ(i,n.x,n.y,n.z);
  }
});

async function save(name, object) {
  const exporter = new GLTFExporter();
  const bytes = await exporter.parseAsync(object,{binary:true,trs:true,onlyVisible:true});
  await writeFile(new URL(name,dir),new Uint8Array(bytes));
  console.log(name, bytes.byteLength, 'bytes');
}
await save('redline-blockout.glb',root);
root.remove(person);
person.position.set(0,0,0);
driver.head.rotation.set(0,0,0);
await save('driver-blockout.glb',person);
