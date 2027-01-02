// The hand rests a few millimetres above several differently curved surfaces.
// A small, chassis-local unsigned distance field lets those surfaces reflect
// the fingers even when the glove itself is outside the camera frame.
globalThis.RedlineContact=function(T){
  'use strict';
  const nx=80,ny=96,nz=212,xy=nx*ny,step=.0028;
  const low=new T.Vector3(-.918,.658,-.051),size=new T.Vector3(nx,ny,nz).multiplyScalar(step);
  const uniforms={sillMap:{value:null},sillMin:{value:low},sillSize:{value:size}};
  const live=typeof globalThis.RedlineRhythm==='function';
  // Bath the fixed forearm in a small distance field, then trace the moving
  // phalanges as tapered capsules. Sampling a static glove leaves a second,
  // motionless set of fingers in the chrome and black lacquer.
  const bones=live?Array.from({length:16},()=>new T.Vector4()):[];
  const previous=live?new Float32Array(4):null;
  let dirty=false;
  if(live)uniforms.fingerBone={value:bones};
  const step01=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
  function fingers(bind,u){
    if(!live||!bind.probes)return;
    const angles=[u.tap.value,u.pip.value,u.dip.value];
    for(let i=0;i<4;i++){
      const pose=angles[0].getComponent(i);
      if(Math.abs(pose-previous[i])>.036){dirty=true;previous[i]=pose}
      for(let j=0;j<4;j++){
        const k=4*i+j;
        let [x,d,h,arc,r]=bind.probes[k];
        const w=step01((x-392)/43)*step01((d-256)/94)*u.rock.value;
        for(let z=2;z>=0;z--){
          const [a,b,t]=bind.pivots[i*3+z];
          const angle=angles[z].getComponent(i)*(z===0?step01((d-a+10)/24):step01((arc-t+(z===1?10:8))/(z===1?21:16)));
          const c=Math.cos(angle),s=Math.sin(angle);
          const off=d-a;
          d=a+c*off+s*(h-b);h=b+c*(h-b)-s*off;
        }
        d+=w*.029*(h-286);
        h-=w*(.77+.024*(d-252));
        if(bind.frame){
          const m=bind.frame,b=bind.offset;
          const apply=j=>m[j][0]*x+m[j][1]*d+m[j][2]*h+b[j];
          bones[k].set(-.322-.001*apply(0),1.145-.001*apply(2),.418-.001*apply(1),r*.001);
        }else bones[k].set(-.322-x*.001,1.145-h*.001,.418-d*.001,r*.001);
      }
    }
  }
  function changed(){const x=dirty;dirty=false;return x}
  function mount(actor){
    // Sample the actual triangles, except those tracked by the dynamic field.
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
      const joint=live&&mesh.name==='Driver / leather'?g.getAttribute('studioLight'):null;
      for(let i=0,n=idx?idx.length:v.count;i<n;i+=3){
        if(joint&&joint.getY(idx?idx[i]:i)>.12&&joint.getZ(idx?idx[i]:i)>.22)continue;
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
  const active=live?`
    uniform vec4 fingerBone[16];
    void leatherTrace(vec3 p,vec3 ray,inout float gap,inout float shade){
      if(p.z<-.14 || p.z>.225 || p.y<.66)return;
      for(int i=0;i<4;i++){
        vec4 a=fingerBone[4*i];
        // Project the tapered segment onto the plane normal to the ray.
        // The penumbra broadens with the reflection's distance from paint.
        for(int j=1;j<4;j++){
          vec4 b=fingerBone[4*i+j];
          vec3 v=b.xyz-a.xyz,u=a.xyz-p;
          float l=max(1e-8,dot(v,v)),h=dot(ray,v);
          float t=clamp(-dot(u,v)/l,0.,1.);
          gap=min(gap,length(u+t*v)-mix(a.w,b.w,t));
          float s=clamp(dot(u,h*ray-v)/max(1e-8,l-h*h),0.,1.);
          vec3 delta=u+s*v;
          float dist=dot(delta,ray);
          float edge=length(delta-dist*ray)-mix(a.w,b.w,s);
          float pen=.0016+.085*max(0.,dist);
          float veil=(1.-smoothstep(-pen*.8,pen,edge))*smoothstep(-.008,.004,dist);
          shade=max(shade,veil*(1.-smoothstep(.056,.212,dist)));
          a=b;
        }
      }
    }
  `:'';
  const shader=`
    #if FINISH==1 || FINISH==2
    uniform highp sampler3D sillMap;
    uniform vec3 sillMin,sillSize;
    ${active}
    float hullGap(vec3 q){
      vec3 o=q-sillMin;
      vec3 inn=clamp(o,vec3(0.),sillSize);
      return textureLod(sillMap,inn/sillSize,0.).r*.0672+length(o-inn);
    }
    vec3 sillLight(vec3 p,vec3 ray,vec3 paint){
      if(p.x>-.676 || p.x<-.965 || p.y<.475 || p.y>.893 || p.z<-.26 || p.z>.685)return paint;
      float nearGap=hullGap(p);
      float localGap=nearGap,silhouette=0.;
      ${live?'leatherTrace(p,ray,localGap,silhouette);':''}
      float dim=mix(.405,1.,smoothstep(.0007,.023,localGap));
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
      float mask=max(silhouette,(1.-veil)*(1.-smoothstep(.052,.265,travel)));
      mask*=smoothstep(-.94,-.88,p.x)*(1.-smoothstep(-.736,-.676,p.x));
      mask*=smoothstep(.49,.615,p.y)*(1.-smoothstep(.83,.893,p.y));
      mask*=smoothstep(-.26,-.12,p.z)*(1.-smoothstep(.48,.68,p.z));
      vec3 stamp=vec3(.067,.035,.043)+vec3(.029,.017,.018)*max(0.,ray.y);
      return mix(paint,stamp,.812*mask)*dim;
    }
    #endif
  `;
  return {mount,uniforms,shader,changed,fingers};
};
