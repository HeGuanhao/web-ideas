(()=>{
  'use strict';
  const id=n=>document.getElementById(n),stage=id('stage'),slider=id('scrub'),notes=id('notes');
  const {sin,cos,PI,max,min,abs,exp}=Math;
  const clamp=(v,lo=0,hi=1)=>max(lo,min(hi,v)),ease=t=>clamp(t)**2*(3-2*clamp(t));
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  let live,stopped=false,ready=false,playing=!reduced.matches,progress=playing?0:1;
  let angle=0,pitch=0,dx=0,dy=0,yaw=0,rise=0,zoom=1,desiredZoom=1,velocity=0;
  let dragging=false,zooming=false,points=new Map(),prevDist=0,prevX=0,prevY=0,lastMove=0,mouseX=0,mouseY=0;
  let started=0,lastTime=0,clock=0,frameId=0,frame=0,dirty=true;
  let lens=0,pan=false;
  const lenses=[...id('lenses').querySelectorAll('button')];
  function choose(i){
    lens=i;
    lenses.forEach((b,j)=>b.setAttribute('aria-pressed',String(j===lens)));
    reset();live?.select(i);
  }
  lenses.forEach((b,i)=>b.onclick=()=>choose(i));
  const files=['00-driver.png','01-redline.png','02-close-up.png','03-departure.png'];
  const captions=['01　白发、方框眼镜和两条白色袖纹固定了车手的轮廓。','02　整车定稿　·　黑色长车头、细红腰线、钢丝辐条轮。','03　近景定稿　·　眼镜保留透明镜片，让人能看见他的视线。','04　车尾定稿　·　两组圆灯和低矮的镀铬保险杠。'];
  const choices=[...notes.querySelectorAll('nav button')];
  const gallery=i=>{
    id('art').src='art/'+files[i];id('art').alt=notes.querySelector('figcaption').textContent=captions[i];
    choices.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  };
  choices.forEach((b,i)=>b.onclick=()=>gallery(i));
  id('open').onclick=()=>{if(!id('art').getAttribute('src'))gallery(2);notes.showModal();release();};
  id('close').onclick=()=>notes.close();
  notes.onclick=e=>{if(e.target===notes&&!(e.clientX>=notes.offsetLeft&&e.clientX<=notes.offsetLeft+notes.offsetWidth&&e.clientY>=notes.offsetTop&&e.clientY<=notes.offsetTop+notes.offsetHeight))notes.close()};
  notes.onclose=()=>{lastTime=performance.now();wake()};
  if(!document.fullscreenEnabled)id('full').hidden=true;
  id('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{ id('full').hidden=true; }};
  document.addEventListener('fullscreenchange',()=>{const label=document.fullscreenElement?'退出全屏':'全屏';id('full').title=label;id('full').setAttribute('aria-label',label)});
  const playIcons={
    '暂停':'<path d="M8 5v14M16 5v14" stroke-width="3"/>',
    '播放':'<path d="M7 4l13 8-13 8z" fill="currentColor" stroke="none"/>',
    '重播':'<path d="M4 10a8.2 8.2 0 1 1 1.6 7.1M4 4v6h6"/>'
  };
  function status() {
    const label=playing?'暂停':progress>=.999?'重播':'播放';
    if(id('play').title!==label){
      id('play').setAttribute('aria-label',label);id('play').title=label;
      id('play').querySelector('svg').innerHTML=playIcons[label];
    }
    slider.value=Math.round(progress*1000);slider.style.setProperty('--p',progress*100+'%');
    slider.setAttribute('aria-valuetext',Math.round(progress*100)+'%');
    id('tc').textContent='0'+progress.toFixed(2)+' s';
    id('chapter').textContent=progress>=.999?'凝住一秒':progress<=.001?'起点':'慢放';
    id('hint').textContent=matchMedia('(pointer:coarse)').matches?'拖动环视　双指缩放':'拖动环视　滚轮缩放';
  }
  function reset() {
    yaw=2*PI*Math.round(angle/(PI*2));rise=0;velocity=0;desiredZoom=1;mouseX=mouseY=0;
    if(reduced.matches){angle=yaw;pitch=0;zoom=1}
    wake();
  }
  function scrub(t) {
    progress=clamp(t);playing=false;status();wake();
  }
  function play(){
    if(!playing&&progress>=.999){progress=0;choose(0)}
    playing=!playing;started=0;status();wake();
  }
  slider.oninput=()=>scrub(Number(slider.value)/1000);
  id('play').onclick=play;id('restore').onclick=()=>choose(lens);
  function changeZoom(scale,x,y){
    const next=clamp(desiredZoom*scale,.76,lens===0?18:2.85);
    live?.focus(x,y,desiredZoom,next);
    desiredZoom=next;wake();
  }
  function distance() {
    const [a,b]=[...points.values()];return Math.hypot(a.x-b.x,a.y-b.y);
  }
  stage.addEventListener('pointerdown',e=>{
    if((e.button!==0&&e.button!==2)||points.size>=2)return;
    pan=e.shiftKey||e.button===2;
    stage.setPointerCapture(e.pointerId);
    points.set(e.pointerId,{x:e.clientX,y:e.clientY});velocity=0;
    prevX=e.clientX;prevY=e.clientY;lastMove=e.timeStamp;
    dragging=true;zooming=points.size===2;
    if(zooming)prevDist=distance();
    mouseX=mouseY=0;wake();
  });
  stage.addEventListener('pointermove',e=>{
    const x=e.clientX,y=e.clientY;
    if(!points.has(e.pointerId)){
      if(e.pointerType==='mouse'&&!dragging&&!reduced.matches){mouseX=x/innerWidth*2-1;mouseY=y/innerHeight*2-1;wake()}
      return;
    }
    points.set(e.pointerId,{x,y});
    if(zooming){
      const d=distance(),[a,b]=[...points.values()];
      changeZoom(d/max(1,prevDist),(a.x+b.x)/2,(a.y+b.y)/2);prevDist=d;
    }else if(pan){
      live?.pan(x-prevX,y-prevY);prevX=x;prevY=y;velocity=0;
    }else {
      const da=(x-prevX)/min(innerWidth,innerHeight*1.7)*4.2;
      yaw+=da;rise=clamp(rise+(y-prevY)/innerHeight*1.6,-.76,1.18);
      velocity=reduced.matches?0:clamp(da*1000/max(12,e.timeStamp-lastMove),-2,2);
      lastMove=e.timeStamp;prevX=x;prevY=y;
    }
    wake();
  });
  function release(e){
    if(e&&!points.has(e.pointerId))return;
    if(e)points.delete(e.pointerId);else points.clear();
    if(points.size){const a=points.values().next().value;prevX=a.x;prevY=a.y;zooming=false;velocity=0}
    else{dragging=zooming=false;if(!e||e.timeStamp-lastMove>95)velocity=0}
  }
  for(const ev of ['pointercancel','lostpointercapture','pointerup'])stage.addEventListener(ev,release);
  stage.onpointerleave=()=>{mouseX=mouseY=0};
  stage.oncontextmenu=e=>e.preventDefault();
  stage.ondblclick=e=>{if(zoom>1.7)choose(lens);else changeZoom(lens?1.65:3.75,e.clientX,e.clientY)};
  stage.addEventListener('wheel',e=>{
    e.preventDefault();
    const d=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?innerHeight:1);
    changeZoom(exp(-clamp(d,-400,400)*(e.ctrlKey?.008:.00185)),e.clientX,e.clientY);
  },{passive:false});
  window.addEventListener('keydown',e=>{
    if(notes.open||!ready||e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.target===slider&&e.code!=='Space')return;
    if(e.code==='Space'&&!e.target.closest('button')){e.preventDefault();if(!e.repeat)play();return}
    switch(e.key){
      case 'ArrowLeft':yaw-=.21;break;
      case 'ArrowRight':yaw+=.21;break;
      case 'ArrowDown':rise=clamp(rise-.08,-.136,.737);break;
      case 'ArrowUp':rise=clamp(rise+.08,-.136,.737);break;
      case 'Escape':case '0':case '1':choose(0);break;
      case '2':choose(1);break;case '3':choose(2);break;
      case 'Home':scrub(0);break;case 'End':scrub(1);break;
      case '=':case '+':changeZoom(1.16,innerWidth/2,innerHeight/2);break;
      case '-':changeZoom(1/1.16,innerWidth/2,innerHeight/2);break;
      default:return;
    }
    e.preventDefault();wake();
  });
  function setup(){
    const T=window.THREE,S=RedlineStudio(T),cam=new T.PerspectiveCamera(32,1,.05,100);
    const renderer=new T.WebGLRenderer({canvas:stage,antialias:true,alpha:false,powerPreference:'high-performance'});
    renderer.autoClear=false;
    const scene=new T.Scene(),set=RedlineSet(S,scene,renderer),car=RedlineCar(S);
    scene.add(car.root);const objects=RedlineObjects(S,scene,renderer);
    const center=S.vec(),offset=S.vec(),goal=S.vec(),cast=new T.Raycaster();
    const mix=(a,b,t)=>a+(b-a)*t;
    const basePosition=S.vec(),current=S.vec(),localX=S.vec(),localY=S.vec(),desired=S.vec();
    let baseAngle=1.238,basePitch=.113,baseHeight=0,baseDist=8.24,step=.15,close=0,switching=0,turn=0;
    function select(i){
      goal.set(0,0,0);
      if(reduced.matches)offset.copy(goal);
      switching=1;
      const a=[.91,.996,3.81][i];
      turn=Math.round((baseAngle-a)/(2*PI))*2*PI;
    }
    function pan(x,y){
      const h=Math.tan(cam.fov*PI/360)*2*baseDist/Math.pow(zoom,.72);
      localX.setFromMatrixColumn(cam.matrixWorld,0);localY.setFromMatrixColumn(cam.matrixWorld,1);
      goal.addScaledVector(localX,-x*h/innerHeight).addScaledVector(localY,y*h/innerHeight);
      goal.clampLength(0,lens===0?2.45:.77);
    }
    function focus(x,y,old,next){
      if(next<=1.001){goal.set(0,0,0);return}
      if(next<old){goal.multiplyScalar(Math.pow((next-1)/(old-1),.31));return}
      if(!x||!y||old===next||switching>.32)return;
      cast.setFromCamera(new T.Vector2(2*x/innerWidth-1,1-2*y/innerHeight),cam);
      const hit=cast.intersectObject(car.root,true).find(hit=>!hit.object.material.transparent);
      if(hit){
        const dest=hit.point.clone().sub(car.root.position).sub(current);
        goal.lerp(dest,clamp((1-old/next)*1.07));
      }else{
        pan((innerWidth/2-x)*(1-old/next),(innerHeight/2-y)*(1-old/next));
      }
    }
    function resize(){
      const w=max(1,stage.clientWidth),h=max(1,stage.clientHeight);
      const ratio=min(devicePixelRatio||1,1.85,Math.sqrt(2270000/(w*h)));
      const rw=Math.round(w*ratio),rh=Math.round(h*ratio);
      renderer.setSize(rw,rh,false);cam.aspect=w/h;set.resize(rw,rh);objects.resize(rw,rh);
      dirty=true;wake();
    }
    function draw(p,tm,dt){
      const a=cam.aspect,narrow=clamp((1.22-a)/.68);
      const glide=ease((p-.09)/.58),impact=ease((p-.36)/.24);
      const dolly=sin(PI*ease((p-.13)/.73));
      const spin=angle+.042*dx;
      const portrait=lens===1,inside=lens===2;
      const theta0=(portrait?.923:inside?3.81:1.238-.33*glide-.117*dolly)+turn;
      const pitch0=portrait?.075:inside?.613:.12+.048*glide+.02*dolly;
      const h0=portrait?max(.473,.359/a):inside?max(.704,.879/a):max(3.39,5.9/a)*(1+.045*glide-.09*dolly-.075*narrow);
      const dist0=portrait?.888:inside?1.05:8.24-.88*dolly;
      const bias=-.126*sin((theta0+spin)*2);
      if(portrait)desired.set(-.348,1.098,.366);
      else if(inside)desired.set(-.112,.726,-.047);
      else desired.set(-cos(theta0+spin)*bias,.887+.022*narrow+.025*dolly,sin(theta0+spin)*bias-.116*(1-glide));
      step=reduced.matches||!baseHeight||switching<.0005?1:1-exp(-dt*6.55);
      switching*=1-step;
      baseAngle=mix(baseAngle,theta0,step);basePitch=mix(basePitch,pitch0,step);
      baseHeight=mix(baseHeight,h0,step);baseDist=mix(baseDist,dist0,step);
      current.lerp(desired,step);offset.lerp(goal,reduced.matches?1:1-exp(-dt*12));
      center.copy(current).add(offset);center.y=clamp(center.y,.17,1.55);
      car.root.position.z=.403*(1-glide);center.z+=car.root.position.z;
      const theta=baseAngle+spin;
      const distance=baseDist/Math.pow(zoom,lens===0?.82:.63);
      const elev=clamp(basePitch+pitch-.021*dy,max(-.42,Math.asin(clamp((.084-center.y)/distance,-.999,0))),1.37);
      const height=baseHeight/zoom,width=height*a;
      cam.fov=2*Math.atan(height*.5/distance)*180/PI;cam.updateProjectionMatrix();
      close=ease((2.97-distance)/1.68);
      id('editorial').classList.toggle('focused',height<2.48||lens!==0);
      cam.position.set(-sin(theta)*cos(elev),sin(elev),-cos(theta)*cos(elev)).multiplyScalar(distance).add(center);
      cam.lookAt(center);
      S.sweep.value=-4.8+10*ease(p/.91);S.lamp.value=.48+.42*impact;
      car.wheels.forEach(w=>w.rotation.x=-glide*1.135);
      car.driver.head.rotation.y=.268+.315*glide+.012*sin(tm*.76);
      car.driver.head.rotation.x=-.041+.024*dolly;
      car.cockpit?.update(p,tm);
      set.update(cam,center,distance,width,height,spin,elev,dx,tm,car.root,objects.root,distance>2.45);
      set.title.visible=distance>4.7;set.title.scale.multiplyScalar(.001+.999*ease((distance-4.7)/2.8));
      objects.update(p,tm,cam,center,distance,width,height,spin,elev,narrow);
      renderer.clear();renderer.render(scene,cam);objects.finish(cam);
    }
    return {draw,resize,select,pan,focus};
  }
  function fail(error){
    stopped=true;console.error(error);id('editorial').classList.add('ready');
    id('fail').hidden=false;document.querySelector('.rail').style.display='none';stage.hidden=true;
  }
  function wake(){dirty=true;if(ready&&!frameId&&!stopped)frameId=requestAnimationFrame(loop)}
  function loop(t){
    frameId=0;
    if(stopped||notes.open||document.hidden)return;
    const dt=min(.08,max(.001,(t-(lastTime||t-16))/1000));lastTime=t;
    if(!reduced.matches)clock+=dt;
    if(playing){
      if(!started)started=t;
      if(progress>0||t-started>340)progress=clamp(progress+dt/3.4);
      if(progress>=1)playing=false;
      status();
    }
    if(!dragging){yaw+=velocity*dt;velocity*=exp(-8*dt)}
    const k=reduced.matches?1:1-exp(-dt*(dragging?36:12));
    angle+=(yaw-angle)*k;pitch+=(rise-pitch)*k;zoom+=(desiredZoom-zoom)*k;
    dx+=(mouseX-dx)*k*.51;dy+=(mouseY-dy)*k*.51;
    try{live.draw(progress,clock,dt);frame++}catch(e){fail(e);return}
    if(frame===1){id('editorial').classList.add('ready');started=0}
    if(!reduced.matches||playing||dirty||abs(angle-yaw)>.0001)frameId=requestAnimationFrame(loop);
    dirty=false;
  }
  stage.addEventListener('webglcontextlost',e=>{e.preventDefault();stopped=true;id('fail').hidden=false});
  stage.addEventListener('webglcontextrestored',()=>{stopped=false;id('fail').hidden=true;live.resize();wake()});
  window.addEventListener('resize',()=>live?.resize());
  window.addEventListener('blur',()=>release());
  document.addEventListener('visibilitychange',()=>{lastTime=performance.now();wake()});
  reduced.addEventListener('change',()=>{if(reduced.matches){mouseX=mouseY=dx=dy=0;scrub(1)}wake()});
  try{live=setup();ready=true;live.resize();status();wake()}catch(e){fail(e)}
})();
