// Shared, scene-linear microfacet lobes and contact shadows. The poster palette
// is specified in display RGB. Only the lighting calculations use linear RGB.
globalThis.RedlineAtelier=function(T,renderer){
  'use strict';
  const maps=globalThis.RedlineMaps, loader=new T.TextureLoader();
  const opt=renderer.capabilities, sampler={},images=[];
  for(const [name,source] of Object.entries(maps)){
    let resolved,rejected;
    images.push(new Promise((ok,bad)=>{resolved=ok;rejected=bad}));
    const tex=loader.load(source,()=>resolved(),undefined,()=>rejected(Error('Missing '+name)));
    tex.wrapS=tex.wrapT=T.RepeatWrapping;
    tex.anisotropy=Math.min(6,renderer.capabilities.getMaxAnisotropy());
    tex.name=name;
    sampler[name]={value:tex};
  }
  globalThis.RedlineMaps=null;
  const rig={
    shadowMapStudio:{value:null},lightSpace:{value:new T.Matrix4()},shadowStep:{value:0},
    flare:{value:0},carOffset:{value:new T.Vector3()},look:{value:new T.Vector2()},gaze:{value:new T.Vector2()},
    sway:{value:0},pulse:{value:0},inkPass:{value:0}
  };
  const contact=RedlineContact(T);
  const uniforms={...rig,...sampler,...contact.uniforms};
  // Compile the fixed Vogel disk to straight-line taps. This avoids
  // derivative-dependent shadow compares inside a translated D3D loop.
  const taps=Array.from({length:12},(_,i)=>{
    const a=i*2.39996323,r=Math.sqrt((i+.45)/12);
    const x=(r*Math.cos(a)).toFixed(7),y=(r*Math.sin(a)).toFixed(7);
    return 'acc+=compareLight(s,vec2('+x+','+y+')*radius,slope,bias);';
  }).join('\n      ');
  const brdf=`
    uniform vec3 carOffset;
    uniform float flare,shadowStep;
    uniform highp sampler2DShadow shadowMapStudio;
    uniform mat4 lightSpace;
    uniform sampler2D woolColor,woolNormal,woolProperties;
    uniform sampler2D hideColor,hideNormal,hideProperties;
    const vec3 lampDir=vec3(-.5453,.7428,-.3886);
    const vec3 rimDir=vec3(.304,.411,.859);
    vec3 linearOf(vec3 c){return c*c;}
    vec3 expose(vec3 c){return sqrt(max(c,vec3(0.)));}
    float compareLight(vec3 s,vec2 delta,vec2 slope,float bias){
      float z=s.z-bias+clamp(dot(delta,slope),-.00143,.00143);
      return textureLod(shadowMapStudio,vec3(s.xy+delta,z),0.);
    }
    float visibility(vec3 p,vec3 n,float k){
      vec3 s=(lightSpace*vec4(p-carOffset+n*.00047,1.)).xyz*.5+.5;
      vec3 edge=min(s,1.-s);
      float coverage=smoothstep(.008,.09,min(edge.x,min(edge.y,edge.z)));
      if(coverage<.001 || shadowStep<.000001)return 1.;
      float slant=max(0.,dot(n,lampDir));
      float bias=.00029+.00085*(1.-slant);
      float reach=1.-textureLod(shadowMapStudio,vec3(s.xy,s.z-.0082),0.);
      float radius=shadowStep*mix(2.38,4.05,reach);
      // Correct the receiver plane over the kernel on sunward surfaces.
      // The key spans 2.38 m laterally and 4.50 m in depth.
      vec2 slope=(mat3(lightSpace)*n).xy*(2.38*2.38/9.)/max(.27,slant);
      slope*=smoothstep(.08,.32,slant);
      float acc=0.;
      ${taps}
      return mix(1.,acc*.08333333,coverage);
    }
    // Isotropic Trowbridge-Reitz with the correlated Smith masking term.
    vec3 ggx(vec3 n,vec3 v,vec3 l,float rough,vec3 f0){
      vec3 h=normalize(l+v);
      float nl=sat(dot(n,l)),nv=max(.0001,sat(dot(n,v)));
      float nh=sat(dot(n,h)),vh=sat(dot(v,h));
      float a=max(.0036,rough*rough), a2=a*a;
      float x=nh*nh*(a2-1.)+1.;
      float D=a2/(3.14159*x*x);
      float g=nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2);
      vec3 F=f0+(1.-f0)*pow(1.-vh,5.);
      return nl*F*(D*.5/max(.001,g));
    }
    // A cotangent frame in world space, derived from metre-scaled panel UVs.
    mat3 basis(vec3 n,vec3 p,vec2 st){
      vec3 qx=dFdx(p),qy=dFdy(p);
      vec2 dx=dFdx(st),dy=dFdy(st);
      vec3 b=cross(qy,n),c=cross(n,qx);
      vec3 t=b*dx.x+c*dy.x, u=b*dx.y+c*dy.y;
      float scale=inversesqrt(max(1.e-28,max(dot(t,t),dot(u,u))));
      return mat3(t*scale,u*scale,n);
    }
    vec3 knitSurface(inout vec3 n,vec3 p,vec2 st,float relief){
      vec3 color=texture2D(woolColor,st).rgb,mask=texture2D(woolProperties,st).rgb;
      vec3 detail=texture2D(woolNormal,st).xyz*2.-1.;
      detail.xy*=relief;
      n=normalize(basis(n,p,st)*detail);
      float tone=dot(color,vec3(.3,.6,.1))/.303;
      return vec3(mix(1.,tone,.94),clamp(mask.g+.115,.53,.96),mask.r);
    }
    // Blend three tangent frames across each glove and the curved leather rolls.
    // The coordinates are at rest in car space, even when the car passes the pane.
    vec3 hideSurface(inout vec3 n,vec3 p,float tiles,float relief){
      vec3 g=p*tiles;
      vec3 w=pow(abs(n),vec3(6.));
      w/=max(.001,w.x+w.y+w.z);
      vec3 cx=texture2D(hideColor,g.zy).rgb, cy=texture2D(hideColor,g.xz).rgb, cz=texture2D(hideColor,g.xy).rgb;
      vec3 ax=texture2D(hideProperties,g.zy).rgb, ay=texture2D(hideProperties,g.xz).rgb, az=texture2D(hideProperties,g.xy).rgb;
      vec2 nx=texture2D(hideNormal,g.zy).xy*2.-1.;
      vec2 ny=texture2D(hideNormal,g.xz).xy*2.-1.;
      vec2 nz=texture2D(hideNormal,g.xy).xy*2.-1.;
      vec3 d=vec3(0.,nx.y,nx.x)*w.x+vec3(ny.x,0.,ny.y)*w.y+vec3(nz,0.)*w.z;
      n=normalize(n+relief*(d-n*dot(n,d)));
      vec3 v=ax*w.x+ay*w.y+az*w.z;
      float tone=dot(cx*w.x+cy*w.y+cz*w.z,vec3(.51,.37,.12))/.236;
      return vec3(mix(1.,tone,.70),clamp(.158+.48*v.g,.29,.62),v.r);
    }
    vec3 leather(vec3 base,vec3 p,vec3 n,vec3 v,vec3 sampleRGB,float occ,float shot,float gloss){
      float nl=max(0.,dot(lampDir,n)),nv=max(0.,dot(n,v));
      vec3 r=reflect(-v,n);
      float ao=(.43+.57*sampleRGB.z)*occ;
      float rough=sampleRGB.y*gloss;
      float edge=pow(1.-nv,4.);
      vec3 D=linearOf(base*sampleRGB.x);
      vec3 envLight=vec3(.22,.198,.228)+vec3(.28,.24,.24)*(.5+.5*n.y);
      envLight+=vec3(.33,.044,.029)*max(0.,dot(rimDir,n));
      vec3 glossy=ggx(n,v,lampDir,rough,vec3(.035))*shot*vec3(1.06,.985,.935);
      glossy+=ggx(n,v,rimDir,rough,vec3(.04))*vec3(1.62,.145,.093)*(.65+flare);
      vec3 indirect=env(r,p,rough*1.4);
      vec3 c=D*(envLight+vec3(1.,.94,.91)*nl*.91*shot)+glossy;
      c+=linearOf(indirect)*(.008+.082*edge)*(1.-rough*.46);
      c+=vec3(.062,.006,.005)*pow(max(0.,dot(rimDir,n)),6.)*(.12+edge);
      c+=vec3(.102,.049,.035)*flare*(.07+edge)*nl;
      return expose(c*ao*ao);
    }
    float stain(vec2 q){
      vec2 a=floor(q),f=fract(q);
      f=f*f*(3.-2.*f);
      return mix(mix(hash(a),hash(a+vec2(1.,0.)),f.x),mix(hash(a+vec2(0.,1.)),hash(a+1.),f.x),f.y);
    }
    vec3 walnut(vec3 p,vec3 dye,float wheel){
      vec2 q=mix(vec2(p.x+.37*p.z,p.y-.11*p.x),vec2(p.x-p.y*.5,p.z+.627*p.y),wheel);
      float w=stain(q*vec2(5.,13.))+.41*stain(q*vec2(19.,77.));
      vec2 c=q*vec2(21.,167.);
      c.y+=9.*w+.27*sin(7.*c.x);
      float grain=.72*stain(c)+.28*stain(c*vec2(1.62,4.8));
      float stripe=sin(c.y*2.+grain*4.)*.13;
      return dye*(.643+.65*grain+stripe)+vec3(.061,.025,.007)*w;
    }
  `;
  // World-space shadow rig is locked to the chassis. The depth pass excludes
  // film glass and the optical surfaces. Its map can be reused across view changes.
  function mount(car,driver){
    contact.mount(car);
    const n=Math.min(opt.maxTextureSize,matchMedia('(pointer:coarse)').matches?1024:2048);
    const depth=new T.WebGLRenderTarget(n,n,{minFilter:T.NearestFilter,magFilter:T.NearestFilter,depthBuffer:true});
    depth.depthTexture=new T.DepthTexture(n,n,T.UnsignedIntType);
    depth.depthTexture.compareFunction=T.LessEqualCompare;
    depth.depthTexture.minFilter=depth.depthTexture.magFilter=T.LinearFilter;
    const key=new T.OrthographicCamera(-1.19,1.19,1.19,-1.19,.08,4.58);
    const target=new T.Vector3(-.109,.752,.121);
    key.position.copy(target).addScaledVector(new T.Vector3(-.5453,.7428,-.3886),2.42);
    key.lookAt(target);key.updateMatrixWorld();
    rig.lightSpace.value.multiplyMatrices(key.projectionMatrix,key.matrixWorldInverse);
    rig.shadowMapStudio.value=depth.depthTexture;
    rig.shadowStep.value=1/n;
    const casters=new T.Scene();
    const solid=new T.MeshDepthMaterial({side:T.DoubleSide,colorWrite:false});
    const actors=driver.shadowMaterial;
    car.updateMatrixWorld(true);
    car.traverse(m=>{
      if(!m.isMesh||m.material.transparent||m.isInstancedMesh||m.material.name==='acetate')return;
      // Wheels and undercarriage are already represented by floor contacts.
      const bbox=m.geometry.boundingBox;
      if(!m.geometry.attributes.studioLight&&!m.geometry.boundingBox)m.geometry.computeBoundingBox();
      if((bbox||m.geometry.boundingBox)?.max.y<.15&&!m.geometry.attributes.studioLight)return;
      const actor=!!m.geometry.attributes.studioLight;
      const c=new T.Mesh(m.geometry,actor?actors:solid);
      c.matrixAutoUpdate=false;c.matrix.copy(m.matrixWorld);
      if(m.morphTargetInfluences)c.morphTargetInfluences=m.morphTargetInfluences;
      casters.add(c);
    });
    let lastWeight=-3,lastYaw=-3,lastPitch=-3,lastLift=-3,valid=false;
    function draw(force=false){
      const a=driver.gust(),b=rig.look.value.x,c=rig.look.value.y;
      if(valid&&!force&&Math.abs(a-lastWeight)<.081&&Math.abs(b-lastYaw)<.0105
          &&Math.abs(c-lastPitch)<.0085&&Math.abs(rig.sway.value-lastLift)<.508)return;
      lastLift=rig.sway.value;
      lastWeight=a;lastYaw=b;lastPitch=c;valid=true;
      renderer.setRenderTarget(depth);
      renderer.clear(true,true,false);
      renderer.render(casters,key);
      renderer.setRenderTarget(null);
    }
    return {draw,invalidate(){valid=false}};
  }
  return {uniforms,rig,brdf,mount,contact,ready:Promise.all(images)};
};
