// The same data filter is used for the review, portable page and desktop scene.
export async function decode(buffer){
  const stream=new Blob([buffer]).stream().pipeThrough(new DecompressionStream('gzip'))
  const bin=await new Response(stream).arrayBuffer()
  const sz=new DataView(bin).getUint32(0,true)
  const meta=JSON.parse(new TextDecoder().decode(new Uint8Array(bin,4,sz)))
  const raw=bin.slice(4+sz)
  let temp=new Uint8Array(0)
  for(const [off,count,w,b,scale] of meta){
    const n=w*b,bytes=new Uint8Array(raw,off,count*n)
    if(temp.length<bytes.length)temp=new Uint8Array(bytes.length)
    temp.set(bytes)
    for(let j=0;j<n;j++){
      for(let i=j,k=j*count;i<bytes.length;i+=n)bytes[i]=temp[k++]
    }
    const v=b===2?new Uint16Array(raw,off,count*w):new Int32Array(raw,off,count*w)
    for(let i=w;i<v.length;i++)v[i]+=v[i-w]
    if(scale){
      const f=new Float32Array(raw,off,v.length)
      for(let i=0;i<v.length;i++)f[i]=v[i]/scale
    }
  }
  return raw
}
export function binary(name){
  const code=document.getElementById(name)
  const encoded=code.textContent.trim();code.remove()
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(encoded)
  const bytes=atob(encoded)
  const raw=new Uint8Array(bytes.length)
  for(let i=0;i<raw.length;i++)raw[i]=bytes.charCodeAt(i)
  return raw
}
