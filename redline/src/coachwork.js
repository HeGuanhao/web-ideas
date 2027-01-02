// Finishing details for the live car. The old scale reference is deliberately
// kept independent so that the modelling cage can still be reproduced.
globalThis.RedlineCoachwork=function(S,root,body,deck){
  'use strict';
  const {T,vec,group,mesh,tube,patch,stick,ring,oval,box,series,m,surface,extrude}=S;
  const {ink,paint,chrome,alloy,black}=m;
  const {sin,cos,PI,max,min,abs}=Math,TAU=PI*2;
  const satin=surface('Polished rims',0xbba9a0,20);
  const dark=surface('Rubber pressings',0x191519,16);
  const mirrorGlass=surface('Mirror • chrome backing',0x7b767a,20);
  function radiusBox(parent,mat,x,y,z,w,h,d,r){
    const shape=new T.Shape(),a=w/2,b=h/2;
    shape.moveTo(-a+r,-b);
    shape.lineTo(a-r,-b);shape.quadraticCurveTo(a,-b,a,-b+r);
    shape.lineTo(a,b-r);shape.quadraticCurveTo(a,b,a-r,b);
    shape.lineTo(-a+r,b);shape.quadraticCurveTo(-a,b,-a,b-r);
    shape.lineTo(-a,-b+r);shape.quadraticCurveTo(-a,-b,-a+r,-b);
    const obj=extrude(parent,mat,shape,d,.00077,5);
    obj.position.set(x,y,z);return obj;
  }
  // The driving mirrors have actual rolled rims, black enamel backs and a
  // socket rather than a chromium ellipse at the end of a stick.
  for(const s of [-1,1]){
    const foot=group(body,s*.753,.802,-.231);
    foot.rotation.z=-s*.122;
    oval(foot,black,0,.002,0,.024,.0061,.046);
    oval(foot,satin,0,.007,0,.022,.007,.044);
    for(const k of [-1,1])oval(foot,chrome,0,.012,k*.031,.003,.002,.003,12);
    stick(foot,alloy,[0,.008,-.018],[s*.028,.034,0],.013,.008);
    tube(foot,chrome,[[s*.024,.031,0],[s*.07,.069,.012],[s*.101,.094,.024],[s*.104,.109,.036]],.0079,17,false,12);
    oval(foot,alloy,s*.104,.109,.036,.014,.014,.014,16);
    const mirror=group(foot,s*.104,.152,.044);
    mirror.rotation.y=-s*.352;mirror.rotation.z=s*.115;
    patch(mirror,paint,series(58,t=>{
      const ang=t*TAU;
      const c=cos(ang)*.060,a=sin(ang)*.048;
      return [[.003*c,.003*a,-.040],[.38*c,.38*a,-.036],[.654*c,.654*a,-.029],
        [.86*c,.86*a,-.018],[.97*c,.97*a,-.008],[c,a,0],[c,a,.005]];
    }));
    const lip=series(59,t=>[.060*cos(t*TAU),.048*sin(t*TAU),.004]).slice(0,-1);
    tube(mirror,satin,lip,.0025,59,true,8);
    tube(mirror,chrome,lip.map(([x,y,z])=>[x*.977,y*.977,z+.0027]),.00125,59,true,7);
    oval(mirror,black,0,0,.005,.059,.047,.003);
    oval(mirror,mirrorGlass,0,0,.008,.0555,.044,.0028,34);
    oval(mirror,satin,0,0,-.039,.0035,.0035,.0018,16);

  }
  // Follow the actual curved pane. The rubber lip touches the glass,
  // the steel bridge is raised on two yokes, the spindle sits in the rail.
  for(const side of [-1,1]){
    function path(u,t,gap){
      return [side*u*(.707-.063*t),.827+.425*t+.031*(1-u*u)+.43*gap,
              -.373+.219*t+.142*u*u-gap];
    }
    const blade=(t,gap)=>path(.083+.621*t,.123-.026*t,gap);
    tube(body,dark,series(28,t=>blade(t,.0036)),.0046,30,false,10);
    tube(body,satin,series(21,t=>blade(t,.0091)),.0026,26,false,8);
    for(const mid of [.228,.772]){
      const strut=series(8,t=>blade(mid+(t-.5)*.369,.0104+.0097*sin(PI*t)));
      tube(body,satin,strut,.0029,13,false,8);
      oval(body,black,...blade(mid,.0199),.0051,.005,.0042,12);
    }
    tube(body,satin,series(12,t=>blade(.228+.544*t,.0197+.0096*sin(PI*t))),.0037,19,false,8);
    oval(body,alloy,...blade(.5,.03),.011,.0059,.0062,14);
    const pin=path(.709,0,.0144),top=path(.709,0,.032);
    stick(body,dark,path(.709,0,0),pin,.0157,.0141,20);
    stick(body,alloy,pin,top,.0128,.0098,16);
    oval(body,chrome,...top,.008,.008,.0048,16);
    stick(body,ink,top,path(.645,.031,.038),.0077,.006,9);
    tube(body,satin,[path(.665,.022,.038),path(.578,.053,.039),path(.411,.109,.038),blade(.5,.031)],.0044,15,false,8);
  }
  // A cast boot release, sitting flush along the slope of the rear deck.
  const at=1.951;
  const lock=group(body,0,deck(0,at)[1],at,'Luggage catch');
  lock.rotation.x=Math.atan2(deck(0,at-.01)[1]-deck(0,at+.01)[1],.02);
  oval(lock,ink,0,.002,0,.023,.006,.058,26);
  oval(lock,satin,0,.005,0,.0215,.0072,.055,28);
  oval(lock,chrome,0,.013,-.011,.013,.0109,.047,22);
  ring(lock,chrome,0,.011,.034,.009,.002,'y',24,8);
  oval(lock,dark,0,.012,.034,.007,.0016,.007,14);
  box(lock,satin,0,.0135,.034,.003,.0018,.009);
  const anchor=group(body,0,1.225,-.077,'Rear-view bracket');
  stick(anchor,satin,[0,.05,-.067],[0,.021,-.023],.006,.0067,12);
  stick(anchor,satin,[0,.021,-.023],[0,-.016,-.019],.0067,.007,12);
  oval(anchor,alloy,0,-.016,-.019,.013,.013,.013);
  const housing=group(anchor,0,-.016,0);
  housing.rotation.y=-.223;housing.rotation.x=.096;
  radiusBox(housing,dark,0,0,-.004,.195,.055,.017,.0115);
  radiusBox(housing,satin,0,0,.005,.195,.055,.0042,.0115);
  radiusBox(housing,black,0,0,.0074,.19,.0509,.002,.0096);
  const reflection=new T.WebGLRenderTarget(394,103,{depthBuffer:true});
  const active={value:0};
  const paneMat=new T.ShaderMaterial({
    name:'Silvered driving mirror',uniforms:{frame:{value:reflection.texture},signal:active},
    vertexShader:S.vertex,fragmentShader:S.common+`
      uniform sampler2D frame;
      uniform float signal;
      void main(){
        vec3 v=normalize(cameraPosition-wp),n=facing(wn,v),r=reflect(-v,n);
        vec2 q=vec2(.5-tex.x/.187,.5+tex.y/.048);
        vec3 inside=texture2D(frame,clamp(q,.001,.999)).rgb;
        vec3 col=mix(vec3(.15,.115,.121)+.3*env(r,wp,.5),inside*vec3(.867,.873,.876)+.038,signal);
        gl_FragColor=vec4(col,1.);
      }`});
  const glass=radiusBox(housing,paneMat,0,0,.0093,.186,.047,.0018,.009);
  body.updateWorldMatrix(true,true);
  root.attach(glass);
  // Two polished locator pins on the backs of the shell.
  for(const sign of [-1,1]){
    oval(housing,satin,sign*.076,0,-.0128,.0038,.0038,.00125,14);
    for(let i=0;i<2;i++){
      const tip=group(body,sign*.653,1.249,-.021);
      tip.rotation.y=-sign*.226;
      oval(tip,chrome,0,-.018*i,-.004,.0052,.0052,.0037,14);
    }
  }
  const mirrorCam=new T.PerspectiveCamera(13,394/103,.029,7);
  const centre=vec(),normal=vec(),aim=vec(),proj=vec(),eye=vec();
  // Light in the centre mirror really is the car behind the camera. Gate this
  // secondary view by facing, projected size and visibility.
  function reflect(renderer,scene,cam,set){
    active.value=0;
    glass.updateWorldMatrix(true,false);
    centre.setFromMatrixPosition(glass.matrixWorld);
    normal.set(0,0,1).transformDirection(glass.matrixWorld);
    eye.copy(cam.position).sub(centre);
    const d=eye.length(),cosine=eye.normalize().dot(normal);
    if(cosine<.23||d>2.65)return;
    proj.copy(centre).project(cam);
    if(proj.z>1||abs(proj.y)>1.08||abs(proj.x)>1.19)return;
    mirrorCam.position.copy(centre);
    aim.copy(eye).negate().reflect(normal);
    mirrorCam.lookAt(aim.add(centre));
    mirrorCam.fov=min(61,max(7,2*Math.atan(.035/d)*180/PI));mirrorCam.updateProjectionMatrix();
    const was=set.title.visible;
    set.floor.visible=glass.visible=set.title.visible=false;
    renderer.setRenderTarget(reflection);renderer.setClearColor(0x550711,1);
    renderer.clear();renderer.render(scene,mirrorCam);
    renderer.setRenderTarget(null);
    set.title.visible=was;glass.visible=set.floor.visible=true;
    active.value=1;
  }
  // The stamped, enamelled rear plate remains readable in the rear orbit.
  const plate=document.createElement('canvas');
  plate.width=1024;plate.height=256;
  const c=plate.getContext('2d');
  c.fillStyle='#120f12';c.fillRect(0,0,1024,256);
  c.strokeStyle='#d1baa4';c.lineWidth=5;c.strokeRect(13,13,998,230);
  c.font='italic 900 158px Arial';c.textAlign='center';c.textBaseline='middle';
  c.fillStyle='#f7e8db';c.fillText('REDLINE',526,138);
  c.fillStyle='#dc1e27';c.transform(1,0,-.4,1,0,0);
  for(let i=0;i<3;i++)c.fillRect(134+i*23,91,14,74);
  const map=new T.CanvasTexture(plate);map.anisotropy=6;
  const number=new T.ShaderMaterial({name:'Enamel registration',uniforms:{decal:{value:map}},
    vertexShader:S.vertex,fragmentShader:S.common+`
      uniform sampler2D decal;
      void main(){
        gl_FragColor=vec4(texture2D(decal,tex).rgb+.063*env(reflect(normalize(wp-cameraPosition),wn),wp,.5),1.);
      }`});
  radiusBox(body,dark,0,.472,2.218,.455,.135,.019,.008);
  radiusBox(body,satin,0,.472,2.23,.444,.128,.009,.006);
  radiusBox(body,ink,0,.472,2.235,.436,.118,.003,.003);
  mesh(body,new T.PlaneGeometry(.431,.114),number,0,.472,2.238);
  for(const s of [-1,1]){
    ring(body,dark,s*.199,.472,2.2384,.0058,.0012,'z',22,6);
    oval(body,satin,s*.199,.472,2.239,.0055,.0055,.0027,16);
    stick(body,ink,[s*.199-.003,.471,2.2414],[s*.199+.003,.473,2.2414],.00056,.00056,6);
  }
  // Rocker rails and two curved exhaust runs close the underside at low angles.
  const belly=group(body,0,.153,0);
  box(belly,black,0,0,0,1.273,.031,3.77);
  for(const s of [-1,1]){
    box(belly,dark,s*.46,-.021,0,.081,.061,3.723);
    tube(belly,satin,[[s*.203,-.021,-1.48],[s*.216,-.052,-.81],[s*.22,-.056,.39],
         [s*.22,-.054,.96],[s*.337,-.044,1.641],[s*.5,.015,2.024]],.024,34,false,10);
    stick(belly,dark,[s*.23,-.038,.293],[s*.23,-.037,.94],.057,.057,24);
  }
  return {reflect};
};


