// Bundle the standing-study cameras, authoring reference and optional previous
// iteration. No server or runtime connection is used to view the result.
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { readFile, writeFile, mkdir, stat } from 'node:fs/promises'
import { parseArgs } from 'node:util'
import assert from 'node:assert/strict'

const here = dirname(fileURLToPath(import.meta.url))
const root = resolve(here,'../../..')
const {createCanvas, loadImage} = createRequire(join(root,'tools/package.json'))('@napi-rs/canvas')
const {values: opts} = parseArgs({options: {
  renders:{type:'string'}, detail:{type:'string'}, previous:{type:'string'},
  previousHands:{type:'string'}, rake:{type:'string'}, orbit:{type:'string'}, output:{type:'string'},
  chest:{type:'boolean',default:false},hands:{type:'boolean',default:false},previousRake:{type:'string'},
  car:{type:'boolean',default:false},draft:{type:'boolean',default:false}
}})
const folder = resolve(opts.renders || join(root,'blender/renders/driver-v2-b/plates'))
const detail = resolve(opts.detail || folder)
const out = resolve(opts.output || join(folder,'REDLINE-V2-B-Review.html'))
const cache = join(root,'blender/scratch/figure/viewer-cache')
const ref = join(root,'art/driver-v2/REDLINE-V2-Body-Turnaround.png')
const src = {}, items = [], orbit = []
await mkdir(cache,{recursive:true})
const exists = async p => { try {return await stat(p)}catch(e){if(e.code!=='ENOENT')throw e} }
async function frame(key,file){
  const info = await exists(file)
  if(!info && opts.draft)return false
  assert(info?.size>100,'Missing camera still '+file)
  const stamp = [file,info.mtimeMs,info.size,96].join('|')
  const memo=join(cache,key+'.json')
  if(await exists(memo)){
    const saved=JSON.parse(await readFile(memo,'utf8'))
    if(saved.stamp===stamp){src[key]=saved.frame;return true}
  }
  const buf = await readFile(file)
  const pic = await loadImage(buf)
  const {width,height}=pic
  assert(width>450 && height>260,'Check resolution for '+key)
  let data=buf
  if(!file.endsWith('.webp')){
    const canvas=createCanvas(width,height)
    canvas.getContext('2d').drawImage(pic,0,0)
    data=canvas.toBuffer('image/webp',96)
  }
  src[key]=[width,height,data.toString('base64')]
  await writeFile(memo,JSON.stringify({stamp,frame:src[key]}))
  return true
}
if(!opts.car&&!opts.hands){
  await frame('drawing',ref)
  assert.deepEqual(src.drawing.slice(0,2),[1561,1008],'Please recalibrate the art-sheet anchors')
}
const rows=opts.hands ? {
  '拇指':[['thumb64','手背'],['thumb6','侧面'],['thumb-110','掌心']],
  '手套':[['glove64','手背'],['glove6','虎口'],['glove-110','掌心'],['glove-40','指腹'],['glove124','指节']]
} : opts.chest ? {
  '前胸':[['jacket0','正面'],['jacket32','斜前'],['jacket90','侧面'],['jacket180','背面']],
  '上身':[['facing0','正面'],['facing32','斜前'],['facing90','侧面'],['facing180','背面'],['torso34','斜侧近景']],
  '全身':[['line0','正面'],['line32','左前'],['line90','左侧'],['line180','背面']]
} : opts.car ? {
  '外形':[['Front-Quarter','车头'],['Rear-Quarter','车尾'],['Front-Profile','前侧'],['Rear-Profile','后侧'],['Roadster','整车']],
  '细节':[['Headlamp','前灯'],['Taillamp','尾灯'],['Tailpipes','排气管'],['Exterior-Handle','门把手'],['Wheel-Red','车轮'],['Glass','破镜']],
  '座舱':[['Cockpit','驾驶舱'],['Steering-Detail','方向盘'],['Radio','收音机'],['Console','中控'],['Glovebox','手套箱'],['Door','车门'],['Seat-Detail','座椅'],['Footwell','脚舱']],
  '内饰细节':[['Door-Release','门锁'],['Window-Winder','摇把'],['Passenger-Floor','副驾'],['Pedal-Profile','踏板']],
  '材质':[['Paint-Rubber','车漆与轮胎'],['Lacquer-Neutral','漆面'],['Sidewall-Neutral','胎壁'],['Leather-Audit','皮革'],['Wood-Shift','木纹'],['Trim-Finishes','饰面']],
} : {
  '上身':[['facing0','正面'],['facing32','斜前'],['facing90','左侧'],['facing180','背面'],['torso34','斜侧近景']],
  '全身':[['line0','正面'],['line32','左前'],['line90','左侧'],['line180','背面'],['line-90','右侧'],['line-32','右前'],['catalog25','棚拍斜前'],['catalog0','棚拍正面'],['catalog90','棚拍侧面'],['catalog180','棚拍背面']],
  '夹克':[['jacket0','正面'],['jacket90','侧面'],['jacket180','背面'],['knit','领口'],['raglan','肩缝'],['caplight','肩头'],['weft','袖窿'],['elbow','肘弯'],['band','下摆'],['jersey','针织'],['selvedge','袋口']],
  '手套':[['glove64','手背'],['glove-110','掌心'],['glove6','虎口'],['glove-40','指腹'],['glove124','指节'],['cuff82','罗纹'],['cuff14','收口']],
  '裤装':[['leg','整体'],['rise0','前裆'],['seat154','后腰'],['knee0','膝前'],['knee54','膝侧'],['knee180','膝后'],['hem0','裤脚正面'],['hem22','搭在鞋面'],['hem90','侧面'],['hem-42','斜侧'],['twill','斜纹']],
  '鞋履':[['shoes','正面'],['sole','侧面'],['vamp','鞋面'],['heel','后跟']]
}
for(const [name,shots] of Object.entries(rows)){
  const group=[]
  for(const [key,title] of shots){
    const hands = /^(glove|cuff|thumb)/.test(key)
    const file=join(hands?detail:folder,(opts.car?'REDLINE-Car-':'')+key+'.png')
    if(!await frame(key,file))continue
    const prev=opts.car?folder:(hands?opts.previousHands:opts.previous)
    if(prev){
      const old=join(prev,(opts.car?'REDLINE-Car-Before-Form-':'')+key+'.png')
      if(await exists(old))await frame('old_'+key,old)
    }
    if(!opts.car&&opts.rake){
      const rake=join(opts.rake,key+'.png')
      if(await exists(rake)){
        await frame('rake_'+key,rake)
        if(opts.previousRake && src['old_'+key]){
          const previous=join(opts.previousRake,key+'.png')
          if(await exists(previous)){
            await frame('old_rake_'+key,previous)
            assert.deepEqual(src['old_rake_'+key].slice(0,2),src['rake_'+key].slice(0,2))
          }
        }
        const [w,h]=src[key],[rw,rh]=src['rake_'+key]
        assert(Math.abs(w/h-rw/rh)<.003,'Light comparison mismatched '+key)
      }
    }
    group.push({key,title})
  }
  if(group.length)items.push({name,group})
}
if(opts.orbit){
  const names = (await import('node:fs/promises')).readdir
  const frames=(await names(opts.orbit)).filter(f=>/^spin_\d+\.webp$/.test(f)).sort()
  assert(frames.length>=4 && frames.length%4===0,'The rotation has missing views')
  for (let i=0;i<frames.length;i++){
    const key='spin_'+String(i).padStart(3,'0')
    assert.equal(frames[i],key+'.webp')
    if(await frame(key,join(opts.orbit,frames[i])))orbit.push(key)
  }
}
assert(items.length,'No renders found')
const [html,css,js]=await Promise.all(['plate.html','plate.css','plate.js'].map(f=>readFile(join(here,f),'utf8')))
const data=JSON.stringify({src,items,orbit,car:!!opts.car,chest:!!opts.chest,hands:!!opts.hands}).replaceAll('<','\\u003c')
const brandFile=await exists(join(root,'index.html'))?join(root,'index.html'):join(here,'brand.svg')
const brand=(await readFile(brandFile,'utf8')).match(/<svg class="brand"[\s\S]*?<\/svg>/)?.[0]
assert(brand,'Missing REDLINE wordmark')
const page=html.replace('<!-- logo -->',()=>brand).replace('/* style */',()=>css).replace('/* run */',()=>js).replace('/* pictures */',()=>data)
assert(!page.includes('src="http'))
await mkdir(dirname(out),{recursive:true})
await writeFile(out,page)
console.log(out, '•',(Buffer.byteLength(page)/1048576).toFixed(1),'MiB •',items.map(x=>x.group.length),'stills •',orbit.length,'orbital views')
