// Build a portable, no-network copy of the Blender proof gallery.
// Production builds must have every full-size frame and 72 original orbit frames.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { join, dirname, resolve, basename } from 'node:path';
import { readFile, writeFile, stat, mkdir } from 'node:fs/promises';
import { parseArgs } from 'node:util';
import assert from 'node:assert/strict';
const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here,'../../..');
const require = createRequire(join(root,'tools','package.json'));
const {createCanvas,loadImage} = require('@napi-rs/canvas');
const {values: args} = parseArgs({ options:{
  out: {type:'string'}, renders: {type:'string'}, frames: {type:'string'},
  'stills-only': { type:'boolean', default:false },
  draft: { type:'boolean', default:false }
}});
const spool = join(root,'blender','renders');
const renders = resolve(args.renders || join(spool,'head-v2-silver'));
const frames = resolve(args.frames || join(spool,'turn-v2-silver'));
const cache = join(spool,'silver-preview-cache');
const out = resolve(args.out || join(spool,args.draft ? 'draft.html':'REDLINE-V2-Head-Review.html'));
const refs = { 'ref-head':'Head-Turnaround','ref-body':'Body-Turnaround',
  'ref-face':'Window','ref-wheel':'AtWheel' };
const directory = JSON.parse(await readFile(join(here,'index.json'),'utf8'));
const groups = {}, pics = {}, orbit = [];
const seen = new Set();
const maybe = async p => {
  try { return await stat(p); } catch (e) { if (e.code!=='ENOENT') throw e; return null; }
};
await mkdir(cache,{recursive:true});
const keyFor = (id) => refs[id] ? join(root,'art','driver-v2','REDLINE-V2-'+refs[id]+'.png')
                                : join(renders,id+'.png');
function encode(img,width,quality) {
  const h = Math.round(img.height*width/img.width);
  const c = createCanvas(width,h), g = c.getContext('2d');
  g.imageSmoothingEnabled = true;
  g.imageSmoothingQuality = 'high';
  g.drawImage(img,0,0,width,h);
  const encoded = c.toBuffer('image/webp',quality);
  return encoded.toString('base64');
}
async function preview(id,path,props) {
  const file = join(cache,id+'.json');
  const stamp = [path,props.size,props.mtimeMs,2].join('|');
  if (await maybe(file)) {
    const saved = JSON.parse(await readFile(file,'utf8'));
    if (saved.stamp===stamp && saved.pic?.length===4) return saved.pic;
  }
  const img = await loadImage(await readFile(path));
  assert.ok(img.width>=480 && img.height>=280, 'Invalid source '+id);
  const pic = [img.width,img.height,encode(img,img.width,94),encode(img,318,84)];
  await writeFile(file,JSON.stringify({stamp,pic}));
  return pic;
}

for (const [name,items] of Object.entries(directory)) {
  const group = [];
  for (const item of items) {
    const id = item[0], file = keyFor(id);
    assert.ok(!seen.has(id),'Duplicate camera '+id);
    seen.add(id);
    const props = await maybe(file);
    if (args.draft && !props) continue;
    assert.ok(props?.size>3000,'Missing proof '+file);
    pics[id] = await preview(id,file,props);
    if (!args.draft && !refs[id]) assert.ok(pics[id][0]>=1800,'Low resolution '+id);
    group.push(item);
  }
  if (group.length) groups[name]=group;
}
assert.ok(pics.cover,'Missing cover');
if (!args['stills-only']) {
  for (let i=0;i<72;i++) {
    const file = join(frames,'az'+String(i*5).padStart(3,'0')+'.webp');
    const buf = await readFile(file);
    const im = await loadImage(buf);
    assert.ok(im.width===768 && im.height===960 && buf.length>5000,'Invalid rotation '+file);
    orbit.push([im.width,im.height,buf.toString('base64')]);
  }
}
const read = name => readFile(join(here,name),'utf8');
const data = JSON.stringify({version:2,groups,pics,orbit}).replaceAll('<','\\u003c');
const [style,js,template]=await Promise.all(['review.css','viewer.js','viewer.html'].map(read));
assert.ok(!js.includes('</script>'));
let html = template.replace('/* @css */',()=>style).replace('/* @app */',()=>js);
if (!orbit.length) {
  html = html.replace('环视由 72 个固定机位构成。','该版本仅包含静帧。')
             .replace('<button id="orbit"','<button hidden id="orbit"')
             .replace(/<dt>360° 环视<\/dt><dd>.*?<\/dd>/,'');
}
if (args.draft) html=html.replace('<h1>车手头部灰模','<h1>试排 · 车手头部');
assert.equal(html.split('__MEDIA__').length,2);
html=html.replace('__MEDIA__',()=>data);
await mkdir(dirname(out),{recursive:true});
await writeFile(out,html,'utf8');
const stats = await stat(out);
console.log(basename(out), Object.keys(pics).length,'stills,',orbit.length,'orbit views,',
  (stats.size/1048576).toFixed(1),'MiB');
