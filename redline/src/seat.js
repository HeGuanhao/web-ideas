// Seated B. The GLB is the relaxed, camera-independent bind pose.
// The real-time performance is evaluated in the driver's own mm frame.
globalThis.RedlineUnpack=async function(){
  const src=globalThis.RedlineArchive;
  if(!src||!window.DecompressionStream)throw Error('A browser with gzip support is required');
  const raw=Uint8Array.fromBase64?Uint8Array.fromBase64(src):Uint8Array.from(atob(src),x=>x.charCodeAt(0));
  globalThis.RedlineArchive=null;
  const stream=new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'));
  globalThis.RedlineMesh=await new Response(stream).arrayBuffer();
};

globalThis.RedlineDriver=function(S,root){
  'use strict';
  const {T,group,atelier:A}=S;
  const driver=group(root,0,0,0,'Pilot / B • Seated');
  const buffer=globalThis.RedlineMesh,view=new DataView(buffer);
  globalThis.RedlineMesh=null;
  const size=view.getUint32(12,true),bin=28+size;
  if(view.getUint32(0,true)!==0x46546c67||view.getUint32(8,true)!==buffer.byteLength)throw Error('Bad seated mesh');
  const data=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,20,size)));
  const E=data.extras;
  const constants=E.materialOrder.map((m,i)=>'#define '+m.toUpperCase()+' '+i).join('\n')+'\n';
  const vector=a=>'vec3('+a.map(q=>q.toFixed(6)).join(',')+')';
  const attrs=i=>{
    const a=data.accessors[i],b=data.bufferViews[a.bufferView];
    const n={VEC2:2,VEC3:3,VEC4:4,SCALAR:1}[a.type];
    const C={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
    return new T.BufferAttribute(new C(buffer,bin+b.byteOffset,n*a.count),n,!!a.normalized);
  };
  // Window at 82 degrees to the car, elevated above the driver. Only
  // visibility is pre-integrated. The light stays in car space during a turn.
  const key=new T.Vector3(-.961,.638,-.135).normalize();
  const weights=new Float32Array(16);
  const rhythm=RedlineRhythm(E.hand);
  // A column-major shader reads the three stored rows as the inverse
  // rotation. The joint centres and the reflection probes are local.
  const handAxes=E.hand.frame||[[1,0,0],[0,1,0],[0,0,1]];
  const acting={
    windowLight:{value:key},weights:{value:weights},heightPx:{value:1080},
    dermis:{value:RedlineSkinPatch(T)},
    tilt:{value:0},easeBack:{value:0},smile:{value:0},shut:{value:0},timeB:{value:0},
    gustB:{value:0},inertia:{value:0},tap:{value:new T.Vector4()},pip:{value:new T.Vector4()},dip:{value:new T.Vector4()},rock:{value:0},joints:{value:E.hand.pivots.map(p=>new T.Vector3(...p))},studyClay:{value:0}
  };
  const orient=`
    vec3 turn(vec3 p,vec3 a){
      vec3 c=cos(a),s=sin(a);
      vec3 m=vec3(p.x,c.y*p.y-s.y*p.z,s.y*p.y+c.y*p.z);
      vec3 f=vec3(c.z*m.x+s.z*m.z,m.y,c.z*m.z-s.z*m.x);
      return vec3(c.x*f.x+s.x*f.y,c.x*f.y-s.x*f.x,f.z);
    }`;
  const vertexShader=constants+`
    attribute vec4 studioLight;
    attribute vec4 handBlend;
    #if defined(SURFACE) && (SURFACE==MANTLE || SURFACE==FIBRE || SURFACE==FLYAWAY)
      attribute vec4 groom;
      varying vec4 woolly;
    #endif
    #if defined(SURFACE) && (SURFACE==SKIN || SURFACE==EYE)
      attribute vec4 sun0,sun1,sun2,sun3;
      uniform vec4 weights[4];
      varying float windowAccess;
    #endif
    #if defined(SURFACE) && SURFACE==SKIN
      attribute vec4 jaw0,jaw1,jaw2,jaw3;
      varying float jawFill;
    #endif
    varying vec3 wp,wn,face,rest,illum;
    varying float strandWidth,lineFill;
    varying vec2 tex;
    uniform vec2 look,gaze;
    uniform float easeBack,sway,pulse,shut,tilt,smile,timeB,gustB,inertia;
    uniform vec4 tap,pip,dip;
    uniform float rock,heightPx;
    uniform vec3 joints[12];
    const mat3 toGlove=mat3(${handAxes.map(vector).join(',')});
    const vec3 heel=${vector(E.hand.offset||[0,0,0])};
    const vec3 origin=${vector(E.origin)},offsetB=${vector(E.offset)},pivotB=${vector(E.pivot)},relaxB=${vector(E.recline)};
    ${orient}
    const float headScaleB=${E.headScale??1.043},neckScaleB=${E.neckRatio??'1.'};
    varying vec4 skinFrame;
    float bulge(vec2 p){return exp(-dot(p,p));}
    void knuckle(inout vec3 q,inout vec3 n,vec3 joint,float a,float arc,float enter,float leave){
      float bend=a*smoothstep(enter,leave,arc-joint.z);
      float c=cos(bend),s=sin(bend);
      mat2 spin=mat2(c,-s,s,c);
      q.yz=joint.xy+spin*(q.yz-joint.xy);
      n.yz=spin*n.yz;
    }
    void main(){
      #if defined(SURFACE) && (SURFACE==SKIN || SURFACE==EYE)
        windowAccess=dot(sun0,weights[0])+dot(sun1,weights[1])+dot(sun2,weights[2])+dot(sun3,weights[3]);
      #endif
      tex=uv;
      strandWidth=abs(uv.x);
      illum=studioLight.xyz;
      int k=int(studioLight.w*255.+.5);
      bool line=k==LASH||k==BROW||k==FIBRE||k==FLYAWAY||k==THREAD;
      vec3 q=(origin-1000.*position).xzy;
      vec3 N=-normal.xzy;
      rest=position;
      face=(q-offsetB)/headScaleB;
      #if defined(SURFACE) && SURFACE==SKIN
        // The throat stays below a turning jaw. Interpolate measured
        // visibility for the side window and the broader skylight separately.
        float heading=clamp((degrees(look.x)+23.)/26.,0.,3.);
        vec4 sampleAt=max(vec4(0.),1.-abs(vec4(0.,1.,2.,3.)-heading));
        float nod=clamp((degrees(look.y)+7.8)/16.8,0.,1.);
        float under=smoothstep(67.,111.,face.z);
        windowAccess=mix(windowAccess,dot(sampleAt,mix(jaw0,jaw1,nod)),under);
        jawFill=mix(1.,dot(sampleAt,mix(jaw2,jaw3,nod)),under);
      #endif
      vec3 f=face;
      float x=abs(f.x);
      if(k==SKIN||k==LID||k==WET||k==LASH){
        float upper=12.47+.0081*(x-31.)*(x-31.)+.85*(1.-smoothstep(18.,24.,x));
        float lower=19.0-.0095*(x-30.)*(x-30.)-2.3*smoothstep(34.,44.,x);
        float crease=mix(upper,lower,.765);
        float delta=lower-upper;
        float edge=smoothstep(14.,19.,x)*(1.-smoothstep(41.,47.,x));
        float upperPart=k==LID?1.:k==WET?0.:k==LASH?(illum.y>.5?1.:0.):1.-smoothstep(upper+.8,max(upper+1.,lower-.4),f.z);
        float gate=k==SKIN?smoothstep(70.,86.,f.y)*edge:edge*(1.-smoothstep(38.,55.,f.z));
        // The margin rolls over the cornea. The lower edge catches up late,
        // and the two corners stay attached instead of sliding as a band.
        float closure=shut+.016*sign(f.x)*4.*shut*(1.-shut);
        float arc=4.*closure*(1.-closure);
        float blink=closure-arc*mix(.086,.004,upperPart);
        float t=mix(lower,upper,upperPart);
        float dist=abs(t-f.z);
        float reach=k==SKIN?1.-smoothstep(1.75,9.4,dist):1.;
        float drag=(crease-t)+mix(-.49,.72,upperPart);
        float close=gate*blink*reach;
        float arcLift=gate*arc*reach*mix(.12,.594,upperPart);
        q.z+=neckScaleB*close*drag;
        q.y+=neckScaleB*(close*mix(1.12,-.67,upperPart)+arcLift);
        if(k==LASH&&upperPart>.5){
          q.z+=neckScaleB*uv.y*(3.38*closure+.37*arc);
          q.y-=neckScaleB*uv.y*(.62*closure-.269*arc);
          N.z+=closure*.509;
        }
        if(k==SKIN&&gate>0.){
          // The upper fold unfurls above the moving lashes, catching the
          // softbox only across the round centre of the covered globe.
          float fold=gate*upperPart*closure*bulge(vec2((f.z-upper+2.8)/3.41,(x-31.)/11.2));
          q.y+=neckScaleB*.409*fold;
          vec3 curve=normalize(vec3(sign(f.x)*(x-29.)*.049,1.,.078*(f.z-upper+2.2)));
          N=normalize(mix(N,curve,fold*.696));
        }
        if(k==SKIN){
          // Leave the entire lip line, including both corners, in the
          // approved closed-mouth rest pose. Only the cheek can rise.
          float c=bulge((vec2(x,f.z)-vec2(33.,43.))/vec2(13.,15.))*
                  (1.-smoothstep(54.,65.,f.z))*smoothstep(67.,91.,f.y);
          q+=headScaleB*smile*vec3(0.,.42*c,-.39*c);
          N.z+=smile*.016*c;
        }
      }
      if(k==SKIN||k==BROW){
        float lift=bulge((f.xz-vec2(37.,1.))/vec2(19.,8.7))*smoothstep(55.,85.,f.y);
        float inner=bulge((vec2(x,f.z)-vec2(21.,1.4))/vec2(15.,7.8))*smoothstep(65.,81.,f.y);
        q.z+=.76*inner-lift*smile*.31+.154*shut*inner;
        q.y+=.49*inner;
      }
      if(k==FIBRE||k==FLYAWAY||k==MANTLE){
        float strand=k==FLYAWAY?1.4:k==FIBRE?.74:.39;
        float t=uv.y,phase=illum.z*2.84;
        float tip=smoothstep(.10,.995,t)*strand;
        float flap=(.56*sin(2.7*timeB+phase+t)+.21*cos(4.92*timeB+phase*2.))*.41;
        float strength=smoothstep(-52.,62.,-f.z)*.52+.48;
        float guard=1.-smoothstep(72.,98.,f.y)*smoothstep(-13.,21.,f.z);
        q+=tip*strength*guard*vec3(gustB*1.45+inertia*3.45,-gustB*(3.1+flap),-gustB*(1.46+flap));
      }
      // The upper ribs take part of the turn. The motion dies away on
      // the two planted forearms and at the waist. Skin under the crew
      // neck and the cloth around it use exactly the same transform.
      vec3 b=(q-relaxB)/neckScaleB;
      float start=57.+39.*smoothstep(44.,88.,b.y);
      float weight=k==SKIN?1.-smoothstep(start,152.,b.z):k<=FLYAWAY?1.:0.;
      float chest=(1.-smoothstep(106.,390.,abs(q.x-offsetB.x)))*
                  (1.-smoothstep(67.,218.,q.y))*(1.-smoothstep(225.,446.,q.z));
      float lead=chest*easeBack;
      vec3 clavicle=lead*vec3(.187,.012,.043);
      vec3 skull=vec3(look.x,look.y,tilt);
      vec3 angles=mix(clavicle,skull,weight);
      if(k==SKIN&&b.z>61.&&b.z<156.){
        // The opposite sternomastoid takes tension, from below the ear
        // to the sternum. One very shallow diagonal, with soft insertions.
        float twist=look.x-clavicle.x;
        float across=b.x-7.-.064*(b.z-87.);
        float ridge=39.-.39*(b.z-81.);
        float strand=(abs(across)-ridge)/10.2;
        float load=max(0.,-sign(across)*twist);
        float relief=1.58*load*exp(-strand*strand)*smoothstep(1.,38.,b.y)*
                      smoothstep(62.,93.,b.z)*(1.-smoothstep(118.,149.,b.z));
        q+=vec3(.36*sign(across),.93,0.)*relief;
        N=normalize(N+vec3(sign(across),0.,.39)*(.173*strand*relief));
      }
      skinFrame=vec4(N,weight);
      #if defined(SURFACE) && (SURFACE==MANTLE || SURFACE==FIBRE || SURFACE==FLYAWAY)
        woolly=vec4(-turn(2.*groom.xyz-1.,angles).xzy,groom.w);
      #endif
      vec3 deltaB=q-pivotB;
      vec3 trunkShift=chest*vec3(6.65*easeBack+.71*pulse,2.53*sway+1.27*easeBack,-1.82*sway+2.15*easeBack);
      vec3 headShift=vec3(7.3*easeBack+5.7*look.x+.77*pulse,1.35*sway+4.8*look.x-4.6*easeBack,
                          -.73*sway+1.91*easeBack+4.25*look.y);
      vec3 spun=turn(deltaB,angles);
      q=pivotB+spun+mix(trunkShift,headShift,weight);
      N=turn(N,angles);
      if(k==SKIN&&weight>0.&&weight<1.){
        // Inverse transpose of the changing neck frame, including the
        // translations. This keeps the highlight continuous across the base.
        float s=clamp((b.y-44.)/44.,0.,1.);
        float v=clamp((b.z-start)/(152.-start),0.,1.);
        float dz=-6.*v*(1.-v)/(152.-start);
        float dy=-dz*(1.-v)*(234./44.)*s*(1.-s);
        vec3 grad=turn(vec3(0.,dy,dz),angles);
        vec3 drift=(turn(deltaB,angles+.002*(skull-clavicle))-spun)*500.+headShift-trunkShift;
        N=normalize(N*(1.+dot(grad,drift))-grad*dot(drift,N));
      }
      #if defined(SURFACE) && SURFACE==LEATHER
        skinFrame=vec4(0.);
      #endif
      if(k>=KNIT){
        if((k==LEATHER||k==THREAD||k==SEAM||k==SUEDE)&&q.x>340.&&q.x<608.&&q.y>176.&&q.z>190.&&q.z<470.){
          q=toGlove*(q-heel);
          N=toGlove*N;
          float w=rock*smoothstep(392.,435.,q.x)*smoothstep(256.,350.,q.y);
          if((k==LEATHER||k==THREAD)&&illum.y>.12){
            int i=clamp(int(illum.y*4.+.5)-1,0,3);
            float arc=876.+106.*illum.z;
            #if defined(SURFACE) && SURFACE==LEATHER
              // Both creases belong to the finger in the rest glove, before
              // articulation. Only the outward half of the hide is folded.
              float dorsal=dot(N,vec3(.22,.576,-.766));
              skinFrame=vec4(arc-joints[3*i+1].z,arc-joints[3*i+2].z,
                smoothstep(.22,.82,dorsal),dot(N,vec3(-.964,.13,-.234)));
            #endif
            knuckle(q,N,joints[3*i+2],dip[i],arc,-8.,8.);
            knuckle(q,N,joints[3*i+1],pip[i],arc,-10.,11.);
          }
          // The four MCP heads are embedded in the palm, well behind
          // the web. Transfer some tension to the back of the glove.
          if(k==LEATHER||k==THREAD){
            vec2 y=q.yz,h=N.yz;
            for(int j=0;j<4;j++){
              vec2 center=joints[3*j].xy;
              float a=tap[j],c=cos(a)-1.,s=sin(a);
              mat2 rotation=mat2(c,-s,s,c);
              q.yz+=handBlend[j]*(rotation*(y-center));
              N.yz+=handBlend[j]*(rotation*h);
            }
          }
          q.y+=w*.029*(q.z-286.);
          q.z-=w*(.77+.024*(q.y-252.));
          N.yz+=w*vec2(.024*N.z,-.029*N.y);
          q=transpose(toGlove)*q+heel;
          N=transpose(toGlove)*N;
        }
      }
      vec3 deformed=.001*(origin-q.xzy);
      vec4 p=modelMatrix*vec4(deformed,1.);
      wn=normalize(mat3(modelMatrix)*(-N.xzy));
      lineFill=1.;
      if(line){
        vec3 side=cross(wn,normalize(cameraPosition-p.xyz));
        float extent=.001*uv.x;
        #if defined(SURFACE) && (SURFACE==BROW || SURFACE==LASH || SURFACE==FIBRE || SURFACE==FLYAWAY)
          // Filter a subpixel ribbon in the projection of this shot. Keep
          // its optical area when widening the footprint, and never cast a
          // wider shadow. Texture coordinates retain the groom's taper.
          float px=2.*max(.001,-(viewMatrix*p).z)/(heightPx*projectionMatrix[1][1]);
          float halfWidth=min(.00053,.61*px);
          float fullWidth=max(abs(extent),halfWidth);
          lineFill=abs(extent)/max(1.e-8,fullWidth);
          extent=sign(extent)*fullWidth;
        #endif
        p.xyz+=side*inversesqrt(max(.000001,dot(side,side)))*extent;
      }
      wp=p.xyz;
      gl_Position=projectionMatrix*viewMatrix*p;
    }`;


  const fragmentShader=constants+S.common+`
    #if SURFACE==SKIN
      varying float jawFill;
    #endif
    varying vec3 face,rest,illum;
    varying float strandWidth,lineFill;
    uniform vec2 gaze,look;
    uniform float tilt;
    varying vec4 skinFrame;
    ${orient}
    uniform float inkPass,studyClay,smile,shut;
    uniform sampler2D dermis;
    uniform vec3 windowLight;
    #if SURFACE==MANTLE || SURFACE==FIBRE || SURFACE==FLYAWAY
      varying vec4 woolly;
    #endif
    #if SURFACE==SKIN || SURFACE==EYE
      varying float windowAccess;
    #endif
    float square(float x){return x*x;}
    float spot(vec2 t){return exp(-dot(t,t));}
    float hill(float x){return exp(-x*x);}
    float irisLine(float x){return 1.-smoothstep(.04,.34,abs(x));}
    vec3 whiteLight=vec3(1.,.948,.922);
    void main(){
      vec3 v=normalize(cameraPosition-wp);
      #if SURFACE==SKIN
        // Avoid a binary flip at the smooth tangent of the chin.
        vec3 n=normalize(wn);
      #else
        vec3 n=facing(wn,v);
      #endif
      vec3 r=reflect(-v,n);
      vec3 h=normalize(lampDir+v);
      float nl=dot(n,lampDir),nv=sat(dot(n,v)),back=sat(dot(n,rimDir));
      float edge=pow(1.-nv,3.);
      float ao=clamp(illum.x,0.,1.);
      vec3 b=face;
      float ax=abs(b.x);
      float y=b.z;
      vec3 col=vec3(.4);
      float alpha=1.;
      #if SURFACE==SKIN
        // Two warm area lights and a cooler fill below the cheek. The
        // masks travel with the topology, including the original lip edge.
        float show=smoothstep(43.,75.,b.y);
        float cheek=spot((vec2(ax,y)-vec2(46.,38.))/vec2(24.,17.))*show;
        float underEye=spot((vec2(ax,y)-vec2(32.,18.))/vec2(20.,9.4))*show;
        float nose=spot((b.xz-vec2(0.,55.59))/vec2(17.,11.))*show;
        float temple=spot((vec2(ax,y)-vec2(77.,27.))/vec2(8.,28.));
        float pigmentMask=sat(illum.y)*1.923;
        float lips=sat(illum.z);
        float oil=sat(tex.x);
        // Evaluate local-space pore relief through all three tangent
        // frames. No polar seam, and no stretching along the sides of the nose.
        vec3 du=dFdx(b),dv=dFdy(b);
        vec3 unposed=normalize(skinFrame.xyz);
        vec3 weight=unposed*unposed;
        vec3 p0=b/48.;
        vec4 dx=texture2D(dermis,p0.yz+vec2(.32,.17));
        vec4 dy=texture2D(dermis,p0.xz);
        vec4 dz=texture2D(dermis,p0.xy+vec2(.68,.39));
        vec4 relief=dx*weight.x+dy*weight.y+dz*weight.z;
        float pixel=.73*(length(du)+length(dv));
        float small=1.-smoothstep(.35,1.2,pixel);
        float roughness=clamp(tex.y,.56,1.38);
        float grain=(relief.b-.493)*roughness;
        float follicle=relief.a;
        vec3 local=vec3(0.,dx.rg-.5)*weight.x+vec3(dy.r-.5,0.,dy.g-.5)*weight.y+vec3(dz.rg-.5,0.)*weight.z;
        vec3 slope=-turn(local,skinFrame.w*vec3(look.x,look.y,tilt)).xzy;
        vec3 roughRelief=slope-n*dot(n,slope);
        float soft=(stain((b.xz+.42*b.yy)*.114)-.5)*.53+(stain((b.yz-.58*b.xx)*.34)-.5)*.32;
        n=normalize(n-roughRelief*.113*roughness);
        vec3 pink=vec3(.824,.627,.596)+vec3(.013,-.019,-.016)*cheek;
        pink+=vec3(.025,-.023,-.010)*(nose+.68*temple);
        // Warmth is a translucent colour in the lid, following its arc.
        // The fold itself is sculpted into the mesh.
        float fold=12.54+.0092*square(ax-31.)+.81*(1.-smoothstep(18.,24.,ax));
        float low=18.90-.0095*square(ax-30.)-2.02*smoothstep(34.,44.,ax);
        float lowerArc=hill((y-low-2.32)/4.67)*hill((ax-33.7)/14.76)*show;
        float lidArc=hill((y-fold+.92)/3.74)*hill((ax-33.5)/14.1)*show;
        float corner=spot((vec2(ax,y)-vec2(43.2,15.1))/vec2(6.26,5.14))*show;
        float crescent=hill((y-low-1.43)/1.79)*hill((ax-33.1)/13.6)*show;
        pink-=vec3(.011,.027,.022)*underEye;
        pink=mix(pink,vec3(.695,.317,.328),.152*lowerArc+.092*corner);
        pink=mix(pink,vec3(.465,.29,.284),.109*lidArc+.063*corner);
        pink-=vec3(.033,.024,.018)*crescent;
        // Very short cool follicle colour only on the beard area. Let the
        // original smooth skin continue through the lips and brow.
        float jaw=hill((y-99.+.007*ax*ax)/18.)*smoothstep(1.,46.,b.y);
        float chin=spot((b.xz-vec2(0.,98.))/vec2(23.,13.))*show;
        float upperLip=hill((y-75.)/4.13)*hill(ax/20.)*show;
        float beard=sat(.86*jaw+.64*chin+.66*upperLip)*(1.-lips);
        pink+=soft*vec3(.069,.051,.042)+grain*vec3(.204,.181,.162);
        pink-=vec3(.055,.04,.029)*beard*(.87+.45*soft);
        pink-=vec3(.188,.155,.143)*follicle*beard;
        pink+=vec3(.018,-.024,-.022)*temple;
        pink*=mix(vec3(1.),vec3(.792,.687,.67),min(1.,pigmentMask*.81));
        float lipTexture=stain(vec2(b.x*2.5,b.z*.614));
        vec3 vermilion=mix(vec3(.619,.339,.347),vec3(.748,.435,.438),smoothstep(81.4,88.7,y));
        pink=mix(pink,vermilion+vec3((lipTexture-.5)*.085*small),.64*lips);
        pink*=1.-.675*smoothstep(.91,1.58,pigmentMask);
        float shade=sat(windowAccess);
        float sideLight=dot(n,windowLight);
        float wrap=sat((sideLight+.34)/1.34);
        float key=.82*sat(sideLight)+.18*wrap;
        float fringe=spot((b.xz-vec2(-29.,-7.))/vec2(38.,41.))*show;
        // Integrate the local skin lobe in linear light. Red travels farther
        // into the shadow side of the nose and under the lower jaw.
        float softShade=.096+.904*shade;
        float direct=.98*key*softShade*(1.-.43*fringe);
        float sky=sat(.54+.46*n.y);
        float windscreen=sat(dot(n,normalize(vec3(.079,.26,-.962))));
        float rim=pow(sat(dot(n,normalize(vec3(-.521,.35,.788)))),3.);
        vec3 bounce=vec3(.079,.071,.087)+sky*vec3(.133,.132,.153);
        bounce+=vec3(.087,.076,.092)*windscreen;
        bounce*=mix(.62,1.,smoothstep(-.24,.78,sideLight));
        // jawFill already integrates the area occluded by the chin. Keep
        // red transmission through the pinched submental angle and avoid
        // lighting the same crease twice with a second contrast curve.
        bounce*=mix(vec3(.49,.39,.37),vec3(1.),pow(sat(jawFill),1.32));
        bounce+=vec3(.066,.04,.043)*sat(-n.y);
        vec3 radiance=bounce+vec3(1.056,.99,.908)*direct;
        radiance+=vec3(.135,.078,.049)*rim;
        radiance+=vec3(.122,.043,.026)*wrap*(1.-shade)*ao;
        vec3 occlusion=mix(vec3(.407,.323,.339),vec3(1.),pow(ao,.77));
        col=expose(linearOf(pink)*radiance*occlusion);
        col+=vec3(.038,.018,.018)*pow(back,3.4)*(.45+.55*edge)*ao;
        col+=vec3(.026,.018,.023)*rim*ao;
        vec3 oilNormal=normalize(n-roughRelief*(.18+.127*oil)*roughness*(1.-.73*lips));
        float lobe=pow(sat(dot(oilNormal,h)),mix(26.,111.,oil));
        vec3 mainCard=normalize(v+windowLight);
        float secondSpec=pow(sat(dot(oilNormal,mainCard)),41.);
        col+=vec3(.045,.043,.040)*secondSpec*(.27+oil*.85)*ao*shade;
        float moisture=pow(sat(dot(n,h)),79.);
        float shimmer=1.+.82*grain+.28*soft;
        col+=whiteLight*(lobe*(.012+oil*.067)+.011*lips*moisture)*shimmer*ao*shade;
        col+=vec3(.041,.026,.028)*pow(1.-nv,2.3)*ao;
        col+=vec3(.032,.025,.023)*lowerArc*hill((y-low-2.1)/1.18)*ao;
        col*=1.-.085*fringe;
        float jawRoll=hill((y-83.-.39*b.y)/23.2)*smoothstep(5.,36.,b.y)
                       *(1.-smoothstep(70.,102.,b.y))*smoothstep(6.,35.,ax);
        col*=mix(vec3(.843,.785,.768),vec3(1.),sat(jawFill));
        col+=vec3(.021,.014,.013)*jawRoll*(1.-.48*shade);
        float lipEnd=spot((vec2(ax,y)-vec2(22.8,82.3))/vec2(4.2,3.2))*show;
        col=mix(col,vec3(.432,.308,.297),.246*lipEnd);
        col+=vec3(.015,-.007,-.01)*nose*show;
        // A grazing reflection on the bridge and a soft warm terminator.
        col+=vec3(.044,.039,.033)*spot((b.xz-vec2(1.4,55.68))/vec2(4.2,2.12))*show*ao*(.90+3.1*grain);
        float shield=spot((vec2(ax,y)-vec2(32.,2.))/vec2(25.,7.8))*show;
        col*=1.-.098*shield;
        float ear=spot((vec2(ax,y)-vec2(80.,31.))/vec2(9.,22.))*(1.-smoothstep(35.,58.,b.y));
        col+=vec3(.042,-.018,-.012)*ear;
        col+=vec3(.015,.006,.003)*lips;
        // Melanin in the cheek material, never a floating polygon.
        float beauty=length((b-vec3(43.52,87.4,23.98))*vec3(1.,.317,1.03));
        float aa=min(.8,pixel*.27);
        float spotMask=(1.-smoothstep(.49-aa,.88+aa,beauty+.081*grain))*.86;
        col=mix(col,vec3(.13,.063,.067),spotMask);
        col+=vec3(.114,.051,.025)*flare*sat(nl);
        alpha=1.-.972*inkPass;
      #elif SURFACE==EYE
        // An angular iris with a separate, moving limbus and reflection.
        vec2 base=vec2(b.x-29.3165*sign(b.x),y-14.4453);
        vec2 q=base-vec2(gaze.x*10.9,gaze.y*9.86);
        // Keep the radial comb and the irregular limbus in register as
        // the pupil contracts. The sclera remains anchored at both corners.
        float rad=length(q)*1.092;
        float t=atan(q.y,q.x);
        float aa=clamp(.66*fwidth(rad),.081,.6);
        float a=t+.019*sin(13.*t-rad)+.019*cos(9.*t+rad*.618);
        float wave=.36*sin(a*93.+1.079*rad)+.28*sin(a*55.-rad)+.21*cos(a*134.+rad*.981)+.15*sin(a*48.);
        float ring=3.63+.143*sin(11.*t)+.103*sin(19.*t+.2);
        float fibres=wave*(1.-smoothstep(.25,.78,aa));
        float solar=(.53+.47*smoothstep(-1.7,4.3,q.y))*(.62+.38*hill((rad-4.3)*1.18));
        vec3 iris=vec3(.204,.115,.081)+vec3( .392,.289,.174)*solar*(.648+.38*fibres);
        iris+=vec3(.064,.047,.026)*hill((q.y-3.2)*.82)*hill(q.x*.26);
        iris+=vec3(.18,.136,.087)*hill((rad-ring)*6.)*(.64+.58*fibres);
        iris*=.535+.411*smoothstep(-1.,3.45,q.y);
        iris=mix(vec3(.07,.039,.043),iris,1.-smoothstep(4.68,5.51,rad));
        iris=mix(vec3(.062,.037,.033),iris,smoothstep(2.116-aa,2.25+aa,rad));
        float top=12.47+.0081*square(ax-31.)+.85*(1.-smoothstep(18.,24.,ax));
        float side=smoothstep(6.7,14.1,abs(base.x));
        float wet=1.-smoothstep(17.9,21.8,ax);
        vec3 white=mix(vec3(.788,.731,.709),vec3(.666,.47,.478),.38*side+.61*wet);
        float coverage=shut+.016*sign(b.x)*4.*shut*(1.-shut);
        float roll=coverage*max(.01,18.2-top-.011*square(ax-30.));
        float lidT=1.-smoothstep(top+.57+roll,top+5.08+roll,y);
        col=mix(iris,white,smoothstep(5.52-aa,5.83+aa,rad));
        col*=mix(vec3( .784,.77,.796),vec3(.394,.321,.365),lidT)*(.992-.281*side);
        col+=vec3(.082,.075,.093)*spot((q+vec2(.6,.57))/vec2(4.28,1.65));
        vec2 high=q+.62*vec2(v.x+.82,.08-v.y);
        float a1=spot((high+vec2(1.38,-.38))/vec2(.416+aa*.513,.315+aa*.439));
        float window=spot((q+vec2(1.59,.94))/vec2(1.733,.557));
        float a2=spot((high-vec2(.81,.27))/vec2(.217+aa*.339,.218+aa*.276));
        col+=whiteLight*(.83*a1+.396*a2+.115*window+.088*pow(sat(dot(r,lampDir)),44.))*(1.-smoothstep(.14,.67,coverage));
        col*=.862+.309*sat(windowAccess);
        col*=1.-.79*smoothstep(.71,.987,coverage);
        alpha=1.-.86*inkPass;
      #elif SURFACE==LID || SURFACE==WET
        #if SURFACE==LID
          col=y>45.?vec3(.116,.049,.058):vec3(.181,.146,.153)*(.632+.54*ao);
        #else
          col=vec3(.486,.286,.267)*(.60+.383*sat(nl));
          col+=whiteLight*.182*pow(sat(dot(n,h)),32.);
        #endif
        alpha=1.-.82*inkPass;
      #elif SURFACE==ACETATE
        float glow=pow(sat(dot(r,normalize(vec3(-.36,.86,-.33)))),12.);
        vec3 sky=env(r,wp,.75);
        col=vec3(.069,.056,.064)*(.77+.54*ao+.43*sat(nl));
        col+=sky*(.095+.124*edge)+.204*glow*whiteLight;
        col+=vec3(.187,.076,.08)*pow(back,5.)*(.15+.85*edge);
      #elif SURFACE==NICKEL || SURFACE==METAL
        vec3 silver=env(r,wp,.19);
        col=vec3(.133,.128,.147)*(.65+.47*sat(nl))+silver*vec3(.937,.912,.886);
        col*=.56+.44*ao;
        if(illum.y>.48)col=mix(col,vec3(.58,.021,.04)*(.58+.48*sat(nl))+silver*.25,.89);
        col+=whiteLight*.28*pow(sat(dot(n,h)),51.);
        alpha=1.-.55*inkPass;
      #elif SURFACE==LENS
        col=vec3(.182,.155,.202)+env(r,wp,.4)*.427;
        alpha=.046+.084*edge;
      #elif SURFACE==BROW || SURFACE==LASH || SURFACE==THREAD
        float shine=pow(max(0.,1.-square(dot(h,wn))),22.);
        #if SURFACE==BROW
          col=vec3(.204,.194,.211)*(.83+illum.y)+vec3(.096,.094,.112)*shine*illum.y;
        #elif SURFACE==LASH
          col=vec3(.152,.14,.162)*(.81+illum.y*.39)+.031*shine;
        #else
          col=(tex.y<0.?vec3(.683,.595,.54):vec3(.267,.243,.249))*(.85+.38*shine);
        #endif
        float scale=tex.x/max(strandWidth,.0001);
        alpha=.887*(1.-.66*smoothstep(.45,1.,abs(scale)));
          #if SURFACE==BROW
            alpha=.968*(1.-.22*smoothstep(.63,1.,abs(scale)));
          #endif


      #elif SURFACE==ROOT || SURFACE==MANTLE || SURFACE==FIBRE || SURFACE==FLYAWAY
        float along=tex.y,straw=illum.y;
        float strand,occ;
        vec3 tangent;
        #if SURFACE==FIBRE || SURFACE==FLYAWAY
          tangent=normalize(wn);
          vec3 avg=normalize(woolly.xyz);
          n=normalize(avg-.587*tangent*dot(avg,tangent)+.22*v);
          nl=dot(n,lampDir);
          back=sat(dot(n,rimDir));
          // Several fine fibres share a guide. Fade its sides softly into
          // neighbouring filaments. Density comes from the original groom.
          float u=tex.x/max(strandWidth,.0001);
          float phase=u*8.31+illum.z*10.7+tex.y*.74;
          float striation= .083*sin(phase)*(1.-smoothstep(1.25,5.81,fwidth(phase)));
          strand=(straw-.6)*.664+striation;
          occ=(.510+.509*smoothstep(.055,.693,ao))*(.796+.204*smoothstep(.001,.322,along));
          float width=1.-smoothstep(.47,1.,abs(u));
          alpha=(.214+.746*width)*smoothstep(0.,.065,strandWidth);
          alpha*=1.-.43*woolly.a;
          #if SURFACE==FLYAWAY
            alpha*=.339;
          #endif
        #else
          tangent=normalize(basis(n,wp,tex)[1]+vec3(.001));
          float a=tex.x*165.+.08*sin(tex.y*13.+tex.x*33.);
          strand=.095*sin(a*6.283185)*(1.-smoothstep(.24,.96,fwidth(a)));
          occ=mix(.386,.986,smoothstep(.022,.614,ao));
          #if SURFACE==ROOT
            occ*=.74;
          #else
            n=normalize(.359*n+.717*woolly.xyz);
          #endif
        #endif
        nl=dot(n,windowLight);
        back=sat(dot(n,rimDir));
        // Orient both softboxes in the stage, so a highlight travels across
        // the part as the head turns. The lower, warm band picks up the seats.
        float lo=smoothstep(-.83,.92,nl);
        float vis=visibility(wp,n,nl);
        float key=(.78*lo+.22*sat(nl))*(.84+.16*vis);
        float lightWrap=.5+.5*dot(n,normalize(vec3(-.71,.43,.67)));
        float coat=smoothstep(.04,.76,ao);
        float shaft=smoothstep(.083,.42,along);
        vec3 dark=vec3(.202,.165,.195),high=vec3(.677,.602,.628);
        float soft=sat(.126+.56*key+.189*n.y+.081*lightWrap);
        col=mix(dark,high,soft);
        float shine=pow(max(0.,1.-square(dot(normalize(windowLight+v),tangent)-.13)),26.);
        vec3 stripH=normalize(vec3(-.36,.82,.39)+v);
        float second=pow(max(0.,1.-square(dot(stripH,tangent)+.183)),48.);
        float inner=.26+.74*coat;
        float silver=shine*(.047+.084*coat)+second*(.034+.097*coat);
        col+=silver*vec3(1.,.924,.973)*(.51+.49*key);
        col*=occ*(1.+strand);
        col+=vec3(.146,.097,.128)*pow(back,2.5)*occ;
        col+=vec3(.052,.037,.059)*square(1.-sat(dot(n,v)));
        #if SURFACE==FIBRE || SURFACE==FLYAWAY
          // A warm slit at the edge resolves individual pale filaments.
          // It is strongest a few millimetres off the supporting hair mass.
          float slit=pow(sat(dot(normalize(vec3(-.87,.37,.35)),avg)),2.);
          col+=vec3( .076,.066,.069)*slit*inner*shaft;
          col*=.921+.132*coat+.065*shaft;
        #else
          // Recess the support locks behind the moving hair, including
          // their roots. They must not paint a grey helmet across the tips.
          col*=.837+.106*coat;
        #endif
        float temple=spot((vec2(abs(b.x),b.z)-vec2(74.,27.))/vec2(16.,29.));
        col*=1.+.237*temple;
        col+=vec3(.12,.06,.039)*flare*sat(nl);
        vec3 over=max(vec3(0.),col-.694);
        col+=.231*(1.-exp(-over/.231))-over;
      #elif SURFACE==LEATHER || SURFACE==SUEDE || SURFACE==BOOT
        vec3 leatherBase=vec3(.145,.123,.143);
        #if SURFACE==BOOT
          leatherBase=vec3(.094,.086,.092);
        #endif
        float vis=visibility(wp,n,nl);
        vec3 smoothHide=n;
        vec3 grain=hideSurface(n,rest,6.36,.57);
        #if SURFACE==LEATHER
          // Oiled black calfskin, softer at the palm. A large window and
          // an overhead silk spread across the knuckles. Hard chrome strip
          // reflections from the body paint do not belong in the hide.
          float grip=smoothstep(.22,.86,tex.x);
          float tuck=smoothstep(.42,.86,-tex.x);
          float thumb=smoothstep(.17,.88,tex.y);
          float wet=.98-.33*grip+.11*tuck-.04*thumb;
          vec3 axis=normalize(mix(smoothHide,n,.71));
          float rough=clamp(.294+.441*grain.y+.055*grip-.023*tuck,.44,.62);
          float facingV=sat(dot(axis,v)),top=sat(.48+.52*axis.y);
          vec3 rear=normalize(vec3(.64,.719,.272));
          vec3 room=normalize(vec3(-.186,.817,.506));
          float shade=(.22+.78*ao)*(.69+.31*grain.z);
          float access=.19+.81*vis;
          vec3 dye=vec3(.119,.106,.117)*clamp(grain.x,.77,1.17)*(1.+.056*grip);
          vec3 soft=vec3(.194,.176,.209)+top*vec3(.285,.283,.305);
          soft+=vec3(.678,.639,.592)*sat(dot(n,lampDir))*access;
          vec3 sheen=ggx(n,v,lampDir,rough+.116,vec3(.027))*access*.53;
          sheen+=ggx(n,v,rear,rough+.085,vec3(.028))*vec3(.41,.39,.36);
          sheen+=ggx(n,v,room,rough+.091,vec3(.027))*.352;
          vec3 coatRay=reflect(-v,axis);
          float bank=hill((coatRay.y-.485)/.314)*(.43+.57*abs(coatRay.z));
          float broad=pow(sat(dot(axis,normalize(vec3(-.48,.81,-.39)+v))),14.);
          float grazing=pow(1.-facingV,3.76);
          float gain=wet*(.72+.28*grain.x);
          vec3 bounce=vec3(.073,.071,.067)*bank+vec3(.139,.151,.173)*broad;
          float strip=hill((coatRay.x+.375)/.289)*smoothstep(-.12,.6,coatRay.y);
          bounce+=vec3(.082,.073,.068)*strip;
          bounce+=vec3(.088,.076,.078)*grazing;
          // Warm light through the windscreen grazes the hand at the
          // wheel. Read the planes of the knuckles even in cabin shadow.
          float windscreen=smoothstep(-.51,-.29,rest.x);
          vec3 panel=normalize(vec3(.37,.74,-.59)+v);
          float fill=pow(sat(dot(axis,panel)),21.);
          float glint=hill((coatRay.y-.32)/.228)*smoothstep(.12,.61,-coatRay.z);
          bounce+=windscreen*(vec3(.131,.115,.105)*fill+vec3(.099,.092,.083)*glint);
          soft+=windscreen*vec3(.154,.134,.122)*(.41+.59*top);
          col=expose(linearOf(dye)*soft+sheen*gain)*shade;
          col+=bounce*shade*gain*(.681+.319*vis);
          col+=vec3(.053,.021,.023)*ao*(1.-top)*(.42+grazing);
          col+=vec3(.017,.016,.022)*(.5+.46*ao+.32*grip);
          col+=vec3(.055,.052,.055)*tuck*top*shade;
          col*=clamp(1.+.33*(grain.x-1.)+.021*(stain(rest.yz*1293.)-.5),.81,1.18);
          // Low, warm door return. Short folds alter the highlight on
          // the knuckle, without making proximalFold ring round the whole finger.
          float widthAA=fwidth(skinFrame.x);
          float foldAA=1.-smoothstep(1.35,3.72,widthAA);
          float proximalFold=skinFrame.x+skinFrame.w*1.1;
          float distalFold=skinFrame.y-.71*skinFrame.w;
          float pad=hill(proximalFold/5.85)+.63*hill(distalFold/4.61);
          float lines=hill((proximalFold-2.2+skinFrame.w)/1.11)*smoothstep(-.92,.31,-skinFrame.w)
                     +.85*hill((proximalFold+3.1-skinFrame.w*1.7)/1.23)*smoothstep(-.74,.21,skinFrame.w)
                     +.65*hill((distalFold-.91)/1.14)*smoothstep(-.87,.22,skinFrame.w);
          float flexShine=(.72+.28*vis)*skinFrame.z;
          col+=vec3(.042,.039,.036)*pad*flexShine*(.31+.69*shade);
          col*=1.-.29*lines*foldAA*flexShine;
          col+=vec3(.025,.017,.016)*smoothstep(.51,.81,-rest.x)*(1.-top)*ao;
          if(tex.y<-.08){
            // Skin crosses underneath the leather binding. Keep the wrist
            // visible in the same draw call, without inheriting its gloss.
            vec3 wristN=smoothHide;
            float skinLight=sat(dot(wristN,lampDir)*.72+.28);
            vec3 noise=texture2D(dermis,rest.yz*38.).rgb;
            vec3 tint=vec3(.789,.595,.535)+vec3(.072,.041,.034)*(noise.b-.48);
            vec3 roomFill=vec3(.373,.303,.352)+top*vec3(.274,.263,.297);
            vec3 arm=expose(linearOf(tint)*(roomFill+skinLight*vec3(.664,.608,.575)*(.41+.59*vis))
                          +.166*ggx(wristN,v,lampDir,.522,vec3(.023)));
            // The bunched cuff screens the wrist from the upper softbox.
            float cuffShade=smoothstep(.224,.256,rest.z);
            float strapShade=1.-smoothstep(.177,.205,rest.z);
            arm*=mix(.44,1.,ao)*(1.-.166*cuffShade-.083*strapShade);
            arm+=vec3(.022,.004,.002)*(1.-top);
            col=mix(col,arm,smoothstep(.337,.61,-tex.y));
          }
        #else
          float finish=1.16;
          #if SURFACE==SUEDE
            finish=1.56;
          #endif
          col=leather(leatherBase,wp,n,v,grain,mix(.483,1.,ao),vis,finish);
          col+=vec3(.019,.015,.024)*(.4+.6*ao);
        #endif
        alpha=1.-.61*inkPass;
      #elif SURFACE==SEAM
        col=vec3(.113,.091,.102)*(.47+.52*sat(nl))*(.62+.38*ao);
      #else
        vec2 uv0=tex*vec2(1.13,1.16);
        float vis=visibility(wp,n,nl);
        vec3 cloth=knitSurface(n,wp,uv0,1.32);
        vec3 dye=vec3(.154,.141,.159);
        float variation=1.+.171*(stain(uv0*127.)-.5)*(1.-smoothstep(.004,.016,length(fwidth(uv0))));
        #if SURFACE==KNIT || SURFACE==SHIRT || SURFACE==STRIPE
          // The warp is attached to the unrolled garment. Fade just the
          // fine loops past the pixel limit, retaining yarn-scale variation.
          vec2 loop=tex*vec2(142.,113.);
          float rate=length(fwidth(loop));
          float pick=cos(6.283185*loop.y+1.68*cos(6.283185*loop.x));
          float yarn=.51*cos(6.283185*loop.x)+.49*pick;
          variation+=.182*yarn*(1.-smoothstep(.4,1.31,rate));
          variation+=.111*(stain(tex*64.)-.5)*(1.-smoothstep(1.8,4.9,rate));
          variation+=.085*(stain(tex*27.)-.5)*(1.-smoothstep(2.7,5.5,rate));
        #endif
        #if SURFACE==STRIPE
          dye=vec3(.907,.847,.788);
        #elif SURFACE==RIB
          dye=vec3(.146,.131,.143);
          float cuff=step(.5,illum.y);
          float rows=tex.x*mix(78.,118.,cuff);
          float ribFade=1.-smoothstep(.29,.95,fwidth(rows));
          float phase=6.2831853*rows;
          float groove=.718*cos(phase)-.233*cos(phase*2.);
          float tiltRib=.247*sin(phase)-.107*sin(2.*phase);
          vec3 across=basis(n,wp,tex)[0];
          n=normalize(n+across*tiltRib*cuff*ribFade);
          variation+=.292*groove*ribFade;
          variation+=.073*sin(2.*phase+2.11*cos(tex.y*591.))*
                    cuff*(1.-smoothstep(.21,.66,fwidth(rows)));
        #elif SURFACE==SHIRT
          dye=vec3(.904,.867,.827);
        #elif SURFACE==PANTS
          dye=vec3(.111,.104,.122);
        #elif SURFACE==TAB
          dye=vec3(.76,.052,.082);
        #endif
        float key=(.78*sat(dot(n,lampDir))+.22*smoothstep(-.57,.81,nl))*vis;
        float fold=.285+.688*key+.117*n.y+.088*sat(dot(n,windowLight));
        vec3 diffuse=linearOf(dye*cloth.x*variation)*fold;
        vec3 sheen=ggx(n,v,lampDir,cloth.y,vec3(.025))*vis*vec3(.91,.818,.773);
        sheen+=ggx(n,v,rimDir,.71,vec3(.021))*kick*.46;
        vec3 fuzz=.0091*pow(1.-sat(dot(n,v)),3.)*vec3(1.,.76,.72);
        col=expose(diffuse+sheen+fuzz)*(.43+.57*ao)*(.88+.12*cloth.z);
        #if SURFACE==KNIT || SURFACE==RIB
          float silk=pow(sat(dot(n,normalize(windowLight+v))),5.25);
          float nap=pow(sat(1.-dot(n,v)),2.26);
          col+=vec3(.068,.066,.072)*(silk+.87*nap)*ao;
          col*=clamp(1.+.55*(variation-1.)+.204*(cloth.x-1.),.71,1.25);
        #endif
        col+=vec3(.081,.016,.019)*pow(back,4.)*ao;
        col+=vec3(.042,.035,.033)*ao*pow(sat(dot(n,normalize(windowLight+v))),8.12);
        alpha=1.-.59*inkPass;
      #endif
      float gray=dot(col,vec3(.30,.58,.12));
      col=mix(col,vec3(gray),studyClay);
      #if SURFACE!=LENS && SURFACE!=FIBRE && SURFACE!=FLYAWAY && SURFACE!=BROW && SURFACE!=LASH
        // This portrait uses optical highlights and fine fibres. Do not
        // invoke the depth-ink pass at every individual hair edge.
        alpha=1.;
      #endif
      #if SURFACE==FIBRE || SURFACE==FLYAWAY || SURFACE==BROW || SURFACE==LASH
        alpha*=lineFill;
        #if SURFACE==FIBRE || SURFACE==FLYAWAY
          // Store the nearest strand for the depth-of-field pass. Otherwise
          // the bokeh of the seat also blurs the groom at the silhouette.
          if(alpha<.026)discard;
        #endif
      #endif
      gl_FragColor=vec4(col,alpha);
    }`;
  function bend(geo){
    // Use cubic tangents captured on the full groom. Split only segments
    // whose straight chord would flatten the fall of a lock on screen.
    const ab=geo.attributes,idx=geo.index.array;
    const p=ab.position.array,n=ab.normal.array;
    const cuts=new Uint8Array(idx.length/2);
    let length=p.length/3;
    for(let j=0;j<idx.length;j+=2){
      const a=idx[j]*3,b=idx[j+1]*3;
      const err=Math.hypot(p[a]-p[b],p[a+1]-p[b+1],p[a+2]-p[b+2])*
                Math.hypot(n[a]-n[b],n[a+1]-n[b+1],n[a+2]-n[b+2])*125;
      const count=err>.94?3:err>.39?2:err>.119?1:0;
      length+=count;cuts[j/2]=count;
    }
    const updated={};
    for(const [key,attr] of Object.entries(ab)){
      const a=attr.array,output=new a.constructor(length*attr.itemSize);
      output.set(a);updated[key]=output;
    }
    const indices=new Uint32Array(idx.length+2*(length-p.length/3));
    let m=p.length/3,d=0;
    const dst=updated.position;
    for(let j=0;j<idx.length;j+=2){
      const a=idx[j],b=idx[j+1],count=cuts[j/2];
      let start=a;
      if(count){
        const dist=Math.hypot(p[3*a]-p[3*b],p[3*a+1]-p[3*b+1],p[3*a+2]-p[3*b+2]);
        for(let c=1;c<=count;c++){
          const h=c/(count+1),s=h*h*(3-2*h);
          for(const key in ab){
            const {array, itemSize:w}=ab[key],o=updated[key];
            for(let k=0;k<w;k++)o[m*w+k]=(1-h)*array[w*a+k]+h*array[w*b+k];
          }
          for(let k=0;k<3;k++){
            const x=a*3+k,y=b*3+k;
            dst[3*m+k]=p[x]+s*(p[y]-p[x])+dist*h*(1-h)*((1-h)*n[x]-h*n[y]);
          }
          indices[d++]=start;indices[d++]=m;start=m++;
        }
      }
      indices[d++]=start;indices[d++]=b;
    }
    for(const key in ab)geo.setAttribute(key,new T.BufferAttribute(updated[key],ab[key].itemSize,ab[key].normalized));
    geo.setIndex(new T.BufferAttribute(indices,1));
  }
  function expand(geo){
    const idx=geo.index.array;
    const triangles=new Uint32Array(idx.length*3);
    for(let j=0;j<idx.length;j+=2){
      const a=idx[j]*2,b=idx[j+1]*2,i=j*3;
      triangles[i]=a;triangles[i+1]=b;triangles[i+2]=b+1;
      triangles[i+3]=a;triangles[i+4]=b+1;triangles[i+5]=a+1;
    }
    for(const [key,attribute] of Object.entries(geo.attributes)){
      const a=attribute.array,size=attribute.itemSize,x=new a.constructor(a.length*2);
      for(let j=0;j<a.length;j+=size){
        for(let i=0;i<size;i++)x[j*2+i]=x[j*2+size+i]=a[j+i];
        if(key==='uv')x[j*2]*=-1;
      }
      geo.setAttribute(key,new T.BufferAttribute(x,size,attribute.normalized));
    }
    geo.setIndex(new T.BufferAttribute(triangles,1));
  }
  for(const part of data.meshes){
    const prim=part.primitives[0],at=prim.attributes,name=part.name;
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',attrs(at.POSITION));
    geo.setAttribute('normal',attrs(at.NORMAL));
    geo.setAttribute('uv',attrs(at.TEXCOORD_0));
    geo.setAttribute('studioLight',attrs(at._LIGHT));
    if(at._GROOM!=null)geo.setAttribute('groom',attrs(at._GROOM));
    if(at._MCP!=null)geo.setAttribute('handBlend',attrs(at._MCP));
    if(name==='skin'||name==='eye'){
      for(let j=0;j<4;j++)geo.setAttribute('sun'+j,attrs(at['_SUN'+j]));
    }
    if(name==='skin')for(let j=0;j<4;j++)geo.setAttribute('jaw'+j,attrs(at['_JAW'+j]));
    geo.setIndex(attrs(prim.indices));
    if(prim.mode===1){if(name==='fibre'||name==='flyaway')bend(geo);expand(geo)}
    geo.computeBoundingSphere();
    // Include all positions of the rotating head in the culling sphere.
    if(E.materialOrder.indexOf(name)<14)geo.boundingSphere.radius+=.18;
    const glass=name==='lens',fibre=name==='fibre'||name==='flyaway',fine=name==='brow'||name==='lash';
    const m=new T.ShaderMaterial({name,vertexShader,fragmentShader,
      uniforms:{...A.uniforms,...acting},defines:{SURFACE:E.materialOrder.indexOf(name)},
      side:glass?T.FrontSide:T.DoubleSide,transparent:glass||fibre||fine,depthWrite:!glass&&!fine});
    m.defaultAttributeValues.handBlend=[0,0,0,0];
    const mesh=S.mesh(driver,geo,m);
    mesh.name='Driver / '+name;
    if(glass)mesh.renderOrder=1;
    if(fibre)mesh.renderOrder=name==='flyaway'?3:2;
  }
  const shadowMaterial=new T.ShaderMaterial({name:'B / active silhouette',side:T.DoubleSide,
    vertexShader,fragmentShader:'void main(){gl_FragColor=vec4(0.);}',colorWrite:false,
    uniforms:{...A.rig,...acting}});
  shadowMaterial.defaultAttributeValues.handBlend=[0,0,0,0];



  const {max,min,sin,cos,exp,abs,PI}=Math;
  const clamp=(x,a=0,b=1)=>min(b,max(a,x));
  const ramp=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)};
  const rad=PI/180;
  const {look,gaze,sway,pulse}=A.rig,iris=gaze.value;
  const restYaw=36.3*rad,restTilt=11.2*rad,restNod=5.3*rad;
  // Return the direction to the lens in the *moving* head frame. Irises
  // move independently of the upper lid. No constraint on a rear orbit.
  function sight(cam,yaw,pitch,tilt){
    const x=-(cam.x+.403),d=.436+A.rig.carOffset.value.z-cam.z,h=1.193-cam.y;
    const inv=1/max(.075,Math.hypot(x,d,h));
    const across=cos(yaw)*x-sin(yaw)*d,road=sin(yaw)*x+cos(yaw)*d;
    const span=across*cos(tilt)-h*sin(tilt);
    const down=across*sin(tilt)+h*cos(tilt);
    const vertical=down*cos(pitch)-road*sin(pitch);
    return [clamp(.892*inv*span,-.347,.378),clamp(.825*inv*vertical+.001,-.131,.141)];
  }
  let previous=restYaw,follow=0,wasFree=false,filmExit=-20,first=true;
  let hold=false,heldAt=0,timeBias=0,lastTime=0;
  const motion=document.getElementById('lookMode');
  if(motion){
    const reduced=matchMedia('(prefers-reduced-motion:reduce)');
    const state=()=>{
      motion.hidden=reduced.matches;
      motion.setAttribute('aria-pressed',String(!hold));
      motion.querySelector('span').textContent=hold?'定格':'随视角';
      motion.title=hold?'恢复人物动作 (G)':'保持人物当前姿势，继续自由观察 (G)';
    };
    motion.addEventListener('click',()=>{
      hold=!hold;
      if(hold)heldAt=lastTime;
      else{timeBias+=lastTime-heldAt;follow=0}
      state();
    });
    addEventListener('keydown',e=>{
      if(e.key.toLowerCase()==='g'&&!e.repeat&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&!motion.hidden&&!motion.inert&&
         !document.querySelector('dialog[open]')&&!document.documentElement.classList.contains('wallpaper')){
        e.preventDefault();motion.click();
      }
    });
    reduced.addEventListener('change',()=>{hold=false;state()});
    state();
  }
  function windowWeights(yaw,nod,bank){
    // Inverse of the vertex rotations, in the head's left/forward/down frame.
    const across=-cos(yaw)*key.x+sin(yaw)*key.z;
    const road=-sin(yaw)*key.x-cos(yaw)*key.z;
    const x=cos(bank)*across+sin(bank)*key.y;
    const z=sin(bank)*across-cos(bank)*key.y;
    const y=cos(nod)*road+sin(nod)*z;
    const height=sin(nod)*road-cos(nod)*z;
    const az=clamp((Math.atan2(x,y)/rad-6.)/16.,0.,7.);
    const k=min(6,Math.floor(az)),u=az-k;
    const v=clamp((Math.asin(clamp(height,-1,1))/rad-17.)/33.);
    weights.fill(0);
    weights[k]=(1-u)*(1-v);weights[k+1]=u*(1-v);
    weights[k+8]=(1-u)*v;weights[k+9]=u*v;
  }
  let fingerCue=-10.,eyeCue=-10.,glanceCue=-12.,performing=false;
  function cue(lens,detail){
    if(hold)return;
    const now=lastTime-timeBias;
    glanceCue=lens===4&&detail===5?now+1.72:-12.;
    if(lens!==4)return;
    if(detail===2)fingerCue=now+1.08;
    if(detail===1)eyeCue=now+1.94;
  }
  function update(p,t,dx,dy,amount,desktop,free,dt=.016,mx=0,my=0,observer=null,take=null,cam=null){
    const step=clamp(dt,0,.1),reset=first;
    first=false;lastTime=t;
    if(hold&&free&&p===1&&!desktop&&!take)return;
    t-=timeBias;
    const live=free&&amount>0;
    const film=p<1;
    if(live&&!wasFree)filmExit=(t<.3||reset)?-20:t;
    const blend=live?ramp(0,.83,t-filmExit):0.;
    wasFree=live;
    let yaw=restYaw,nod=restNod,bank=restTilt,eyes=.32,lift=-.011;
    let contact=desktop?.65:.87;
    let eyelid=0,breath=0,twist=0,amused=.79,breeze=0,drum=0;
    if(live){
      // A passing glance while resting on the door. Return to the road
      // briefly in an idle pose. The gaze leads both departures and returns.
      const ph=t%17.38;
      const shift=rhythm.glance(ph-9.074);
      const glance=shift.head;
      const flick=ramp(8.952,9.148,ph)*(1.-ramp(11.09,11.29,ph));
      breath=sin(t*1.54-.32)*.78+.22*sin(2.971*t);
      eyelid=t-eyeCue<1.83?rhythm.blink(t-eyeCue):rhythm.idle(t);
      breeze=.74*sin(t*1.75+.46*sin(t*.67))+.33*sin(t*3.09)+.15*cos(t*5.3);
      const time=t%13.62;
      drum=t-fingerCue<4.1?t-fingerCue:time<6.?time-1.12:time-8.42;
      if(observer&&!desktop){
        const a=observer;
        const invite=ramp(9*rad,47*rad,a.yaw)*a.interest;
        yaw=a.yaw-invite*glance*.247;
        const caught=a.yaw-.105-a.lean;
        nod=a.pitch+.074*invite+invite*(.62*shift.pitch-.007-.073*glance)+.061*abs(caught);
        bank=-.016+.183*invite+.79*a.roll-.49*(shift.tilt+.012)*invite;
        contact=a.interest*(1.-.975*flick*invite);
        twist=clamp(a.lean,-.54,.83)-.287*shift.ribs*invite;
        // A hint of cheek and eyelid response after eye contact.
        amused=.09+.413*invite*(1.-.78*glance)+.12*ramp(-.08,.6,a.lean);
        eyes=1.07*a.eyes-.271*flick*invite;
        lift=.62*a.lift-.027*invite+.023*flick*invite;
        eyelid=max(eyelid,a.blink,.071*invite);
      }else{
        yaw+=.113*dx;nod+=.056*dy;
        eyes+=.096*(mx-.21*dx);lift+=.067*(my-.18*dy);
        twist=.19+.25*dx;
      }
      const q=t-glanceCue;
      if(!desktop&&q<5.13){
        const weight=ramp(-1.718,-1.031,q)*(1.-ramp(4.04,5.13,q));
        const a=rhythm.glance(q);
        yaw+=(a.yaw-yaw)*weight;bank+=(a.tilt-bank)*weight;
        nod+=(a.pitch-nod)*weight;twist+=(a.ribs-twist)*weight;
        eyes+=(a.eyes-eyes)*weight;lift+=(a.lift-lift)*weight;
        contact+=(a.target-contact)*weight;
        eyelid+=(a.blink-eyelid)*weight;
        amused+=(.057+.665*a.soften-amused)*weight;
      }
      yaw+=.011*sin(.751*t)+.005*breath;
      nod+=.0095*breath+.004*cos(.88*t);
      bank+=.0065*cos(.68*t);
      eyes+=.0075*sin(1.67*t)+.014*(ramp(5.011,5.09,ph)-ramp(5.57,5.75,ph));
      lift+=.003*sin(t*1.816);amused+=.046*sin(.71*t);
      const k=amount*blend;
      yaw=restYaw+(yaw-restYaw)*k;
      nod=restNod+(nod-restNod)*k;
      bank=restTilt+(bank-restTilt)*k;
      eyes=.32+(eyes-.32)*k;lift=-.011+(lift+.011)*k;
      amused=.79+(amused-.79)*k;
      breath*=k;twist*=k;eyelid*=k;breeze*=k;
    }else if(film&&amount>0){
      const lag=p-.276;
      const shock=lag<=0?0:sin(lag*32.7)*exp(-lag*12.6)*(1.-ramp(.59,.75,p));
      const turn=ramp(.462,.864,p),seek=ramp(.357,.658,p);
      yaw=.061+(restYaw-.061)*turn;
      nod=.014+.078*turn+.099*shock;
      bank=-.006+.201*turn;
      contact=seek;
      amused=.067+.723*ramp(.572,.936,p);
      eyes=.17*seek+.068*(seek-turn);
      lift=-.045*seek;
      breath=.82*shock;
      eyelid=ramp(.258,.282,p)*(1.-ramp(.296,.341,p));
      breeze=(ramp(.18,.305,p)-ramp(.345,.734,p))*(1.51+sin(p*37.9));
    }
    if(take&&amount>0){
      const localTime=take.t*19.2;
      const a=rhythm.glance(localTime-12.55);
      const shock=take.shock;
      const flinch=shock*sin((take.t-.232)*261.);
      yaw=a.yaw-.027*flinch;
      nod=a.pitch+.057*flinch;
      bank=a.tilt-.021*flinch;
      eyes=a.eyes;lift=a.lift;
      contact=a.target;
      amused=.088+.55*a.soften;
      twist=a.ribs+.056*take.hand;
      const fade=1.-ramp(.041,.236,take.pause);
      eyelid=max(.039*a.soften,fade*max(a.blink,rhythm.blink(localTime-4.561),rhythm.blink(localTime-9.74)));
      breath=sin(1.39*localTime)*.52+flinch*.39;
      breeze=(1.22+.38*cos(localTime*4.52))*take.speed+flinch*.71+.24*sin(2.53*localTime);
      drum=take.gesture;
      // Ease out of a paused contact, even midway through a downstroke.
      if(take.hand>.2&&take.pause>1.3)drum=(take.pause-1.3)%6.41;
      const idle=ramp(1.4,1.88,take.pause)*(1-shock);
      if(idle>0){
        if(eyelid<.13)eyelid=max(eyelid,rhythm.idle(take.pause)*idle);
        breath+=sin(take.pause*1.75)*.42*idle;
        breeze+=sin(take.pause*1.815)*.31*idle;
        yaw+=.0085*sin(take.pause*1.4)*idle;
      }
    }
    // Inertial drag is calculated from the *actual* neck velocity so a fast
    // reverse orbit never flips the hair at the seam behind the seat.
    const automatic=live&&p===1;
    follow=automatic?clamp(follow+step*2.65):0;
    const ease=automatic?1.-exp(-(6.1+follow*18.)*step):1.;
    let change=automatic?ease:1.;
    if(reset||film||!live)change=1.;
    look.value.x+=(yaw-look.value.x)*change;
    look.value.y+=(nod-look.value.y)*change;
    if(cam&&contact>.0001){
      const b=acting.tilt.value+(bank-acting.tilt.value)*change;
      const [tx,ty]=sight(cam,look.value.x,look.value.y,b);
      const k=clamp(contact)*(desktop?.62:.964);
      eyes+=(tx-eyes)*k;
      lift+=(ty-lift)*k;
    }
    const saccade=automatic?1.-exp(-25.*step):1.;
    iris.x+=(eyes-iris.x)*saccade;iris.y+=(lift-iris.y)*saccade;
    const drift=automatic?clamp((previous-look.value.x)/(max(.002,step)*2.7),-1,1):0;
    previous=look.value.x;
    acting.inertia.value+=(drift-acting.inertia.value)*(automatic?1.-exp(-step*8.):1);
    acting.smile.value+=(amused-acting.smile.value)*(automatic?1.-exp(-step*5.7):1);
    acting.tilt.value+=(bank-acting.tilt.value)*change;
    windowWeights(look.value.x,look.value.y,acting.tilt.value);
    acting.easeBack.value+=(twist-acting.easeBack.value)*change;
    acting.shut.value=eyelid;acting.timeB.value=take?take.t*19.2:live?t:p*4.56;
    acting.gustB.value=breeze;
    const fingers=rhythm.tap(drum);
    const pressure=take?amount*(take.pause>1.3?1.:1.-ramp(.48,1.2,take.pause)):live?amount*blend:0.;
    acting.tap.value.fromArray(fingers.mcp).multiplyScalar(pressure);
    acting.pip.value.fromArray(fingers.pip).multiplyScalar(pressure);
    acting.dip.value.fromArray(fingers.dip).multiplyScalar(pressure);
    acting.rock.value=pressure*fingers.roll;
    A.contact.fingers(E.hand,acting);
    performing=!hold&&amount>0&&(
      (drum>-.01&&drum<2.59)||(live&&t-glanceCue<5.14)||
      eyelid>.081||abs(drift)>.026||abs(iris.x-eyes)>.009||
      (live&&rhythm.idle(t+.073)>.002)
    );
    sway.value=breath;pulse.value=live?sin(.76*t)*blend:0.;
  }
  update(1,0,0,0,0,false,false);
  const point=new T.Vector3(),axis=new T.Vector3();
  const cameras={
    inserts:{4:[['肖像'],
      ['眼神',-.416,1.206,.431,1.137,.029,1.133,.166,.205,-.043],
      ['手套',-.817,.813,.167,1.398,.316,.844,.253,.356,-.026],
      ['后颈',-.356,1.214,.514,3.667,.341,.891,.36,.368,-.026],
      ['车窗',-.412,1.156,.417,.972,.0375,1.61,.331,.304,-.034],
      ['回眸',-.495,1.045,.218,.9355,-.0562,3.18,.552,.727,-.0171],
      ['握盘',-.201,1.004,.058,4.695,.349,.589,.264,.337,.0]]},
    pick(macro,n,a,desktop){
      if(macro)return {theta:1.154,pitch:.022,distance:1.699,height:max(.399,.342/a),roll:-.043,x:-.4-.01*n,y:1.183,z:.451+.011*n};
      return {theta:(desktop?1.067:1.064)+.054*n,pitch:.016+.028*n,distance:2.867,
        height:desktop?max(.702,.493/a):max(.76,.525/a),roll:-.024+.005*n,x:-.461+.017*n,y:.994+.011*n,z:.227+.124*n};
    },
    focus(cam,center,distance,height,portrait,macro,detail,offset){
      if(!portrait&&!macro)return null;
      const focal=point.set(-.409,1.205,.436).add(offset);
      axis.copy(center).sub(cam.position).normalize();
      const d=distance+clamp(focal.sub(center).dot(axis),-.20,.20);
      const free=detail===2||detail===3||detail===6||height<.142;
      return {d:free?distance:d,band:free?.209:detail===5?.473:macro?.129:.36,scale:free?.24:detail===5?.34:macro?1.12:.49};
    }
  };
  return {driver,cameras,posed:true,update,cue,resize:(_w,h)=>{acting.heightPx.value=h},performing:()=>performing,shadowMaterial,eye:{x:-.407,y:1.204,z:.445},
    gust:()=>acting.gustB.value*.24+acting.inertia.value*.35+acting.tap.value.length()};
};
