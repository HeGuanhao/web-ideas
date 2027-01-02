// Screen fracture at contact, then physical fragments in world space.
// There is no intact pane in the studio in front of the windshield.
globalThis.RedlineObjects=function(S){
  'use strict';
  const {T}=S,plate=RedlineFracture(T);
  const root=new T.Scene();
  const uniforms={image:{value:null},opaqueDepth:{value:null},pixel:{value:new T.Vector2()},
    tick:{value:0},flash:S.atelier.rig.flare,contactPoint:{value:new T.Vector2()},
    drift:{value:0},suspension:{value:new T.Vector2()},perimeters:{value:plate.support}};
  const vertexShader=`
    uniform float tick;
    uniform vec2 suspension;
    attribute vec3 centre;
    attribute vec4 impulse,rotationRate;
    #ifdef SLIVER
      attribute vec3 chip;
    #else
      attribute float bevel;
      attribute vec3 boundary;
      uniform sampler2D perimeters;
    #endif
    varying vec3 n0,point,info;
    varying vec2 screen;
    vec3 spinBy(vec3 v,vec3 a,float t){
      float c=cos(t);
      return v*c+sin(t)*cross(a,v)+a*dot(a,v)*(1.-c);
    }
    void main(){
      float age=tick-impulse.w;
      float t=max(0.,age);
      vec2 lamp=vec2(abs(centre.x)-.584,centre.y-.559);
      vec2 rail=vec2(max(0.,abs(centre.x)-.427),centre.y-.309);
      float arrival=min(.008+.014*length(lamp),.002+.018*length(rail));
      float crack=smoothstep(arrival,arrival+.009,tick);
      float breakage=smoothstep(-.008,.014,age);
      float lift=centre.y;
      float g=9.81;
      float impact=(impulse.y+sqrt(impulse.y*impulse.y+2.*g*lift))/g;
      float rebound=max(0.,t-impact);
      float ground=max(0.,(g*impact-impulse.y)*.31*rebound-.5*g*rebound*rebound);
      float xz=(1.-exp(-.61*(t-.48*rebound)))/.61;
      vec3 shift=impulse.xyz*vec3(xz,t,xz);
      shift.y-=.5*g*t*t;
      if(rebound>0.)shift.y=-lift+.004+ground;
      vec3 shape=position;
      float side;
      #ifdef SLIVER
        vec3 shardSize=chip*smoothstep(-.003,.031,age);
        shape*=shardSize;
        side=.62;
      #else
        // The propagation front arrives before the plate actually separates.
        side=bevel*crack;
        shape.z=mix(sign(normal.z)*.00288,shape.z,crack);
        shape.xy*=1.-.004*crack-.01*breakage;
      #endif
      float swept=1.-smoothstep(.69,1.11,abs(centre.x+shift.x));
      swept*=1.-smoothstep(.63,1.047,centre.y+shift.y);
      shift.z=mix(shift.z,min(shift.z,-5.73*tick+.044),swept*smoothstep(0.,.014,t));

      // Rotate a common rigid frame for all vertices. On the first strike,
      // dissipate tilt, keep some spin about the contact normal and allow a
      // short bounce. With absolute time the shot can scrub in both directions.
      vec3 axis=rotationRate.xyz;
      float rate=rotationRate.w;
      float angle=min(t,impact)*rate;
      // Only the suspended wallpaper take has a slow angular shimmer.
      // The film and every hand-scrubbed frame are absolute functions of tick.
      angle+=dot(suspension,axis.xz)*smoothstep(.07,.16,t)*(1.-smoothstep(max(0.,impact-.14),impact,t));
      vec3 normalZ=spinBy(vec3(0.,0.,1.),axis,angle);
      vec3 along=spinBy(vec3(1.,0.,0.),axis,angle);
      float touching=smoothstep(max(.0,impact-.067),impact,t);
      if(touching>0.){
        float facingAtHit=spinBy(vec3(0.,0.,1.),axis,impact*rate).y;
        vec3 up=vec3(0.,facingAtHit<0.?-1.:1.,0.);
        float friction=touching*(1.-min(.32,ground*4.6));
        vec3 target=normalize(mix(normalZ,up,friction));
        vec3 tilt=cross(normalZ,target);
        along+=cross(tilt,along)+cross(tilt,cross(tilt,along))/max(.00001,1.+dot(normalZ,target));
        normalZ=target;
        along=spinBy(along,normalZ,(1.-exp(-11.*rebound))*.037*rate);
      }
      mat3 rot=mat3(along,cross(normalZ,along),normalZ);
      float support=0.;
      #ifdef SLIVER
        vec3 span=abs(vec3(rot[0].y,rot[1].y,rot[2].y)*shardSize);
        support=max(span.x,max(span.y,span.z));
      #else
        if(lift+shift.y<boundary.z+.014){
          vec2 vertical=-vec2(rot[0].y,rot[1].y);
          for(int i=0;i<int(boundary.y);i+=2){
            vec4 xy=texelFetch(perimeters,ivec2(i/2,int(boundary.x)),0);
            support=max(support,max(dot(xy.xy,vertical),dot(xy.zw,vertical)));
          }
          support+=.00288*abs(rot[2].y);
        }
      #endif
      shift.y=max(shift.y,support+.0011-lift);
      point=centre+shift+rot*shape;
      n0=rot*normal;
      #ifndef SLIVER
        n0=mix(vec3(0.,0.,sign(normal.z)),n0,crack);
      #endif
      info=vec3(side,crack,age);
      screen=centre.xy+shape.xy;
      gl_Position=projectionMatrix*viewMatrix*vec4(point,1.);
    }`;
  const fragmentShader=S.common+`
    uniform sampler2D image,opaqueDepth;
    uniform vec2 pixel;
    uniform float tick,flash,drift;

    varying vec3 n0,point,info;
    varying vec2 screen;
    void main(){
      vec2 q=gl_FragCoord.xy*pixel;
      if(info.z<=.004)discard;
      float d=textureLod(opaqueDepth,q,0.).r;
      if(gl_FragCoord.z>d+.000002)discard;
      vec3 v=normalize(cameraPosition-point);
      vec3 n=facing(n0,v);
      float nv=clamp(dot(n,v),.0,1.);
      vec3 rv=reflect(-v,n);
      float edge=info.x,release=info.y,t=max(info.z,0.);
      float fres=.042+.694*pow(1.-nv,4.);
      vec3 eyeNormal=mat3(viewMatrix)*n;
      float hot=smoothstep(.013,.075,t);
      float depth=max(.015,length(cameraPosition-point));
      vec2 offset=eyeNormal.xy*(.0017+.006*edge+.011*hot)/max(1.,depth*.23);
      vec3 opaque=texture2D(image,q).rgb;
      vec2 at=clamp(q+offset,.001,.999);
      vec3 refracted=texture2D(image,at).rgb;
      refracted.r=texture2D(image,clamp(at+.074*offset,.001,.999)).r;
      refracted.b=texture2D(image,clamp(at-.074*offset,.001,.999)).b;
      vec3 source=env(rv,point,.215);
      float contact=exp(-abs(info.z+.004)*49.);
      float gleam=pow(sat(dot(rv,normalize(vec3(-.42,.52,-.77)))),42.);
      float slab=screen.x+.467*screen.y-.27*drift;
      float light=.221*band(slab,-.67,.123,.142)+.108*band(slab,-.36,.037,.035)
                 +.125*band(slab,1.86,.081,.245)+.061*band(slab,2.35,.387,.227);
      vec3 cold=vec3(.87,.954,1.);
      vec3 base=mix(refracted*vec3(.934,.962,.979),vec3(.304,.252,.293),.087+.056*hot);
      base=mix(base,source*vec3(.89,.916,.935),min(.824,fres+.108*hot));
      base+=cold*(light*(1.-hot)+.28*gleam);
      float rim=edge*release;
      // Distinct narrow and broad highlights on the ground and polished edges.
      float keyGlint=pow(max(0.,dot(rv,normalize(vec3(-.48,.784,-.314)))),69.);
      float backGlint=pow(max(0.,dot(rv,normalize(vec3(.315,.478,.842)))),93.);
      float bandGlint=band(rv.y-.17*rv.z,.694,.022,.089);
      float edgeLight=.58*keyGlint+.27*backGlint+.16*bandGlint;
      #ifdef SLIVER
        base=mix(refracted,source,.61)+cold*(.29+.54*gleam+.218*flash);
      #else
        base+=rim*(cold*(.133+.242*hot)+source*.428);
        base+=edgeLight*(.39*hot+rim)*cold;
        base+=hot*(.035+rim*.077)*vec3(.39,.674,.815)*pow(1.-nv,2.);
        base+=contact*cold*edge*1.15;
        base+=vec3(1.,.765,.589)*flash*(.023+.20*rim);
      #endif
      float fade=smoothstep(.004,.05,info.z)*smoothstep(.38,1.728,depth)*(1.-smoothstep(.501,.718,tick));
      float focus=1.-smoothstep(1.1,3.03,depth);
      float contrast=mix(1.,.802,hot)-.266*focus;
      float shade=1.-smoothstep(.005,.338,point.y);
      base*=mix(1.,.8,shade*hot);
      gl_FragColor=vec4(mix(opaque,base,fade*contrast),1.);
    }`;
  for(const [geometry,isChip] of [[plate.geo,false],[plate.splints,true]]){
    const mat=new T.ShaderMaterial({name:isChip?'Edge splinters':'12.56 m² / breakaway glass',
      vertexShader,fragmentShader,uniforms,side:T.DoubleSide,defines:isChip?{SLIVER:1}:{}});
    const mesh=new T.Mesh(geometry,mat);
    mesh.name=mat.name;mesh.frustumCulled=false;
    mesh.renderOrder=isChip?1:0;
    root.add(mesh);
  }
  const screen=RedlineScreen(T,uniforms);
  root.add(screen);
  const strike=new T.Vector3();
  let active=false;
  function resize(w,h){uniforms.pixel.value.set(1/w,1/h)}
  function update(p,tm,cam,center,distance,width,height,spin,elev,narrow,held=false){
    const now=p-plate.hit;
    uniforms.tick.value=now;
    uniforms.suspension.value.set(held?.038*Math.sin(tm*.83):0,held?.047*Math.sin(tm*.49):0);
    uniforms.drift.value=spin;
    active=now>=0&&now<.718;
    root.children[0].visible=active&&now>.004;
    root.children[1].visible=active&&now>.008;
    screen.visible=active&&now<.235;
    if(screen.visible){
      // Project the central grille at the instant of impact. Hold the
      // impact mark still as the camera moves beyond the screen.
      if(cam.userData.contact)uniforms.contactPoint.value.copy(cam.userData.contact);
      else{
        cam.updateMatrixWorld();
        strike.set(0,.468,plate.pane).project(cam);
        const limit=x=>Math.max(.18,Math.min(.82,.5+x*.5));
        uniforms.contactPoint.value.set(limit(strike.x),limit(strike.y));
      }
    }
    S.atelier.rig.flare.value=active?Math.min(1,now*205)*(.735*Math.exp(-(((now-.029)/.035)**2))+.312*Math.exp(-(((now-.106)/.13)**2))):0;
  }
  function draw(renderer,cam,color,depth){
    uniforms.image.value=color;uniforms.opaqueDepth.value=depth;
    renderer.render(root,cam);
  }
  return {root,resize,update,draw,active:()=>active,travel:plate.travel,hit:plate.hit,
    sheetCount:plate.cells.length,chipCount:plate.splints.instanceCount};
};

// The wallpaper can hold one instant of the film. Make the second scene on
// demand so a portrait-only desktop never pays the cost of fracture geometry.
globalThis.RedlineTableau=function(S){
  const empty=new S.T.Group();
  let fx=null,width=1,height=1;
  return {
    get root(){return fx?.root??empty},
    get travel(){return fx?.travel??0},
    prime(){
      if(fx)return;
      fx=RedlineObjects(S);
      fx.resize(width,height);
    },
    resize(w,h){width=w;height=h;fx?.resize(w,h)},
    update(...pose){fx?.update(...pose)},
    active(){return fx?.active()??false},
    draw(...pass){fx.draw(...pass)}
  };
};
