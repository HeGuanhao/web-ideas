// The hand rests a few millimetres above several differently curved surfaces.
// A small, chassis-local unsigned distance field lets those surfaces reflect
// the fingers even when the glove itself is outside the camera frame.
globalThis.RedlineContact=function(T){
  'use strict';
  const nx=80,ny=96,nz=212,xy=nx*ny,step=.0028;
  const low=new T.Vector3(-.918,.658,-.051),size=new T.Vector3(nx,ny,nz).multiplyScalar(step);
  const uniforms={sillMap:{value:null},sillMin:{value:low},sillSize:{value:size}};
  function mount(actor){
    // Sample the actual triangles, including the inner faces of all four
    // fingertips. The grip and cuff are pinned in both animation clips.
    const work=new Uint16Array(xy*nz),max=24*24;
    work.fill(max);
    const a=new T.Vector3(),b=a.clone(),c=a.clone(),edge=a.clone();
    function mark(x,y,z){
      const i=Math.floor(x),j=Math.floor(y),k=Math.floor(z);
      if(i>=0&&i<nx&&j>=0&&j<ny&&k>=0&&k<nz){
        const id=i+nx*j+xy*k;
        const delta=(x-i-.5)**2+(y-j-.5)**2+(z-k-.5)**2;
        if(delta<.49)work[id]=0;
      }
    }
    let count=0;
    actor.traverse(mesh=>{
      if(!mesh.isMesh||!/^Driver \/ (leather|knit|stripe|gusset|seam)$/.test(mesh.name))return;
      const g=mesh.geometry,v=g.getAttribute('position'),idx=g.index?.array;
      for(let i=0,n=idx?idx.length:v.count;i<n;i+=3){
        a.fromBufferAttribute(v,idx?idx[i]:i);
        if(a.x>-.660||a.z>.57||a.y<.63)continue;
        b.fromBufferAttribute(v,idx?idx[i+1]:i+1);
        c.fromBufferAttribute(v,idx?idx[i+2]:i+2);
        a.sub(low).multiplyScalar(1/step);
        b.sub(low).multiplyScalar(1/step).sub(a);
        c.sub(low).multiplyScalar(1/step).sub(a);
        const d=Math.ceil(1.55*Math.sqrt(Math.max(b.lengthSq(),c.lengthSq(),edge.subVectors(b,c).lengthSq())));
        if(d<1||d>86)continue;
        b.multiplyScalar(1/d);c.multiplyScalar(1/d);
        for(let u=0;u<=d;u++)for(let r=0;r<=d-u;r++){
          mark(a.x+u*b.x+r*c.x,a.y+u*b.y+r*c.y,a.z+u*b.z+r*c.z);
        }
        count++;
      }
    });
    // Separable squared Euclidean distance transform. Saturation limits the
    // influence to 24 cells and lets empty scanlines return immediately.
    const sites=new Int32Array(nz),cost=new Int32Array(nz),starts=new Float32Array(nz);
    function line(base,stride,n){
      let k=-1;
      for(let i=0,p=base;i<n;i++,p+=stride){
        const w=work[p];if(w===max)continue;
        const f=w+i*i;
        let x;
        while(k>=0){
          x=(f-cost[k])/(2*(i-sites[k]));
          if(x>starts[k])break;
          k--;
        }
        k++;sites[k]=i;cost[k]=f;starts[k]=k?x:-Infinity;
      }
      if(k<0)return;
      let j=0;
      for(let i=0,p=base;i<n;i++,p+=stride){
        while(j<k&&starts[j+1]<i)j++;
        work[p]=Math.min(max,cost[j]+i*(i-2*sites[j]));
      }
    }
    for(let z=0;z<nz;z++){
      for(let y=0;y<ny;y++)line(z*xy+y*nx,1,nx);
      for(let x=0;x<nx;x++)line(z*xy+x,nx,ny);
    }
    for(let i=0;i<xy;i++)line(i,xy,nz);
    const lut=Uint8Array.from({length:max+1},(_,i)=>Math.round(Math.sqrt(i)*255/24));
    const pixels=new Uint8Array(work.length);
    // Filter just the first few cells of the distance ramp. This softens
    // the reflected silhouette without erasing the gaps between fingers.
    for(let i=0;i<pixels.length;i++){
      const x=lut[work[i]];
      if(x>68||i<xy||i>=pixels.length-xy||i%nx===0||i%nx===nx-1){pixels[i]=x;continue;}
      const s=lut[work[i-1]]+lut[work[i+1]]+lut[work[i-nx]]+
        lut[work[i+nx]]+lut[work[i-xy]]+lut[work[i+xy]];
      pixels[i]=Math.round((x*6+s)/12);
    }
    const tex=new T.Data3DTexture(pixels,nx,ny,nz);
    tex.format=T.RedFormat;
    tex.name='Paint  /  reflection below the wrist';
    tex.minFilter=tex.magFilter=T.LinearFilter;
    tex.unpackAlignment=1;tex.generateMipmaps=false;tex.needsUpdate=true;
    uniforms.sillMap.value=tex;
    return count;
  }
  const shader=`
    #if FINISH==1 || FINISH==2
    uniform highp sampler3D sillMap;
    uniform vec3 sillMin,sillSize;
    float hullGap(vec3 q){
      vec3 o=q-sillMin;
      vec3 inn=clamp(o,vec3(0.),sillSize);
      return textureLod(sillMap,inn/sillSize,0.).r*.0672+length(o-inn);
    }
    vec3 sillLight(vec3 p,vec3 ray,vec3 paint){
      if(p.x>-.676 || p.x<-.965 || p.y<.475 || p.y>.893 || p.z<-.26 || p.z>.685)return paint;
      float nearGap=hullGap(p);
      float dim=mix(.405,1.,smoothstep(.0007,.023,nearGap));
      float range=max(.001,nearGap*.89),veil=1.,travel=range;
      for(int i=0;i<16;i++){
        if(range>.275)break;
        float d=hullGap(p+ray*range);
        float blur=.0021+.072*range;
        float seen=smoothstep(.00165,.00165+blur,d);
        if(seen<veil){veil=seen;travel=range;}
        if(veil<.015)break;
        range+=max(.0017,.88*d);
      }
      float mask=(1.-veil)*(1.-smoothstep(.052,.265,travel));
      mask*=smoothstep(-.94,-.88,p.x)*(1.-smoothstep(-.736,-.676,p.x));
      mask*=smoothstep(.49,.615,p.y)*(1.-smoothstep(.83,.893,p.y));
      mask*=smoothstep(-.26,-.12,p.z)*(1.-smoothstep(.48,.68,p.z));
      vec3 stamp=vec3(.067,.035,.043)+vec3(.029,.017,.018)*max(0.,ray.y);
      return mix(paint,stamp,.812*mask)*dim;
    }
    #endif
  `;
  return {mount,uniforms,shader};
};