// A common normal along adjoining stamped panels lets narrow strip lights
// move smoothly from the bonnet onto the fenders and nose during an orbit.
globalThis.RedlineFairing=function(S,body){
  const shared=new Map();
  for(const obj of body.children){
    const g=obj.geometry;
    if(!g?.userData.shellEdge)continue;
    const {position:p,normal:n,uv}=g.attributes;
    for(let i=0;i<p.count;i++){
      if(uv.getX(i)%1!==0&&uv.getY(i)%1!==0)continue;
      const key=[p.getX(i),p.getY(i),p.getZ(i)].map(x=>Math.round(x*1e5)).join('/');
      if(!shared.has(key))shared.set(key,[]);
      shared.get(key).push([n,i]);
    }
  }
  for(const edge of shared.values()){
    if(edge.length<2)continue;
    const sum=S.vec();
    for(const [n,i] of edge){
      const v=S.vec().fromBufferAttribute(n,i);
      sum.addScaledVector(v,v.dot(sum)<0?-1:1);
    }
    sum.normalize();
    for(const [n,i] of edge){
      const d=S.vec().fromBufferAttribute(n,i).dot(sum)<0?-1:1;
      n.setXYZ(i,d*sum.x,d*sum.y,d*sum.z);
    }
  }
  // Each upper corner is a three-way join, with a pole on the return
  // between hood and wing. Fair its normals in *metres*, not mesh steps:
  // denser rows near the lamps otherwise squeeze the strip-light into a loop.
  const regions=[[],[],[],[]],{min,max,abs}=Math;
  const radius=.065;
  for(const obj of body.children){
    const g=obj.geometry;
    if(!g?.userData.shellEdge)continue;
    const {position:p,normal:n}=g.attributes;
    for(let i=0;i<p.count;i++){
      const x=p.getX(i),y=p.getY(i),z=p.getZ(i),u=abs(x),v=abs(z);
      if(u<.336||u>.814||v<1.912||y<.612)continue;
      const k=max(0,min(1,(v-1.948)/.109,(y-.658)/.043,(u-.386)/.092,(.807-u)/.058));
      const normal=S.vec().fromBufferAttribute(n,i);
      const sign=normal.x*x+normal.y+normal.z*z*.45<0?-1:1;
      const region=regions[Number(x<0)+2*Number(z<0)];
      region.push({x,y,z,n,i,sign,k:k*k*(3-2*k),normal:normal.multiplyScalar(sign)});
    }
  }
  for(const region of regions){
    const out=S.vec();
    for(const p of region){
      if(!p.k)continue;
      out.set(0,0,0);
      for(const q of region){
        if(abs(p.x-q.x)>radius)continue;
        const d=(p.x-q.x)**2+(p.y-q.y)**2+(p.z-q.z)**2;
        if(d>=radius*radius||p.normal.dot(q.normal)<.22)continue;
        const w=1-d/(radius*radius);
        out.addScaledVector(q.normal,w*w);
      }
      out.normalize().lerp(p.normal,1-p.k).normalize().multiplyScalar(p.sign);
      p.n.setXYZ(p.i,out.x,out.y,out.z);
    }
  }
};

