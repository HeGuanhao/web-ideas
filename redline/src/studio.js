// A small studio in world space. All surface shaders output display-referred RGB.
// The same soft boxes and flags are reflected by the body, brightwork and props.
globalThis.RedlineStudio = function(T) {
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
        1.55*band(a,.675,.065,w)*smoothstep(-1.,-.34,d.x)+
        2.20*band(b,.48,.035,w)*smoothstep(.25,.7,d.z)+
        1.48*band(b,.87,.016,w)*smoothstep(-.98,-.60,d.z)+
        1.03*band(u,-.75,.035,w)*smoothstep(.04,.1,a)+
        .90*band(b,.14,.016,w)*smoothstep(-.02,.3,d.x)+
        .82*band(d.z,-.825,.022,w)*smoothstep(.03,.37,a));
      sky+=vec3(1.1,.075,.065)*(band(a,.045,.015,.19)+band(d.z,.86,.008,.09)*.6);
      vec3 lower=mix(vec3(.02,.011,.022),vec3(.80,.018,.04),smoothstep(-.85,-.24,d.y));
      lower*=.25+.75*band(d.y,-.32,.05,.13+blur);
      lower+=vec3(.92,.52,.45)*band(d.y,-.56,.014,w);
      return mix(lower,sky,smoothstep(-.13,-.075,d.y));
    }
    float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.55);}
  `;
  const vertex=`
    varying vec3 wp,wn;
    varying vec2 tex;
    void main(){
      tex=uv;
      vec4 pos=modelMatrix*vec4(position,1.);
      wp=pos.xyz;
      wn=normalize(normalMatrix*normal)*mat3(viewMatrix);
      gl_Position=projectionMatrix*viewMatrix*pos;
    }`;
  const lamp={value:.58},sweep={value:0};
  const base=`
    uniform vec3 color;
    uniform float lamp,sweep;
    void main(){
      vec3 V=normalize(cameraPosition-wp),N=facing(wn,V),R=reflect(-V,N);
      float nv=sat(dot(N,V)),rim=pow(1.-nv,3.),h=sat(N.y*.5+.5);
      vec3 L=normalize(vec3(-.51,.72,-.47));
      float key=max(0.,dot(N,L)),back=max(0.,dot(N,vec3(.19,.63,.72)));
      float ao=smoothstep(.02,.45,wp.y);
      vec3 fill=vec3(.52,.42,.41)+h*vec3(.4,.39,.41)+key*.27;
      vec3 C=color;
      #if FINISH==1
        vec3 e=env(R,wp,.95);
        vec3 flare=env(R,wp,.06);
        float bright=smoothstep(.65,1.97,flare.g);
        C=vec3(.032,.022,.03)+(.070+.062*rim)*e+(.048+.028*rim+.34*bright)*flare;
        C*=.7+.30*ao;
        C+=vec3(.32,.058,.044)*rim+vec3(.029,.023,.023)*key;
        C+=vec3(.33,.27,.21)*band(wp.z+wp.x*.61,sweep,.022,.40)*(.08+.7*rim+pow(h,5.));
      #elif FINISH==2
        C=color*(.13+.66*env(R,wp,.23)+.18*env(R,wp,1.));
        C+=.22*rim+pow(max(0.,dot(R,L)),64.)*.92;
        C*=.61+.39*ao;
      #elif FINISH==3
        C=color*(.53+.71*key+.22*back)*(.65+.35*h);
        C+=vec3(.22,.20,.21)*pow(max(0.,dot(R,L)),12.)+vec3(.12,.095,.092)*rim;
        C+=vec3(.21,.015,.021)*pow(back,3.);
        C*=.38+.62*ao;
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
        C=vec3(.24,.15,.17)+.83*env(R,wp,.1);
        gl_FragColor=vec4(C,min(.78,.105+.37*rim+.24*C.g));return;
      #elif FINISH==9
        C=vec3(1.,.025,.034)*(.59+.2*key+.21*lamp)+.35*env(R,wp,.38);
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
      #endif
      gl_FragColor=vec4(C,1.);
    }`;
  function surface(name,hex,kind=0) {
    const transparent=kind===8||kind===13;
    const mat=new T.ShaderMaterial({name,side:T.DoubleSide,transparent,depthWrite:!transparent,
      uniforms:{color:{value:new T.Color(hex).convertLinearToSRGB()},lamp,sweep},defines:{FINISH:kind},
      vertexShader:vertex,fragmentShader:common+base});
    mat.forceSinglePass=true;
    mat.userData={color:hex,kind};return mat;
  }
  const m={paint:surface('Obsidian coachwork',0x121018,1),chrome:surface('Polished nickel',0xfffaf6,2),
    alloy:surface('Brushed steel',0xb1adb4,2),rubber:surface('Sidewall',0x29272c,3),
    black:surface('Black rubber',0x110d12,3),ink:surface('Carbon',0x090609),
    seam:surface('Seam',0x291418),red:surface('Vermilion enamel',0xff0714,9),
    lamp:surface('Fluted lens',0xffe9da,5),tail:surface('Ruby prism',0xff0914,9),
    glass:surface('Windscreen',0xecf5ff,8), hide:surface('Oxblood leather',0xb11922,4),
    wood:surface('Walnut',0x793115,4), ivory:surface('Ivory',0xfff5e7,7)};
  return {T,vec,group,mesh,box,oval,ring,tube,stick,patch,series,lathe,extrude,polygon,batch,
    surface,common,vertex,lamp,sweep,m};
};
