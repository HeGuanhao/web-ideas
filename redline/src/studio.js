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
  // Merge only rigid parts. Count first, then write straight to the final
  // geometry buffers. This avoids growing four temporary JS arrays for each
  // leather, metal and paint batch on first load.
  function batch(g) {
    g.updateWorldMatrix(true,true);
    const inv=g.matrixWorld.clone().invert(),parts=new Map();
    g.traverse(obj=>{
      if(!obj.isMesh)return;
      const geo=obj.geometry;
      if(!parts.has(obj.material))parts.set(obj.material,{objects:[],size:0,indices:0});
      const b=parts.get(obj.material);
      b.objects.push(obj);
      b.size+=geo.attributes.position.count;
      b.indices+=geo.index?.count??geo.attributes.position.count;
    });
    g.clear();
    for(const [m,{objects,size,indices}] of parts){
      const pos=new Float32Array(3*size),nrm=new Float32Array(3*size),uv=new Float32Array(2*size);
      const ix=size>65535?new Uint32Array(indices):new Uint16Array(indices);
      let offset=0,k=0;
      for(const obj of objects){
        const geo=obj.geometry.clone().applyMatrix4(inv.clone().multiply(obj.matrixWorld));
        const a=geo.attributes;
        pos.set(a.position.array,offset*3);nrm.set(a.normal.array,offset*3);
        if(a.uv)uv.set(a.uv.array,offset*2);
        if(geo.index)for(const v of geo.index.array)ix[k++]=v+offset;
        else for(let i=0;i<a.position.count;i++)ix[k++]=i+offset;
        offset+=a.position.count;
        geo.dispose();obj.geometry.dispose();
      }
      const geo=new T.BufferGeometry();
      geo.setAttribute('position',new T.BufferAttribute(pos,3));
      geo.setAttribute('normal',new T.BufferAttribute(nrm,3));
      geo.setAttribute('uv',new T.BufferAttribute(uv,2));
      geo.setIndex(new T.BufferAttribute(ix,1));mesh(g,geo,m).name=m.name;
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
      #ifdef REDLINE_NEUTRAL_STUDIO
        vec3 d=normalize(r);
        float feather=.041+.29*blur;
        float ceiling=.12+.53*smoothstep(-.58,.78,d.y);
        float reflector=(1.-smoothstep(.285,.285+feather,abs(d.x+.648)))*
          (1.-smoothstep(.18,.18+feather,abs(d.y-.536)))*smoothstep(-.45,.14,d.z);
        float rim=(1.-smoothstep(.032,.032+feather,abs(d.x-.76)))*
          (1.-smoothstep(.38,.38+feather,abs(d.y-.211)))*smoothstep(-.47,.43,d.z);
        float rear=(1.-smoothstep(.041,.041+feather,abs(d.y-.41)))*smoothstep(.26,.762,-d.z);
        float floor=.21*(1.-smoothstep(-.331,.081,d.y));
        return vec3(ceiling+.914*reflector+.62*rim+.757*rear+floor);
      #else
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
      #endif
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
      #if defined(FINISH) && FINISH==21
        // A small contact patch fixed to the ground while the casing rotates.
        pos.y=max(.0003,pos.y-.00535*(1.-smoothstep(.005,.049,pos.y)));
      #endif
      wp=pos.xyz;
      wn=normalize(normalMatrix*nr)*mat3(viewMatrix);
      gl_Position=projectionMatrix*viewMatrix*pos;
    }`;
  const lamp={value:.58},sweep={value:0};
  const base=`
    ${atelier?.contact?.shader||''}
    uniform vec3 color;
    uniform float lamp,sweep;
    #if FINISH==15 || FINISH==18
      uniform sampler2D veneerColor,veneerNormal,veneerProperties;
    #elif FINISH==21
      uniform sampler2D casing;
    #endif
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
        // Black cellulose under clear lacquer. Keep the diffuse body separate
        // from the grazing reflection and project long softboxes along the car.
        // A trace of orange peel rides the sheet metal at close focus only.
        vec2 grain=(settled.xz+settled.y*vec2(.57,-.96))*531.;
        float detail=1.-smoothstep(.27,1.28,length(fwidth(grain)));
        vec2 slope=vec2(stain(grain),stain(grain+26.15))-.5;
        vec3 d=normalize(R+clamp(wp,vec3(-2.),vec3(2.))*.102+
          vec3(slope.x,slope.y,.51*slope.x)*.0057*detail);
        float fresnel=.041+.959*pow(1.-nv,5.);
        float above=smoothstep(.055,.397,d.y);
        float a=d.x-.122*d.z-.076*d.y;
        float b=d.y-.069*d.z+.052*d.x;
        float c=d.x+.25*d.z;
        float rail=studioStrip(a,-.387,.019,.039)*above;
        float farRail=studioStrip(c,.586,.013,.029)*above;
        float strip=studioStrip(b,.398,.008,.034)*smoothstep(.28,.67,abs(d.z));
        float high=band(a,-.45,.023,.38)*above;
        float window=band(c,.54,.073,.24)*smoothstep(.35,.64,d.y);
        float soft=band(b,.19,.023,.43)*smoothstep(-.98,-.16,d.z);
        float low=band(d.y,-.513,.052,.351);
        float skirt=band(N.y,-.25,.051,.25)*smoothstep(.09,.55,settled.y);
        #ifdef REDLINE_NEUTRAL_STUDIO
          vec3 keyTint=vec3(.995,.994,1.),wall=vec3(.29),floorLight=vec3(.26);
        #else
          vec3 keyTint=vec3(1.,.928,.867),wall=vec3(.51,.075,.086),floorLight=vec3(.42,.047,.064);
        #endif
        vec3 diffuse=color*(.342+.217*key+.136*max(0.,N.y));
        vec3 room=keyTint*(.36*high+.28*window+.124*soft+.072*above);
        room+=floorLight*(low+.31*skirt)+wall*(.42*band(b,.017,.005,.103)+.11*above);
        float falloff=1.-.61*smoothstep(.67,.94,abs(d.z));
        vec3 panels=keyTint*((.827*rail+.614*farRail)*falloff+.257*strip);
        panels+=keyTint*(.16*band(a,-.387,.032,.144)*above+.076*band(b,.398,.01,.12));
        // End the light banks short of the bonnet and boot centre lines.
        float deck=smoothstep(.49,.977,N.y)*(1.-smoothstep(.35,.73,abs(settled.x)));
        float nose=smoothstep(1.92,2.16,-settled.z)*smoothstep(.22,.58,abs(N.z));
        float corner=smoothstep(1.935,2.096,abs(settled.z))*smoothstep(.433,.603,abs(settled.x));
        corner*=smoothstep(.628,.689,settled.y)*(1.-smoothstep(.712,.777,abs(settled.x)));
        panels*=(1.-.725*deck)*(1.-.755*nose)*(1.-.887*corner)/(.911+.227*panels.r);
        C=diffuse+room*sqrt(fresnel)+panels*(.73+.51*rim)+wall*rim*.252;
        // A flagged overhead bank grazes only the shoulder. Its reflected
        // elevation tracks the camera while the broad bonnet stays black.
        float flank=smoothstep(.694,.768,abs(settled.x))*smoothstep(.622,.746,settled.y);
        flank*=1.-smoothstep(1.904,2.136,abs(settled.z));
        float elevation=N.y/max(.12,length(N.xy))-.246*V.y;
        float ribbon=studioStrip(elevation,.737,.007,.046);
        C+=keyTint*flank*(.256*ribbon+.052*band(elevation,.738,.031,.103)+.24*rail);
        // Low card behind the valance, directly below the standing lamps.
        float apron=smoothstep(1.824,2.146,abs(settled.z))*(1.-smoothstep(.389,.583,settled.y));
        float card=band(N.y-.17*V.y,-.21,.062,.298)*(.46+.54*smoothstep(.263,.384,settled.y));
        C+=keyTint*(.082*card+.039*studioStrip(N.y,-.181,.009,.109))*apron;
        C+=keyTint*.23*band(wp.z+wp.x*.61,sweep,.022,.40)*(.08+.7*rim+pow(h,5.));
        C*=(.594+.406*direct)*(.71+.29*ao);
      #elif FINISH==2
        #ifdef WHEEL_CAST
          // The deep rim reflects the wheel well as well as the stage. A
          // softer brushed hub sits behind the polished rolled edge.
          float well=smoothstep(.572,.813,abs(settled.x));
          float lip=mix(.873,smoothstep(.853,.914,abs(settled.x)),well);
          vec3 field=env(R,wp,.42);
          field=mix(vec3(dot(field,vec3(.313,.504,.183))),field,.61);
          vec3 sky=env(R,wp,.99);
          float blackFlag=band(R.y,-.147,.036,.119);
          C=color*(.136+.091*h+.312*field+.142*sky+.048*key);
          C*=mix(.542,1.,lip)*(1.-.36*blackFlag);
          C+=vec3(.076+.088*lip)*rim+.328*pow(sat(dot(R,L)),24.);
          C*=(.712+.288*ao)*(.618+.382*direct);
        #else
          C=color*(.127+.599*env(R,wp,.31)+.166*env(R,wp,1.));
        C+=.158*rim+pow(max(0.,dot(R,L)),59.)*.71;
        C*=.61+.39*ao;
        C*=.64+.36*direct;
        C+=.105*expose(ggx(N,V,L,.27,vec3(.51)))*direct;
        // A white reflection board breaks up the red floor across the
        // flat, chrome bumper face, leaving the floor on the lower return.
        float blade=smoothstep(1.964,2.046,abs(settled.z))*(1.-smoothstep(.404,.482,settled.y));
        float card=band(R.y+.12*R.x,-.135,.024,.184);
        vec3 neutral=vec3(dot(C,vec3(.37,.474,.156)));
        float blackCard=band(R.y-.031*R.x,-.469,.046,.214);
        vec3 steel=mix(C,neutral,.694)*(.999-.63*blackCard)+vec3(.327,.313,.295)*card;
        C=mix(C,steel,blade);
        #endif
      #elif FINISH==3
        C=color*(.53+.71*key+.22*back)*(.65+.35*h);
        C+=vec3(.22,.20,.21)*pow(max(0.,dot(R,L)),12.)+vec3(.12,.095,.092)*rim;
        C+=vec3(.21,.015,.021)*pow(back,3.);
        C*=.38+.62*ao;
        C*=.68+.32*direct;
      #elif FINISH==4
        C=color*fill+env(R,wp,.8)*(.052+.145*rim)+vec3(.11,.01,.016)*back;
      #elif FINISH==5
        // The reflector is silvered behind the fluted lens. Keep filament
        // glare local to the optical axis, even at the end of the sequence.
        float pilot=step(1.5,tex.x);
        vec2 q=2.*(tex-vec2(.5+2.*pilot,.5));
        float a=length(q);
        float roll=q.y+.056*q.x-.19*R.y;
        float beam=band(roll,-.045,.042,.222);
        float centre=1.-smoothstep(.06,.926,a);
        float crown=studioStrip(a,.912,.012,.037)+studioStrip(a,.836,.004,.021);
        float row=smoothstep(.06,.11,q.y)+smoothstep(.39,.44,-q.y);
        float flutes=q.x*mix(12.,10.,step(.5,row))+.09*step(.5,row);
        float aa=1.-smoothstep(.19,.61,fwidth(flutes));
        float grooveLight=.088*cos(6.283185*flutes)*aa;
        float lens=lamp*(.266+.248*centre+.265*beam+.078*max(0.,-q.y));
        vec3 hot=mix(vec3(1.092,.842,.716),vec3(1.085,.493,.168),pilot);
        vec3 glass=mix(vec3(.349,.301,.28),vec3(.312,.132,.067),pilot);
        C=glass*(.52+.22*h+.482*centre)+hot*(lens+grooveLight+.103*crown);
        C+=.082*env(R,wp,.56)+vec3(.126,.082,.047)*pow(sat(dot(R,L)),43.);
        C*=1.-.47*smoothstep(.83,1.03,a);
        C*=1.-.092*pilot;
      #elif FINISH==26
        // Convex front glass, with a second field of narrow pressed prisms.
        vec2 q=tex*2.-1.;
        float rad=length(q);
        float rows=smoothstep(.21,.26,q.y)+smoothstep(.31,.36,-q.y);
        float flutes=q.x*mix(12.,10.,step(.5,rows))+.127*step(.5,rows);
        float aa=1.-smoothstep(.16,.74,fwidth(flutes));
        float ridge=sin(6.283185*flutes)*aa;
        vec3 normal=normalize(N+vec3(.107*ridge,.023*rows,0.));
        vec3 ray=reflect(-V,normal);
        vec3 spec=env(ray,wp,.29);
        float light=pow(sat(dot(ray,L)),52.);
        float arcs=studioStrip(rad,.934,.008,.011)+studioStrip(rad,.872,.003,.013);
        float row=studioStrip(q.y,.23,.002,.012)+studioStrip(q.y,-.335,.003,.015);
        vec3 film=vec3(.358,.275,.21)+.417*spec+.073*ridge+.323*arcs+.137*row+.432*light;
        film+=vec3(.353,.272,.163)*lamp*(1.-smoothstep(.31,.923,rad));
        float alpha=.232+.28*rim+.25*arcs+.117*row+.195*smoothstep(.23,1.4,spec.g);
        gl_FragColor=vec4(film,sat(alpha));return;
      #elif FINISH==6
        C=color*(.54+.43*key+.16*back);
        C+=vec3(.28,.055,.04)*back+vec3(.16,.16,.165)*pow(nv,3.)*key;
        C+=vec3(.4,.07,.02)*rim;
      #elif FINISH==7
        C=color*mix(vec3(.60,.50,.54),vec3(1.04,.98,.94),smoothstep(.10,.19,dot(N,L)));
        C+=vec3(.3,.08,.055)*smoothstep(.3,.68,back);
        C*=mix(.55,1.,smoothstep(.06,.15,nv));
      #elif FINISH==8
        // Laminated windscreen. Offset the reflected ray by the location on
        // the curved glass, so a finite studio card slides in parallax.
        vec3 d=normalize(R+(settled-vec3(0.,1.,-.26))*.23);
        float q=abs(d.x)+.665*d.y+.51*d.z;
        float bank=studioStrip(q,.675,.021,.038);
        float glow=band(q,.68,.018,.182);
        float top=smoothstep(.21,.52,d.y);
        float facingOut=smoothstep(-.24,.30,d.y);
        float sky=band(q,.7,.064,.48)*facingOut;
        float pillar=studioStrip(q,.176,.009,.068);
        // Compress grazing reflectance for the two overlapping sides of
        // the bow. The last few centimetres catch the bright metal frame.
        float fres=.04+.96*pow(1.-nv,5.);
        vec2 border=min(tex,1.-tex)*vec2(1.35,.478);
        float edge=1.-smoothstep(.015,.058,min(border.x,border.y));
        vec3 tint=mix(vec3(.164,.083,.098),vec3(.214,.226,.243),facingOut);
        tint+=vec3(.158,.147,.173)*(sky+.54*edge+.27*top);
        // Flag the lower half of the softbox and reduce its contribution
        // head-on, retaining a clear sightline to the eyes and wheel.
        float panel=(.119*bank+.046*glow+.035*pillar)*top*(1.-.623*smoothstep(.56,.916,nv));
        panel*=.26+.74*smoothstep(.07,.74,tex.y);
        panel*=mix(.475,1.,smoothstep(-.45,.47,d.x));
        // Inside, the dark padded dash lip and its piping reflect back
        // in the glass. Use a local plane at the crown of the crash pad.
        vec2 pad=settled.xz+R.xz*(max(0.,settled.y-.889)/max(.23,-R.y));
        float welt=pad.y+.128-.017*pad.x*pad.x;
        float inside=smoothstep(.31,.762,-R.y)*(1.-smoothstep(.55,.67,abs(pad.x)));
        panel+=inside*(.042*studioStrip(welt,0.,.0013,.014)+.025*band(welt,-.013,.006,.071));
        float opacity=.084+.20*fres+.029*sky+.092*edge;
        // Straight alpha keeps the glint separate from the glass tint.
        C=mix(tint,vec3(.981,.914,.933),panel/(opacity+panel));
        gl_FragColor=vec4(C,opacity+panel);return;
      #elif FINISH==9
        // Ruby pressed-glass Fresnel rings and the smaller marker below.
        float marker=1.-step(.456,settled.y);
        vec2 lens=vec2(abs(settled.x)-.611,settled.y-.529+.128*marker)/mix(.063,.022,marker);
        float r=length(lens);
        float lines=cos(r*62.83)*(1.-smoothstep(.018,.084,fwidth(r)));
        float ribs=sin(57.*lens.x)*(1.-smoothstep(.019,.089,fwidth(lens.x)));
        float fire=(.237+.31*max(0.,1.-r)+.117*lines+.05*ribs+.322*exp(-r*r*19.))*(1.-.87*marker);
        C=vec3(.809,.008,.023)*(.71+.13*key+.14*lamp)+env(R,wp,.38)*.244;
        C+=vec3(1.28,.55,.295)*fire*(.56+.44*nv);
        C+=vec3(.919,.468,.401)*pow(nv,52.);
        C*=1.-.338*marker;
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
        // Scanned open-pore wood, beneath a smoother continuous clear coat.
        // Texture, OpenGL tangent normal and ARM all follow the same cut.
        vec3 grain=texture2D(veneerColor,tex).rgb;
        vec3 arm=texture2D(veneerProperties,tex).rgb;
        vec3 fibre=texture2D(veneerNormal,tex).rgb*2.-1.;
        fibre.xy*=.72;
        vec3 timber=normalize(basis(N,settled,tex)*fibre);
        vec3 varnish=normalize(mix(N,timber,.26));
        vec3 ray=reflect(-V,varnish);
        float passage=1.-smoothstep(.52,.97,settled.y);
        float rough=clamp(.335+.64*(arm.g-.63),.257,.417);
        #if FINISH==15
          grain*=vec3(1.23,1.19,1.09);
          rough*=.91;
        #endif
        float nl=sat(dot(timber,L));
        vec3 fillWood=vec3(.628,.565,.50)+vec3(.417,.398,.364)*h;
        fillWood+=vec3(.736,.673,.549)*nl*direct+.19*passage;
        vec3 diffuse=linearOf(grain)*fillWood*(.67+.33*direct)*arm.r;
        float fres=.021+.186*pow(1.-nv,4.);
        vec3 reflection=env(ray,wp,.56);
        vec3 polish=ggx(varnish,V,L,rough,vec3(.023))*direct;
        vec3 bounce=ggx(timber,V,normalize(vec3(.49,.624,.656)),.495,vec3(.022));
        vec3 clear=.33*polish+.195*bounce+linearOf(reflection)*fres*.601;
        C=expose(diffuse+clear*(.65+.35*direct));
        C+=vec3(.048,.022,.013)*back*rim;
      #elif FINISH==16
        C=color*(.49+.48*key*direct+.18*h);
        C+=.40*expose(ggx(N,V,L,.4,vec3(.021)))*direct;
        C+=env(R,wp,.32)*(.043+.069*rim);
        C*=.66+.34*direct;
      #elif FINISH==17
        vec3 sampleRGB=hideSurface(N,settled,3.93,.68);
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
        #ifdef PLEATED
          // Stitched tucks lose bounce light while the taut leather at each
          // crown catches the softbox. Only the upholstery carries these UVs.
          float crown=sat(tex.y);
          float panel=sat(tex.x);
          vec3 high=normalize(vec3(-.338,.758,-.564));
          float glint=pow(sat(dot(N,high)),9.);
          float shoulder=smoothstep(.55,.948,settled.y);
          float shine=.4+.6*crown;
          C+=vec3(.148,.111,.084)*glint*shine*(.36+.64*shoulder)*sampleRGB.r;
          C+=vec3(.048,.016,.013)*shine*sat(dot(N,vec3(.65,.74,-.14)));
          C*=.98*panel;
        #endif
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
        vec3 bulb=vec3(.361*sign(settled.x),.562,-.348)-settled;
        float light=max(0.,dot(N,normalize(bulb)))/(1.+13.6*dot(bulb,bulb));
        C+=vec3(.042,.036,.034)*flecks.r+vec3(.245,.157,.111)*light*flecks.r;
        vec2 pattern=settled.xz*vec2(711.,483.);
        float tuft=(stain(pattern)-.5)*(1.-smoothstep(.27,1.31,length(fwidth(pattern))));
        float grain=(stain(vec2(settled.x+settled.y,settled.z)*83.)-.5);
        C*=1.+.19*tuft+.044*grain;
        // Short-range occlusion from the shoes and the projecting pedals.
        float heel=length(vec2((settled.x+.447)*14.5,(settled.z+.291)*6.86));
        float tip=length(vec2((settled.x+.221)*14.3,(settled.z+.324)*6.41));
        float shoes=1.-smoothstep(.57,1.65,min(heel,tip));
        float px=min(abs(settled.x+.447),min(abs(settled.x+.325),abs(settled.x+.212)));
        float shade=(1.-smoothstep(.022,.066,px))*(1.-smoothstep(.006,.078,abs(settled.z+.436)));
        C*=(.892+.108*smoothstep(.16,.37,settled.y))*(1.-.41*shoes)*(1.-.26*shade);
        C*=.64+.36*smoothstep(.003,.082,min(.624-abs(settled.x),abs(settled.x)-.1));
      #elif FINISH==20
        #ifdef SATIN
          // Brushed nickel in the cabin. Direction follows each stamping;
          // fade its micro-scratches once they are smaller than a pixel.
          bool card=abs(settled.x)>.52&&settled.z>-.075;
          bool chest=abs(settled.x)<.14&&settled.z>-.072&&settled.y<.53;
          vec2 panel=card?settled.zy:(chest?settled.xz:settled.xy);
          vec2 micro=panel*vec2(81.,1930.);
          float mask=1.-smoothstep(.32,1.84,fwidth(micro.y));
          float grain=(stain(micro)-.5)*mask;
          float sheen=pow(sat(dot(R,normalize(vec3(.29,.856,.422)))),5.);
          vec3 spec=env(R,wp,.93);
          vec3 polish=expose(ggx(N,V,L,.382+.048*grain,vec3(.484)))*direct;
          C=color*(.256+.114*h+.14*key+.129*sheen+.068*back+.17*rim);
          C+=color*(.339*spec+.077*env(R,wp,.43))+.178*polish;
          C*=(1.+.15*grain)*(.733+.267*direct);
          float foot=(1.-smoothstep(.455,.588,settled.y))*(1.-smoothstep(-.241,-.132,settled.z));
          float penumbra=smoothstep(.16,.65,N.y+.27*N.z);
          C+=vec3(.193,.129,.083)*foot*(.19+.81*penumbra);
        #else
          float grind=stain(settled.xy*vec2(801.,24.));
          C=color*(.174+.39*env(R,wp,.66)+.23*env(R,wp,1.));
          C+=.13*rim+pow(max(0.,dot(R,L)),39.)*.49;
          C*=.78+.22*grind;
          C*=.56+.44*direct;
        #endif
      #elif FINISH==24
        // The rear panels are woven fabric, kept in the same oxblood dye
        // family as the hide. The yarn catches grazing light but no clear coat.
        vec3 yarn=knitSurface(N,settled,tex,.79);
        float scatter=pow(1.-sat(dot(N,V)),3.);
        float nKey=sat(dot(N,L));
        float card=pow(sat(dot(N,rimDir)),2.);
        C=color*(.551+.143*h+.428*nKey*direct+.203*card)*yarn.x;
        C+=vec3(.056,.042,.037)*(.29+.71*nKey)*yarn.z;
        C+=vec3(.137,.091,.084)*scatter*yarn.z;
        C*=.72+.28*direct;
      #elif FINISH==21
        float u=abs(tex.x),v=tex.y;
        vec2 st=vec2(tex.x,2.055*tex.y);
        mat3 frame=basis(N,wp,st);
        float span=max(.00001,max(fwidth(st.x),fwidth(st.y)));
        float face=1.-smoothstep(.099,.134,u);
        float shoulder=smoothstep(.046,.095,u);
        float roll=v*64.+.081*sin(v*18.84956);
        float notch=abs(fract(53.*u+.14)-.5);
        float phase=roll+.53*step(0.,tex.x)+5.18*u+(.12+.18*shoulder)*notch;
        phase+=.27*smoothstep(.041,.055,u)-.17*step(.017,u);
        float d=fract(phase+.5)-.5;
        float aa=min(.49,.47*fwidth(phase));
        float w=.039+.03*shoulder;
        float cuts=1.-smoothstep(w-.013-aa,w+.024+aa,abs(d));
        float etched=1.-smoothstep(.002,.012,span);
        float siping=studioStrip(fract(phase+.17*notch),.524,.014,.019);
        float tread=(cuts+.53*siping*etched)*face*(1.-smoothstep(.018,.049,span));
        float channel=abs(abs(u-.0345)-.0175);
        float depth=1.-smoothstep(.00132,.00387+span*.39,channel);
        float gutter=depth*(1.-smoothstep(.006,.019,span));
        float bevel=sign(d)*studioStrip(abs(d),w,.018,.03)*face*etched;
        vec2 decal=vec2(v+.25,.5-(u-.178)/.09);
        vec2 px=vec2(.00049,.0078125);
        float h0=texture2D(casing,decal).r;
        float hx=texture2D(casing,decal+vec2(px.x,0.)).r;
        float hy=texture2D(casing,decal+vec2(0.,px.y)).r;
        float mark=smoothstep(.133,.146,u)*(1.-smoothstep(.214,.226,u))*etched;
        float logoShade=mark*(.27*(h0-hx)+.43*(h0-hy));
        float ribs=sin(2990.*u)*band(u,.143,.004,.006)*etched;
        float rimU=abs(u-.178)-.027;
        float bead=studioStrip(abs(rimU),.0005,.00045,.00167);
        float radius=studioStrip(u,.205,.0021,.0034);
        float curl=sin(2120.*rimU)*sign(u-.178)*bead*etched;
        float dust=(stain(st*985.)-.5)*(1.-smoothstep(.00042,.0021,span));
        float grain=(stain(st*292.)-.5)*etched+.73*dust;
        vec2 slope=vec2(sign(tex.x)*(.063*ribs-.23*curl+.41*mark*(hy-h0)),
          -.37*mark*(hx-h0)-.43*bevel);
        slope+=vec2(.027*grain,.053*dust);
        N=normalize(frame*vec3(slope,1.));
        R=reflect(-V,N);
        float diffuse=sat(dot(N,L));
        vec3 sheen=expose(ggx(N,V,L,.694+.052*face,vec3(.015)))*direct;
        float skin=1.+.081*ribs+.082*grain+.097*bead+.065*radius+.132*mark*h0;
        vec3 col=color*(.394+.491*diffuse+.115*h+.137*back)*(skin+logoShade);
        float hoop=studioStrip(abs(u-.178),.026,.00081,.0024);
        col*=1.-.147*hoop*etched;
        #ifdef REDLINE_NEUTRAL_STUDIO
          vec3 bounce=vec3(.066);
        #else
          vec3 bounce=vec3(.116,.038,.023);
        #endif
        col+=sheen*.62+(.036+.034*rim)*env(R,wp,.995)+bounce*(rim+.396*pow(back,4.));
        col*=1.-.59*max(gutter,tread);
        float crown=smoothstep(.46,.729,wp.y)*smoothstep(.017,.163,.95-abs(settled.x))*smoothstep(.71,.889,abs(settled.z));
        C=col*(.86+.14*direct)*(.403+.597*ao)*(1.-.667*crown);
      #elif FINISH==23
        C=vec3(.839,.026,.044)*(.72+.167*key+.069*lamp)+.106*env(R,wp,.58);
        C+=vec3(.084,.025,.021)*rim;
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
  const m={paint:surface('Obsidian coachwork',0x111014,1),chrome:surface('Polished nickel',0xfffaf6,2),
    alloy:surface('Brushed steel',0xb1adb4,2),rubber:surface('Sidewall',0x29272c,3),
    black:surface('Black rubber',0x110d12,3),ink:surface('Carbon',0x090609),
    seam:surface('Seam',0x291418),red:surface('Vermilion enamel',0xff0714,23),
    lamp:surface('Fluted lens',0xffe9da,5),tail:surface('Ruby prism',0xff0914,9),
    glass:surface('Windscreen',0xecf5ff,8), hide:surface('Oxblood leather',0xb11922,4),
    wood:surface('Walnut',0x793115,4), ivory:surface('Ivory',0xfff5e7,7)};
  return {T,vec,group,mesh,box,oval,ring,tube,stick,patch,series,lathe,extrude,polygon,batch,
    surface,common,vertex,lamp,sweep,m,atelier};
};