// Folded blade bumpers. A long vertical face, a narrow catch-light on each
// bend and a short reverse flange replace tubing. Both rear halves are joined
// under the guards. Rubber faces sit proud of the stamped metal.
globalThis.RedlineBumpers=function(S,body,fair,end){
  'use strict';
  const {T,vec,series,stick,oval,m:{chrome,ink,black,alloy}}=S;
  const {hypot,min,max}=Math;
  const front=end<0,y=front?.306:.314;
  const section=[[-.019,-.026],[-.023,-.025],[-.0265,-.02],[-.027,-.015],
    [-.0265,.011],[-.026,.017],[-.023,.022],[-.02,.0235],[-.0175,.024],
    [-.0095,.02482],[.001,.02527],[.0125,.02498],[.015,.02475],[.017,.0244],[.0237,.0187],[.0264,.015],
    [.027,.011],[.0265,-.014],[.026,-.021],[.022,-.025],[.017,-.026]];
  const face=series(6,t=>[(t-.5)*.031,-.0258]);
  if(!front){
    for(const [mat,profile] of [[chrome,section],[black,face]])
      fair(body,mat,series(20,t=>profile.map(([h,d])=>
        [.916*(t-.5),y+h,2.268-.012*(2*t-1)**2+d])));
  }
  const profile=front?[[.423,2.263,.933],[.428,2.263,.986],[.434,2.262,1]]:
    [[.432,2.257,1],[.44,2.257,1]];
  const curve=new T.CatmullRomCurve3([...profile,[.476,2.253,1],[.622,2.226,1],
    [.688,2.211,1],[.724,2.196,.998],[.754,2.168,.99],[.773,2.131,.983],
    [.79,2.076,.966],[.8,2.032,.913],[.802,2.021,.878],[.802,2.017,.813]]
    .map(([x,z,k])=>vec(x,z,k*.022)));
  for(const s of [-1,1]){
    const at=(x,h,z)=>[s*x,y+h,end*z];
    const rail=(t,h,d)=>{
      const p=curve.getPoint(t),q=curve.getTangent(t);
      const k=p.z/.022,l=hypot(q.x,q.y);
      return at(p.x-d*k*q.y/l,h*k-.0046*min(1,max(0,(.67-p.x)*-8)),p.y+d*k*q.x/l);
    };
    fair(body,chrome,series(43,t=>section.map(([h,d])=>rail(t,h,d))));
    fair(body,black,series(30,t=>face.map(([h,d])=>rail(t,h,d))));
    for(const u of front?[0,1]:[1]){
      const point=rail(u,0,0);
      fair(body,chrome,[...section,section[0]].map(([h,d])=>[rail(u,h,d),point]));
    }
    const guard=[
      [-.092,.0205,2.283,2.252],[-.091,.023,2.288,2.247],[-.087,.026,2.296,2.234],
      [-.074,.03,2.313,2.224],[-.069,.031,2.318,2.223],[-.062,.0315,2.32,2.222],
      [-.055,.0315,2.3205,2.221],[-.01,.0315,2.321,2.219],
      [.049,.0305,2.318,2.222],[.063,.03,2.317,2.224],[.068,.029,2.315,2.226],
      [.073,.0285,2.311,2.229],[.094,.026,2.273,2.242],[.096,.024,2.267,2.247],
      [.097,.021,2.261,2.254]];
    const edge=[[0,0],[.725,-.001],[.811,-.005],[.896,-.023],[.970,-.058],
      [.997,-.093],[1,-.134],[.965,-.837],[.943,-.922],[.843,-.985],[.742,-1],
      [-.742,-1],[-.843,-.985],[-.943,-.922],[-.965,-.837],[-1,-.134],
      [-.997,-.093],[-.970,-.058],[-.896,-.023],[-.811,-.005],[-.725,-.001],[0,0]];
    // The rubber contact plane is 2.3325 m from centre, matching the
    // approved 4.665 m luggage-to-nose envelope of the Blender reference.
    const x=front?.471:.449,standOff=.0076;
    const guardPoint=([k,t],[h,w,f,b])=>at(x+k*w-.035*h,h,f+(f-b)*t+standOff);
    fair(body,chrome,edge.map(q=>guard.map(station=>guardPoint(q,station))),true);
    for(const station of [guard[0],guard.at(-1)]){
      fair(body,alloy,edge.map(e=>[guardPoint(e,station),guardPoint([0,-.5],station)]),true);
    }
    // A rectangular contact strip with rolled ends, not a full rubber sleeve.
    const rubber=[[-1,-.0007],[-1,.0024],[-.934,.0034],[-.826,.0039],
      [.826,.0039],[.934,.0034],[1,.0024],[1,-.0007]];
    const pad=guard.slice(2,-2).map(([h,w,f],i)=>{
      const k=.468*w*(i===0||i===10?.83:1);
      return rubber.map(([q,d])=>at(x+q*k-.035*h,h,f+d+standOff));
    });
    fair(body,black,pad);
    for(const row of [pad[0],pad.at(-1)])fair(body,black,row.map(p=>[p,[p[0],p[1],p[2]-end*.005]]));
    for(const [offset,length] of [[x,2.237],[.689,2.205]]){
      const back=offset>.6?2.046:2.108;
      stick(body,black,at(offset,-.005,back),at(offset,-.005,length),.018,.014,10);
      stick(body,ink,at(offset,-.005,length-.06),at(offset,-.005,length-.035),.022,.022,10);
    }
    // Rubber-isolated outer return. The short mounting bolt and head run
    // through the bumper, normal to the side of the quarter.
    stick(body,black,at(.697,-.009,2.061),at(.781,-.009,2.061),.0187,.017,16);
    stick(body,ink,at(.742,-.009,2.061),at(.761,-.009,2.061),.022,.022,16);
    oval(body,alloy,...at(.817,-.007,2.061),.0032,.0064,.0064,12);
    for(const h of [-.048,.049]){
      oval(body,alloy,...at(x+.0305-.035*h,h,2.291+standOff),.0027,.0046,.0046,10);
    }
  }
};

