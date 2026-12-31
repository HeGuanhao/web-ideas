// A small studio in world space. All surface shaders output display-referred RGB.
// The same soft boxes and flags are reflected by the body, brightwork and props.
globalThis.RedlineStudio = function(T,atelier) {
  'use strict';
  const {sin,cos,sqrt,abs,PI,exp,max,min}=Math, TAU=2*PI;
  const vec=(...a)=>new T.Vector3(...a), sat=a=>min(1,max(0,a));
  const group=(p,x=0,y=0,z=0,name='')=>{
    const g=new T.Group(); if(p)p.add(g);g.position.set(x,y,z);g.name=name;return g;
  };
  function mesh(p,geo,material,x=0,y=0,z=0) {
    const m=new T.Mesh(geo,material); m.position.set(x,y,z);p.add(m);return m;
  }
  const box=(p,m,x,y,z,w,h,d)=>mesh(p,new T.BoxGeometry(w,h,d),m,x,y,z);
  function oval(p,m,x,y,z,w,h,d,n=20) {
    const b=mesh(p,new T.SphereGeometry(1,n,Math.max(8,Math.ceil(n*.62))),m,x,y,z);
    b.scale.set(w,h,d);return b;
  }
  function ring(p,m,x,y,z,r,t,ax='z',n=48,side=9) {
    const a=mesh(p,new T.TorusGeometry(r,t,side,n),m,x,y,z);
    if(ax==='x')a.rotation.y=PI/2;
    if(ax==='y')a.rotation.x=PI/2;
    return a;
  }
  function tube(p,m,coords,r,steps=25,closed=false,sides=7) {
    const path=new T.CatmullRomCurve3(coords.map(a=>vec(...a)),closed);
    return mesh(p,new T.TubeGeometry(path,steps,r,sides,closed),m);
  }
  function stick(p,m,a,b,r,r2=r,n=10) {
    const start=vec(...a),end=vec(...b),center=start.clone().lerp(end,.5);
    const g=mesh(p,new T.CylinderGeometry(r2,r,start.distanceTo(end),n),m,...center.toArray());
    g.quaternion.setFromUnitVectors(vec(0,1,0),end.sub(start).normalize());return g;
  }
  function patch(p,m,rows) {
    const pos=[],indices=[],uv=[],cols=rows[0].length;
    rows.forEach((row,i)=>row.forEach((pt,j)=>{
      pos.push(...pt);uv.push(j/(cols-1),i/(rows.length-1));const k=i*cols+j;
      if(i*j)indices.push(k-cols-1,k-1,k,k-cols-1,k,k-cols);
    }));
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    geo.setIndex(indices);geo.computeVertexNormals();return mesh(p,geo,m);
  }
  const series=(steps,fn)=>Array.from({length:steps+1},(_,i)=>fn(i/steps,i));
  function lathe(p,m,profile,n=32) {
    return patch(p,m,series(n,t=>profile.map(([y,w,d,z=0])=>[w*cos(t*TAU),y,z+d*sin(t*TAU)])));
  }
  function extrude(p,m,shape,depth,bevel=0,curveSegments=18) {
    const g=new T.ExtrudeGeometry(shape,{depth,bevelEnabled:bevel>0,bevelThickness:bevel,bevelSize:bevel,bevelSegments:3,curveSegments});
    g.translate(0,0,-depth/2);return mesh(p,g,m);
  }
  function polygon(points){return new T.Shape(points.map(([x,y])=>new T.Vector2(x,y)))}
  // Merge only rigid parts. A turn of the wheel still moves the spokes as one.
  function batch(g) {
    g.updateWorldMatrix(true,true);
    const inv=g.matrixWorld.clone().invert(),parts=new Map();
    g.traverse(obj=>{
      if(!obj.isMesh)return;
      const geo=obj.geometry.clone().applyMatrix4(inv.clone().multiply(obj.matrixWorld));
      if(!parts.has(obj.material))parts.set(obj.material,{p:[],n:[],i:[],u:[]});
      const b=parts.get(obj.material),offset=b.p.length/3;
      for(const v of geo.attributes.position.array)b.p.push(v);
      for(const v of geo.attributes.normal.array)b.n.push(v);
      if(geo.attributes.uv)for(const v of geo.attributes.uv.array)b.u.push(v);
      else for(let k=0;k<geo.attributes.position.count;k++)b.u.push(0,0);
      if(geo.index)for(const v of geo.index.array)b.i.push(v+offset);
      else for(let k=0;k<geo.attributes.position.count;k++)b.i.push(k+offset);
      geo.dispose();obj.geometry.dispose();
    });
    g.clear();
    for(const [m,b] of parts){
      const geo=new T.BufferGeometry();
      for(const [attr,list,size] of [['position',b.p,3],['normal',b.n,3],['uv',b.u,2]])geo.setAttribute(attr,new T.Float32BufferAttribute(list,size));
      geo.setIndex(b.i);mesh(g,geo,m).name=m.name;
    }
    return g;
  }
  const common=`
    varying vec3 wp, wn;
    varying vec2 tex;
    float band(float a,float x,float width,float blur){
      return 1.-smoothstep(width,width+blur,abs(a-x));
    }
    // Convolve both edges of the narrowest studio lights with the projected
    // pixel footprint. A strip keeps its integrated brightness as the view
    // turns over a tiny radius, e.g. a rim, wiper or piece of chrome.
    float studioStrip(float a,float x,float width,float blur){
      float f=min(.784,fwidth(a));
      float r=sqrt(.25*blur*blur+.279*f*f);
      float w=width+.5*blur;
      float d=a-x;
      return smoothstep(-r,r,d+w)-smoothstep(-r,r,d-w);
    }
    float sat(float x){return clamp(x,0.,1.);}
    vec3 facing(vec3 n,vec3 eye){n=normalize(n);return n*sign(dot(n,eye));}
    vec3 env(vec3 r,vec3 p,float blur) {
      vec3 d=normalize(r+vec3(p.x*.17,p.y*.19-.12,p.z*.12));
      float a=d.y+.085*d.z-.08*d.x;
      float b=d.y-.125*d.x-.09*d.z;
      float u=d.x+.23*d.z;
      float w=.012+blur*.09;
      vec3 sky=mix(vec3(.034,.018,.031),vec3(.53,.48,.49),smoothstep(.08,1.,a));
      sky+=vec3(.16,.12,.12)*band(a,.25,.00,.32)*smoothstep(-.9,.7,d.z);
      sky*=1.-.94*band(a,.40,.105,.1+w);
      sky*=1.-.74*band(u,.23,.16,.06+w)*smoothstep(.1,.7,b);
      sky+=vec3(1.,.975,.934)*(
        1.55*studioStrip(a,.675,.065,w)*smoothstep(-1.,-.34,d.x)+
        2.20*studioStrip(b,.48,.035,w)*smoothstep(.25,.7,d.z)+
        1.48*studioStrip(b,.87,.016,w)*smoothstep(-.98,-.60,d.z)+
        1.03*studioStrip(u,-.75,.035,w)*smoothstep(.04,.1,a)+
        .90*studioStrip(b,.14,.016,w)*smoothstep(-.02,.3,d.x)+
        .82*studioStrip(d.z,-.825,.022,w)*smoothstep(.03,.37,a));
      sky+=vec3(1.1,.075,.065)*(band(a,.045,.015,.19)+band(d.z,.86,.008,.09)*.6);
      vec3 lower=mix(vec3(.02,.011,.022),vec3(.80,.018,.04),smoothstep(-.85,-.24,d.y));
      lower*=.25+.75*band(d.y,-.32,.05,.13+blur);
      lower+=vec3(.92,.52,.45)*studioStrip(d.y,-.56,.014,w);
      return mix(lower,sky,smoothstep(-.13,-.075,d.y));
    }
    float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.55);}
  `+(atelier?.brdf||'');
  const vertex=`
    varying vec3 wp,wn;
    varying vec2 tex;
    void main(){
      tex=uv;
      vec4 at=vec4(position,1.);
      vec3 nr=normal;
      #ifdef USE_INSTANCING
        at=instanceMatrix*at;
        mat3 stretch=mat3(instanceMatrix);
        nr/=vec3(dot(stretch[0],stretch[0]),dot(stretch[1],stretch[1]),dot(stretch[2],stretch[2]));
        nr=stretch*nr;
      #endif
      vec4 pos=modelMatrix*at;
      wp=pos.xyz;
      wn=normalize(normalMatrix*nr)*mat3(viewMatrix);
      gl_Position=projectionMatrix*viewMatrix*pos;
    }`;
  const lamp={value:.58},sweep={value:0};
  const base=`
    ${atelier?.contact?.shader||''}
    uniform vec3 color;
    uniform float lamp,sweep;
    void main(){
      vec3 V=normalize(cameraPosition-wp),N=facing(wn,V),R=reflect(-V,N);
      float nv=sat(dot(N,V)),rim=pow(1.-nv,3.),h=sat(N.y*.5+.5);
      vec3 L=lampDir;
      vec3 settled=wp-carOffset;
      float key=max(0.,dot(N,L)),back=max(0.,dot(N,vec3(.19,.63,.72)));
      float ao=smoothstep(.02,.45,wp.y);
      vec3 fill=vec3(.52,.42,.41)+h*vec3(.4,.39,.41)+key*.27;
      vec3 C=color;
      #if FINISH==1 || FINISH==2 || FINISH==3 || FINISH==9 || FINISH>=15
        float direct=visibility(wp,N,key);
      #endif
      #if FINISH==1
        vec3 e=env(R,wp,.95);
        vec3 stripLight=env(R,wp,.06);
        float bright=smoothstep(.65,1.97,stripLight.g);
        C=vec3(.022,.016,.025)+(.070+.072*rim)*e+(.043+.054*rim+.274*bright)*stripLight;
        // Wide roof reflections should stay a dark red gradient when
        // looking down onto the convex deck, not obliterate the shut lines.
        float above=smoothstep(.38,.94,V.y)*smoothstep(.49,.93,N.y);
        vec3 lacquer=vec3(.039,.025,.038)+vec3(.106,.029,.04)*smoothstep(-.54,.83,N.x);
        lacquer+=vec3(.112,.039,.047)*band(R.z,-.344,.047,.433);
        lacquer+=vec3(.169,.099,.094)*band(R.x,.255,.009,.126);
        lacquer+=vec3(.521,.219,.176)*band(R.x+.09*R.z,-.429,.005,.031);
        C=mix(C,lacquer*.684+.068*e,.93*above);
        C*=1.-.248*smoothstep(1.86,2.116,settled.z)*smoothstep(.28,.92,abs(N.y));
        C*=.7+.30*ao;
        C+=vec3(.31,.037,.033)*rim+vec3(.023,.021,.024)*key;
        C*=.66+.34*direct;
        C+=vec3(.33,.27,.21)*band(wp.z+wp.x*.61,sweep,.022,.40)*(.08+.7*rim+pow(h,5.));
        float cove=band(N.y,-.242,.042,.235)*smoothstep(.16,.49,wp.y);
        C+=vec3(.038,.006,.009)*cove;
      #elif FINISH==2
        C=color*(.127+.599*env(R,wp,.31)+.166*env(R,wp,1.));
        C+=.158*rim+pow(max(0.,dot(R,L)),59.)*.71;
        C*=.61+.39*ao;
        C*=.64+.36*direct;
        C+=.105*expose(ggx(N,V,L,.27,vec3(.51)))*direct;
      #elif FINISH==3
        C=color*(.53+.71*key+.22*back)*(.65+.35*h);
        C+=vec3(.22,.20,.21)*pow(max(0.,dot(R,L)),12.)+vec3(.12,.095,.092)*rim;
        C+=vec3(.21,.015,.021)*pow(back,3.);
        C*=.38+.62*ao;
        C*=.68+.32*direct;
      #elif FINISH==4
        C=color*fill+env(R,wp,.8)*(.052+.145*rim)+vec3(.11,.01,.016)*back;
      #elif FINISH==5
        C=color*(.195+.46*h)+vec3(.31,.22,.14)*lamp;
        float ripples=(.5+.5*cos(wp.x*706.));
        C+=vec3(1.,.95,.87)*(.24*ripples+.57*band(N.y,.04,.06,.08)+.38*pow(nv,6.)*lamp);
        C+=env(R,wp,.1)*.3;
      #elif FINISH==6
        C=color*(.54+.43*key+.16*back);
        C+=vec3(.28,.055,.04)*back+vec3(.16,.16,.165)*pow(nv,3.)*key;
        C+=vec3(.4,.07,.02)*rim;
      #elif FINISH==7
        C=color*mix(vec3(.60,.50,.54),vec3(1.04,.98,.94),smoothstep(.10,.19,dot(N,L)));
        C+=vec3(.3,.08,.055)*smoothstep(.3,.68,back);
        C*=mix(.55,1.,smoothstep(.06,.15,nv));
      #elif FINISH==8
        C=vec3(.211,.117,.128)+.43*env(R,wp,.20);
        gl_FragColor=vec4(C,min(.347,.047+.197*rim+.117*C.g));return;
      #elif FINISH==9
        // Ruby pressed-glass Fresnel rings and the smaller marker below.
        float marker=1.-step(.456,settled.y);
        vec2 lens=vec2(abs(settled.x)-.611,settled.y-.529+.128*marker)/mix(.072,.03,marker);
        float r=length(lens);
        float lines=cos(r*62.83)*(1.-smoothstep(.018,.084,fwidth(r)));
        float ribs=sin(57.*lens.x)*(1.-smoothstep(.019,.089,fwidth(lens.x)));
        float fire=(.237+.31*max(0.,1.-r)+.117*lines+.05*ribs+.322*exp(-r*r*19.))*(1.-.61*marker);
        C=vec3(.809,.008,.023)*(.71+.13*key+.14*lamp)+env(R,wp,.38)*.244;
        C+=vec3(1.28,.55,.295)*fire*(.56+.44*nv);
        C+=vec3(.919,.468,.401)*pow(nv,52.);
      #elif FINISH==10
        C=color*mix(vec3(.76,.67,.66),vec3(.969,.96,.952),smoothstep(-.05,.052,dot(N,L)));
        C+=vec3(.06,.045,.036)*smoothstep(.66,.91,key)+vec3(.24,.066,.033)*pow(back,3.);
        C*=.85+.15*smoothstep(.0,.107,nv);
      #elif FINISH==11
        float l=dot(N,L);
        C=color*mix(vec3(.67,.624,.67),vec3(1.,1.,1.),smoothstep(-.018,.035,l));
        C=mix(C,color*vec3(.96,.818,.798),smoothstep(.25,.80,back));
        C+=vec3(.13,.12,.108)*pow(max(0.,dot(R,L)),6.);
        C*=.15+.85*smoothstep(.025,.10,nv);
      #elif FINISH==12
        C=color*(.46+.6*key)+env(R,wp,.45)*(.055+.17*rim);
        C+=vec3(.16,.14,.13)*pow(max(0.,dot(R,L)),24.);
      #elif FINISH==13
        float glint=env(R,wp,.07).g;
        float strong=smoothstep(.62,.83,glint);
        gl_FragColor=vec4(mix(vec3(.08,.047,.054),vec3(1.,.95,.9),strong),.046+.09*rim+.12*strong);return;
      #elif FINISH==14
        float li=dot(N,L);
        float line=smoothstep(.0,.095,nv);
        C=color*(.38+.35*smoothstep(.01,.086,li)+.32*smoothstep(.54,.59,li));
        C+=vec3(.085,.079,.077)*smoothstep(.895,.935,li)+vec3(.30,.02,.014)*pow(back,4.);
        C+=.12*env(R,wp,.87)*smoothstep(.1,.17,rim);
        C*=.5+.5*line;
      #elif FINISH==15 || FINISH==18
        vec3 wood=walnut(settled,color,FINISH==15?1.:0.);
        float edge=.044+.079*rim;
        float varnish=pow(max(0.,dot(vec3(-.24,.774,.585),N)),2.);
        float interior=1.-smoothstep(.48,.975,settled.y);
        C=wood*(.659+.445*key*direct+.128*h)*(.81+.19*direct);
        C+=wood*vec3(.217,.182,.136)*interior+vec3(.096,.046,.023)*varnish;
        C+=env(R,wp,.53)*edge+(.449-.267*interior)*expose(ggx(N,V,L,.32,vec3(.026)))*direct;
        C+=vec3(.22,.061,.032)*back*rim;
      #elif FINISH==16
        C=color*(.49+.48*key*direct+.18*h);
        C+=.40*expose(ggx(N,V,L,.4,vec3(.021)))*direct;
        C+=env(R,wp,.32)*(.043+.069*rim);
        C*=.66+.34*direct;
      #elif FINISH==17
        vec3 sampleRGB=hideSurface(N,settled,3.68,.79);
        float seat=1.-smoothstep(.036,.51,settled.y-.235);
        float baffle=1.-smoothstep(-.28,.21,settled.z);
        float volume=.87+.13*smoothstep(.4,.98,settled.y)-.21*seat-.085*baffle;
        C=leather(color,wp,N,V,sampleRGB,volume,direct,.979);
        float saddle=smoothstep(.12,.32,color.r);
        float scroll=smoothstep(.12,.556,settled.z);
        float stripe=pow(max(0.,dot(N,normalize(vec3(.037,.734,-.679)))),3.);
        C+=vec3(.125,.022,.021)*rim*.84;
        C+=vec3(.174,.020,.027)*saddle*scroll*stripe*sampleRGB.x;
        C+=vec3(.091,.025,.026)*saddle*scroll*pow(max(0.,N.y),3.)*sampleRGB.x;
        C+=vec3(.06,.026,.022)*(1.-saddle)*(.43+.57*h)*sampleRGB.x*volume;
        C+=vec3(.032,.013,.016)*saddle*sampleRGB.x*volume;
      #elif FINISH==19
        vec2 st=vec2(settled.x+settled.y*.54,settled.z+settled.y*.47)*3.66;
        vec3 flecks=knitSurface(N,wp,st,1.1);
        C=color*(.53+.32*h+.37*direct*key)*flecks.r;
        C+=vec3(.047,.038,.039)*(.39+.61*key)*flecks.b*direct;
        // Courtesy bulbs under the shelf cast a small pool of amber light.
        vec2 toe=vec2((abs(settled.x)-.353)*3.76,(settled.z+.24)*3.85);
        float pool=exp(-dot(toe,toe));
        float filament=clamp(dot(N,normalize(vec3(.18,.69,-.721))),.17,1.);
        C+=flecks.r*vec3(.225,.115,.069)*pool*filament;
        C+=vec3(.034,.024,.029)*flecks.r;
        C*=.918+.082*smoothstep(.16,.37,settled.y);
      #elif FINISH==20
        float grind=stain(settled.xy*vec2(801.,24.));
        C=color*(.174+.39*env(R,wp,.66)+.23*env(R,wp,1.));
        C+=.13*rim+pow(max(0.,dot(R,L)),39.)*.49;
        C*=.78+.22*grind;
        C*=.56+.44*direct;
      #elif FINISH==21
        // Continuous tread along the rolling direction. Suppress subpixel
        // grooves instead of allowing them to strobe on the studio floor.
        float u=tex.x*14.;
        float pos=clamp(u-5.,0.,1.)+.159*clamp(u-6.,0.,3.)-.167*clamp(5.-u,0.,3.);
        float face=smoothstep(2.07,4.97,u)*(1.-smoothstep(6.,9.21,u));
        float s=tex.y*66.+.92*abs(pos-.5)+.091*sin(19.*pos);
        float aa=min(.48,fwidth(s));
        float cell=fract(s+.5)-.5;
        float groove=1.-smoothstep(.018,.069+aa,abs(cell));
        float tread=face*(1.-smoothstep(.23,.61,aa));
        float ripple=sin(cell*44.)*groove;
        vec3 dx=normalize(basis(N,wp,tex)[1]+vec3(.00001));
        N=normalize(N+dx*.39*ripple*tread);
        float diffuse=sat(dot(N,L));
        vec3 glint=expose(ggx(N,V,L,.582,vec3(.013)))*direct;
        float rings=sin(129.*u)*.022*(1.-smoothstep(.008,.06,fwidth(u)));
        float skin=mix(1.+rings,.887,face);
        vec3 col=color*(.345+.58*diffuse+.18*h+back*.18)*skin;
        col+=glint*.711+.047*env(R,wp,.94)*(.41+rim)+vec3(.105,.021,.013)*rim;
        col+=vec3(.11,.027,.016)*pow(back,5.);
        C=col*(1.-.604*groove*tread)*(.71+.29*direct)*(.431+.569*ao);
      #elif FINISH==23
        C=vec3(.94,.025,.034)*(.704+.2*key+.078*lamp)+.197*env(R,wp,.51);
        C*=.71+.29*direct;
      #elif FINISH==22
        // Drawn steel wire has a broad response on a screen-sized wheel.
        C=color*(.291+.174*h+.202*key+.255*env(R,wp,.96))*(.67+.33*direct);
        C+=pow(max(0.,dot(R,L)),11.)*.18*direct;
      #endif
      ${atelier?.contact?`
      #if FINISH==1 || FINISH==2
        C=sillLight(settled,R,C);
      #endif
      `:''}
      #if FINISH!=0
        C+=vec3(.317,.15,.092)*flare*(.2+.36*rim+.35*key);
      #endif
      gl_FragColor=vec4(C,1.);
    }`;
  function surface(name,hex,kind=0) {
    const transparent=kind===8||kind===13;
    const mat=new T.ShaderMaterial({name,side:T.DoubleSide,transparent,depthWrite:!transparent,
      uniforms:{color:{value:new T.Color(hex).convertLinearToSRGB()},lamp,sweep,...atelier?.uniforms},defines:{FINISH:kind},
      vertexShader:vertex,fragmentShader:common+base});
    mat.forceSinglePass=true;
    mat.userData={color:hex,kind};return mat;
  }
  const m={paint:surface('Obsidian coachwork',0x121018,1),chrome:surface('Polished nickel',0xfffaf6,2),
    alloy:surface('Brushed steel',0xb1adb4,2),rubber:surface('Sidewall',0x29272c,3),
    black:surface('Black rubber',0x110d12,3),ink:surface('Carbon',0x090609),
    seam:surface('Seam',0x291418),red:surface('Vermilion enamel',0xff0714,23),
    lamp:surface('Fluted lens',0xffe9da,5),tail:surface('Ruby prism',0xff0914,9),
    glass:surface('Windscreen',0xecf5ff,8), hide:surface('Oxblood leather',0xb11922,4),
    wood:surface('Walnut',0x793115,4), ivory:surface('Ivory',0xfff5e7,7)};
  return {T,vec,group,mesh,box,oval,ring,tube,stick,patch,series,lathe,extrude,polygon,batch,
    surface,common,vertex,lamp,sweep,m,atelier};
};
