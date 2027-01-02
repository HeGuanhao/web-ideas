// Index-only collapses preserve an exact correspondence to the rigged source.
const { MeshoptSimplifier:mesh }=require('meshoptimizer');
const fs=require('node:fs');
(async()=>{
  await mesh.ready;
  const lines=require('node:readline').createInterface({input:process.stdin,terminal:false});
  for await (const line of lines) {
    const {file, nv, nt, stride, count, flags}=JSON.parse(line);
    const bytes=fs.readFileSync(file);
    let o=bytes.byteOffset;
    function take(C,n){const a=new C(bytes.buffer,o,n);o+=n*C.BYTES_PER_ELEMENT;return a;}
    const indices=take(Uint32Array,3*nt),pos=take(Float32Array,3*nv);
    const attrs=take(Float32Array,nv*stride),locks=take(Uint8Array,nv);
    const [dst,error]=mesh.simplifyWithAttributes(indices,pos,3,attrs,stride,Array(stride).fill(1),locks,count*3,1,flags);
    fs.writeFileSync(file,Buffer.from(dst.buffer,dst.byteOffset,dst.byteLength));
    console.log(JSON.stringify([dst.length/3,error]));
  }
})().catch(e=>{console.error(e);process.exit(1);});
