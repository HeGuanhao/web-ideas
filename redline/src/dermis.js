// A repeatable 48 mm skin patch. Two slopes, unlit mottling and a sparse
// follicle channel in linear space. The face shader projects this volume from
// the three local axes and modulates it by the artist's original skin masks.
globalThis.RedlineSkinPatch=function(T){
  'use strict';
  const size=512,area=size*size,border=size-1;
  const height=new Float32Array(area),tone=new Float32Array(area),root=new Float32Array(area);
  let seed=0x25d1b992;
  function random(){
    seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;
    return (seed>>>0)*2.3283064365386963e-10;
  }
  const addr=(x,y)=>(x&border)+((y&border)<<9);
  // Independent bands of shallow ridges and low contrast pigmentation.
  for(const [cell,scale,tint] of [[1,.09,.089],[2,.115,.086],[4,.098,.082],[8,.074,.060],[16,.038,.057],[32,.018,.07],[64,.01,.046]]){
    const n=size/cell,field=new Float32Array(n*n);
    for(let i=0;i<n*n;i++)field[i]=random()-.5;
    for(let y=0;y<size;y++){
      const a=y/cell,j=Math.floor(a),l=j*n,k=((j+1)%n)*n;
      const f=a-j,t=f*f*(3-2*f);
      for(let x=0;x<size;x++){
        const b=x/cell,i=Math.floor(b),u=(i+1)%n;
        const e=b-i,r=e*e*(3-2*e);
        const c=(1-r)*(field[l+i]*(1-t)+field[k+i]*t)+r*(field[l+u]*(1-t)+field[k+u]*t);
        height[y*size+x]+=scale*c;
        tone[y*size+x]+=tint*c;
      }
    }
  }
  // Vary the pore diameter, orientation, brightness and local ridge height.
  for(let i=0;i<12350;i++){
    const x=random()*size,y=random()*size;
    const a=.49+random()*.77,b=a*(1.07+random()*.63),angle=random()*3.142;
    const u=Math.cos(angle),v=Math.sin(angle),weight=.36+random()*.64;
    const chin=i%5===0;
    for(let j=-3;j<=3;j++)for(let k=-3;k<=3;k++){
      const dx=j+Math.floor(x)-x,dy=k+Math.floor(y)-y;
      const r=(dx*u+dy*v)**2/(a*a)+(dy*u-dx*v)**2/(b*b);
      if(r>10.)continue;
      const p=addr(j+Math.floor(x),k+Math.floor(y));
      const s=Math.exp(-r*1.33)*weight;
      const lip=.34*Math.exp(-r*.43)*weight;
      height[p]+=.437*(lip-s);
      tone[p]+=.253*(lip*.42-s);
      if(chin)root[p]+=s;
    }
  }
  const image=new Uint8ClampedArray(4*area);
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){
    const p=y*size+x;
    image[4*p]=127.5+(height[addr(x+1,y)]-height[addr(x-1,y)])*385;
    image[4*p+1]=127.5+(height[addr(x,y+1)]-height[addr(x,y-1)])*385;
    image[4*p+2]=128+tone[p]*337;
    image[4*p+3]=root[p]*339;
  }
  const tex=new T.DataTexture(new Uint8Array(image.buffer),size,size,T.RGBAFormat);
  tex.name='B / Skin relief';
  tex.wrapS=tex.wrapT=T.RepeatWrapping;
  tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;
  tex.generateMipmaps=true;tex.anisotropy=4;tex.needsUpdate=true;
  return tex;
};