// Form the recesses before fitting a reflector, its retaining rings and
// the front glass. The grille sits back under the rolled lip of the nose.
globalThis.RedlineFront=function(S,body,fair){
  'use strict';
  const {series,patch,stick,oval,surface,m:{paint,chrome,alloy,black,ink,lamp}}=S;
  const {abs,hypot,max,sin,cos,PI}=Math,tau=PI*2;
  const ease=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
  const lens=surface('Reeded optical glass',0xf9f0e1,26);
  lens.transparent=true;lens.depthWrite=false;
  const cx=.605,cy=.622,gw=.441,gh=.128,gy=.447;
  const curve=x=>2.224-.032*(x/gw)**2;
  const fascia=(x,y,d)=>[x,y,-curve(x)-d];
  // A full-width, shallow bottom rail and slightly flared upper corners.
  // The grille surround, matrix and all five blades use the same aperture.
  const power=t=>t<0?5.15:3.09;
  const arc=t=>max(0,1-abs(t)**power(t))**(1/power(t));
  const taper=t=>1+.042*t;
  const outline=(mat,profile)=>fair(body,mat,series(112,t=>{
    const a=t*tau,dx=cos(a),dy=sin(a),p=power(dy);
    const k=(abs(dx)**p+abs(dy)**p)**(-1/p);
    const x=dx*k*taper(dy*k),y=dy*k;
    return profile.map(([k,d])=>fascia(x*(gw+k),gy+y*(gh+k),d));
  }),true);
  outline(paint,[[.028,-.064],[.023,-.032],[.019,-.011],[.015,-.003],[.011,-.001],[.005,-.005]]);
  outline(ink,[[.014,-.004],[.0125,.002],[.011,.004],[.001,.004],[-.004,.003],[-.011,-.048]]);
  outline(chrome,[[.0105,.003],[.0104,.009],[.0091,.0116],[.008,.0124],
    [-.002,.0127],[-.0033,.0122],[-.0049,.0104],[-.0056,.007],[-.006,-.003]]);
  outline(alloy,[[-.0057,.007],[-.008,.002],[-.009,-.011],[-.011,-.028]]);
  outline(ink,[[-.011,-.027],[-.012,-.043],[-.016,-.044]]);
  patch(body,ink,series(46,t=>series(7,k=>{
    const u=2*t-1;
    return fascia((k*2-1)*(gw-.009)*arc(u)*taper(u),gy+u*(gh-.009),-.042);
  })));
  // The grid is behind the blades. Rear braces and forward folded edges
  // differ in both depth and reflectance.
  const spanAt=(y,inset)=>(gw-inset)*arc(y)*taper(y);
  for(let i=-18;i<=18;i++){
    const x=i*.0222,d=i%3===0?-.019:-.034,k=i%3===0?.00217:.00119;
    const edge=side=>{
      let a=0,b=1;
      for(let j=0;j<12;j++){
        const y=(a+b)/2;
        if(abs(x)<spanAt(y*side,.01))a=y;else b=y;
      }
      return gy+side*a*(gh-.01);
    };
    stick(body,i%3===0?black:ink,fascia(x,edge(-1),d),fascia(x,edge(1),d),k,k,6);
  }
  const vanes=surface('Nickel • grille blades',0xd6c5bc,22);
  for(let i=-2;i<=2;i++){
    const y=gy+.042*i,span=spanAt((y-gy)/(gh-.006),.007);
    const blade=(mat,profile)=>fair(body,mat,series(32,t=>
      profile.map(([v,d])=>fascia((t*2-1)*span,y+v,d))));
    blade(black,[[-.0043,-.026],[-.0042,-.009],[-.0027,-.0045],
      [.0026,-.0054],[.0043,-.0081],[.0062,-.024]]);
    blade(alloy,[[.003,-.005],[.004,-.004],[.005,-.018],[.0051,-.022]]);
    blade(vanes,[[-.0032,-.006],[-.0031,-.003],[-.0021,-.0018],
      [.0018,-.0016],[.00286,-.0024],[.0031,-.005]]);
  }
  // A small die-cast badge sits flush on the curved nose.
  const crest=surface('Enamel • nose badge',0xa0171b,23);
  const crestPoint=(a,k,d)=>{
    const x=.046*k*cos(a),y=.632+.0126*k*sin(a);
    return [x,y,-2.2103+.1*(y-.632)+.169*x*x-d];
  };
  fair(body,chrome,series(44,t=>[[.97,-.004],[1,.0001],[.978,.0024],
    [.873,.0041],[.79,.0036],[.70,.002]].map(([k,d])=>crestPoint(t*tau,k,d))),true);
  fair(body,crest,series(44,t=>[[.85,.0035],[.56,.0042],[.0001,.0048]]
    .map(([k,d])=>crestPoint(t*tau,k,d))),true);
  for(let i=-1;i<=1;i++)stick(body,alloy,[.009*i-.002,.625,-2.2164],
    [.009*i+.002,.639,-2.2141],.00184,.00184,6);
  for(const s of [-1,1]){
    const lampPoint=(x,y,d)=>[s*cx+x,cy+y,-2.184+.142*x*s+.139*y-d];
    const spun=(mat,prof,n=64)=>{
      const part=fair(body,mat,series(n,t=>prof.map(([r,d])=>
        lampPoint(r*cos(t*tau),r*sin(t*tau),d))),true);
      if(mat===lamp||mat===lens){
        const {uv,position:a}=part.geometry.attributes;
        for(let i=0;i<uv.count;i++)uv.setXY(i,.5+(a.getX(i)-s*cx)/.19,.5+(a.getY(i)-cy)/.19);
      }
      return part;
    };
    // The nacelle returns into the steel wing, followed by a rubber seal
    // and a chrome bezel with a turned inner edge and retaining screws.
    spun(paint,[[.109,-.193],[.123,-.129],[.126,-.084],[.125,-.058],[.121,-.031],
      [.117,-.016],[.112,-.006],[.108,-.003],[.102,-.008]]);
    spun(ink,[[.114,-.011],[.113,-.001],[.111,.001],[.102,.001],[.098,-.004]]);
    spun(chrome,[[.1112,-.003],[.1115,.001],[.11,.009],[.1085,.014],
      [.1065,.0178],[.1032,.0198],[.099,.0194],[.0968,.0179],[.096,.014],[.096,.01]]);
    spun(black,[[.0965,.009],[.096,.014],[.095,.015],[.0939,.013],[.093,.01]]);
    spun(alloy,[[.0934,.011],[.0938,.013],[.0926,.0138],[.0917,.0133],[.091,.011]]);
    for(const a of [.54,2.60,4.712]){
      const x=.103*cos(a),y=.103*sin(a);
      oval(body,ink,...lampPoint(x,y,.0196),.00373,.00373,.00062,10);
      oval(body,alloy,...lampPoint(x,y,.0201),.00313,.00313,.00074,10);
      stick(body,ink,lampPoint(x-.00176,y-.00099,.0208),lampPoint(x+.00176,y+.00099,.0208),.000389,.000389,5);
    }
    // A short parabolic silver reflector, bulb stalk, and focusing shield.
    spun(lamp,series(12,t=>[.005+.09*t,-.054+.062*t*t]),52);
    spun(alloy,[[.011,-.056],[.011,-.043],[.008,-.042],[.008,-.022]],28);
    for(const a of [-PI*.5,PI/6,5*PI/6]){
      const tip=(r,d)=>lampPoint(r*cos(a),r*sin(a),d);
      stick(body,alloy,tip(.007,-.005),tip(.094,.0087),.00087,.00111,7);
      oval(body,alloy,...tip(.09,.0086),.00279,.00279,.00192,9);
    }
    spun(alloy,[[.008,-.023],[.009,-.012],[.0098,-.006],[.008,-.004],[.0041,-.002],[.0001,-.001]],28);
    // Clear outer lens. Its reeding is filtered in the material, so it
    // remains stable as the camera moves and does not need hairline strips.
    spun(lens,series(7,t=>[.0001+.0946*t,.033-.0219*t*t]),56).renderOrder=1;

    // Recessed amber pilot light and thin metal collar below each headlamp.
    const px=.622*s,py=.438;
    const pilotPoint=(x,y,d)=>[px+x,py+y,-2.158+.142*x*s-d];
    const pilot=(mat,profile)=>{
      const part=fair(body,mat,series(36,t=>profile.map(([r,k])=>
        pilotPoint(r*cos(t*tau),r*sin(t*tau),k))),true);
      if(mat===lamp){
        const {uv,position:a}=part.geometry.attributes;
        for(let i=0;i<uv.count;i++)uv.setXY(i,2.5+(a.getX(i)-px)/.056,.5+(a.getY(i)-py)/.056);
      }
    };
    pilot(ink,[[.037,-.027],[.037,-.002],[.034,.001],[.029,.001]]);
    pilot(chrome,[[.035,-.001],[.034,.006],[.032,.009],[.029,.01],[.027,.008],[.026,.005]]);
    pilot(lamp,[[.027,.007],[.025,.011],[.02,.014],[.008,.016],[.0001,.0167]]);
  }

  return ([x,y,z])=>{
    const a=hypot(abs(x)-cx,y-cy);
    const h=(y-gy)/gh,p=power(h),b=(abs(x/(gw*taper(h)))**p+abs(h)**p)**(1/p);
    const inset=.081*ease((.114-a)/.024)+.073*ease((1.044-b)/.115);
    return [x,y,z+inset*ease((-z-2.108)/.014)];
  };
};

