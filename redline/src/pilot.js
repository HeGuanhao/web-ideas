// The driver is the actual posed and animated Blender mesh. The inline gzip is
// bit-identical to models/driver-web.glb after expansion. No file: fetch required.
globalThis.RedlineUnpack=async function(){
  const ascii=globalThis.RedlineArchive;
  if(!ascii||!window.DecompressionStream)throw Error('A browser with gzip support is required');
  const raw=Uint8Array.fromBase64?Uint8Array.fromBase64(ascii):(()=>{
    const src=atob(ascii), u8=new Uint8Array(src.length);
    for(let i=0;i<u8.length;i++)u8[i]=src.charCodeAt(i);
    return u8;
  })();
  const stream=new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'));
  globalThis.RedlineMesh=await new Response(stream).arrayBuffer();
  globalThis.RedlineArchive=null;
};

globalThis.RedlineDriver=function(S,root){
  'use strict';
  const {T,group,atelier:A}=S;
  const driver=group(root,0,0,0,'Pilot / Slipstream');
  const buffer=globalThis.RedlineMesh,view=new DataView(buffer);
  globalThis.RedlineMesh=null;
  const length=view.getUint32(12,true), bin=28+length;
  if(view.getUint32(0,true)!==0x46546c67||view.getUint32(8,true)!==buffer.byteLength)throw Error('Bad portrait data');
  const data=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,20,length)));
  const arrayTypes={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array};
  function attr(idx){
    const a=data.accessors[idx], b=data.bufferViews[a.bufferView];
    const n={VEC2:2,VEC3:3,VEC4:4,SCALAR:1}[a.type];
    return new T.BufferAttribute(new arrayTypes[a.componentType](buffer,bin+b.byteOffset,a.count*n),n,!!a.normalized);
  }
  const vertexShader=`
    #include <morphtarget_pars_vertex>
    attribute vec4 studioLight;
    varying vec3 wp,wn,illum,rest,head;
    varying vec2 tex;
    uniform vec2 look,gaze;
    uniform float sway,pulse;
    // Local basis measured at the bridge of the posed glasses.
    const vec3 sideAxis=vec3(-.7918,.1028,.6021);
    const vec3 faceAxis=vec3(-.5969,.0789,-.7984);
    const vec3 upAxis=vec3(.1296,.9916,.0011);
    vec3 spin(vec3 p,vec3 axis,float theta){
      float c=cos(theta);
      return p*c+cross(axis,p)*sin(theta)+axis*dot(axis,p)*(1.-c);
    }
    float cornea(float x,float z){
      float a=abs(x)-.0344;
      vec2 r=vec2(a/.0268,(z+.0012)/.0179);
      return .0763-.272*a+.01725*sqrt(max(.001,1.-dot(r,r)));
    }
    void main(){
      vec3 transformed=position;
      vec3 objectNormal=normal;
      #include <morphnormal_vertex>
      #include <morphtarget_vertex>
      tex=uv;
      illum=studioLight.xyz;
      rest=position;
      vec3 c=transformed-vec3(-.322,1.145,.418);
      head=vec3(dot(c,sideAxis),dot(c,faceAxis),dot(c,upAxis));
      #ifdef PUPIL
        vec2 ocular=vec2(.022*gaze.x,-.021*gaze.y);
        float dep=cornea(head.x+ocular.x,head.z+ocular.y)-cornea(head.x,head.z);
        transformed+=sideAxis*ocular.x+upAxis*ocular.y+faceAxis*dep;
      #endif
      // A narrow transition along the neck keeps the collar and both hands planted.
      vec3 pivot=vec3(-.322,1.06,.418);
      float w=studioLight.w;
      vec3 relative=transformed-pivot;
      relative=spin(relative,vec3(0.,1.,0.),look.x*w);
      transformed=spin(relative,sideAxis,look.y*w)+pivot;
      vec3 nr=spin(objectNormal,vec3(0.,1.,0.),look.x*w);
      nr=spin(nr,sideAxis,look.y*w);
      float torso=(1.-smoothstep(.135,.302,abs(rest.x+.322)))*smoothstep(.817,1.011,rest.y)*smoothstep(.142,.251,rest.z);
      float elastic=mix(torso,1.,w);
      transformed+=elastic*vec3(-.00035*pulse,.00169*sway,-.00131*sway);
      vec4 p=modelMatrix*vec4(transformed,1.);
      wp=p.xyz;
      wn=normalize(mat3(modelMatrix)*nr);
      gl_Position=projectionMatrix*viewMatrix*p;
    }`;
  const fragmentShader=S.common+`
    uniform vec3 pigment;
    uniform float lamp,inkPass;
    varying vec3 illum,rest,head;
    float spot(vec2 t){return exp(-dot(t,t));}
    void main(){
      vec3 v=normalize(cameraPosition-wp);
      vec3 n=facing(wn,v);
      float k=dot(n,lampDir),nl=max(0.,k),nv=sat(dot(n,v));
      float rim=pow(1.-nv,3.),rake=max(0.,dot(n,rimDir));
      vec3 r=reflect(-v,n);
      float ao=clamp(illum.x,0.,1.);
      float occ=mix(.39,1.,ao);
      float direct=mix(.34,1.,illum.y);
      #if SURFACE==0 || SURFACE==1 || SURFACE==2 || SURFACE==3 || SURFACE==6 || SURFACE==8 || SURFACE==10 || SURFACE==11 || SURFACE==15
        float shadow=visibility(wp,n,k);
        direct=mix(.33+.67*shadow,direct,.19);
      #endif
      float plane=.49*smoothstep(-.055,.106,k)+.51*smoothstep(-.625,.945,k);
      float key=plane*direct;
      vec3 red=vec3(1.,.071,.052);
      vec3 col=pigment;
      float alpha=1.;
      #if SURFACE==0
        vec3 face=head*1000.;
        float cheek=spot(vec2((abs(face.x)-41.)/26.,(face.z+29.)/15.))*smoothstep(58.,80.,face.y);
        float lips=spot(vec2(face.x/21.,(face.z+68.4)/4.8))*smoothstep(86.,98.,face.y);
        float eye=spot(vec2((abs(face.x)-34.5)/23.,(face.z-.45)/10.))*smoothstep(67.,87.,face.y);
        float saturn=spot(vec2((abs(face.x)-79.)/6.,(face.z+9.)/27.));
        vec3 skin=mix(vec3(.918,.673,.551),vec3(.942,.549,.428),.29*cheek);
        skin=mix(skin,vec3(.835,.464,.395),.68*lips);
        vec3 shade=vec3(.496,.239,.207);
        float planeBreak=smoothstep(.025,.213,k);
        float warmth=.067+.648*key+.125*planeBreak*direct+.175*nl+.113*max(0.,-n.z);
        col=mix(shade,skin,sat(warmth));
        col*=mix(vec3(.471,.276,.23),vec3(1.),pow(ao,.61));
        col*=1.-.073*eye;
        col+=vec3(.057,.045,.042)*pow(max(0.,dot(r,lampDir)),10.)*direct*(1.-.74*lips);
        col+=vec3(.016,.013,.012)*pow(max(0.,dot(n,normalize(lampDir+v))),76.)*direct;
        col+=vec3(.22,.039,.019)*(pow(rake,4.)+.17*rim)*ao;
        col+=vec3(.133,.024,.017)*saturn*ao;
        float cheekEdge=pow(max(0.,dot(n,normalize(vec3(-.37,.075,.91)))),3.2);
        col+=vec3(.18,.029,.019)*cheekEdge*ao;
        // Warm bounce behind the pinna and a crisp lower jaw plane.
        float under=1.-smoothstep(-.85,-.32,n.y);
        float jaw=spot(vec2((face.z+88.)/29.,face.x*.013));
        col*=1.-.16*under*jaw;
        col+=vec3(.243,.049,.025)*pow(rake,4.)*rim*ao;
        col*=.71+.29*smoothstep(.00,.141,nv);
      #elif SURFACE==1
        // Shaded lock, directional filaments and a silky split highlight.
        mat3 frame=basis(n,wp,tex);
        vec3 t=normalize(frame[1]+vec3(.00001));
        vec3 h=normalize(lampDir+v);
        float wave=tex.x*35.+.14*sin(17.*tex.y+tex.x*4.)+.36*sin(57.*tex.x);
        float mask=1.-smoothstep(.15,.54,fwidth(wave));
        float fibre=.53*sin(wave*6.283)+.34*sin(wave*3.1+tex.y*3.)+.21*cos(wave*13.31);
        float streak=pow(max(0.,1.-pow(abs(dot(t,h)),2.)),26.)*direct;
        float sheen=pow(max(0.,dot(n,h)),12.)*direct;
        vec3 shadowColor=vec3(.575,.476,.517);
        float value=clamp(.104+.62*key+.188*nl+.18*n.y,0.,1.);
        col=mix(shadowColor,vec3(1.,.968,.954),value)*pigment;
        col*=mix(.524,1.,pow(ao,.67))*(1.+.064*fibre*mask);
        col+=vec3(1.,.947,.913)*(.068*streak*sheen+.047*sheen)*(1.+.54*fibre*mask);
        col+=vec3(.269,.079,.085)*(pow(rake,4.)+.56*rim)*ao;
        float span=tex.x*77.1+.32*sin(tex.y*9.+tex.x*13.);
        float wisps=1.-smoothstep(1.02,3.09,fwidth(span));
        col+=.025*wisps*(.78*cos(span)+.68*sin(span*1.57+tex.y))*(.39+.61*direct);
        // The long red strip is visible on the backlit edges of the
        // swept locks. Keep the roots cool and the partings legible.
        col+=vec3(.215,.053,.045)*pow(rake,3.8)*smoothstep(.37,.93,nv)*ao;
        float edgeLight=max(0.,dot(n,normalize(vec3(-.184,.599,.809))));
        col+=vec3(.105,.025,.023)*edgeLight*edgeLight*ao;
        col+=vec3(.102,.052,.047)*smoothstep(.25,.91,1.-nv)*nl*ao;
        col*=.53+.47*smoothstep(.004,.145,nv);
        // Compress only the ivory shoulder, preserving partings at the crown.
        vec3 over=max(vec3(0.),col-.8);
        col+=.151*(1.-exp(-over/.151))-over;
      #elif SURFACE==2
        vec2 weave=tex*vec2(3.08,3.04);
        vec3 s=knitSurface(n,wp,weave,1.20);
        float visibilityFold=.91+.09*s.b;
        float fold=.21+.62*key+.13*(n.y*.5+.5)+.195*direct*max(0.,dot(n,lampDir));
        vec3 diff=linearOf(pigment*s.x)*fold;
        vec3 raglan=vec3(.042,.035,.036)*pow(max(0.,dot(n,normalize(vec3(-.935,.309,-.174)))),4.)*s.x;
        vec3 gloss=ggx(n,v,lampDir,s.y,vec3(.019))*vec3(.88,.76,.7)*direct;
        vec3 fuzz=.019*pow(1.-max(0.,dot(n,v)),3.)*vec3(1.,.687,.602)*(.29+.71*direct);
        vec3 kicker=ggx(n,v,rimDir,.67,vec3(.039))*red*vec3(.86,.92,.76);
        col=expose(diff+gloss*.79+fuzz+kicker)*occ*visibilityFold+raglan*ao;
        vec3 edgeDir=normalize(vec3(-.707,.432,.675));
        float edge=pow(sat(dot(edgeDir,n)),3.45);
        col+=vec3(.182,.025,.016)*pow(rake,4.7)*ao;
        col+=(vec3(.111,.045,.046)*edge+rim*vec3(.049,.027,.029))*(.65+.35*s.x)*ao;
        col+=vec3(.175,.034,.023)*pow(rake,3.12)*rim*ao;
        col*=mix(vec3(.958,.903,.929),vec3(.999,.961,.959),s.x);
      #elif SURFACE==3
        float strip=band(r.y+.15*r.x,.38,.044,.115);
        col=pigment*(.41+.39*key)*occ+.097*strip+.044*env(r,wp,.38)*ao;
        col+=.287*expose(ggx(n,v,lampDir,.214,vec3(.034)))*direct;
        col+=vec3(.162,.051,.035)*pow(max(0.,dot(r,normalize(vec3(.516,.79,.326)))),46.);
        col+=rim*vec3(.191,.083,.074)+pow(rake,4.)*red*.164;
        col+=vec3(.252,.062,.047)*band(r.y+.22*r.z,.751,.013,.036)*smoothstep(.08,.52,-r.x)*ao;
        col+=vec3(.191,.166,.157)*band(.866*r.x-.5*r.z-.425*r.y,.017,.012,.046)*max(0.,-r.z)*direct;
      #elif SURFACE==4
        // A vertical softbox traces the curved lenses as the observer
        // moves. A narrow gap between its two panels stays readable even
        // over the dark temple, while the iris retains its local contrast.
        float strip=band(r.y-.16*r.x,.56,.018,.14);
        float q=.866*r.x-.50*r.z-.425*r.y;
        float border=band(q,.017,.008,.021);
        float screen=band(q,-.079,.031,.038);
        float planeLight=(1.-smoothstep(.18,.46,abs(r.y)))*smoothstep(.34,.82,-r.z);
        float edge=band(r.z-.29*r.y,.011,.013,.065)*smoothstep(.74,.936,-r.x);
        float clearEye=smoothstep(.004,.013,length(vec2((abs(head.x)-.0344)*.61,head.z+.0014)));
        float card=(border+.42*screen)*planeLight*(.28+.72*clearEye);
        col=mix(vec3(.975,.87,.891),vec3(.809,.895,1.),card)+vec3(.2,.25,.22)*strip;
        col=mix(col,vec3(1.,.368,.282),edge*.76);
        alpha=.012+.033*rim+.071*strip+.019*flare+.189*card+.085*edge;
      #elif SURFACE==5
        float amber=sat(illum.z*1.24);
        float honey=smoothstep(.0011,.0063,-head.z);
        vec3 base=mix(vec3(.088,.033,.035),vec3(.772,.374,.159),amber);
        col=base*mix(.54,1.08,smoothstep(-.0013,.0036,-head.z));
        col+=vec3(.223,.137,.033)*honey*amber*amber;
        col+=vec3(.082,.066,.063)*pow(max(0.,dot(r,lampDir)),17.);
        col+=vec3(.021,.028,.037)*(1.-honey);
      #elif SURFACE==6
        col=pigment*(.167+.69*env(r,wp,.24)+.21*env(r,wp,1.))*occ;
        col+=red*pow(rake,4.)*.24+.17*rim;
        col*=.64+.36*direct;
      #elif SURFACE==7
        col=pigment*(.75+.25*plane)+vec3(.018,.008,.008)*rim;
      #elif SURFACE==8
        col=pigment*(.56+.51*key)*occ+.165*env(r,wp,.455)*direct;
        col+=pow(rake,5.)*.157;
      #elif SURFACE==9
        col=pigment;
      #elif SURFACE==10
        vec3 s=hideSurface(n,rest,5.25,.832);
        col=leather(pigment,wp,n,v,s,occ,direct,.921);
        // Slender strip below the window separates fingers from dark coachwork.
        float low=smoothstep(.27,.77,rest.y);
        float door=1.-smoothstep(-.82,-.654,rest.x);
        vec3 stripDir=normalize(vec3(-.45,-.26,-.819));
        float dr=pow(max(dot(n,stripDir),0.),2.5);
        vec3 strip=expose(ggx(n,v,stripDir,max(.295,s.y*.89),vec3(.032)));
        vec3 card=normalize(vec3(-.79,.361,.432));
        vec3 edge=expose(ggx(n,v,card,max(.355,s.y),vec3(.038)));
        col+=vec3(.021,.016,.017)*s.x*ao;
        col+=(vec3(.089,.016,.019)*rim+vec3(.039,.031,.029)*s.x*dr)*ao;
        col+=low*ao*(edge*vec3(.425,.418,.498)+strip*vec3(.515,.152,.113)*(.37+.63*door));
        col+=vec3(.082,.017,.013)*dr*door*ao;
        float cardLip=pow(max(0.,dot(n,normalize(vec3(-.31,.73,.59)))),6.);
        col+=low*ao*cardLip*vec3(.131,.052,.043)*(.65+.35*s.x);
      #elif SURFACE==15
        // Diagonal twill follows the length of the thigh and bends at
        // the knees. Local coordinates keep the grain still in the wind.
        vec3 bias=normalize(vec3(0.,.984,.178));
        vec2 st=vec2(rest.x+rest.y*.14,dot(rest,vec3(.173,.382,-.93)))*4.83;
        float twill=(st.x*.71+st.y)*155.;
        float thread=cos(twill*6.283)*(1.-smoothstep(.24,.49,fwidth(twill)));
        float mottling=texture2D(woolColor,st).g;
        float fold=sat(dot(bias,n));
        col=pigment*(.456+.58*key+.105*fold)*occ*(.79+.593*mottling);
        col+=vec3(.042,.033,.041)*pow(1.-nv,2.5)*ao+.021*pow(fold,2.)*ao;
        col+=vec3(.095,.021,.029)*pow(rake,3.)*ao;
        col*=1.+.058*thread;
      #elif SURFACE==11
        col=pigment*(.43+.57*key+.10*n.y)*occ;
        col+=.026*env(r,wp,.975)*direct+.094*rim*ao;
        col+=red*.123*pow(rake,5.)*ao;
      #elif SURFACE==14
        // Close-cropped roots follow the whorl instead of reading as a dark
        // hole when two outer locks spring apart. Fade microfibres at distance.
        float az=atan(head.x,-head.y+.00001);
        float bend=az+.054*sin(52.*head.z-.8*az)+.037*sin(23.*head.z+2.*az);
        float thread=bend*69.+.26*cos(15.*bend+9.*head.z);
        float vis=1.-smoothstep(.146,.48,fwidth(thread));
        float yarn=sin(thread*6.28318)+.49*cos(thread*14.1+3.);
        float depth=.42+.24*sqrt(ao)+.22*key+.028*cos(27.*bend);
        col=pigment*depth*(1.+.041*yarn*vis);
        col+=.072*rim*ao+vec3(.12,.022,.017)*pow(rake,4.)*ao;
      #elif SURFACE==13
        // A small, sharp catch on each carved brow fibre separates the
        // dark strokes even where the brow passes behind the spectacle rim.
        vec3 h=normalize(v+normalize(vec3(-.648,.742,.17)));
        float edge=pow(1.-nv,3.);
        float nap=pow(max(0.,dot(n,h)),28.);
        col=pigment*(.74+.42*plane)+vec3(.101,.059,.047)*nap;
        col+=vec3(.136,.026,.014)*edge*(.55+.45*rake);
      #elif SURFACE==12
        vec2 ep=vec2((abs(head.x)-.0344)/.021,head.z/.006);
        float inside=1.-smoothstep(.22,1.,abs(ep.x));
        col=mix(vec3(.49,.345,.328),pigment,.22+.58*inside+.13*sat(-ep.y));
      #endif
      col+=vec3(.29,.151,.096)*flare*(.17+.44*rim+.39*nl);
      // Only the beauty pass writes an ink mask. Lens transmittance and
      // opacity in the mirror and floor passes stay physically separate.
      #if SURFACE==1
        alpha=1.-.825*inkPass;
      #elif SURFACE==0
        alpha=1.-.962*inkPass;
      #elif SURFACE==2 || SURFACE==10 || SURFACE==11
        alpha=1.-.495*inkPass;
      #elif SURFACE==13 || SURFACE==14
        alpha=1.-.624*inkPass;
      #endif
      gl_FragColor=vec4(col,alpha);
    }`;
  const families={skin:0,ivory:1,silver:1,ash:1,knit:2,stripe:2,acetate:3,lens:4,iris:5,metal:6,crimson:8,
    shine:9,bounce:9,leather:10,ridge:10,gusset:10,boot:10,silk:11,cream:11,seam:11,braid:11,pants:15,temple:14,sclera:12,brow:13,tuft:13};
  const eyes=new Set(['iris','limbus','pupil','shine','bounce']);
  const tint={leather:0x2a2022,ridge:0x453132,gusset:0x170f14,knit:0x251f26,stripe:0xeee2da,braid:0x382322,
    temple:0xb6a29e,acetate:0x150e10,ash:0xc2aeae,iris:0x683327,tuft:0x512e24,cream:0xece3db,thread:0x947566,
    sleeve:0x221d22,shine:0xfffbf3,crease:0x884f42,brow:0x241418,sclera:0xfff9f3};
  const animation=data.animations[0],systems={};
  for(const part of data.meshes){
    const prim=part.primitives[0],name=part.name,at=prim.attributes;
    const geom=new T.BufferGeometry();
    geom.setAttribute('position',attr(at.POSITION));
    geom.setAttribute('normal',attr(at.NORMAL));
    geom.setAttribute('studioLight',attr(at._LIGHT));
    if(at.TEXCOORD_0!==undefined)geom.setAttribute('uv',attr(at.TEXCOORD_0));
    if(prim.targets){
      geom.morphAttributes.position=prim.targets.map(r=>attr(r.POSITION));
      geom.morphAttributes.normal=prim.targets.map(r=>attr(r.NORMAL));
      geom.morphTargetsRelative=true;
    }
    geom.setIndex(attr(prim.indices));
    const rgb=data.materials[prim.material].pbrMetallicRoughness.baseColorFactor;
    const pigment=tint[name]!==undefined?new T.Color(tint[name]).convertLinearToSRGB():new T.Vector3(...rgb.slice(0,3).map(x=>Math.pow(x,1/2.2)));
    const glass=name==='lens';
    const defines={SURFACE:families[name]??7};
    if(eyes.has(name))defines.PUPIL=1;
    const material=new T.ShaderMaterial({name,vertexShader,fragmentShader,defines,
      uniforms:{...A.uniforms,pigment:{value:pigment},lamp:S.lamp},
      side:glass?T.FrontSide:T.DoubleSide,transparent:glass,depthWrite:!glass});
    const mesh=S.mesh(driver,geom,material);
    mesh.name='Driver / '+name;
    if(glass)mesh.renderOrder=1;
    if(prim.targets){
      const key=part.extras.wind;
      const channel=animation.channels.find(c=>data.nodes[c.target.node].mesh===prim.material);
      const sampler=animation.samplers[channel.sampler];
      const track=systems[key]??={samples:attr(sampler.output).array,count:prim.targets.length,refs:[]};
      track.refs.push(mesh.morphTargetInfluences);
    }
  }
  const shadowMaterial=new T.ShaderMaterial({name:'Wind depth',side:T.DoubleSide,
    vertexShader,fragmentShader:'void main(){gl_FragColor=vec4(0.);}',colorWrite:false,
    uniforms:{look:A.rig.look,gaze:A.rig.gaze,pulse:A.rig.pulse,sway:A.rig.sway}});
  const quiet=globalThis.RedlineBreeze;
  // Forward-only playback. The last solver second has been overlapped with
  // the next one in ambient.py. Do not turn a gust around at the loop seam.
  function sail(key,f,blend){
    const {count:n,refs,samples}=systems[key];
    const i=Math.floor(f),k=f-i;
    const lo=i*n,hi=((i+1)%quiet.frames)*n,weights=quiet[key];
    for(let j=0;j<n;j++){
      const a=weights[lo+j],target=a+(weights[hi+j]-a)*k;
      const last=samples[89*n+j];
      for(const ref of refs)ref[j]=last+(target-last)*blend;
    }
  }
  function sample(system,f,override){
    const {samples:a,count:n,refs}=system;
    const t=Math.min(89,Math.max(0,f)),lo=Math.min(88,Math.floor(t)),k=t-lo;
    for(let j=0;j<n;j++){
      const i=lo*n+j,y=override??(a[i]+k*(a[i+n]-a[i]));
      for(const ref of refs)ref[j]=y;
    }
  }
  let easedFromFilm=-10,wasFree=true;
  function update(progress,t,dx,dy,amount,wallpaper,free,dt=.016,mx=0,my=0,observer=null){
    let f=progress*89,blink,breath=0,blend=0;
    if(free){
      if(!wasFree)easedFromFilm=t;
      const ease=Math.min(1,Math.max(0,(t-easedFromFilm)/.84));
      blend=ease*ease*(3-2*ease);
      const b=t%12.37;
      const lid=x=>x<-.078||x>.166?0:x<0?.5+.5*Math.cos(x*40.27):.5+.5*Math.cos(x*18.92);
      blink=blend*Math.max(lid(b-4.24),lid(b-10.82));
      breath=blend*(Math.sin(t*1.73-.42)*.82+.18*Math.sin(3.27*t));
      const flow=(t*24.2+3.64*Math.sin(.832*t)+5.31*Math.sin(.411*t)+9)%quiet.frames;
      sail('Breeze',flow,blend);sail('Jersey',flow,blend);
    }else{
      sample(systems.Breeze,f);sample(systems.Jersey,f);
    }
    wasFree=free;
    const xScale=wallpaper?.092:.054, yScale=wallpaper?.047:.03;
    A.rig.sway.value=breath;
    A.rig.pulse.value=blend*Math.sin(.91*t);
    A.rig.look.value.set(amount*blend*(xScale*dx+.0072*Math.sin(t*.642)),
      amount*blend*(yScale*dy+.004*breath));
    // Eyes catch the moving target before the head, then settle back towards
    // the pupil centre as the neck finishes turning.
    const k=free&&amount?1-Math.exp(-dt*20):1;
    const iris=A.rig.gaze.value;
    iris.x+=k*(amount*blend*(xScale*(1.08*mx-.18*dx)+.0033*Math.sin(1.11*t))-iris.x);
    iris.y+=k*(amount*blend*(yScale*(1.08*my-.18*dy)+.0026*Math.sin(.96*t))-iris.y);
    if(observer&&free&&amount&&!wallpaper){
      // V1 was sculpted 36.8 degrees away from the road. Leave some of
      // this turn in place so the shorter neck stays above its fixed collar.
      const weight=amount*blend;
      A.rig.look.value.x+=weight*Math.max(-.338,Math.min(.187,.59*(observer.yaw-.642)));
      A.rig.look.value.y+=weight*.79*observer.pitch;
      iris.x+=k*weight*.46*observer.eyes;
      iris.y+=k*weight*.51*observer.lift;
      blink=Math.max(blink,weight*observer.blink);
    }
    if(!free&&f<89&&amount>0){
      // The eyes lead the glance by a few frames. The tilt peaks after the
      // bumper meets the pane and has settled before the camera closes in.
      const arc=(a,b)=>{const q=Math.min(1,Math.max(0,(progress-a)/(b-a)));return q*q*(3-2*q)};
      const lag=progress-.276;
      const shock=lag<0?0:Math.sin(lag*32.7)*Math.exp(-lag*12.6)*(1-arc(.59,.75));
      const glance=1-arc(.445,.846);
      A.rig.look.value.set(-.099*glance-.014*shock,.019*glance+.066*shock);
      A.rig.sway.value=.873*shock;
      A.rig.pulse.value=-.445*shock;
      iris.set(-.063*(1-arc(.405,.69)),.018*glance);
    }
    sample(systems.Blink,f,blink);
  }
  update(1,0,0,0,0,false,false);
  return {driver,posed:true,update,shadowMaterial,gust:()=>systems.Breeze.refs[0][0]};
};
