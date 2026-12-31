// The PNG stays an ordinary still. One short tEXt record in front of IDAT
// can restore a camera in either viewer. No pixels are used to recreate 3D.
globalThis.RedlinePostcard=(()=>{
  'use strict';
  const signature=[137,80,78,71,13,10,26,10];
  const tag='tEXtREDLINE\0';
  const decoder=new TextDecoder(),encoder=new TextEncoder();
  const names=['az','el','roll','distance','height','aspect','near','x','y','z','time'];
  const bounds=[[0,6.283186],[-.71,1.44],[-.19,.19],[.05,17],[.012,90],[.055,16],
                [.001,1],[-4.3,4.3],[0,1.7],[-5.1,5.1],[0,1]];
  function encode(view){
    const numeric=names.map(key=>view[key].toFixed(7));
    return '1 '+numeric.join(' ');
  }
  function parse(value){
    if(typeof value!=='string'||value.length>230||!/^1( -?\d+\.\d{7}){11}$/.test(value))return null;
    const data=value.slice(2).split(' ').map(Number),view={};
    for(let i=0;i<names.length;i++){
      const x=data[i],[lo,hi]=bounds[i];
      if(!Number.isFinite(x)||x<lo||x>hi)return null;
      view[names[i]]=x;
    }
    if(view.near>=view.distance||view.height/view.distance>20)return null;
    return view;
  }
  function crc(bytes){
    let c=0xffffffff;
    for(let b of bytes){
      c^=b;
      for(let k=0;k<8;k++)c=(c>>>1)^((c&1)?0xedb88320:0);
    }
    return (c^0xffffffff)>>>0;
  }
  async function stamp(file,view){
    const value=encode(view);
    if(!parse(value)||!file||file.type!=='image/png')throw Error('Invalid photograph');
    const text=encoder.encode(tag+value);
    const section=new Uint8Array(text.length+8);
    const words=new DataView(section.buffer);
    words.setUint32(0,text.length-4);section.set(text,4);
    words.setUint32(text.length+4,crc(text));
    // 8 signature bytes, 25 IHDR bytes, then the text section.
    return new Blob([file.slice(0,33),section,file.slice(33)],{type:'image/png'});
  }
  // Read only our own prefix. Do not decode an imported bitmap or take paths
  // or executable content from a photo.
  function unpack(bytes){
    if(bytes.length<56||!signature.every((v,i)=>bytes[i]===v))return null;
    const words=new DataView(bytes.buffer,bytes.byteOffset,bytes.length);
    if(words.getUint32(8)!==13||words.getUint32(12)!==0x49484452)return null;
    const end=41+words.getUint32(33);
    if(end+4>bytes.length||end>310||crc(bytes.subarray(37,end))!==words.getUint32(end))return null;
    const text=decoder.decode(bytes.subarray(37,end));
    return text.startsWith(tag)?parse(text.slice(tag.length)):null;
  }
  async function read(file){
    return unpack(new Uint8Array(await file.slice(0,320).arrayBuffer()));
  }
  // Fit both landscape and portrait imports inside the available film gate.
  function conform(view,aspect){
    const height=view.height*Math.max(1,view.aspect/aspect);
    return Math.min(9*view.distance,height);
  }
  return {encode,parse,stamp,unpack,read,conform};
})();
