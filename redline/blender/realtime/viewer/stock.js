import * as T from 'three'

export function shadowPlane(){
  const v=new T.ShaderMaterial({
    transparent:true,depthWrite:false,
    uniforms:{},
    vertexShader:`varying vec2 ground;
    void main(){ground=vec2(position.x,-position.y);
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec2 ground;
    float shade(vec2 xy,float n){return exp(-dot(xy,xy)*n);}
    void main(){
      vec2 p=ground-vec2(.102,-.068);
      vec2 axle=abs(p)-vec2(.772,1.355);
      float zone=pow(abs(p.x)/1.02,4.)+pow(abs(p.y)/2.21,4.);
      float cover=.89*exp(-.76*zone)+.401*exp(-.145*zone)+.34*shade(p*vec2(.82,.43),1.25);
      float tyre=shade(axle*vec2(6.,3.8),1.75);
      float track=shade((p+vec2(-.131,.162))*vec2(.65,.361),.8);
      float a=1.-(1.-min(cover,.956))*(1.-.89*tyre)*(1.-.33*track);
      if(a<.002)discard;
      gl_FragColor=vec4(.0017,.00095,.00131,a);}`})
  const m=new T.Mesh(new T.PlaneGeometry(18,18),v)
  m.rotation.x=-Math.PI/2;m.position.y=-.0445;m.renderOrder=-8
  m.frustumCulled=false
  return m
}
const vertexShader=`varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`
const fragmentShader=`
  precision highp float;
  uniform sampler2D picture,zmap;
  uniform vec2 px;
  uniform float expo,noiseAmount,vintage,camp,sweep,fade,focusDist,focalRange,nearD,farD,lowKey,grainTime;
  varying vec2 vUv;
  float grain(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
  vec3 grade(vec3 x) {
    x=max(x,vec3(0.));
    // A toe with enough separation for the glove seams and an extended shoulder
    // so that the chrome and the warm skin highlights can coexist.
    x=(x*(2.24*x+.075))/(x*(2.14*x+.783)+.204);
    x=clamp(x,0.,1.);
    vec3 y=pow(x,vec3(.45454));
    float l=dot(y,vec3(.26,.62,.12));
    y=mix(vec3(l),y,.924);
    y+=vec3(.023,.014,.024)*(1.-l)+vec3(.012,-.005,-.009)*l;
    return y;
  }
  float distanceAt(vec2 u){
    float z=texture2D(zmap,u).r;
    return nearD*farD/max(.0001,farD+(nearD-farD)*z);
  }
  void main(){
    vec4 c=texture2D(picture,vUv);
    vec2 p=vUv-.5;
    vec3 glow=vec3(0.);
    float glowAlpha=0.;
    float focus=0.;
    #ifndef QUICK
    if(focalRange>.001&&c.a>.35){
      float d=distanceAt(vUv);
      focus=smoothstep(.04,1.0,abs(d-focusDist)/max(.001,focalRange));
      float rad=focus*max(.92,0.00259/px.y);
      if(rad>.62){
        vec4 q=c;
        float w=1.;
        for(int i=0;i<10;i++){
          float a=2.40*float(i);
          vec2 v=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/10.)*px*rad;
          vec4 s=texture2D(picture,vUv+v);
          float k=smoothstep(.0,.3,s.a);
          w+=k;q+=s*k;
        } c=q/w;
      }
    }
    for(int i=0;i<11;i++){
      float u=float(i)+.53;
      float angle=u*2.40;
      vec2 q=vec2(cos(angle),sin(angle))*u*px*vec2(1.95,1.12)*max(.51,.001/px.y);
      vec3 w=texture2D(picture,vUv+q).rgb;
      glow+=min(vec3(4.),max(vec3(0.),w-.93))*.032;
    }
    glowAlpha=.12*dot(glow,vec3(.27,.64,.09));
    #endif
    if(c.a<.001&&glowAlpha<.001){gl_FragColor=vec4(0.);return;}
    vec3 rgb=c.rgb/max(c.a,.005);
    float mask=1.-smoothstep(.026,.189,abs(p.y+.214*p.x-sweep));
    float light=(1.-.43*dot(p,p))*expo;
    light*=1.-lowKey*(1.-.85*mask);
    rgb*=light;
    rgb+=vec3(1.,.86,.79)*glow*.451;
    vec3 outColor=grade(rgb);
    outColor += noiseAmount*(grain(gl_FragCoord.xy+grainTime)-.5);
    float alpha=clamp(c.a+glowAlpha,0.,1.);
    outColor+=glowAlpha*.61;
    gl_FragColor=vec4(clamp(outColor,0.,1.)*alpha,alpha);
  }
`
export function composite(r,eco,options){
  const depthTexture=new T.DepthTexture(2,2,T.UnsignedIntType)
  const fp=r.extensions.has('EXT_color_buffer_float')
  const target=new T.WebGLRenderTarget(2,2,{type:fp?T.HalfFloatType:T.UnsignedByteType,format:T.RGBAFormat,depthTexture,depthBuffer:true,samples:eco?0:Math.min(4,r.capabilities.maxSamples)})
  const flat=new T.Scene(),ortho=new T.OrthographicCamera(-1,1,1,-1,0,1)
  const uniforms={}
  for(const [k,v] of Object.entries({picture:target.texture,zmap:depthTexture,px:new T.Vector2(),expo:.75,noiseAmount:.018,vintage:0,camp:0,sweep:0,fade:1,focusDist:4.,focalRange:0.,nearD:.01,farD:80.,lowKey:0.,grainTime:0.}))uniforms[k]={value:v}
  const mat=new T.ShaderMaterial({vertexShader,fragmentShader,uniforms,defines:eco?{QUICK:1}:{},depthTest:false,depthWrite:false})
  const pass=new T.Mesh(new T.PlaneGeometry(2,2),mat)
  pass.frustumCulled=false;flat.add(pass)
  const tick={value:0},contactPoint={value:new T.Vector2(.5,.5)}
  const screen=globalThis.RedlineScreen(T,{tick,contactPoint,pixel:uniforms.px,image:uniforms.picture})
  flat.add(screen)
  let w=2,h=2
  function size(a,b){w=a;h=b;target.setSize(w,h);uniforms.px.value.set(1./w,1./h)}
  function paint(scene,camera,settings,set){
    const {frame=131,exposure=.64,focus=0,range=0,sweep=0,lowKey=0,grain=.018,hits=-1,point=[.49,.46],duo=null}=settings
    const state={expo:exposure,noiseAmount:grain,focalRange:range,focusDist:focus,nearD:camera.near,farD:camera.far,
      lowKey,sweep:settings.lightBand??sweep,grainTime:Math.floor((settings.time||0)*13)%89}
    for(const k in state)uniforms[k].value=state[k]
    tick.value=hits;contactPoint.value.set(...point);screen.visible=hits>0&&hits<.24
    r.setRenderTarget(target)
    if(duo){
      const split=Math.floor(w*duo.at),top=duo.top
      target.scissorTest=true;r.setScissorTest(true)
      const draw=(x,y,a,b,shot)=>{
        if(a<1||b<1)return
        r.setScissor(x,y,a,b);r.setViewport(x,y,a,b);set(shot,a/b);r.render(scene,camera)
      }
      if(top){
        const y=Math.round(h*(1-duo.at))
        draw(0,y,w,h-y,settings.shot);draw(0,0,w,y,duo.shot)
      }else{
        draw(0,0,split,h,settings.shot);draw(split,0,w-split,h,duo.shot)
      }
      target.scissorTest=false;r.setScissorTest(false)
    }else r.render(scene,camera)
    r.setRenderTarget(null);r.setViewport(0,0,w,h);r.setScissorTest(false);r.render(flat,ortho)
  }
  return {target,size,paint}
}
