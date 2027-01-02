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
  // The low poster key casts an exterior silhouette distinct from the
  // diffuse contact beneath the tyres. The car moves along Z as one unit,
  // so a small local mask can be reused throughout the dolly and the orbit.
  const stamp=new T.WebGLRenderTarget(512,640,{depthBuffer:false,stencilBuffer:false,
    generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,magFilter:T.LinearFilter});
  const orthographic=new T.OrthographicCamera(-10,10,10,-10,.05,20);
  orthographic.position.set(0,6,1);orthographic.lookAt(0,0,0);
  let exposed=false;
  const stencil=new T.ShaderMaterial({
    name:'Stage / silhouette',side:T.DoubleSide,depthWrite:false,depthTest:false,uniforms:{offset:S.atelier.rig.carOffset},
    vertexShader:`
      uniform vec3 offset;
      void main(){
        vec3 local=(modelMatrix*vec4(position,1.)).xyz-offset;
        vec2 mark=local.xz+vec2(.734,.523)*max(.0,local.y-.018);
        gl_Position=vec4(mark*vec2(.38,.306),0.,1.);
      }`,
    fragmentShader:'void main(){gl_FragColor=vec4(1.);}'
  });
  function expose(){
    const original=scene.overrideMaterial;
    try{
      scene.overrideMaterial=stencil;
      renderer.setRenderTarget(stamp);renderer.setClearColor(0,0);renderer.clear();
      renderer.render(scene,orthographic);
      exposed=true;
    }finally{
      scene.overrideMaterial=original;renderer.setRenderTarget(null);
    }
  }
  const reflected=new T.PerspectiveCamera(),target=vec(),flip=vec(0,-1,0);
  const uniforms={roadFilm:{value:new T.Vector3()},silhouette:{value:stamp.texture},reflection:{value:floorRT.texture},inv:{value:new T.Matrix4()},pixel:{value:new T.Vector2()},
    local:{value:new T.Matrix4()},power:{value:0},portrait:{value:0},drift:{value:0},departure:{value:0},road:{value:1},crash:S.atelier.rig.flare};
  // Project a soft contact shadow and the mirrored car onto the red seamless.
  const floor=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    uniforms,depthWrite:false,depthTest:false,
    vertexShader:`varying vec2 uv0;
      void main(){uv0=uv;gl_Position=vec4(position.xy,.99999,1.);}`,
    fragmentShader:`
      varying vec2 uv0;
      uniform sampler2D reflection,silhouette;
      uniform mat4 inv, local;
      uniform vec3 roadFilm;
      uniform vec2 pixel;
      uniform float power,portrait,drift,crash,departure,road;
      float noise(vec2 p){vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
      float gauss(vec2 a){return exp(-dot(a,a));}
      void main(){
        vec2 q=uv0;
        vec4 fp=inv*vec4(q*2.-1.,.5,1.);
        vec3 ray=normalize(fp.xyz/fp.w-cameraPosition);
        vec3 sky=mix(vec3(.205,.002,.022),vec3(.511,.014,.044),.42+.45*cos((q.y-.37)*3.8));
        sky+=vec3(.423,.038,.033)*gauss((q-vec2(-.09,1.12))*vec2(2.74,1.73));
        sky+=vec3(.305,.211,.172)*gauss((q-vec2(-.012,.965))*vec2(6.02,4.08))*(1.-portrait*.62);
        sky+=vec3(.227,.019,.011)*gauss((q-vec2(.119,.34))*vec2(2.76,2.81));
        sky+=vec3(.265,.021,.018)*gauss((q-vec2(.95,.415))*vec2(2.24,5.72));
        sky-=vec3(.19,.018,.026)*gauss((q-vec2(.89,.961))*vec2(2.66,1.9));
        float line=q.y-.117*q.x-.009*drift;
        float tail=smoothstep(.52,.99,q.x);
        float streak=.17*exp(-pow(abs((line-.553)/.0058),2.))+
                     .44*exp(-pow(abs((line-.50)/.0064),2.))+
                     .73*exp(-pow(abs((line-.433)/.0092),2.))+
                     .173*exp(-pow(abs((line-.433)/.045),2.));
        sky+=vec3(.649,.026,.037)*streak*tail;
        sky+=crash*vec3(.228,.095,.042)*gauss((q-vec2(.29,.52))*vec2(2.,3.));
        float d=-cameraPosition.y/min(-.0001,ray.y);
        vec3 world=cameraPosition+d*ray;
        vec2 p=(local*vec4(world,1.)).xz;
        vec2 r=abs(p);
        float mask=1.-smoothstep(10.+roadFilm.y,18.+roadFilm.y*1.14,d);
        mask*=1.-.81*portrait*smoothstep(1.28,5.54,d);
        vec3 stage=mix(vec3(.454,.002,.029),vec3(.96,.046,.075),.24+.76*gauss((p-vec2(.6,-2.))*vec2(.29,.22)));
        stage+=vec3(.22,.056,.038)*gauss((p-vec2(-1.,-3.))*vec2(.75,.32));
        stage+=vec3(.175,.017,.024)*gauss((p-vec2(.4,2.1))*vec2(.56,.58));
        stage+=vec3(.125,.026,.021)*gauss((p-vec2(1.8,.25))*vec2(.673,.21));
        // A strip of reflected light painted on the curved floor, in
        // metres. Fade the far end before it can turn back into the sky.
        float fore=clamp(p.y-.932,-7.,6.);
        float arc=p.x*road+1.934-.085*fore*fore;
        float aa=min(.31,fwidth(arc));
        float stripe=1.-smoothstep(.057-aa*.42,.068+aa*.5,abs(arc));
        float vanish=smoothstep(-5.92,-3.3,p.y)*(1.-smoothstep(3.17,5.5,p.y));
        float stria=noise(vec2(floor(arc*216.),0.));
        float sweep=noise(vec2(floor(arc*49.),.5));
        float brush=1.+(.21*(stria-.5)+.124*(sweep-.5))*(1.-smoothstep(.008,.046,aa));
        float glow=exp(-6.3*abs(arc));
        float runway=vanish*departure;
        stage+=runway*(vec3(.965,.802,.706)*stripe*brush+vec3(.327,.124,.093)*glow);
        stage+=vec3(.96,.047,.023)*departure*gauss((vec2(r.x-.61,p.y-2.31))*vec2(5.63,1.24))*.38;
        stage*=1.+departure*vanish*.783*(brush-1.);
        // Reflected strips are planted in the room, not attached to the car.
        // Their parallax gives the tyre motion a stationary point of reference.
        if(roadFilm.x>.0){
          float longitudinal=world.z+(world.x*.29);
          float track=abs(world.x)-1.83;
          float ribbon=exp(-27.*abs(track))*.28+exp(-5.9*abs(track))*.097;
          float shutter=smoothstep(.24,.4,cos(longitudinal*2.86+.28));
          stage+=vec3(1.,.673,.601)*ribbon*roadFilm.x*(.4+.6*shutter);
          float f=sin(1.4*world.z+2.28*world.x);
          stage*=1.+.122*f*roadFilm.x;
          stage+=vec3(.104,.009,.004)*roadFilm.x*gauss((p-vec2(0.,1.))*vec2(.8,.36));
          stage*=1.-.636*roadFilm.z;
        }
        float s1=gauss(max(vec2(0.),r-vec2(.58,1.68))*vec2(1.98,1.51));
        float s2=gauss(max(vec2(0.),abs(p-vec2(.37,.7))-vec2(.52,1.74))*vec2(1.15,.96));
        float s3=gauss(max(vec2(0.),abs(p-vec2(.15,.37))-vec2(.76,1.635))*vec2(3.3,2.22));
        vec2 tyreOffset=vec2(r.x-.795,abs(p.y-.017)-1.355);
        float tire=gauss(tyreOffset*vec2(4.5,2.9));
        // Do not fade the rear wheel's contact shadow into the horizon when
        // looking past a front tyre with the close inspection camera.
        mask=max(mask,1.-smoothstep(.14,.57,length(tyreOffset)));
        float footprint=gauss(max(abs(tyreOffset)-vec2(.075,.058),vec2(0.))*vec2(15.,11.3));
        float shade=clamp(max(tire*1.1,max(.87*s1+.28*s3,.67*s2)),0.,1.);
        vec2 coords=p*vec2(.19,.153)+.5;
        float edge=textureLod(silhouette,coords,2.48).r;
        float penumbra=textureLod(silhouette,coords,4.13).r;
        float fill=textureLod(silhouette,coords,5.09).r;
        float direct=.573*edge+.286*penumbra+.141*fill;
        shade=1.-(1.-.97*shade)*(1.-.768*direct);
        shade=max(shade,footprint);
        stage=mix(stage,vec3(.036,.001,.008),shade);
        vec2 uv=vec2(q.x,1.-q.y);
        float grit=noise(floor(gl_FragCoord.xy))-.5;
        float blur=clamp((r.x-.76)*4.+(r.y-1.48)*1.45,0.,9.);
        vec2 stepv=pixel*vec2(.57,1.1)*(1.+blur);
        uv.y+=grit*stepv.y;
        vec4 reflected=texture2D(reflection,uv)*.30+
          (texture2D(reflection,uv+stepv)+texture2D(reflection,uv-stepv))*.20+
          (texture2D(reflection,uv+vec2(-stepv.x,stepv.y)*2.)+texture2D(reflection,uv+vec2(stepv.x,-stepv.y)*2.))*.15;
        float gleam=gauss(max(vec2(0.),r-vec2(.63,1.76))*vec2(.75,.7));
        stage=mix(stage,reflected.rgb*vec3(1.,.52,.48),reflected.a*(.294*gleam+.049)*(1.-.86*footprint));
        stage+=vec3(1.,.28,.14)*power*.36*gauss((vec2(r.x-.61,p.y+2.61))*vec2(3.3,1.61));
        vec3 col=mix(sky,stage,mask);
        col*=.74+.26*smoothstep(0.,.24,q.y);
        col+=.015*grit;
        gl_FragColor=vec4(col,1.);
      }`
  }));
  floor.frustumCulled=false;floor.renderOrder=-100;scene.add(floor);
  function resize(w,h) {
    const scale=Math.min(.46,660/w);
    floorRT.setSize(Math.ceil(w*scale),Math.ceil(h*scale));uniforms.pixel.value.set(1/floorRT.width,1/floorRT.height);
  }
  const temp=vec();
  function update(cam,center,distance,width,height,angle,pitch,mouse,elapsed,car,objects,refresh,theta,take=null) {
    cam.updateMatrixWorld();
    const mobile=cam.aspect<.95;
    uniforms.roadFilm.value.set(take?.speed??0,take?.run??0,take?.end??0);
    const high=T.MathUtils.smoothstep(pitch,.11,.96);
    const rear=T.MathUtils.smoothstep(-Math.cos(theta),.26,.65);
    const short=1-T.MathUtils.smoothstep(innerHeight,356,609);
    const weight=1-(mobile?.09:.612)*high-(mobile?.07:.302)*rear*(1-high);
    const w=(mobile?.908:.563)*width*weight*(1.-.178*short);
    const h=Math.min(height*(mobile?.173:.208),width*(mobile?.24:.364))*weight*(1.-.25*short);
    const k=1+4.8/distance;
    const shift=(mobile?0:-.456+w/width*.5)+Math.sin(angle)*.007+mouse*.005;
    const location=(mobile?.806:.889)-.057*short-h/height*.5;
    temp.set(shift*width*k,(location-.5)*height*k,-distance*k).applyMatrix4(cam.matrixWorld);
    title.position.copy(temp);title.quaternion.copy(cam.quaternion);
    title.rotateY(-.046*Math.sin(angle)-mouse*.018);
    title.scale.set(k*w/extent,k*h/100,k*h/100);
    if(take&&take.cover<1){
      const leave=take.cover;
      const band=Math.min(.305,.194*cam.aspect+.109);
      const fontW=width*.858*(1.+.14*leave);
      const fontH=height*band;
      const top=.146+.056*take.narrow;
      temp.set(-2.*take.shift*distance/Math.max(.1,cam.projectionMatrix.elements[0]),
        height*(.5-top-.5*band+leave*.502),-distance).multiplyScalar(k).applyMatrix4(cam.matrixWorld);
      title.position.copy(temp);title.quaternion.copy(cam.quaternion);
      title.scale.set(k*fontW/extent,k*fontH/100,k*fontH/100);
    }
    title.visible=!take||take.cover<1;
    uniforms.inv.value.multiplyMatrices(cam.matrixWorld,cam.projectionMatrixInverse);
    car.updateMatrixWorld();uniforms.local.value.copy(car.matrixWorld).invert();
    uniforms.power.value=S.lamp.value;
    uniforms.road.value=Math.sin(theta)<0?-1:1;
    uniforms.departure.value=rear*(1.-T.MathUtils.smoothstep(pitch,.19,.57))
      *T.MathUtils.smoothstep(distance,3.6,5.2)*T.MathUtils.smoothstep(Math.abs(Math.sin(theta)),.07,.32);
    uniforms.portrait.value=1.-Math.min(1,Math.max(0,(height-.74)/1.87));
    uniforms.drift.value=angle+mouse*.38;
    if(!refresh&&exposed)return;
    reflected.position.copy(cam.position);reflected.position.y*=-1;
    target.copy(center);target.y*=-1;
    reflected.up.set(0,1,0);reflected.lookAt(target);
    reflected.projectionMatrix.copy(cam.projectionMatrix);
    reflected.projectionMatrixInverse.copy(cam.projectionMatrixInverse);
    title.visible=floor.visible=objects.visible=false;
    if(!exposed)expose();
    renderer.setRenderTarget(floorRT);renderer.setClearColor(0x160608,0);renderer.clear();
    renderer.render(scene,reflected);
    renderer.setRenderTarget(null);
    floor.visible=objects.visible=true;
    title.visible=!take||take.cover<1;
  }
  return {resize,update,title,floor,invalidate(){exposed=false}};
};