// The tail is a separate pressing. The ruby lenses and reflectors follow its
// fall across the car, with individual returning edges and rubber gaskets.
globalThis.RedlineRear=function(S,body,fair){
  const {series,stick,oval,m:{ink,black,alloy,chrome,tail}}=S;
  const {PI,cos,sin}=Math,tau=2*PI;
  for(const s of [-1,1]){
    const centre=.611*s;
    const point=(a,r,d,marker=false)=>{
      const x=r*cos(a),y=r*sin(a);
      return [centre+x,(marker?.401:.529)+y,(marker?2.1668:2.1678)-.164*s*x-.059*y+d];
    };
    const spin=(mat,profile,marker=false)=>fair(body,mat,series(marker?40:64,t=>
      profile.map(([r,d])=>point(t*tau,r,d,marker))),true);
    spin(black,[[.081,-.035],[.081,-.002],[.0795,.0005],[.077,.0014],[.071,.001]]);
    spin(alloy,[[.078,.001],[.0779,.003],[.076,.0075],[.073,.009]]);
    spin(chrome,[[.076,.007],[.075,.009],[.073,.0108],[.068,.0119],[.066,.0109],[.065,.0086]]);
    spin(ink,[[.067,.007],[.066,.009],[.064,.0097],[.062,.008],[.062,.005]]);
    spin(tail,[[.064,.007],[.063,.012],[.061,.015],[.058,.016],[.049,.017],
      [.047,.016],[.045,.017],[.042,.018],[.03,.021],[.022,.022],[.0001,.0233]]);
    for(const a of [PI*.5,PI*1.5]){
      const [x,y,z]=point(a,.0704,.0112);
      oval(body,alloy,x,y,z,.0033,.0033,.00142,10);
      stick(body,ink,[x-.00197,y+.0008,z+.00124],[x+.00197,y-.0008,z+.00124],.00043,.00043,5);
    }
    spin(ink,[[.029,-.014],[.029,.0002],[.028,.0015],[.022,.0014]],true);
    spin(chrome,[[.027,.0002],[.027,.0036],[.026,.0055],[.023,.0057],[.021,.0036]],true);
    spin(tail,[[.022,.003],[.022,.0063],[.0207,.0076],[.014,.0082],[.0001,.00845]],true);

    // Rolled, hollow stainless tips, just visible below the valance.
    const pipe=(mat,section)=>fair(body,mat,series(36,t=>section.map(([z,r])=>
      [s*.5+cos(t*tau)*r,.167-.045*(z-2.024)+sin(t*tau)*r,z+.26*r*sin(t*tau)])),true);
    pipe(black,[[1.984,.024],[2.004,.027],[2.045,.029],[2.146,.0287]]);
    pipe(alloy,[[2.042,.028],[2.065,.0314],[2.193,.0314],[2.224,.0324]]);
    pipe(chrome,[[2.216,.0322],[2.224,.0324],[2.226,.0316],[2.227,.03],
      [2.2265,.0284],[2.225,.0277],[2.215,.0275]]);
    pipe(black,[[2.22,.0277],[2.216,.0274],[2.132,.0269],[2.087,.021]]);
    pipe(ink,[[2.147,.0272],[2.091,.0259],[2.084,.0001]]);
  }
};

