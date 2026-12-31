// Finishing details for the live car. The old scale reference is deliberately
// kept independent so that the modelling cage can still be reproduced.
globalThis.RedlineCoachwork=function(S,root,body,wheels,section){
  'use strict';
  const {T,vec,group,mesh,tube,patch,stick,ring,oval,box,series,m,surface,extrude,batch}=S;
  const {ink,paint,chrome,alloy,red,black}=m;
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
    // Closed chrome bumper tips.
    for(const end of [-1,1]){
      oval(body,chrome,s*.796,.296,end*1.99,.034,.034,.034,22);
      stick(body,black,[s*.784,.296,end*2.034],[s*.68,.296,end*2.031],.015,.021,10);
    }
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
  const lock=group(body,0,section(at).c+.056,at,'Luggage catch');
  lock.rotation.x=Math.atan2(section(at-.01).c-section(at+.01).c,.02);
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
  mesh(body,new T.PlaneGeometry(.431,.114),number,0,.472,2.238);
  for(const s of [-1,1])oval(body,satin,s*.199,.472,2.239,.0055,.0055,.0027,16);
  // Rocker rails and two curved exhaust runs close the underside at low angles.
  const belly=group(body,0,.153,0);
  box(belly,black,0,0,0,1.273,.031,3.918);
  for(const s of [-1,1]){
    box(belly,dark,s*.46,-.021,0,.081,.061,3.723);
    tube(belly,satin,[[s*.203,-.021,-1.48],[s*.216,-.052,-.81],[s*.22,-.056,.39],
         [s*.22,-.054,.96],[s*.337,-.044,1.641],[s*.5,.015,2.024]],.024,34,false,10);
    stick(belly,dark,[s*.23,-.038,.293],[s*.23,-.037,.94],.057,.057,24);
  }
  return {reflect};
};


// At the head and tail, connect the flank to a rounded transverse panel.
// The side tangents and the end tangents are sampled from their adjacent
// panels in metres, so a highlight runs through the corner without a kink.
globalThis.RedlineCaps=function(S,body,side,end,deck,shoulder,fair){
  const {series,m:{paint},tube}=S;
  const {sin,PI,min}=Math;
  const z=side*end;
  const knots=[0,.074,.127,.16,.191,.22,.264,.32,.392,.466,.539,.615,.688,.763,.857,1];
  const sample=(x,v)=>{
    const [a,b]=deck(x,z),q=v*v*(3-2*v);
    const variation=x*x;
    const drop=.105*v*(1-v)*(1-v);
    const edge=.121-.069*variation;
    const frontLift=side<0?.056*(1-variation):0;
    const arc=frontLift*(1-q)+edge*sin(v*PI)*(1.-frontLift*6.56);
    const retreat=.059*v**8;
    return [a*(1-.105*q),b-(b-.177)*q-drop,z+side*(arc-retreat)];
  };
  const levels=[];
  for(let k=0;k<knots.length-1;k++)levels.push(knots[k],(knots[k]+knots[k+1])*.5);
  levels.push(1);
  const plate=series(80,t=>levels.map(v=>sample(2*t-1,v)));
  fair(body,paint,plate);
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
      const exact=sample(hand,levels[i*2+1]);
      patch.push(w[i].map((p,j)=>p.map((v,k)=>
        .5*(v+w[i+1][j][k])+(exact[k]-.5*(a[k]+b[k]))*j/17)));
    }
    patch.push(w.at(-1));fair(body,paint,patch);
  }
  // The edge of each opening returns round the end of the deck.
  const zz=side<0?z+.072:z-.068;
  const radius=side<0?.67:.89;
  const seam=series(54,u=>{
    const x=(u*2-1)*radius;
    const depth=zz+side*.022*(1-(x/radius)**6);
    const [a,b,c]=deck(x,depth);
    return [a,b+.0018,c];
  });
  tube(body,S.m.ink,seam,.0026,52,false,8);
};
