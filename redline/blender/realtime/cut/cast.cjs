// The two checked B2 exports share a skeleton and all animated driver channel IDs.
// Copy whole encoded views, including sparse values, so the selective closeups
// never requantize a vertex or change the contact frames in the original take.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const {gzipSync,gunzipSync}=require('node:zlib')
const assert=require('node:assert/strict')
const select=['iris','lashline','lashes','lashes_2','lashes_3','lid','brow','roots','locks','veil','flyaway','glace']
const texture=['stroma','iris-light','undercoat']
function transport(buffer){
  const block=gunzipSync(buffer)
  const skip=block.readUInt32LE(0)+4
  const records=JSON.parse(block.toString('ascii',4,skip))
  const glb=block.subarray(skip)
  const offset=28+glb.readUInt32LE(12)
  const doc=JSON.parse(glb.toString('utf8',20,offset-8))
  const filters=new Map(records.map(([at,...rest])=>[at-offset,rest]))
  return {doc,bin:glb.subarray(offset),filters}
}
const pad=b=>(4-b%4)%4
const uint=k=>{const b=Buffer.alloc(4);b.writeUInt32LE(k,0);return b}
// Rebuild bounds from the actual unpacked positions. Source accessors describe
// the pre-filtered floats, which can differ by a quantization step at either end.
// This is a header-only change and includes the implicit zeroes in sparse morphs.
function bounds(a,src){
  if(!a.min||a.type!=='VEC3')return
  assert.equal(a.componentType,5126)
  const part=a.sparse?a.sparse.values:a
  if(part.bufferView===undefined)return
  const view=src.doc.bufferViews[part.bufferView]
  const count=a.sparse?.count??a.count
  const lo=a.sparse&&count<a.count?0:Infinity
  const offset=(view.byteOffset||0)+(part.byteOffset||0)
  const filter=src.filters.get(offset)
  const bytes=src.bin.subarray(offset,offset+count*12)
  if(filter)assert.deepEqual(filter.slice(0,3),[count,3,4])
  assert(!view.byteStride||view.byteStride===12)
  for(let k=0;k<3;k++){
    let min=lo,max=-lo,q=0
    for(let i=0;i<count;i++){
      let n
      if(filter){
        const j=i+(k*4)*count
        const delta=bytes[j]|bytes[j+count]<<8|bytes[j+2*count]<<16|bytes[j+3*count]<<24
        q=(q+delta)|0
        n=Math.fround(q/filter[3])
      }else n=bytes.readFloatLE(i*12+k*4)
      min=Math.min(min,n);max=Math.max(max,n)
    }
    assert(Number.isFinite(min)&&Number.isFinite(max))
    a.min[k]=min;a.max[k]=max
  }
}
function compose(a,b,options={}){
  const choose=options.select||select
  const images=options.texture||texture
  const small=transport(a),large=transport(b)
  const doc=structuredClone(small.doc)
  for(const key of ['skins','animations'])assert.deepEqual(doc[key],large.doc[key],key+' out of register')
  assert.deepEqual(doc.materials.slice(0,37),large.doc.materials.slice(0,37))
  const picked=new Set()
  let triangles=0
  for(const key of choose){
    const i=doc.meshes.findIndex(m=>m.name==='Driver_'+key)
    assert.ok(i>=0,key)
    assert.deepEqual(doc.meshes[i],large.doc.meshes[i])
    for(const p of doc.meshes[i].primitives){
      picked.add(p.indices)
      triangles+=(large.doc.accessors[p.indices].count-doc.accessors[p.indices].count)/3
      for(const index of Object.values(p.attributes))picked.add(index)
      for(const target of p.targets||[])for(const index of Object.values(target))picked.add(index)
    }
  }
  const views=[],pieces=[],filters=[],map=new Map()
  let offset=0
  function transfer(info,src){
    if(!('bufferView'in info))return
    const id=info.bufferView,tag=(src===large?'b':'a')+id
    if(map.has(tag)){info.bufferView=map.get(tag);return}
    const from=src.doc.bufferViews[id],start=from.byteOffset||0,end=start+from.byteLength
    const f=src.filters.get(start)
    if(f)filters.push([offset,...f])
    map.set(tag,views.length)
    info.bufferView=views.length
    views.push({...from,byteOffset:offset})
    pieces.push(src.bin.subarray(start,end),Buffer.alloc(pad(end)))
    offset+=from.byteLength+pad(end)
  }
  for(let i=0;i<doc.accessors.length;i++){
    const source=picked.has(i)?large:small
    const accessor=structuredClone(source.doc.accessors[i])
    bounds(accessor,source)
    transfer(accessor,source)
    if(accessor.sparse){
      transfer(accessor.sparse.indices,source)
      transfer(accessor.sparse.values,source)
    }
    doc.accessors[i]=accessor
  }
  doc.images.forEach((item,i)=>{
    const source=images.includes(item.name)?large:small
    const image=structuredClone(source.doc.images[i])
    assert.equal(image.name,item.name)
    transfer(image,source)
    doc.images[i]=image
  })
  doc.bufferViews=views
  doc.buffers=[{byteLength:offset}]
  doc.extras.revision='B2 / REDLINE film'
  const data=Buffer.from(JSON.stringify(doc))
  const text=Buffer.concat([data,Buffer.alloc(pad(data.length),32)])
  const at=28+text.length
  const glb=Buffer.concat([Buffer.from('glTF'),uint(2),uint(at+offset),uint(text.length),Buffer.from('JSON'),text,uint(offset),Buffer.from('BIN\0'),...pieces])
  assert.equal(glb.length,at+offset)
  const records=Buffer.from(JSON.stringify(filters.map(([pos,...f])=>[pos+at,...f])))
  const bytes=gzipSync(Buffer.concat([uint(records.length),records,glb]),{level:9})
  console.log('B2 inserts +'+triangles+' triangles, '+bytes.length+' bytes')
  return bytes
}
function assemble(a,b,options={}){
 const preview=process.env.CHECK
 if(!preview)return compose(a,b,options)
 const sum=crypto.createHash('sha256').update(fs.readFileSync(__filename)).update(a).update(b).update(JSON.stringify(options)).digest('hex')
 const cache=path.join(preview,'transport.'+(options.id||'r4')),proof=cache+'.key'
 if(fs.existsSync(cache)&&fs.existsSync(proof)&&fs.readFileSync(proof,'utf8')===sum)return fs.readFileSync(cache)
 fs.mkdirSync(preview,{recursive:true})
 const data=compose(a,b,options)
 fs.writeFileSync(cache,data);fs.writeFileSync(proof,sum)
 return data
}
module.exports=assemble