// Only the hand recess and the intake need a tighter grid. Subdivide the
// corresponding spans in place, retaining the same perimeter positions and
// normals as the original sheet metal. No overlapping patch under a recess.
globalThis.RedlineHardware=function(S,body,s,flank,rail,g,fair){
  'use strict';
  const {T,series,patch,stick,ring,extrude,m:{paint,chrome,black,ink,alloy,red}}=S;
  const {sin,cos,max,min,floor,abs,hypot,PI}=Math,tau=2*PI;
  const at=(z,y,k=0)=>[s*(flank(z,y)+k),y,z];
  function press(z0,z1,j0,j1,n,m,depth){
    const width=rail[0].length;
    const first=rail.findIndex(row=>row[0][2]>z0)-1;
    const last=rail.findIndex(row=>row[0][2]>=z1);
    const a=g.index.array,indices=[];
    for(let i=0;i<a.length;i+=6){
      const row=floor(a[i]/width),col=a[i]%width;
      if(row<first||row>=last||col<j0||col>=j1)
        for(let j=0;j<6;j++)indices.push(a[i+j]);
    }
    g.setIndex(indices);
    const normals=[],delta=.00012,axis=g.attributes.normal;
    const rows=series((last-first)*n,(_,iz)=>series((j1-j0)*m,(_,iy)=>{
      const i=min(first+floor(iz/n),last-1),j=min(j0+floor(iy/m),j1-1);
      const v=iz/n+first-i,u=iy/m+j0-j;
      let x=0,y=0,z=0,nx=0,ny=0,nz=0;
      for(let l=0;l<2;l++)for(let k=0;k<2;k++){
        const weight=(k?v:1-v)*(l?u:1-u);
        const p=rail[i+k][j+l],q=(i+k)*width+j+l;
        x+=weight*p[0];y+=weight*p[1];z+=weight*p[2];
        nx+=weight*axis.getX(q);ny+=weight*axis.getY(q);nz+=weight*axis.getZ(q);
      }
      ny+=nx*s*(depth(z,y+delta)-depth(z,y-delta))/(2*delta);
      nz+=nx*s*(depth(z+delta,y)-depth(z-delta,y))/(2*delta);
      const length=hypot(nx,ny,nz);
      normals.push(nx/length,ny/length,nz/length);
      return [x-s*depth(z,y),y,z];
    }));
    const geo=patch(body,paint,rows).geometry;
    geo.attributes.normal.array.set(normals);
    if(j0===7)RedlineCoachline(S,body,geo,s,red);
  }

  // The steel is pressed inward between the two gaskets. The chrome bow
  // rises above the paint, leaving a finger gap over the dished panel.
  const centre=.604,height=.620;
  const recess=(z,y)=>.0165*max(0,1-((z-centre)/.089)**2-((y-height)/.044)**2)**2.6;
  press(.489,.724,7,10,6,12,recess);
  const foot=(z,r,k)=>fair(body,black,series(26,t=>{
    const a=t*tau,u=cos(a)*r,v=sin(a)*r;
    return [[1,-.00054],[1,.0017],[.88,.00287],[.37,.00292]]
      .map(([b,h])=>at(z+k*u*b,height+b*v,h));
  }),true);
  foot(.508,.0165,1.21);foot(.704,.0214,1.29);
  const bow=[
    [.490,-.0004,.0001,.0001],[.4903,.0018,.00175,.0049],[.492,.0039,.0038,.0085],[.495,.0062,.0053,.0118],
    [.500,.0094,.0082,.0148],[.506,.0118,.0102,.0152],
    [.514,.0149,.0135,.0147],[.522,.0222,.0127,.0136],
    [.532,.0284,.0116,.0125],[.550,.0334,.0102,.0111],
    [.574,.0364,.0098,.0104],[.608,.0377,.0096,.0102],
    [.642,.0366,.0101,.0107],[.663,.0341,.0108,.0119],
    [.677,.0301,.0119,.0131],[.686,.0238,.0128,.0152],
    [.696,.0171,.0158,.0176],[.707,.0148,.0136,.0183],
    [.718,.0131,.0117,.0152],[.725,.0087,.0077,.0105],[.73,.0047,.0038,.0051],
    [.731,.002,.00124,.0027],[.731,-.0008,.00028,.00028]];
  const sweep=bow.flatMap((p,i)=>i===bow.length-1?[p]:[.25,.75].map(t=>p.map((a,k)=>a+(bow[i+1][k]-a)*t)));
  sweep.unshift(bow[0]);
  fair(body,chrome,series(28,t=>sweep.map(([z,b,r,h])=>
    at(z,height+h*cos(t*tau),b+r*sin(t*tau)))),true);
  const barrel=(mat,z,r,a,b)=>stick(body,mat,at(z,height,a),at(z,height,b),r,r,38);
  for(const [z,r] of [[.508,.0145],[.704,.0188]]){
    barrel(chrome,z,r,.0021,.011);
    ring(body,chrome,...at(z,height,.0041),r,.00145,'x',34,7);
  }
  const z=.704;
  barrel(ink,z,.0146,.018,.0324);
  barrel(alloy,z,.0121,.028,.035);
  ring(body,chrome,...at(z,height,.032),.0134,.00148,'x',36,7);
  barrel(ink,z,.0104,.0347,.03562);
  const face=new T.Shape(),key=new T.Path();
  face.absarc(0,0,.00949,0,tau);
  for(const [i,[x,y]] of [[-1.6,6.7],[1.4,6.7],[1.4,1.1],[.62,.26],[.62,-.63],
    [1.65,-1.64],[1.65,-6.7],[-1.22,-6.7],[-1.22,-.92],[-2.02,-.13],[-2.02,1.12],[-1.6,1.55]].entries()){
    if(i)key.lineTo(x*.001,y*.001);else key.moveTo(x*.001,y*.001);
  }
  key.closePath();face.holes.push(key);
  const core=extrude(body,alloy,face,.00195,.00022,15);
  core.position.set(...at(z,height,.03695));core.rotation.y=s*PI/2;
  ring(body,chrome,...at(z,height,.03785),.00921,.0005,'x',34,6);

  // Three slim vanes set into a radiused and slightly raked aperture.
  const ventZ=-.64,ventY=.532,half=.148,high=.069,r=.023;
  const ease=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
  const shape=(z,y)=>{
    const a=abs(z-ventZ+.158*(y-ventY))-half+r,b=abs(y-ventY)-high+r;
    const d=hypot(max(0,a),max(0,b))+min(max(a,b),0)-r;
    return .018*ease((.013-d)/.028);
  };
  press(-.849,-.436,7,12,4,8,shape);
  const vent=(u,v,k)=>at(ventZ+u-.158*v,ventY+v,k);
  function loop(mat,profile){
    const rows=[];
    for(let i=0;i<4;i++){
      const start=i*PI/2;
      const a=(i===0||i===3?1:-1)*(half-r),b=(i<2?1:-1)*(high-r);
      for(let j=0;j<=7;j++){
        const q=start+j*PI/14;
        rows.push(profile.map(([d,k])=>vent(a+(r+d)*cos(q),b+(r+d)*sin(q),k)));
      }
      const count=i%2===0?15:9;
      for(let j=1;j<count;j++){
        const t=1-2*j/count;
        rows.push(profile.map(([d,k])=>i%2===0?vent(a*t,b+(r+d)*Math.sign(b),k):
          vent(a+(r+d)*Math.sign(a),b*t,k)));
      }
    }
    rows.push(rows[0]);
    fair(body,mat,rows,true);
  }
  loop(ink,[[.005,-.007],[.0037,-.0029],[.002,-.0022],[-.001,-.002],
    [-.002,-.003],[-.004,-.013],[-.009,-.0172]]);
  loop(alloy,[[.002,-.0031],[.001,-.0015],[-.0006,-.0019],[-.0015,-.0048]]);
  patch(body,ink,series(24,t=>series(4,k=>{
    const u=(t*2-1)*(half-.006);
    const v=high-r+Math.sqrt(max(0,(r-.006)**2-max(0,abs(u)-half+r)**2));
    return vent(u,(k*2-1)*v,-.0163);
  })));
  for(let i=-7;i<=7;i++)stick(body,black,vent(i*.018,-.062,-.0139),vent(i*.018,.062,-.0139),.0018,.0018,6);
  for(const h of [-.034,0,.034]){
    const blade=(mat,profile)=>fair(body,mat,series(20,t=>profile.map(([v,k])=>
      vent((t*2-1)*(half-.0015),h+v,k+.0017*sin(t*PI)))));
    blade(black,[[-.0032,-.015],[-.003,-.0035],[-.0023,-.0007],[.001,.0005],[.004,-.002],[.0056,-.015]]);
    blade(alloy,[[-.00195,-.0022],[-.0018,.0008],[-.0005,.0017],[.00095,.0015],[.00185,.0003],[.002,-.0028]]);
  }
};

