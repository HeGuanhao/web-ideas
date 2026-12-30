globalThis.RedlineSet = function(S,scene,renderer) {
  const {T,group,extrude,vec,polygon,surface}=S;
  const title=group(scene,0,0,0,'Masthead'),paper=surface('Porcelain letters',0xfff9f0),side=surface('Edge of type',0xd72122);
  // A cut-to-fit alphabet. Forward slant is applied to the extrusion as well.
  const glyphs=[
    [69,[[0,0],[0,100],[56,100],[65,97],[69,90],[69,61],[65,53],[52,49],[62,46],[66,40],[66,0],[39,0],[39,35],[36,39],[27,39],[27,0]],[[27,59],[38,59],[42,63],[42,77],[39,80],[27,80]]],
    [59,[[0,0],[0,100],[59,100],[59,79],[27,79],[27,62],[53,62],[53,41],[27,41],[27,21],[59,21],[59,0]]],
    [69,[[0,0],[0,100],[49,100],[61,97],[68,89],[69,79],[69,21],[66,10],[59,3],[49,0]],[[27,20],[37,20],[42,25],[42,75],[38,80],[27,80]]],
    [57,[[0,0],[0,100],[27,100],[27,21],[57,21],[57,0]]],
    [27,[[0,0],[0,100],[27,100],[27,0]]],
    [70,[[0,0],[0,100],[29,100],[47,48],[47,100],[70,100],[70,0],[42,0],[24,53],[24,0]]],
  ];
  glyphs.push(glyphs[1]);let cursor=0;
  for(const [width,outer,inner] of glyphs) {
    const p=polygon(outer);
    if(inner)p.holes.push(polygon(inner));
    const letter=extrude(title,[paper,side],p,1.35,.12,1);
    letter.geometry.applyMatrix4(new T.Matrix4().makeShear(0,0,.324,0,0,0));
    letter.position.set(cursor,-50,0);cursor+=width+4;
  }
  const extent=cursor-4+32.4;
  for(const l of title.children)l.position.x-=extent/2;
  const floorRT=new T.WebGLRenderTarget(2,2,{depthBuffer:true,generateMipmaps:false});
  const reflected=new T.PerspectiveCamera(),target=vec(),flip=vec(0,-1,0);
  const uniforms={reflection:{value:floorRT.texture},inv:{value:new T.Matrix4()},pixel:{value:new T.Vector2()},
    local:{value:new T.Matrix4()},power:{value:0}};
  // Project a soft contact shadow and the mirrored car onto the red seamless.
  const floor=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    uniforms,depthWrite:false,depthTest:false,
    vertexShader:`varying vec2 uv0;
      void main(){uv0=uv;gl_Position=vec4(position.xy,.99999,1.);}`,
    fragmentShader:`
      varying vec2 uv0;
      uniform sampler2D reflection;
      uniform mat4 inv, local;
      uniform vec2 pixel;
      uniform float power;
      float noise(vec2 p){vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
      float gauss(vec2 a){return exp(-dot(a,a));}
      void main(){
        vec2 q=uv0;
        vec4 fp=inv*vec4(q*2.-1.,.5,1.);
        vec3 ray=normalize(fp.xyz/fp.w-cameraPosition);
        vec3 sky=mix(vec3(.47,.0,.042),vec3(.985,.061,.073),smoothstep(.25,.86,q.y));
        sky+=vec3(.25,.112,.102)*gauss((q-vec2(.05,.75))*vec2(2.4,2.1));
        sky-=vec3(.34,.072,.052)*gauss((q-vec2(.94,.96))*vec2(2.22,2.1));
        sky+=vec3(.175,.044,.033)*gauss((q-vec2(.92,.53))*vec2(3.,6.));
        float line=q.y-.256*q.x;
        sky+=vec3(.12,.026,.021)*smoothstep(.28,.303,line)*(1.-smoothstep(.303,.435,line));
        float d=-cameraPosition.y/min(-.0001,ray.y);
        vec3 world=cameraPosition+d*ray;
        vec2 p=(local*vec4(world,1.)).xz;
        vec2 r=abs(p);
        float mask=1.-smoothstep(10.,17.,d);
        vec3 stage=mix(vec3(.62,.005,.04),vec3(1.,.075,.089),.38+.6*gauss((p-vec2(.6,-2.))*vec2(.29,.22)));
        stage+=vec3(.22,.056,.038)*gauss((p-vec2(-1.,-3.))*vec2(.75,.32));
        stage+=vec3(.14,.018,.021)*smoothstep(-2.,-1.97,p.y+p.x*.51)*gauss((p-vec2(1.,-2.))*vec2(.32,.62));
        float s1=gauss(max(vec2(0.),r-vec2(.58,1.68))*vec2(1.98,1.51));
        float s2=gauss(max(vec2(0.),abs(p-vec2(.37,.7))-vec2(.52,1.74))*vec2(1.15,.96));
        float s3=gauss(max(vec2(0.),abs(p-vec2(.15,.37))-vec2(.76,1.635))*vec2(3.3,2.22));
        float tire=gauss((vec2(r.x-.79,abs(p.y-.017)-1.355))*vec2(4.5,2.9));
        float shade=clamp(max(tire*1.1,max(.87*s1+.28*s3,.67*s2)),0.,1.);
        stage=mix(stage,vec3(.07,.002,.018),shade);
        vec2 uv=vec2(q.x,1.-q.y);
        float grit=noise(floor(gl_FragCoord.xy))-.5;
        float blur=clamp((r.x-.76)*4.+(r.y-1.48)*1.45,0.,9.);
        vec2 stepv=pixel*vec2(.57,1.1)*(1.+blur);
        uv.y+=grit*stepv.y;
        vec4 reflected=texture2D(reflection,uv)*.30+
          (texture2D(reflection,uv+stepv)+texture2D(reflection,uv-stepv))*.20+
          (texture2D(reflection,uv+vec2(-stepv.x,stepv.y)*2.)+texture2D(reflection,uv+vec2(stepv.x,-stepv.y)*2.))*.15;
        float gleam=gauss(max(vec2(0.),r-vec2(.63,1.76))*vec2(.75,.7));
        stage=mix(stage,reflected.rgb*vec3(1.,.52,.48),reflected.a*(.34*gleam+.062));
        stage+=vec3(1.,.28,.14)*power*.36*gauss((vec2(r.x-.61,p.y+2.61))*vec2(3.3,1.61));
        vec3 col=mix(sky,stage,mask);
        col*=.74+.26*smoothstep(0.,.24,q.y);
        col+=.021*grit;
        gl_FragColor=vec4(col,1.);
      }`
  }));
  floor.frustumCulled=false;floor.renderOrder=-100;scene.add(floor);
  function resize(w,h) {
    const scale=Math.min(.46,660/w);
    floorRT.setSize(Math.ceil(w*scale),Math.ceil(h*scale));uniforms.pixel.value.set(1/floorRT.width,1/floorRT.height);
  }
  const temp=vec();
  function update(cam,center,distance,width,height,angle,pitch,mouse,elapsed,car,objects,refresh) {
    cam.updateMatrixWorld();
    const shift=Math.sin(angle)*.023+mouse*.007;
    const mobile=cam.aspect<.95;
    const w=(mobile?.91:.862)*width;
    const h=Math.min(height*(mobile?.178:.272),width*(mobile?.255:.371));
    const k=1+4.8/distance;
    const location=mobile?.747:.74;
    temp.set(shift*width*k,(location-.5)*height*k,-distance*k).applyMatrix4(cam.matrixWorld);
    title.position.copy(temp);title.quaternion.copy(cam.quaternion);
    title.rotateY(-.12*Math.sin(angle)-mouse*.026);
    title.scale.set(k*w/extent,k*h/100,k*h/100);
    uniforms.inv.value.multiplyMatrices(cam.matrixWorld,cam.projectionMatrixInverse);
    car.updateMatrixWorld();uniforms.local.value.copy(car.matrixWorld).invert();
    uniforms.power.value=S.lamp.value;
    if(!refresh)return;
    reflected.position.copy(cam.position);reflected.position.y*=-1;
    target.copy(center);target.y*=-1;
    reflected.up.set(0,1,0);reflected.lookAt(target);
    reflected.projectionMatrix.copy(cam.projectionMatrix);
    reflected.projectionMatrixInverse.copy(cam.projectionMatrixInverse);
    title.visible=floor.visible=objects.visible=false;
    renderer.setRenderTarget(floorRT);renderer.setClearColor(0x160608,0);renderer.clear();
    renderer.render(scene,reflected);
    renderer.setRenderTarget(null);
    title.visible=floor.visible=objects.visible=true;
  }
  return {resize,update,title};
};
