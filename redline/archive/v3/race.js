// World coordinates are in metres, with a moving origin at the car.
window.buildDrive = function(T) {
  'use strict';
  const canvas=document.getElementById('race'), frame=document.getElementById('cinema');
  const renderer=new T.WebGLRenderer({canvas,alpha:false,antialias:true,powerPreference:'high-performance'});
  const world=new T.Scene(), cam=new T.PerspectiveCamera(46,1672/941,.06,160);
  const {PI,sin,cos,abs,exp,sqrt,max,min}=Math, tau=2*PI;
  const clamp=t=>max(0,min(1,t)),smooth=t=>clamp(t)**2*(3-2*clamp(t)),bump=(x,w)=>exp(-((x/w)**2));
  let seed=2181;
  const random=()=>((seed=(seed*1664525+1013904223)>>>0)/4294967296);
  const basic=(color,extra={})=>new T.MeshBasicMaterial({color,side:T.DoubleSide,...extra});
  function texture(w,h,draw) {
    const surface=document.createElement('canvas');surface.width=w;surface.height=h;
    draw(surface.getContext('2d'),w,h);
    const map=new T.CanvasTexture(surface);map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;return map;
  }
  const env=texture(1024,512,(c,w,h)=>{
    c.fillStyle='#090610';c.fillRect(0,0,w,h);
    for(const [y,height,col] of [[0,107,'#120811'],[102,13,'#ffe9d5'],[116,12,'#541823'],[173,8,'#ff2726'],[191,2,'#ffbda0'],[232,32,'#34040d'],[264,15,'#ff0011'],[354,75,'#210710']]){
      c.fillStyle=col;c.fillRect(0,y,w,height);
    }
    for(let i=0;i<12;i++){c.fillStyle=i%2?'#f82d21':'#fff2df';c.fillRect(38+i*85,120+i%4*9,i%3?6:24,60)}
  });
  env.mapping=T.EquirectangularReflectionMapping;
  world.background=new T.Color(0xec1820);world.fog=new T.FogExp2(0xdb090e,.026);
  const sky=new T.HemisphereLight(0xffecdf,0xb42a27,1.42);world.add(sky);
  function light(hex,value,x,y,z) {
    const l=new T.DirectionalLight(hex,value);l.position.set(x,y,z);world.add(l);return l;
  }
  const keylight=light(0xfff6ed,2.38,-5,7,3);
  light(0xff231d,2.52,4,2,-5);
  const {full,body,wheels}=window.roadster(T,env);world.add(full);
  function grp(p) {const o=new T.Group();p.add(o);return o}
  function mesh(p,g,m,x=0,y=0,z=0) {const o=new T.Mesh(g,m);o.position.set(x,y,z);p.add(o);return o}
  const unit=new T.BoxGeometry(1,1,1),plane=new T.PlaneGeometry(1,1);
  function box(p,m,x,y,z,w,h,d){const o=mesh(p,unit,m,x,y,z);o.scale.set(w,h,d);return o}
  const red=basic(0xf50b14),black=basic(0x18060c),hot=basic(0xfff0e5),wine=basic(0x7f0009);
  const metal=new T.MeshPhongMaterial({color:0x5e535a,envMap:env,reflectivity:.63,combine:T.MixOperation});
  const shade=texture(256,256,(c,w,h)=>{
    const g=c.createRadialGradient(128,128,0,128,128,128);
    g.addColorStop(0,'#fff');g.addColorStop(.63,'#ffffffde');g.addColorStop(1,'#ffffff00');c.fillStyle=g;c.fillRect(0,0,w,h);
  });
  function shadow(p,x,z,w,h,alpha){
    const o=mesh(p,plane,basic(0x060205,{transparent:true,map:shade,opacity:alpha,depthWrite:false}),x,.009,z);
    o.scale.set(w,h,1);o.rotation.x=-PI/2;
  }
  shadow(full,0,0,3.15,6.6,.96);shadow(full,0,0,2.47,5.4,1);
  for(const wh of wheels)shadow(full,wh.position.x,wh.position.z,.62,1.25,.99);
  const sparkTex=texture(128,128,(c,w,h)=>{
    const g=c.createRadialGradient(64,64,0,64,64,64);
    for(const [p,s] of [[0,'#fffce5'],[.09,'#ffd098'],[.22,'#ff3d24af'],[.58,'#fb05073f'],[1,'#dd000000']])g.addColorStop(p,s);
    c.fillStyle=g;c.fillRect(0,0,w,h);
  });
  const glowMat=new T.SpriteMaterial({map:sparkTex,transparent:true,blending:T.AdditiveBlending,depthWrite:false});
  const trailMat=basic(0xff3a24,{transparent:true,opacity:.6,blending:T.AdditiveBlending,depthWrite:false});
  const trails=[];
  for(const side of [-1,1]){
    const lamp=new T.Sprite(glowMat);lamp.position.set(.654*side,.57,2.241);lamp.scale.set(.75,.57,1);body.add(lamp);
    const rect=box(body,trailMat,.654*side,.57,2.8,.018,.022,1.14);trails.push(rect);
    const wash=mesh(full,plane,basic(0xf60000,{map:shade,transparent:true,depthWrite:false,blending:T.AdditiveBlending}),.65*side,.022,2.42);
    wash.rotation.x=-PI/2;wash.scale.set(.8,2.7,1);
  }
  const pavement=texture(1024,1024,(c,w,h)=>{
    const g=c.createLinearGradient(0,0,w,0);
    ['#ff3028','#78080c','#431017','#270914','#380410','#690609','#fc1215'].forEach((v,i)=>g.addColorStop(i/6,v));
    c.fillStyle=g;c.fillRect(0,0,w,h);
    for(let i=0;i<10000;i++){
      c.fillStyle=i%2?'#00000021':'#ff9b9d13';c.fillRect(random()*w,random()*h,.5+random()*1.6,random()*110);
    }
    for(const x of [108,916]){
      c.fillStyle='#ffddce';c.fillRect(x,0,8,h);
      c.fillStyle='#ff2334';c.fillRect(x-12,0,3,h);
    }
    for(const x of [315,708]){
      c.fillStyle='#ffb6afad';for(let i=0;i<2;i++)c.fillRect(x,i*512,6,159);
    }
    c.fillStyle='#ff251f';c.fillRect(0,0,57,h);c.fillRect(967,0,57,h);
    for(let i=0;i<8;i++) {
      c.fillStyle='#191013';c.fillRect(0,i*128,57,64);c.fillRect(967,i*128,57,64);
    }
  });
  pavement.wrapT=T.RepeatWrapping;pavement.repeat.y=10;
  const floor=mesh(world,plane,basic(0xffffff,{map:pavement}),0,0,-46);floor.rotation.x=-PI/2;floor.scale.set(12.6,120,1);
  // Curved light gantries, long guide rails and fast perspective lines.
  const track=grp(world);
  const chevron=texture(1024,128,(c,w,h)=>{
    c.fillStyle='#31020b';c.fillRect(0,0,w,h);
    c.fillStyle='#ff4337';
    for(let i=0;i<8;i++){c.beginPath();[[0,6],[50,6],[123,64],[50,122],[0,122],[73,64]].forEach(([x,y])=>c.lineTo(x+128*i,y));c.fill()}
  });
  const buildingMats=[black,wine,red,basic(0x410510)];
  const batches=new Map(),mat=new T.Matrix4(),tmp=new T.Object3D();
  function block(m,x,y,z,w,h,d,rz=0) {
    tmp.position.set(x,y,z);tmp.scale.set(w,h,d);tmp.rotation.z=rz;tmp.updateMatrix();
    if(!batches.has(m))batches.set(m,[]);batches.get(m).push(tmp.matrix.clone());
  }
  const way=basic(0xffffff,{map:chevron});
  for(const s of [-1,1]){
    box(world,black,s*6.33,-.21,-50,.35,1.89,125);
    for(const y of [.12,.53,.64])box(world,y===.64?hot:red,s*6.12,y,-50,.081,.041,125);
    for(let i=0;i<45;i++){
      const z=18-3*i;
      block(black,s*6.37,1,z,.135,1.97,.132);
      if(i%3===1)block(way,s*6.31,1.27,z,.08,1.07,8.86);
      if(i%2)block(hot,s*6.19,1.76,z,.1,.05,3.8);
      const h=2+random()*17;
      block(buildingMats[i%4],s*(15+random()*11),h*.5,z,4,h,3);
      block(red,s*11.91,h*.5,z,.1,h,.12);
    }
  }
  for(let i=0;i<11;i++){
    const z=15-i*12;
    for(const s of [-1,1]){
      block(black,s*7.2,2.24,z,.48,4.48,1.05);
      block(black,s*6.06,5.51,z,.49,3.29,1.05,s*.7854);
      block(red,s*6.922,2.05,z,.1,4.1,.58);
      block(hot,s*5.878,5.21,z,.07,3.23,.27,s*.7854);
      block(red,s*6.69,3.36,z,.24,6.72,.21);
    }
    block(black,0,6.61,z,9.93,.49,1.05);
    block(hot,0,6.33,z,9.62,.07,.27);
    block(red,0,7.22,z,16,.08,.04);
  }
  for(const [m,array] of batches){
    const o=new T.InstancedMesh(unit,m,array.length);
    array.forEach((a,i)=>o.setMatrixAt(i,a));o.frustumCulled=false;track.add(o);
  }
  const wall=grp(world),sign=grp(world),bits=grp(world);
  const glass=new T.MeshPhongMaterial({color:0xc9dff9,envMap:env,combine:T.MixOperation,reflectivity:.5,side:T.DoubleSide,transparent:true,opacity:.28,depthWrite:false});
  const gleam=basic(0xffefec,{transparent:true,opacity:.92,depthWrite:false});
  const panes=[],boards=[];
  // Each pane is a radial Voronoi-like fracture with shared, irregular edges.
  const sectors=22, rings=[0,.34,.85,1.72,3.44,6.9].map((r,j)=>Array.from({length:sectors},(_,i)=>{
    const a=tau*(i+.36*(random()-.5)+j*.09)/sectors,d=r*(.84+.28*random());
    return [d*cos(a),d*sin(a)];
  }));
  function polygon(points) {
    let result=points;
    for(const [axis,s,limit] of [[0,-1,4.8],[0,1,4.8],[1,1,3.27],[1,-1,1.04]]){
      const out=[];
      for(let j=0;j<result.length;j++){
        const a=result[j],b=result[(j+1)%result.length];
        const av=s*a[axis]-limit,bv=s*b[axis]-limit;
        if(av<=0)out.push(a);
        if((av>0)!==(bv>0))out.push(a.map((v,i)=>v+(b[i]-v)*av/(av-bv)));
      }result=out;
    }
    if(result.length<3)return;
    const x=result.reduce((v,a)=>v+a[0],0)/result.length,y=result.reduce((v,a)=>v+a[1],0)/result.length;
    const shape=new T.Shape(result.map(([a,b])=>new T.Vector2(a-x,b-y)));
    const obj=mesh(wall,new T.ShapeGeometry(shape),glass,x,y,0);
    const outline=new T.LineLoop(new T.BufferGeometry().setFromPoints(result.map(([a,b])=>new T.Vector3(a-x,b-y,.006))),gleam);
    obj.add(outline);
    panes.push({obj,outline,x,y,k:random(),r:random(),v:random(),turn:random()-.5});
  }
  for(let j=0;j<rings.length-1;j++)for(let i=0;i<sectors;i++){
    const n=(i+1)%sectors,A=rings[j][i],B=rings[j][n],C=rings[j+1][i],D=rings[j+1][n];
    if(j)polygon([A,B,C]);polygon([B,C,D]);
  }
  for(const s of [-1,1])box(wall,black,s*4.84,1.09,0,.1,4.38,.13);
  box(wall,red,0,3.3,0,9.8,.1,.2);
  const decal=texture(1536,512,(c,w,h)=>{
    c.fillStyle='#fcf4e7';c.fillRect(0,0,w,h);
    c.fillStyle='#e10b1b';c.fillRect(0,0,w,29);c.fillRect(0,479,w,33);
    c.fillStyle='#120509';c.save();c.translate(45,352);c.transform(1,0,-.22,1,0,0);
    c.font='1000 317px Arial';c.fillText('REDLINE',0,0,1110);c.restore();
    for(let i=0;i<3;i++)for(let j=0;j<5;j++)if((i+j)%2===0)c.fillRect(1250+i*89,33+89*j,89,89);
    c.fillStyle='#dd1018';c.fillRect(42,395,1120,30);
  });
  const printed=basic(0xffffff,{map:decal});
  for(let i=0;i<6;i++)for(let j=0;j<2;j++){
    const panel=grp(sign);const g=new T.PlaneGeometry(.937,.933);
    const uv=g.attributes.uv;
    for(let k=0;k<4;k++)uv.setXY(k,(i+uv.getX(k))/6,(j+uv.getY(k))/2);
    mesh(panel,g,printed,0,0,.054);
    box(panel,black,0,0,0,.94,.94,.099);box(panel,metal,0,0,-.075,.88,.067,.058);
    boards.push({panel,x:(i-2.5)*.94,y:(j-.5)*.94,k:random(),s:random()-.5,i,j});
  }
  const poles=[];
  for(const z of [0,1]){
    const p=grp(sign);p.position.set(z?2.29:-2.29,-1.384,-.13);
    box(p,metal,0,1.07,0,.101,2.14,.1);poles.push(p);
  }
  const sparks=new Float32Array(140*6), lines=new T.BufferGeometry();
  lines.setAttribute('position',new T.BufferAttribute(sparks,3));
  const sparksObj=new T.LineSegments(lines,new T.LineBasicMaterial({color:0xfff5be,blending:T.AdditiveBlending,transparent:true}));
  sparksObj.frustumCulled=false;bits.add(sparksObj);
  const velocities=Array.from({length:140},()=>[random()-.5,random(),random(),random()]);
  const cubic=(x,w)=>exp(-abs(x*x*x)/(w*w*w));
  let distance=0,last=0,elapsed=0,hits=0,impact=0,nextHit=26,pressed=false,dx=0,boost=0,slow=1,speed=0;
  let shadowPulse=0;
  const trackX=d=>-.36*sin(.123*d)+1.52*bump(d-77,14)-1.02*bump(d-108,14);
  function debris(age,signHit){
    bits.visible=age>=0 && age<.88;
    if(!bits.visible)return;
    for(let i=0;i<velocities.length;i++){
      const [kx,ky,kz,l]=velocities[i];
      const t=max(0,age-l*.067),vx=kx*22,vy=ky*10,vz=kz*19;
      const x=(signHit?.73:0)+vx*t,y=.6+vy*t-6*t*t,z=-2+vz*t,off=i*6;
      sparks.set([x,y,z,x-vx*.014,y-(vy-12*t)*.014,z-.018*vz],off);
    }
    lines.attributes.position.needsUpdate=true;
    sparksObj.material.opacity=clamp(1-age/.87);
  }
  const cycle=136;
  function obstacles(d) {
    const a=d-26, b=d-77;
    const t=max(0,a/28);
    wall.visible=a<15&&a>-65;
    if(wall.visible){
      wall.position.set(trackX(26),1.04,a-2.1);
      glass.opacity=a<0?.29:.56;gleam.opacity=a<-.8?.06:.97;
      for(const q of panes){
        const {obj,x,y,k,r,v,turn}=q, r0=sqrt(x*x+y*y);
        const dt=max(0,t-r0*.009);
        const radial=1+dt*(2.3+2*k);
        obj.position.set(x*radial+dt*turn*7,y*radial+dt*(v*9+1)-7*dt*dt,-dt*(4+10*r));
        obj.rotation.set(turn*20*dt,(k-.5)*24*dt,(v-.5)*9*dt);
      }
    }
    const u=max(0,b/28);
    sign.visible=b<28 && b>-72;
    if(sign.visible){
      sign.position.set(3.48,1.384,b-2.13);
      for(const piece of boards){
        const {panel,x,y,k,s,i,j}=piece,dt=max(0,u-i*.018);
        panel.position.set(x+dt*(s*9+1.6),y+dt*(5+6*k+1.8*j)-10*dt*dt,-dt*(5+k*12-i*.4));
        panel.rotation.set(dt*(2.8+k*6),dt*(s*11-1),dt*(s*6-2));
      }
      poles[0].rotation.x=-min(1.59,u*9);poles[1].rotation.x=-min(1.59,max(0,u-.1)*6);
    }
    bits.position.x=trackX(d);
    debris(a>=0&&a<26?t:b>=0&&b<27?u:1,b>=0);
  }
  function resize(){
    const width=frame.clientWidth;
    const scale=Math.min(devicePixelRatio||1,1550/width);
    renderer.setSize(Math.round(scale*width),Math.round(scale*width*941/1672),false);
  }
  new ResizeObserver(resize).observe(frame);resize();
  function draw(ms,notify) {
    const dt=min(.075,max(0,(ms-last)/1000));last=ms;
    elapsed+=dt;
    const old=distance;
    slow=1-.84*Math.max(cubic(distance-27.2,2.33),cubic(distance-78.45,2.68));
    const delta=(pressed?1:0)-boost;boost+=delta*(1-exp(-dt*6));
    speed=(28+9*boost)*(1-.43*exp(-elapsed*3.4));
    distance+=speed*slow*dt;
    if(distance>=cycle){distance-=cycle;nextHit=26}
    const d=distance;
    if(old<nextHit&&d>=nextHit){
      hits++;impact=1;shadowPulse=1;notify?.(nextHit===26?'glass':'board');nextHit=nextHit===26?77:Infinity;
    }
    impact*=exp(-dt*4.7);shadowPulse*=exp(-dt*12);
    track.position.z=d%12;pavement.offset.y=-(d%12)/12;
    const x=trackX(d),yaw=-(trackX(d+.1)-x)*10+.13*bump(d-81,6)-.12*bump(d-99,8);
    full.position.x=x;full.rotation.y=yaw;
    body.rotation.x=.006*sin(d*1.8)+impact*.028*sin(ms/48);
    body.rotation.z=.003*sin(d*1.7)-yaw*.09+impact*.022*sin(ms/31);
    body.position.y=.003*sin(d*.83)+.025*impact;
    for(const wh of wheels){wh.rotation.x=-d/.348;wh.rotation.y=wh.position.z<0?yaw*.44:0}
    for(const trail of trails){trail.scale.z=.49+boost*1.35+.78*(1-slow);trail.position.z=2.23+trail.scale.z/2}
    trailMat.opacity=.39+boost*.32;
    keylight.position.x=sin(d*.18)*4;
    keylight.intensity=2+.95*Math.pow(.5+.5*cos(d*PI/6),3)+shadowPulse*3;
    const lift=bump(d-116,11);
    const side=-2.18*cos(d*tau/cycle)-.85*bump(d-31,7)+2.1*bump(d-79,7)+dx*.9;
    const shake=impact*.103;
    cam.position.set(x*.84+side+sin(ms/12)*shake,1.46+.64*sin(d*tau/cycle)**2+lift*2.65+shake*cos(ms/10),5.88-.65*bump(d-29,8)-1.36*bump(d-79,7)+.5*lift+boost*.64);
    cam.fov=43+boost*6+impact*4;cam.updateProjectionMatrix();
    cam.lookAt(x*.78,.71+lift*.22,-.51);
    cam.rotateZ(-.028*side+yaw*.14+shake*.25*sin(ms/23));
    obstacles(d);
    renderer.render(world,cam);
    return {speed,slow,impact,flash:shadowPulse,hits,boost,d};
  }
  return {
    restart(){last=performance.now();distance=elapsed=hits=impact=boost=shadowPulse=0;nextHit=26;pressed=false;dx=0},
    draw, steer(v){dx=v}, accelerate(v){pressed=v}
  };
};