// A 7 mm painted coachline, including its taper, is clipped directly to
// the two triangles of each body panel. It crosses the wheel-arch shoulder
// without the free-floating sections that a separate tube would create.
globalThis.RedlineCoachline=function(S,body,geometry,side,material){
  'use strict';
  const {T}=S,{position:p,normal:n}=geometry.attributes;
  const pos=[],normals=[],uv=[],indices=[];
  const sq=x=>x*x;
  const ease=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
  function at(i){
    const z=p.getZ(i),y=p.getY(i);
    const front=Math.exp(-sq((z+1.338)/.472)),rear=Math.exp(-sq((z-1.372)/.484));
    const height=.671+.088*front+.096*rear-(z<0?.107:.154)*(z/2.108)**10;
    const half=.00355*(.026+.974*ease((2.108-Math.abs(z))/.215));
    return [p.getX(i),y,z,n.getX(i),n.getY(i),n.getZ(i),y-height,half];
  }
  const nodes=Array.from({length:p.count},(_,i)=>at(i));
  function clip(row,sign){
    if(!row.length)return [];
    const out=[];
    let a=row.at(-1),x=a[6]*sign-a[7];
    for(const b of row){
      const y=b[6]*sign-b[7];
      if((y<0)!==(x<0))out.push(a.map((v,j)=>v+(b[j]-v)*x/(x-y)));
      if(y<0)out.push(b);
      x=y;a=b;
    }
    return out;
  }
  const list=geometry.index.array;
  for(let i=0;i<list.length;i+=3){
    const a=nodes[list[i]],b=nodes[list[i+1]],c=nodes[list[i+2]];
    if(Math.min(a[6],b[6],c[6])>.00356||Math.max(a[6],b[6],c[6])<-.00356)continue;
    const cut=clip(clip([a,b,c],1),-1),start=pos.length/3;
    if(cut.length<3)continue;
    for(const [x,y,z,nx,ny,nz,d,h] of cut){
      pos.push(x+side*.00048,y,z);
      normals.push(nx,ny,nz);
      uv.push(.5+z/4.216,.5+.5*d/h);
    }
    for(let j=2;j<cut.length;j++)indices.push(start,start+j-1,start+j);
  }
  const g=new T.BufferGeometry();
  for(const [key,a,k] of [['position',pos,3],['normal',normals,3],['uv',uv,2]])
    g.setAttribute(key,new T.Float32BufferAttribute(a,k));
  g.setIndex(indices);
  S.mesh(body,g,material);
};

// Each rolling assembly has a single revolved casing with four real tread
// channels. The first UV coordinate is distance in metres from the centre of
// the tread, the second is a full turn. Both follow the wheel, including the
// mould lines and lettering. All four wheels share the same relief texture.
globalThis.RedlineWheels=function(S,fair,tyre,wire){
  'use strict';
  const {T,vec,mesh,patch,stick,series,m:{black,ink,alloy}}=S;
  const chrome=S.surface('Rolled nickel • wire wheels',0xf5eae0,2);
  chrome.defines.WHEEL_CAST=1;
  const {sin,cos,PI}=Math,tau=2*PI;
  if(S.atelier?.uniforms?.hideColor){
    const stamp=document.createElement('canvas');
    stamp.width=2048;stamp.height=128;
    const c=stamp.getContext('2d');
    c.fillStyle='black';c.fillRect(0,0,2048,128);
    c.fillStyle='white';c.textBaseline='middle';c.textAlign='center';
    for(let i=0;i<2;i++){
      const x=512+1024*i;
      c.font='italic 900 39px Arial';
      c.fillText('REDLINE',x,64);
      for(const s of [-1,1]){
        c.fillRect(x+s*144-32,61,64,2);
        c.fillRect(x+s*132-20,66,40,2);
        c.font='bold 18px Arial';
        c.fillText(s<0?'TOURING':'CROSS PLY',x+s*291,64);
        c.beginPath();
        c.moveTo(x+s*417,55);c.lineTo(x+s*424,71);c.lineTo(x+s*410,71);
        c.closePath();c.fill();
      }
    }
    const map=new T.CanvasTexture(stamp);
    map.wrapS=T.RepeatWrapping;map.anisotropy=4;
    tyre.uniforms.casing={value:map};
  }
  const half=[[0,.356,0]];
  for(const x of [.017,.052]){
    const y=.356-.0016*(x/.072)**2;
    half.push([x-.0044,y,x-.0044],[x-.0032,y-.00088,x-.0032],
      [x-.0022,y-.0062,x-.0022],[x+.0022,y-.0062,x+.0022],
      [x+.0032,y-.00088,x+.0032],[x+.0044,y,x+.0044]);
  }
  half.push([.073,.354,.073],[.081,.352,.081],[.091,.347,.092],
    [.100,.340,.103],[.107,.331,.115],[.113,.319,.128],
    [.117,.307,.141],[.120,.291,.157],[.121,.273,.175],
    [.119,.257,.191],[.115,.244,.205],[.109,.237,.214],
    [.106,.229,.222],[.093,.219,.238]);
  const profile=[...half.slice(1).reverse().map(([x,y,u])=>[-x,y,-u]),...half];
  const bySide=new Map();
  return function wheel(w,body,s,z){
    // Close the wheel well behind the tyre without covering the rocker rail.
    patch(body,ink,series(38,t=>{
      const y=.333+.399*sin(t*PI),q=z+.405*cos(t*PI);
      return [[s*.611,.143,q],[s*.611,y,q]];
    }));
    for(const d of [-1,1]){
      const q=z+d*.406;
      patch(body,ink,[[[s*.606,.144,q],[s*.795,.144,q]],
        [[s*.606,.336,q],[s*.795,.336,q]]]);
    }
    // Front and rear can roll independently while sharing their buffers.
    if(bySide.has(s)){
      for(const part of bySide.get(s))w.add(part.clone());
      return;
    }
    const at=(x,r,a)=>[s*x,r*cos(a),r*sin(a)];
    const turned=(mat,profile,n)=>fair(w,mat,series(n,t=>profile.map(([x,r])=>at(x,r,t*tau))),true);
    const rolling=turned(tyre,profile,112);
    const {uv}=rolling.geometry.attributes;
    for(let i=0;i<uv.count;i++){
      const v=uv.getY(i);
      uv.setXY(i,profile[i%profile.length][2],s<0?v:1-v);
    }
    // Deep wheel dish and rolled return edge. Spoke sockets meet both
    // the inner bevel and the outer bead at separate radii.
    turned(ink,[[-.107,.218],[-.106,.003],[.013,.003],[.013,.216],[.099,.219]],44);
    turned(black,[[.014,.073],[.025,.079],[.031,.145],[.025,.157],[.014,.158]],48);
    turned(chrome,[[.104,.232],[.112,.238],[.118,.238],[.122,.234],
      [.122,.229],[.115,.226],[.109,.225],[.105,.219],[.102,.214],
      [.099,.212],[.086,.212],[.082,.215],[.073,.217],[.062,.214],
      [.053,.211],[.033,.209],[.024,.214]],88);
    turned(alloy,[[.024,.214],[.025,.212],[.022,.205],[.012,.201]],68);
    turned(chrome,[[.014,.057],[.033,.078],[.045,.078],[.051,.068],
      [.057,.057],[.086,.047],[.108,.049],[.112,.055],
      [.119,.057],[.133,.056],[.136,.048]],48);
    turned(ink,[[.132,.047],[.133,.052],[.138,.052],[.14,.046]],42);
    turned(chrome,[[.136,.049],[.140,.053],[.149,.051],[.155,.047],
      [.158,.041],[.157,.038],[.154,.036],[.157,.033],
      [.161,.027],[.162,.025],[.162,.0001]],54);
    turned(wire,[[.161,.027],[.163,.025],[.164,.0001]],36);
    for(let i=-1;i<=1;i++)
      stick(w,chrome,[.1644*s,-.011,.003+.008*i],[.1644*s,.011,-.003+.008*i],.00264,.00264,7);
    function ferrule(a,b,r1,r2,n){
      const start=vec(...a),end=vec(...b),len=start.distanceTo(end);
      const g=new T.CylinderGeometry(r2,r1,len,n,1,true);
      const centre=start.clone().lerp(end,.5);
      const part=mesh(w,g,wire,...centre.toArray());
      part.quaternion.setFromUnitVectors(vec(0,1,0),end.sub(start).normalize());
    }
    for(let i=0;i<60;i++){
      const a=tau*i/60,d=a+(i%2===0?.974:-.974);
      const outer=i%4<2;
      const A=at(outer?.093:.054,outer?.214:.212,a);
      const B=at(outer?.122:.043,outer?.053:.073,d);
      const lerp=t=>A.map((p,j)=>p+(B[j]-p)*t);
      ferrule(A,B,.0021,.0018,7);
      ferrule(A,lerp(.092),.00366,.00318,7);
      ferrule(lerp(.957),B,.00289,.0036,6);
    }
    // Recessed metal valve with a rubber tip inside the outer lip.
    stick(w,alloy,at(.107,.224,2.61),at(.127,.208,2.61),.0043,.0033,10);
    stick(w,black,at(.126,.209,2.61),at(.134,.202,2.61),.0044,.0039,10);
    S.batch(w);
    bySide.set(s,w.children);
  };
};

