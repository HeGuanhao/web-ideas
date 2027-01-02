// Scene colour and depth are resolved before the shattering pane is drawn.
// Thresholded bloom and a short ray march for headlamp haze are evaluated at
// lower resolution. There is no full-frame veil over the portrait.
globalThis.RedlineDevelop=function(S,renderer,objects,wallpaper){
  'use strict';
  const {T}=S;
  const compact=matchMedia('(pointer:coarse)').matches;
  const hdr=!compact&&renderer.extensions.has('EXT_color_buffer_float');
  const kind=hdr?T.HalfFloatType:T.UnsignedByteType;
  const samples=Math.min(compact?2:4,renderer.capabilities.maxSamples||0);
  function target(depth=false,msaa=0){
    return new T.WebGLRenderTarget(1,1,{type:kind,depthBuffer:depth,stencilBuffer:false,samples:msaa,
      generateMipmaps:false,minFilter:T.LinearFilter,magFilter:T.LinearFilter});
  }
  const raw=target(true,samples);
  raw.depthTexture=new T.DepthTexture(1,1,T.UnsignedIntType);
  // Preserve a subpixel highlight on the edge of tapered shards. Avoid a
  // second multisample allocation on compact devices and large desktops.
  const glass=target(true,wallpaper||compact?0:Math.min(2,samples));
  const small=target(), blur=target(),wide=target(),mist=target();
  const passCamera=new T.Camera(),pass=new T.Scene();
  const quad=new T.Mesh(new T.PlaneGeometry(2,2));
  quad.frustumCulled=false;pass.add(quad);
  const u={focusPlane:{value:new T.Vector3()},image:{value:raw.texture},glow:{value:small.texture},smear:{value:wide.texture},
    zbuffer:{value:raw.depthTexture},pixel:{value:new T.Vector2()},axis:{value:new T.Vector2()},
    opacity:{value:1},tailA:{value:new T.Vector3()},tailB:{value:new T.Vector3()},halation:{value:new T.Vector3()},
    depthScale:{value:new T.Vector3()},diffuser:{value:0},unproject:{value:new T.Matrix4()},
    origin:{value:new T.Vector3()},offset:S.atelier.rig.carOffset,flash:S.atelier.rig.flare};
  const vertexShader='varying vec2 q;void main(){q=uv;gl_Position=vec4(position.xy,0.,1.);}';
  function program(name,body){
    return new T.ShaderMaterial({name,vertexShader,depthWrite:false,depthTest:false,uniforms:u,fragmentShader:`
      varying vec2 q;
      uniform sampler2D image,glow,smear,zbuffer;
      uniform vec2 axis,pixel;
      uniform float diffuser,flash;
      uniform mat4 unproject;
      uniform vec3 origin,offset;
      float grain(vec2 v){
        vec3 a=fract(v.xyx*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);
      }
      `+body});
  }
  const copy=program('Refraction underlay','void main(){gl_FragColor=texture2D(image,q);}');
  const highlight=program('Headlamps / diffusion',`
    vec3 exposed(vec2 uv){
      vec4 lit=texture2D(image,uv);
      // A grazing ray at a silhouette may resolve to a non-finite HDR
      // texel. It must not seed both wide diffusion passes.
      if(any(isnan(lit))||any(isinf(lit)))return vec3(0.);
      vec3 v=lit.rgb*(.756+.244*lit.a);
      float e=dot(v,vec3(.29,.58,.13));
      return v*max(0.,smoothstep(.645,1.05,e)*.695+smoothstep(1.,1.55,e)*.33);
    }
    void main(){
      vec2 off=pixel*.96;
      vec3 color=.25*(exposed(q+off)+exposed(q-off)+exposed(q+vec2(off.x,-off.y))+exposed(q+vec2(-off.x,off.y)));
      if(diffuser>.0001){
        // Integrate only along the unoccluded camera ray. The light volume has
        // a finite throw and two slightly divergent cones below the bonnet.
        float depth=texture2D(zbuffer,q).r;
        vec4 pj=unproject*vec4(q*2.-1.,2.*depth-1.,1.);
        vec3 endPos=pj.xyz/pj.w-origin;
        vec3 d=normalize(endPos);
        float start=max(.018,length(origin-offset)-4.8);
        float stop=min(length(endPos),start+6.7);
        float stepSize=max(0.,stop-start)/16.;
        float haze=0.;
        float bias=.5+.52*(grain(gl_FragCoord.xy)-.5);
        for(int i=0;i<16;i++){
          vec3 p=origin+d*(start+(float(i)+bias)*stepSize)-offset;
          float z=-p.z-2.196;
          float radius=.111+.156*max(.0,z);
          vec2 v=vec2(abs(p.x)-.60-.045*z,p.y-.584+.083*z);
          float intensity=exp(-1.97*dot(v,v)/(radius*radius));
          haze+=intensity*smoothstep(.0,.064,z)*exp(-.96*max(0.,z))*stepSize;
        }
        color+=vec3(1.,.628,.395)*haze*diffuser*2.15;
      }
      gl_FragColor=vec4(color,1.);
    }`);
  const soften=program('Panchromatic bloom',`
    void main(){
      vec3 c=texture2D(image,q).rgb*.227027;
      c+=(texture2D(image,q+axis*1.384615).rgb+texture2D(image,q-axis*1.384615).rgb)*.316216;
      c+=(texture2D(image,q+axis*3.230769).rgb+texture2D(image,q-axis*3.230769).rgb)*.07027;
      gl_FragColor=vec4(c,1.);
    }`);
  const composite=program('Final colour',`
    uniform vec3 depthScale,tailA,tailB,halation,focusPlane;
    uniform float opacity;
    vec3 taillight(vec3 lamp){
      vec2 v=(q-lamp.xy)*vec2(halation.y,1.)*halation.z;
      float edge=max(abs(lamp.x-.5),abs(lamp.y-.5));
      float z=texture2D(zbuffer,lamp.xy).r;
      float clearance=depthScale.x/(depthScale.y-z)-depthScale.x/(depthScale.y-lamp.z);
      float visible=smoothstep(-.126,-.062,clearance)*(1.-smoothstep(.472,.513,edge));
      float flare=.66*exp(-dot(v,v)*623.)+.18*exp(-dot(v,v)*87.);
      float strip=exp(-abs(v.y)*134.-abs(v.x)*5.2);
      float glint=exp(-abs(v.y-.009)*413.-abs(v.x)*7.7)+exp(-abs(v.y+.008)*536.-abs(v.x)*8.9);
      return visible*(vec3(1.,.092,.057)*flare+vec3(.839,.014,.028)*(.686*strip+.192*glint));
    }
    // Short, tapered strokes on the near side of a step in depth. The
    // threshold is measured in view space and scales with the pixel footprint.
    // Neither the car paint nor the face highlights are edge detected.
    float stroke(float mask){
      if(mask<.01||depthScale.z<=.0)return 0.;
      vec2 s=vec2(pixel.x,0.),t=vec2(0.,pixel.y);
      vec4 farZ=vec4(texture2D(zbuffer,q-s).r,texture2D(zbuffer,q+s).r,
                  texture2D(zbuffer,q-t).r,texture2D(zbuffer,q+t).r);
      float z=texture2D(zbuffer,q).r;
      float dist=depthScale.x/(depthScale.y-z);
      float span=dist*depthScale.z;
      vec4 stepZ=depthScale.x/(depthScale.y-farZ)-dist;
      vec4 edge=smoothstep(.0018+2.23*span,.0069+6.2*span,stepZ);
      return min(1.,.773*dot(edge,vec4(1.)))*mask;
    }
    // Depth-aware soft focus for the seated portrait. The falloff follows
    // the actor in view space. Depth tests protect eyelashes and frame edges.
    vec3 portrait(vec3 center){
      float z=depthScale.x/(depthScale.y-texture2D(zbuffer,q).r);
      float defocus=max(0.,abs(z-focusPlane.x)-focusPlane.y);
      float amount=1.-exp(-defocus/max(.064,.159*focusPlane.x));
      float radius=amount*focusPlane.z;
      if(radius<.34)return center;
      vec3 light=center;float weight=1.;
      float limit=.065+.14*defocus;
      vec2 off=vec2(.731,.682);
      for(int i=0;i<16;i++){
        vec2 at=q+off*sqrt((float(i)+.5)*.0625)*pixel*radius;
        off=mat2(-.737369,.67549,-.67549,-.737369)*off;
        float depth=depthScale.x/(depthScale.y-textureLod(zbuffer,at,0.).r);
        float w=1.-smoothstep(limit*.18,limit,abs(z-depth));
        vec3 c=textureLod(image,at,0.).rgb;
        w*=1.+.42*smoothstep(.54,.97,c.g);
        light+=w*c;weight+=w;
      }
      return light/weight;
    }
    void main(){
      vec4 lit=texture2D(image,q);
      vec3 c=lit.rgb;
      float line=stroke(1.-lit.a);
      if(focusPlane.z>.01){
        c=portrait(c);
        // Pull the saturated cyclos and seat into wine tones when
        // exposing for the face. Leave skin and pale silver neutral.
        float red=smoothstep(.19,.51,c.r-max(c.g,c.b))*(1.-smoothstep(.36,.61,c.g/max(.001,c.r)));
        float strength=smoothstep(.0,.84,focusPlane.z)*red;
        c=mix(c,vec3(c.r*.486,c.g*.67+.037*c.r,c.b*.7+.059*c.r),strength);
      }
      // Preserve black ink and skin mids. Compress just specular shoulders.
      vec3 excess=max(vec3(0.),c-.849);
      c=min(c,vec3(.849))+excess/(1.+excess*4.62);
      vec3 c1=texture2D(glow,q).rgb;
      vec3 c2=texture2D(smear,q).rgb;
      c+=(.091+.223*flash)*c1+(.157+.273*flash)*c2;
      c=mix(c,vec3(.067,.032,.043),.745*line);
      if(halation.x>.001)c+=halation.x*(taillight(tailA)+taillight(tailB));
      vec2 p=(q-.5)*vec2(1.35,1.21);
      c*=1.-.196*pow(min(1.,dot(p,p)),1.47);
      c=(c-.33)*vec3(1.041,1.028,1.03)+.33;
      c+=vec3(.003,.0015,.006)*(1.-smoothstep(.004,.23,c.r));
      c+=.012*(grain(gl_FragCoord.xy)-.5);
      gl_FragColor=vec4(c,opacity);
    }`);
  composite.transparent=true;
  // Read one resolved depth texel from the last picture, before bloom and
  // breakaway glass. This includes the animated mesh, but not its clear lenses.
  const tap=new T.WebGLRenderTarget(1,1,{depthBuffer:false,stencilBuffer:false,
    generateMipmaps:false,type:T.UnsignedByteType,minFilter:T.NearestFilter,magFilter:T.NearestFilter});
  const rgba=new Uint8Array(4),pickUV=new T.Vector2();
  u.pickUV={value:pickUV};
  const sample=program('Focal point',`
    uniform vec2 pickUV;
    void main(){
      float value=floor(texture2D(zbuffer,pickUV).r*16777215.);
      vec3 bytes=mod(floor(value/vec3(65536.,256.,1.)),256.);
      gl_FragColor=vec4(bytes/255.,1.);
    }`);
  let resolved=false;
  function point(u0,v0,dest){
    if(!resolved||wallpaper||u0<0||v0<0||u0>=1||v0>=1)return false;
    pickUV.set((Math.floor(u0*raw.width)+.5)/raw.width,(Math.floor(v0*raw.height)+.5)/raw.height);
    const prev=renderer.getRenderTarget();
    try{
      paint(sample,raw,tap);
      renderer.readRenderTargetPixels(tap,0,0,1,1,rgba);
    }finally{renderer.setRenderTarget(prev)}
    const depth=(rgba[0]*65536+rgba[1]*256+rgba[2])/16777215;
    if(!rgba[3]||depth<=0||depth>=1)return false;
    dest.set(2*pickUV.x-1,2*pickUV.y-1,2*depth-1).applyMatrix4(u.unproject.value);
    return true;
  }
  function resize(w,h,profile=1){
    resolved=false;
    if(wallpaper){
      // Allocate only on first use and release the old attachments when
      // changing profile, even if the visible window size stays the same.
      const aa=profile>0&&!compact&&w*h<=2800000?Math.min(2,samples):0;
      if(aa!==glass.samples){
        glass.dispose();
        glass.samples=aa;
      }
    }
    const low=compact?4:3;
    raw.setSize(w,h);
    if(!wallpaper&&objects.active())glass.setSize(w,h);
    u.pixel.value.set(1/w,1/h);
    small.setSize(Math.ceil(w/low),Math.ceil(h/low));
    blur.setSize(small.width,small.height);
    wide.setSize(Math.ceil(small.width/2),Math.ceil(small.height/2));
    mist.setSize(wide.width,wide.height);
  }
  function paint(material,input,out,x=0,y=0){
    quad.material=material;u.image.value=input.texture;
    u.axis.value.set(x/input.width,y/input.height);
    renderer.setRenderTarget(out);
    renderer.render(pass,passCamera);
  }
  function frame(scene,cam,sz){
    renderer.setRenderTarget(raw);renderer.setClearColor(0x100609,1);
    const ink=!objects.active()&&sz<1.72;
    const factor=cam.far/(cam.far-cam.near);
    u.depthScale.value.set(factor*cam.near,factor,ink?2./(raw.height*cam.projectionMatrix.elements[5]):0);
    const matte=S.atelier.rig.inkPass;
    matte.value=ink?1:0;
    const focus=cam.userData.portrait;
    if(focus&&!objects.active()){
      u.focusPlane.value.set(focus.d,focus.band,Math.min(8.1,focus.scale*raw.height*(compact?.0033:.0049)));
    }else u.focusPlane.value.set(0,0,0);
    renderer.clear();renderer.render(scene,cam);
    matte.value=0;
    let source=raw;
    if(objects.active()){
      if(glass.width!==raw.width||glass.height!==raw.height)glass.setSize(raw.width,raw.height);
      renderer.setRenderTarget(glass);renderer.clear();
      paint(copy,raw,glass);
      objects.draw(renderer,cam,raw.texture,raw.depthTexture);
      source=glass;
    }else if(wallpaper&&glass.width>1){
      glass.setSize(1,1);
    }
    u.unproject.value.multiplyMatrices(cam.matrixWorld,cam.projectionMatrixInverse);
    u.origin.value.copy(cam.position);
    // The two anamorphic trails stay locked to their lenses when orbiting.
    // Fade out before a macro shot or if the body is hiding a lens.
    const offset=u.offset.value;
    const dist=cam.position.distanceTo(offset),fade=T.MathUtils.smoothstep;
    const strength=fade((cam.position.z-offset.z)/dist,.31,.62)*fade(dist,3.12,5.19)
      *(1-fade(cam.position.y/dist,.3,.57));
    u.halation.value.set(strength,cam.aspect,Math.max(.69,sz/2.81));
    if(strength>.001){
      u.tailA.value.set(-.611,.529,2.213).add(offset).project(cam).multiplyScalar(.5).addScalar(.5);
      u.tailB.value.set( .611,.529,2.213).add(offset).project(cam).multiplyScalar(.5).addScalar(.5);
    }
    u.diffuser.value=objects.active()?(.22+.79*u.flash.value)*Math.min(1,Math.max(0,(sz-.9)/1.28)):0;
    paint(highlight,source,small);
    paint(soften,small,blur,1.22,0);
    paint(soften,blur,small,0,1.13);
    paint(soften,small,mist,3.72,0);
    paint(soften,mist,wide,0,1.96);
    paint(composite,source,null);
    resolved=true;
  }
  function photo(scene,cam,height){
    // Repaint the exact last pose. Release the large MSAA attachments before
    // going to print resolution so an export does not need two 4K scenes.
    const w0=raw.width,h0=raw.height,aa=raw.samples,ag=glass.samples;
    const canvas=renderer.domElement,gl=renderer.getContext();
    const small=compact||(navigator.deviceMemory&&navigator.deviceMemory<4);
    const cap=Math.min(small?2160:3840,gl.getParameter(gl.MAX_RENDERBUFFER_SIZE),renderer.capabilities.maxTextureSize);
    const pixels=small?2536448:8294400;
    const a=cam.aspect;
    const sh=Math.min(cap,cap/a,Math.sqrt(pixels/a));
    const w=Math.round(a*sh),h=Math.round(sh);
    const large=w!==w0||h!==h0;
    const projection=cam.projectionMatrix.clone();
    function format(rw,rh){
      renderer.setSize(rw,rh,false);
      objects.resize(rw,rh);
      resize(rw,rh);
      if(glass.width>1&&!objects.active())glass.setSize(1,1);
    }
    try{
      if(large){
        format(w,h);
        raw.samples=0;glass.samples=0;
      }
      // A rotated grid of subpixel camera samples shares a single HDR
      // scene target. Blend in the drawing buffer before taking the PNG.
      // No extra full-resolution colour texture or 4K MSAA is required.
      const grid=!large&&aa>=4?[[0,0]]:small?
        [[-.25,.125],[.25,-.125]]:[[-.125,-.375],[.375,-.125],[-.375,.125],[.125,.375]];
      for(let i=0;i<grid.length;i++){
        cam.projectionMatrix.copy(projection);
        cam.projectionMatrix.elements[8]+=2*grid[i][0]/w;
        cam.projectionMatrix.elements[9]+=2*grid[i][1]/h;
        cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
        u.opacity.value=1/(i+1);
        frame(scene,cam,height);
      }
      return new Promise((resolve,reject)=>{
        canvas.toBlob(file=>file?resolve(file):reject(Error('No PNG data')),'image/png');
      });
    }finally{
      u.opacity.value=1;
      cam.projectionMatrix.copy(projection);
      cam.projectionMatrixInverse.copy(projection).invert();
      if(large){
        format(w0,h0);raw.samples=aa;glass.samples=ag;
      }
    }
  }
  return {resize,frame,point,photo};
};