// At the head and tail, connect the flank to a rounded transverse panel.
// The side tangents and the end tangents are sampled from their adjacent
// panels in metres, so a highlight runs through the corner without a kink.
globalThis.RedlineCaps=function(S,body,side,end,deck,shoulder,fair,press){
  const {series,m:{paint}}=S;
  const {min}=Math;
  const z=side*end;
  // Stations through the centre and the end of each transverse stamping.
  // Offsets are in metres. A short return below the boot forms the tip of
  // its upper fold. The vertical outer skin then turns under the chassis.
  const nose=side<0,stations=nose?[
    // Y, depth, depth at the lamp, edge drop, net width
    [0,0,0,0,1],[.721,.078,.013,-.005,1],[.705,.091,.024,-.001,1],
    [.685,.099,.032,.001,1],[.679,.1,.034,.001,1],[.671,.1,.036,.001,1],
    [.653,.1,.039,.001,1],[.613,.104,.042,.002,1],
    [.553,.108,.045,.002,1],[.509,.109,.046,.002,1],[.461,.11,.046,.002,1],
    [.408,.109,.045,.003,1],[.345,.107,.045,.003,.998],
    [.321,.098,.039,.002,.993],[.275,.075,.015,.002,.972],[.223,-.013,-.035,0,.92]
  ]:[
    [0,0,0,0,1],[.724,.038,.018,.018,1],[.698,.071,.036,.009,1],
    [.668,.099,.052,.005,1],[.656,.108,.057,.003,1],[.647,.111,.059,.003,1],
    [.638,.11,.058,.003,1],[.618,.104,.054,.003,1],
    [.565,.105,.054,.003,1],[.515,.108,.056,.002,1],[.459,.111,.058,.002,1],
    [.402,.108,.055,.002,1],[.337,.104,.052,.002,.999],
    [.308,.097,.046,.002,.992],[.256,.072,.021,.001,.967],[.19,-.013,-.036,0,.91]
  ];
  const knots=stations.map((_,i)=>i);
  const sample=(x,v)=>{
    const [a,b,d]=deck(x,z),t=x*x;
    const at=i=>{
      if(!i)return [a,b,d];
      const [y,c,e,drop,w]=stations[i];
      return [a*w,y-drop*t,z+side*(c+(e-c)*t)];
    };
    const i=min(Math.floor(v),stations.length-2),k=v-i;
    const start=at(i),stop=at(i+1);
    if(k===0)return start;
    if(k===1)return stop;
    const prev=i?at(i-1):deck(x,z-side*.009);
    const next=i<stations.length-2?at(i+2):stop;
    const slope=(u,v)=>{
      const d=v.map((f,j)=>f-u[j]),s=Math.hypot(...d);
      return d.map(n=>n/(s||1));
    };
    const before=slope(prev,start),tangent=slope(start,stop),after=slope(stop,next);
    const chord=Math.hypot(...start.map((n,j)=>n-stop[j])),s=k*k*(3-2*k);
    return start.map((n,j)=>n+(stop[j]-n)*s+.5*chord*k*(1-k)*
      ((1-k)*(before[j]+tangent[j])-k*(after[j]+tangent[j])));
  };
  const levels=[],div=press?4:2;
  for(let k=0;k<knots.length-1;k++)for(let j=0;j<div;j++)levels.push(k+j/div);
  levels.push(knots.length-1);
  // Fit the denser press to the actual chords of the forty-span deck.
  const edge=series(40,t=>deck(2*t-1,z));
  const plate=series(press?120:80,t=>{
    const row=levels.map(v=>sample(2*t-1,v));
    const i=min(39,Math.floor(t*40)),f=t*40-i;
    row[0]=edge[i].map((v,j)=>v+(edge[i+1][j]-v)*f);
    return row;
  });
  function shell(rows){
    const skin=fair(body,paint,rows);
    skin.geometry.userData.shellEdge=true;
    if(!press)return;
    // The punched-out pockets are hidden by their retaining rings. Preserve
    // the surrounding steel's undisturbed normals on their exposed borders.
    const a=skin.geometry.attributes.position;
    let i=0;
    for(const row of rows)for(const point of row)a.setXYZ(i++,...press(point));
  }
  shell(plate);
  for(const hand of [-1,1]){
    const front=shoulder(hand,z),prev=shoulder(hand,z-side*.005);
    const w=series(knots.length-1,(_,i)=>{
      const a=front[i],b=sample(hand,knots[i]),back=sample(hand*.99,knots[i]);
      const distance=Math.hypot(...a.map((x,j)=>x-b[j]));
      const r=min(.058,distance*.316)/.005,s=min(.084,distance*.448)/.0058;
      return series(17,t=>{
        const k=1-t;
        return a.map((x,j)=>x*k*k*k+3*t*k*k*(x+(x-prev[i][j])*r)+
               3*t*t*k*(b[j]+(b[j]-back[j])*s)+b[j]*t*t*t);
      });
    });
    // The two boundaries share one pole. Intermediate rows at the end
    // are evaluated on the end panel instead of linearly interpolated.
    const patch=[];
    for(let i=0;i<w.length-1;i++){
      patch.push(w[i]);
      const a=sample(hand,knots[i]),b=sample(hand,knots[i+1]);
      for(let n=1;n<div;n++){
        const exact=sample(hand,levels[i*div+n]),t=n/div;
        patch.push(w[i].map((p,j)=>p.map((v,k)=>
          (1-t)*v+t*w[i+1][j][k]+(exact[k]-(1-t)*a[k]-t*b[k])*j/17)));
      }
    }
    patch.push(w.at(-1));shell(patch);
  }
};
