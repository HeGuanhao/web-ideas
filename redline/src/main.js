(()=>{
  'use strict';
  const id=n=>document.getElementById(n),stage=id('stage'),slider=id('scrub'),notes=id('notes');
  const {sin,cos,PI,max,min,abs,exp}=Math;
  const clamp=(v,lo=0,hi=1)=>max(lo,min(hi,v)),ease=t=>clamp(t)**2*(3-2*clamp(t));
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const editorial=id('editorial'),wallpaper=document.documentElement.classList.contains('wallpaper');
  const host=wallpaper&&location.hash==='#wallpaper'&&window.chrome?.webview;
  let verifyFrame=false,wallProfile=1,repaint=false,wallLayout=0;
  let windowPreview=!host,wallFrame=1;
  if(wallpaper){
    const extra=host?'预览窗口中右键打开菜单。':'按 O 载入取景照片。';
    stage.setAttribute('aria-label','动态壁纸。移动鼠标改变车手视线和画面角度。点画面或按 V 选取景，空格暂停。1 整车，2 车手，3 座舱，4 破镜，5 眼神，6 车尾，7 俯视，8 手套，9 后颈，0 脚舱。'+extra);
    stage.setAttribute('aria-keyshortcuts','V Enter 1 2 3 4 5 6 7 8 9 0 L C R O Space');
    editorial.querySelector('h1').textContent='REDLINE 动态壁纸';
  }
  function place(layout){
    wallLayout=layout;
    repaint=true;
    live?.align();wake();
  }
  let suspended=false,panMode=false,shortIntro=0,wallLook=1;
  let live,stopped=false,ready=false,playing=false,progress=1;
  let angle=0,pitch=0,dx=0,dy=0,yaw=0,rise=0,zoom=1,desiredZoom=1,velocity=0;
  let dragging=false,zooming=false,points=new Map(),prevDist=0,prevX=0,prevY=0,lastMove=0,mouseX=0,mouseY=0;
  let started=0,lastTime=0,clock=0,frameId=0,frame=0,dirty=true;
  let lens=1,pan=false;
  const lenses=[...id('lenses').querySelectorAll('button')];
  let detail=0,custom=null;
  const wallPicker=wallpaper?RedlineWallPicker(stage,
    ()=>({active:custom?-1:wallFrame,enabled:ready&&windowPreview&&!stopped}),
    changeDesktop,()=>{lastTime=0;wake()}):null;
  const proof=()=>!!custom&&!wallpaper;
  function importGate(gate){
    wallPicker?.close();
    custom=gate;mouseX=mouseY=dx=dy=0;
    repaint=true;live?.align();wake();
  }
  function leaveProof(){
    editorial.classList.remove('proof');
    custom=null;dx=dy=mouseX=mouseY=0;
    lastTime=0;live?.resize();wake();
  }
  const prints=RedlinePrints({
    wallpaper,host,
    freeze(){
      if(!ready||stopped||notes.open||custom||frame===0)return false;
      release();velocity=0;
      if(playing){playing=false;started=0;status()}
      return true;
    },
    capture:()=>live.capture(),
    restore:gate=>{if(wallpaper)importGate(gate);else{playing=false;status();editorial.classList.add('proof');importGate(gate)}},
    preview:gate=>{editorial.classList.add('proof');importGate(gate)},
    resume:()=>{lastTime=0;live?.resize();wake()}
  });
  // Hero / inserts. Use hard cuts for the two interior viewpoints below the
  // windscreen, so a virtual camera never flies through the walnut dashboard.
  const inserts=RedlineShots;
  function pickInsert(i,force=false){
    const cut=force||(lens===2&&(detail!==0||i!==0))||(lens===4&&(detail===6||i===6));
    detail=i;
    const row=inserts[lens];
    const bar=id('inserts');
    bar.hidden=!row||wallpaper;
    if(row&&bar.dataset.lens!==String(lens)){
      bar.dataset.lens=String(lens);
      bar.setAttribute('aria-label',lens===0?'车身取景':lens===4?'人物细节':'座舱细节');
      bar.replaceChildren(...row.map(([name],j)=>{
        const b=document.createElement('button');
        b.type='button';b.textContent=name;b.onclick=()=>pickInsert(j);
        return b;
      }));
    }
    if(row)[...bar.children].forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
    reset();
    if(cut){angle=yaw;pitch=0;zoom=1;dx=dy=0}
    live?.select(lens,cut,row?.[i]?.[4]);
  }
  function choose(i,preserve=false,insert=0,cut=false){
    if(wallpaper)custom=null;
    const low=lens===2&&detail!==0;
    lens=i;editorial.dataset.shot=String(i);
    lenses.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.lens)===lens)));
    if(lens===3&&!preserve&&!playing){progress=RedlineTime.still;started=0}
    pickInsert(insert,low||cut);status();
  }
  // The enclosed and close-up shots cut directly. A continuous camera move
  // would cross the windscreen, the seat, or the back of the driver's head.
  function selectDesktop(i){
    repaint=true;
    const cut=[2,4,7,8,9].includes(i)||[2,4,7,8,9].includes(wallFrame)||!!custom;
    wallFrame=i;
    const [group,sub]=[[0,0],[1,0],[2,0],[3,0],[4,1],[0,2],[0,3],[4,2],[4,3],[2,2]][i];
    choose(group,true,sub,cut);
  }
  function changeDesktop(i){
    if(host)host.postMessage('frame'+((i+1)%10));
    else selectDesktop(i);
  }
  const story=wallpaper||!globalThis.RedlineStory?null:RedlineStory({
    editorial,stage,notes,reduced,wake,blocked:()=>!ready||stopped||prints.isOpen()||!!custom,
    inspect(i,j){
      release();playing=false;progress=1;started=0;
      choose(i,false,j,true);wake();
    },
    enter(){
      release();playing=false;progress=1;started=0;
      choose(1,true,0,true);wake();
    }
  });
  lenses.forEach(b=>b.onclick=()=>choose(Number(b.dataset.lens)));
  // Keep Space as the film shortcut after mouse clicks. A keyboard-focused
  // button still handles Space natively for people navigating with Tab.
  editorial.addEventListener('click',e=>{
    const button=e.target.closest('button');
    if(e.detail>0&&button===document.activeElement)button.blur();
  });
  const seated=!!globalThis.RedlineRhythm;
  const files=[seated?'driver-v2/REDLINE-V2-AtWheel.png':'00-driver.png','01-redline.png',
    seated?'driver-v2/REDLINE-V2-Window.png':'02-close-up.png','03-departure.png'];
  const captions=['01　白发、方框眼镜和两条白色袖纹固定了车手的轮廓。','02　整车定稿　·　黑色长车头、细红腰线、钢丝辐条轮。','03　近景定稿　·　眼镜保留透明镜片，让人能看见他的视线。','04　车尾定稿　·　两组圆灯和低矮的镀铬保险杠。'];
  if(seated){
    captions[0]='01　车内坐姿　·　一只手握住胡桃木方向盘，另一只手轻搭在车门上。';
    captions[2]='03　车手近景　·　银灰发丝下，黑框眼镜露出一双琥珀色的眼睛。';
  }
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
    const label=playing?'暂停':'播放';
    editorial.classList.toggle('rolling',playing);
    if(id('play').title!==label+'破镜'){
      id('play').setAttribute('aria-label',label+'破镜');id('play').title=label+'破镜';
      id('play').querySelector('svg').innerHTML=playIcons[label];
    }
    slider.value=Math.round(progress*1000);slider.style.setProperty('--p',progress*100+'%');
    slider.setAttribute('aria-valuetext',Math.round(progress*100)+'%');
    id('tc').textContent='0'+RedlineTime.elapsed(progress).toFixed(2)+' s';
    id('chapter').textContent=progress>=.999?'撞破玻璃':playing?(progress<.276?'驶近':progress<.54?'破镜':'穿过'):'继续播放';
    id('hint').textContent=matchMedia('(pointer:coarse)').matches?'拖动环视　双指缩放':panMode?'拖动平移　滚轮缩放':'拖动环视　滚轮缩放';
  }
  function reset() {
    yaw=2*PI*Math.round(angle/(PI*2));rise=0;velocity=0;desiredZoom=1;mouseX=mouseY=0;
    if(reduced.matches){angle=yaw;pitch=0;zoom=1}
    wake();
  }
  function scrub(t) {
    const begin=progress>=.999&&!playing&&t<.999;
    progress=clamp(t);playing=false;started=0;
    if(begin&&lens!==3)choose(3,true);
    shortIntro=0;status();wake();
  }
  function play(){
    if(!ready||wallpaper||stopped)return;
    if(!playing&&progress>=.999){
      progress=0;choose(3,true);shortIntro=reduced.matches?0:.51;
    }else shortIntro=0;
    playing=!playing;started=0;status();wake();
  }
  slider.oninput=()=>scrub(Number(slider.value)/1000);
  id('chapter').onclick=id('play').onclick=play;id('restore').onclick=()=>pickInsert(detail);
  function togglePan(){
    panMode=!panMode;id('pan').setAttribute('aria-pressed',String(panMode));
    editorial.classList.toggle('panning',panMode);status();
  }
  id('pan').onclick=togglePan;
  function changeZoom(scale,x,y,centre=false){
    const next=clamp(desiredZoom*scale,.68,lens===0||lens===3?16:lens===4?3.5:5.1);
    live?.focus(x,y,desiredZoom,next,centre);
    desiredZoom=next;wake();
  }
  function distance() {
    const [a,b]=[...points.values()];return Math.hypot(a.x-b.x,a.y-b.y);
  }
  stage.addEventListener('pointerdown',e=>{
    if(proof()){leaveProof();return}
    if(wallpaper||(e.button!==0&&e.button!==2)||points.size>=2)return;
    pan=panMode||e.shiftKey||e.button===2;
    stage.setPointerCapture(e.pointerId);
    points.set(e.pointerId,{x:e.clientX,y:e.clientY});velocity=0;
    prevX=e.clientX;prevY=e.clientY;lastMove=e.timeStamp;
    dragging=true;zooming=points.size===2;
    if(zooming){
      prevDist=distance();
      const [a,b]=[...points.values()];prevX=(a.x+b.x)/2;prevY=(a.y+b.y)/2;
    }
    mouseX=mouseY=0;wake();
  });
  stage.addEventListener('pointermove',e=>{
    const x=e.clientX,y=e.clientY;
    if(!points.has(e.pointerId)){
      if(!host&&e.pointerType==='mouse'&&!dragging&&!reduced.matches){mouseX=x/innerWidth*2-1;mouseY=y/innerHeight*2-1;wake()}
      return;
    }
    points.set(e.pointerId,{x,y});
    if(zooming){
      const d=distance(),[a,b]=[...points.values()];
      const cx=(a.x+b.x)/2,cy=(a.y+b.y)/2;
      live?.pan(cx-prevX,cy-prevY);prevX=cx;prevY=cy;
      if(Math.abs(d-prevDist)>.7){changeZoom(d/max(1,prevDist),cx,cy);prevDist=d}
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
  stage.onpointerleave=()=>{if(!host){mouseX=mouseY=0;wake()}};
  stage.oncontextmenu=e=>{
    e.preventDefault();
    if(host)host.postMessage('menu');
    else wallPicker?.toggle();
  };
  stage.ondblclick=e=>{if(wallpaper)return;if(zoom>1.7)pickInsert(detail);else changeZoom(lens===0||lens===3?3.75:2.06,e.clientX,e.clientY,true)};
  stage.addEventListener('wheel',e=>{
    if(wallpaper||proof())return;
    e.preventDefault();
    const d=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?innerHeight:1);
    changeZoom(exp(-clamp(d,-400,400)*(e.ctrlKey?.008:.00185)),e.clientX,e.clientY);
  },{passive:false});
  window.addEventListener('keydown',e=>{
    if(prints.isOpen())return;
    if(proof()){
      if(e.key==='Escape'||e.key==='Enter'||e.code==='Space'){e.preventDefault();leaveProof()}
      return;
    }
    if(wallpaper&&!e.repeat&&!e.ctrlKey&&!e.metaKey&&!e.altKey){
      const k=e.key.toLowerCase();
      if(!windowPreview)return;
      if(k==='v'||(e.key==='Enter'&&!wallPicker.isOpen())){
        e.preventDefault();wallPicker.toggle();return
      }
      if(/^[0-9]$/.test(k)){
        e.preventDefault();wallPicker.close();changeDesktop((Number(k)+9)%10);return
      }
      if(wallPicker.isOpen())return;
      if(host&&k==='o'){e.preventDefault();host.postMessage('openPhoto')}
      if(k==='l'||k==='r'||k==='c'){
        if(host)host.postMessage(k==='l'?'left':k==='r'?'right':'center');
        else place(k==='l'?1:k==='r'?-1:0);
      }
      if(e.code==='Space'){
        e.preventDefault();
        if(host)host.postMessage('pause');
        else{suspended=!suspended;lastTime=0;wake()}
      }
    }
    if(wallpaper||notes.open||!ready||e.ctrlKey||e.metaKey||e.altKey)return;
    if(story?.key(e)){e.preventDefault();wake();return}
    if(story?.active)return;
    if(e.target===slider&&['Home','End','ArrowLeft','ArrowRight','ArrowDown','ArrowUp'].includes(e.key))return;
    if(e.code==='Space'&&!e.target.closest('button')){e.preventDefault();if(!e.repeat)play();return}
    switch(e.key){
      case 'ArrowLeft':yaw-=.21;break;
      case 'ArrowRight':yaw+=.21;break;
      case 'ArrowDown':rise=clamp(rise-.08,-.76,1.18);break;
      case 'ArrowUp':rise=clamp(rise+.08,-.76,1.18);break;
      case 'Escape':if(editorial.classList.contains('clean')){editorial.classList.remove('clean');break}
        playing=false;progress=1;choose(1);break;
      case '0':case '1':choose(0);break;
      case '4':choose(3);break;case '5':choose(4);break;
      case 'r':case 'R':pickInsert(detail);break;
      case 's':case 'S':if(!e.repeat)prints.shoot();break;
      case 'h':case 'H':editorial.classList.toggle('clean');break;
      case 'p':case 'P':togglePan();break;
      case '2':choose(1);break;case '3':choose(2);break;
      case 'Home':scrub(0);break;case 'End':scrub(1);break;
      case '=':case '+':changeZoom(1.16,innerWidth/2,innerHeight/2);break;
      case '-':changeZoom(1/1.16,innerWidth/2,innerHeight/2);break;
      default:return;
    }
    e.preventDefault();wake();
  });
  async function setup(){
    const unpack=RedlineUnpack();
    const T=window.THREE,cam=new T.PerspectiveCamera(32,1,.018,100);
    const renderer=new T.WebGLRenderer({canvas:stage,antialias:false,alpha:false,powerPreference:'high-performance'});
    renderer.autoClear=false;
    const atelier=RedlineAtelier(T,renderer),S=RedlineStudio(T,atelier);
    const scene=new T.Scene(),set=RedlineSet(S,scene,renderer);
    await unpack;
    const car=RedlineCar(S),attention=RedlineAttention();
    const studies=car.driver.cameras;
    if(studies)Object.assign(inserts,studies.inserts);
    const eye=car.driver.eye??{x:-.37,y:1.145,z:.351};
    scene.add(car.root);
    const objects=wallpaper?RedlineTableau(S):RedlineObjects(S);
    story?.readyScene(objects);
    const impactPoint=new T.Vector2(.5,.391);
    const shadows=atelier.mount(car.root,car.driver),develop=RedlineDevelop(S,renderer,objects,wallpaper);
    await atelier.ready;
    const center=S.vec(),offset=S.vec(),goal=S.vec();
    const mix=(a,b,t)=>a+(b-a)*t;
    const current=S.vec(),localX=S.vec(),localY=S.vec(),desired=S.vec();
    let baseAngle=1.238,basePitch=.113,baseHeight=0,baseDist=8.24,step=.15,bank=0,switching=0,turn=0,shift=0;
    function select(i,cut,azimuth){
      car.driver.cue?.(i,detail);
      goal.set(0,0,0);pickTime=-1000;
      if(cut||reduced.matches)offset.copy(goal);
      switching=cut?0:1;
      const a=azimuth??[1.037,1.34,3.877,.58,1.265][i];
      turn=Math.round((baseAngle-a)/(2*PI))*2*PI;
    }
    // The two enclosed inserts use a shorter dolly and a stronger optical
    // zoom. Pulling back must not carry the camera back into the driver's leg.
    function dollyPower(){return lens===2&&detail?(detail===2?.12:.28):lens===0||lens===3?.812:.653}
    function pan(x,y){
      const h=baseHeight/zoom;
      localX.setFromMatrixColumn(cam.matrixWorld,0);localY.setFromMatrixColumn(cam.matrixWorld,1);
      goal.addScaledVector(localX,-x*h/innerHeight).addScaledVector(localY,y*h/innerHeight);
      goal.clampLength(0,lens===0||lens===3?2.95:2.76);
    }
    const selected=S.vec(),cached=S.vec(),axis=S.vec();
    let pickTime=-1000,hitX=0,hitY=0,hit=false;
    function focus(x,y,old,next,centre){
      if(x==null||y==null||old===next||switching>.32)return;
      if(!centre&&next<old){
        // Undo a magnified detail gracefully and recover the base composition.
        if(old>1)goal.multiplyScalar(Math.pow(clamp((next-1)/(old-1)),.42));
        return;
      }
      const u=x/innerWidth,v=1-y/innerHeight,now=performance.now();
      // One synchronous 1-pixel read per gesture, not per wheel delta.
      if(centre||now-pickTime>205||Math.hypot(hitX-x,hitY-y)>13){
        hitX=x;hitY=y;
        hit=develop.point(u,v,cached);
        if(hit){
          cached.sub(car.root.position);
          hit=abs(cached.x)<1.085&&abs(cached.z)<2.52&&cached.y>-.025&&cached.y<1.462;
        }
      }
      pickTime=now;
      if(!hit){
        pan((innerWidth/2-x)*(1-old/next),(innerHeight/2-y)*(1-old/next));
        return;
      }
      selected.copy(cached).sub(current);
      if(centre)goal.copy(selected);
      else{
        // Dolly distance and field of view both change. Preserve the projected
        // point exactly at the pointer even on the near side of the cabin.
        axis.setFromMatrixColumn(cam.matrixWorld,2);
        const depth=axis.dot(selected)-axis.dot(goal);
        const power=dollyPower();
        const d0=baseDist/Math.pow(old,power),d1=baseDist/Math.pow(next,power);
        const ratio=old/next;
        const remain=ratio/max(.001,1-depth/d0+ratio*depth/d1);
        goal.lerp(selected,clamp(1-remain));
      }
      goal.clampLength(0,lens===0||lens===3?2.95:2.76);
    }
    function resize(){
      pickTime=-1000;
      const w=max(1,stage.clientWidth),h=max(1,stage.clientHeight);
      const budget=wallpaper?[1200000,2750000,8847360][wallProfile]:2810000;
      const upper=wallpaper&&wallProfile===2?4:1.98;
      const limit=renderer.capabilities.maxTextureSize;
      // Supersample small 1x windows without exceeding the profile's pixel
      // budget. Economy keeps a 1x display at or below native resolution.
      const density=wallpaper?[1,1.42,2][wallProfile]:1.23;
      const ratio=min(max(devicePixelRatio||1,density),upper,Math.sqrt(budget/(w*h)),limit/max(w,h));
      const rw=Math.round(w*ratio),rh=Math.round(h*ratio);
      renderer.setSize(rw,rh,false);cam.aspect=w/h;set.resize(rw,rh);objects.resize(rw,rh);develop.resize(rw,rh,wallProfile);
      car.driver.resize?.(rw,rh);
      dirty=true;repaint=true;wake();
    }
    let lastView;
    async function capture(){
      const view=lastView;
      const visible=set.title.visible;
      set.title.visible=false;
      let file;
      try{file=develop.photo(scene,cam,view.height)}
      finally{
        set.title.visible=visible;
        develop.frame(scene,cam,view.height);
      }
      return {file:await RedlinePostcard.stamp(await file,view)};
    }
    function draw(p,tm,dt){
      const a=cam.aspect,narrow=clamp((1.22-a)/.68);
      const take=story?.active&&!custom?story.frame(a,objects.travel):null;
      if(take)p=take.p;
      const movie=lens===3,portrait=lens===1,inside=lens===2,macro=lens===4;
      const desktop=wallpaper||!!custom;
      const whole=lens===0,held=custom?custom.time<1:wallpaper&&movie;
      if(custom)p=custom.time;
      else if(held)p=RedlineTime.still;
      if(held&&wallpaper)objects.prime();
      const dolly=ease((p-.49)/.51),jolt=Math.exp(-(((p-.322)/.087)**2));
      const handheld=movie&&!held&&!reduced.matches?jolt:0;
      // Keep the cursor arc tight at high magnification, particularly for
      // an eye or a glove photographed from inside the car.
      const tight=wallpaper&&detail&&(inside||macro);
      const depthOfView=custom?.height??(tight?inserts[lens][detail][7]:1);
      const parallax=clamp(.18+depthOfView*.96,.24,1);
      const spin=take?0:custom?-.053*wallLook*dx*parallax:angle+(wallpaper?-.053*wallLook*parallax:.041)*dx;
      // The windshield pillar must fall to the left of the hand on the rim.
      const hero=studies?.pick(false,narrow,a,wallpaper);
      const heroAngle=hero?.theta??mix(wallpaper?1.391:1.354,1.175,narrow);
      const heroPitch=hero?.pitch??mix(.054,.069,narrow);
      const heroHeight=hero?.height??(wallpaper?max(.796,.489/a):max(.854,.507/a));
      const heroBank=hero?.roll??mix(-.051,-.021,narrow);
      const portraitY=hero?.y??mix(wallpaper?.941:.922,.941,narrow);
      const portraitZ=hero?.z??mix(.226,.324,narrow);
      let theta0,pitch0,h0,dist0,roll0;
      const insert=detail&&inserts[lens]?.[detail];
      if(take){
        theta0=take.theta;pitch0=take.pitch;h0=take.height;dist0=take.distance;roll0=take.roll;
        desired.set(take.x,take.y,take.z);
      }else if(whole){
        theta0=insert?insert[4]:1.037;
        pitch0=insert?insert[5]:.061;
        dist0=insert?insert[6]:8.65;roll0=0;
        const fit=RedlineFrame.fit(theta0+angle,clamp(pitch0+pitch,-.085,1.422),dist0,a,wallpaper);
        const hold=baseHeight>0&&switching<.0005&&(abs(zoom-1)>.001||goal.lengthSq()>1.e-7);
        if(hold){
          // A user-selected focus takes precedence over automatic fitting.
          desired.copy(current);h0=baseHeight/(wallpaper&&wallLayout?1+.21*(1-.7*narrow):1);
        }else{
          desired.set(fit.x,fit.y,fit.z);
          h0=fit.h;
        }
      }else if(insert){
        const [,x,y,z,az,el,d,h,w,roll]=insert;
        theta0=az;pitch0=el;h0=max(h,w/a);dist0=d;roll0=roll;desired.set(x,y,z);
        if(wallpaper&&macro&&detail===2)theta0-=.42;
      }else if(portrait||macro){
        theta0=macro?1.258:heroAngle;
        pitch0=macro?-.029:heroPitch;
        h0=macro?max(.456,.362/a):heroHeight;
        dist0=macro?1.699:2.73;
        roll0=macro?-.048:heroBank;
        if(macro)desired.set(-.322-.042*narrow,1.089,.304+.093*narrow);
        else desired.set(-.322-.047*narrow,portraitY,portraitZ);
      }else if(inside){
        theta0=3.877;pitch0=.702;h0=max(.946,1.033/a);dist0=1.537;roll0=-.012;
        desired.set(-.097,.664,.082);

      }else{
        const slide=ease((p+.033)/.88),settle=RedlineTime.settle(p);
        const orbit=mix(.197+1.078*slide,heroAngle,dolly);
        theta0=orbit+handheld*.008*sin(p*168.);
        pitch0=mix(.036+.105*slide,heroPitch,dolly)+.012*handheld*cos(p*220.);
        const h=max(2.675+.508*slide, (3.224+1.942*slide)/a);
        h0=mix(h,heroHeight,dolly)*(1+.044*settle);
        dist0=mix(6.728-1.073*slide,2.73,dolly);
        roll0=mix(-.029-.045*slide,heroBank,dolly)+.006*handheld*sin(p*194.);
        desired.set((hero?.x??(-.322-.047*narrow))*dolly,mix(.814,portraitY,dolly)+.003*handheld*sin(p*176.),
          mix(-.615-.115*slide,portraitZ,dolly)+.193*settle);
      }
      let frameShift=take?.shift??0;
      if(wallpaper&&wallLayout){
        // An off-axis gate keeps the pillar on the same side of the hand
        // and preserves parallax. Scale the margin down on tall monitors.
        const room=1.-.7*narrow;
        const margin=whole||held?.21:macro?.081:.116;
        h0*=1+margin*room;
        frameShift=room*(whole||held?.084:macro?.116:.143)*(wallLayout>0?.79:-1);
      }
      if(!take&&studies&&!insert&&(portrait||macro)){
        const shot=studies.pick(macro,narrow,a,wallpaper);
        theta0=shot.theta;pitch0=shot.pitch;h0=shot.height*(wallLayout&&wallpaper?1.135:1);
        dist0=shot.distance;roll0=shot.roll;
        desired.set(shot.x,shot.y,shot.z);
      }
      theta0+=turn;
      step=take||suspended||reduced.matches||!baseHeight||switching<.0005?1:1-exp(-dt*(movie?9.93:7.32));
      switching*=1-step;
      baseAngle=mix(baseAngle,theta0,step);basePitch=mix(basePitch,pitch0,step);
      baseHeight=mix(baseHeight,h0,step);baseDist=mix(baseDist,dist0,step);
      bank=mix(bank,roll0,step);shift=mix(shift,frameShift,step);
      current.lerp(desired,step);offset.lerp(goal,reduced.matches?1:1-exp(-dt*12));
      center.copy(current).add(offset);center.y=clamp(center.y,.051,1.625);
      car.root.position.z=take?take.road:objects.travel*(1-p);center.z+=car.root.position.z;
      const theta=(custom?custom.az:baseAngle)+spin;
      const distance=custom?custom.distance:baseDist/Math.pow(zoom,dollyPower());
      if(custom)center.set(custom.x,custom.y,custom.z+car.root.position.z);
      const pitchAngle=custom?custom.el:basePitch+pitch;
      const elev=clamp(pitchAngle-(take?0:desktop?-.024*wallLook*parallax:.024)*dy,max(-.69,Math.asin(clamp((.084-center.y)/distance,-.999,0))),1.422);
      const height=custom?RedlinePostcard.conform(custom,a)*(wallLayout?1+.13*(1-.7*narrow):1):baseHeight/zoom;
      const width=height*a;
      // A focus gate lets one inspect the pedals from inside the knee space
      // and keeps the chrome windscreen rail behind the seat camera.
      cam.near=custom?custom.near:inside&&detail?distance*[0,.24,.456,.23][detail]:distance<.48?.005:.018;
      cam.fov=2*Math.atan(height*.5/distance)*180/PI;cam.updateProjectionMatrix();
      if(shift){
        cam.projectionMatrix.elements[8]-=2*shift;
        cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
      }
      if(take)impactPoint.set(.5,.5-.129/Math.max(.89,Math.max(.987,1.835*(1.-.192*take.narrow)/a)));
      cam.userData.contact=take?impactPoint:null;
      cam.position.set(-sin(theta)*cos(elev),sin(elev),-cos(theta)*cos(elev)).multiplyScalar(distance).add(center);
      cam.lookAt(center);cam.rotateZ(custom?custom.roll:bank);
      if(studies)cam.userData.portrait=take?take.inside>.56?
        studies.focus(cam,center,distance,height,true,take.sight>.63||take.hand>.63,take.hand>.42?2:0,car.root.position):null:
        studies.focus(cam,center,distance,height,portrait,macro,detail,car.root.position);
      if(!desktop)lastView={az:((theta%(2*PI))+2*PI)%(2*PI),el:elev,roll:bank,distance,height,aspect:a,
        near:cam.near,x:center.x,y:center.y,z:center.z-car.root.position.z,time:p};
      S.sweep.value=take?take.road-5.3+10.6*ease((take.t-.016)/.493):-4.8+10*ease(p/.91);
      S.lamp.value=take ? .72+.28*ease(take.t/.114):.54+.36*ease((p-.13)/.17);
      car.wheels.forEach(w=>w.rotation.x=car.root.position.z/.356);
      car.cockpit.update(p,tm);
      atelier.rig.carOffset.value.copy(car.root.position);
      const ambient=!take&&(held||p===1)&&!playing&&!reduced.matches;
      // Resolve the real camera position after pan, focus and zoom. Preserve
      // the authored glass shot, saved stills and the wallpaper's cursor response.
      const observer=attention.sample(cam.position.x-eye.x,cam.position.y-eye.y,
        cam.position.z-car.root.position.z-eye.z,dt,ambient&&!desktop&&p===1);
      car.driver.update(p,tm,dx,dy,reduced.matches?0:wallLook,desktop,ambient,dt,mouseX,mouseY,
                        ambient&&!desktop&&p===1?observer:null,take,cam.position);
      objects.update(p,tm,cam,center,distance,width,height,spin,elev,narrow,held&&!reduced.matches);
      shadows.draw();
      set.update(cam,center,distance,width,height,spin,elev,desktop?dx*wallLook:dx,tm,car.root,objects.root,
                 distance>3.1||elev>.23||height>1.11,theta,take);
      if(!take){
        set.title.visible=whole&&!desktop&&height>1.52&&distance>4.53;
        set.title.scale.multiplyScalar(.001+.999*ease((distance-4.49)/2.81));
      }
      editorial.classList.toggle('focused',!set.title.visible);
      car.trim.reflect(renderer,scene,cam,set);
      develop.frame(scene,cam,height);
    }
    return {draw,resize,select,pan,focus,capture,align:()=>{switching=1},invalidate:()=>{shadows.invalidate();set.invalidate()},performing:()=>car.driver.performing?.()||false,moving:()=>switching>.0001||offset.distanceToSquared(goal)>1e-10};
  }
  function showStill(){
    const im=id('backup');
    if(!im.getAttribute('src'))im.src=seated?'art/driver-v2/window.webp':'blender/review/live/poster-12.webp';
    id('fail').hidden=false;
  }
  function fail(error){
    stopped=true;console.error(error);if(host)host.postMessage('failed');id('editorial').classList.add('ready');
    if(story?.active)story.exit(1);
    showStill();document.querySelector('.rail').style.display='none';stage.hidden=true;
  }
  function wake(){dirty=true;if(ready&&!frameId&&!stopped&&(!suspended||repaint))frameId=requestAnimationFrame(loop)}
  function loop(t){
    frameId=0;
    if(stopped||prints.isOpen()||notes.open||wallPicker?.isOpen()||(document.hidden&&!host)||(suspended&&!repaint))return;
    const passive=!dirty&&!story?.moving&&!playing&&!dragging&&!live.moving()&&Math.abs(dx-mouseX)+Math.abs(dy-mouseY)<.002
      &&abs(angle-yaw)<.0001&&abs(pitch-rise)<.0001&&abs(zoom-desiredZoom)<.0001;
    // The camera may be still while the performer moves. Only throttle
    // between gestures, never mid-blink or halfway through an arpeggio.
    const portrait=!story?.active&&lens===4&&!!globalThis.RedlineRhythm;
    const acting=!reduced.matches&&(portrait||live.performing());
    const spacing=wallpaper?(wallProfile===0?48:31):passive&&!acting?32:0;
    if(lastTime&&t-lastTime<spacing){frameId=requestAnimationFrame(loop);return}
    const dt=suspended?0:min(.098,max(.001,(t-(lastTime||t-16))/1000));lastTime=t;
    if(!reduced.matches)clock+=dt;
    story?.tick(dt);
    if(playing){
      if(!started)started=t;
      if(progress>0||t-started>shortIntro*1000){
        progress=RedlineTime.frame(RedlineTime.elapsed(progress)+dt);
      }
      if(progress>=1){
        playing=false;
        if(lens===3){lens=1;editorial.dataset.shot='1';lenses.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.lens)===lens)))}
      }
      status();
    }
    if(!dragging){yaw+=velocity*dt;velocity*=exp(-8*dt)}
    const k=reduced.matches?1:1-exp(-dt*(dragging?36:12));
    angle+=(yaw-angle)*k;pitch+=(rise-pitch)*k;zoom=1/((1-k)/zoom+k/desiredZoom);
    const follow=1-exp(-dt*(wallpaper?5.83:7.05));
    dx+=(mouseX-dx)*follow;dy+=(mouseY-dy)*follow;
    try{live.draw(progress,clock,dt);frame++}catch(e){fail(e);return}
    if(frame===1){editorial.classList.add('ready');started=0;if(host)host.postMessage('ready')}
    if(host&&verifyFrame){host.postMessage(custom?'photoDrawn':'drawn');verifyFrame=false}
    repaint=false;
    if(suspended){dirty=false;return}
    if((progress===1||custom)&&!reduced.matches||story?.moving||playing||dirty||abs(angle-yaw)>.0001||abs(pitch-rise)>.0001||abs(zoom-desiredZoom)>.0001||abs(velocity)>.0001||live.moving()||abs(mouseX-dx)>.001||abs(mouseY-dy)>.001)frameId=requestAnimationFrame(loop);
    dirty=false;
  }
  stage.addEventListener('webglcontextlost',e=>{e.preventDefault();stopped=true;showStill()});
  stage.addEventListener('webglcontextrestored',()=>{stopped=false;id('fail').hidden=true;live.invalidate();live.resize();wake()});
  window.addEventListener('resize',()=>live?.resize());
  window.addEventListener('blur',()=>release());
  document.addEventListener('visibilitychange',()=>{lastTime=performance.now();wake()});
  reduced.addEventListener('change',()=>{if(reduced.matches){mouseX=mouseY=dx=dy=0;scrub(1)}wake()});
  if(host){
    host.addEventListener('message',ev=>{
      const d=ev.data;
      if(!d||typeof d!=='object')return;
      if(typeof d.preview==='boolean')windowPreview=d.preview;
      if(d.verifyFrame===true)verifyFrame=true;
      if([0,1,2].includes(d.profile)&&wallProfile!==d.profile){
        wallProfile=d.profile;live?.resize();
      }
      if(Number.isInteger(d.frame)&&d.frame>=0&&d.frame<10){wallPicker.close();selectDesktop(d.frame)}
      if([-1,0,1].includes(d.layout)&&d.layout!==wallLayout)place(d.layout);
      if(typeof d.take==='string'){
        const gate=RedlinePostcard.parse(d.take);
        if(gate)importGate(gate);
        else if(d.take)host.postMessage('invalid');
        else importGate(null);
      }
      if(Number.isFinite(d.strength)){
        const next=clamp(d.strength,0,1.24);
        if(wallLook!==next){wallLook=next;repaint=true}
      }
      if(Number.isFinite(d.x)&&Number.isFinite(d.y)&&!reduced.matches){
        mouseX=clamp(d.x,-1,1);mouseY=clamp(d.y,-1,1);
      }
      if(typeof d.paused==='boolean'&&suspended!==d.paused){suspended=d.paused;lastTime=0}
      wake();
    });
  }
  setup().then(result=>{live=result;ready=true;live.resize();if(!custom)choose(lens,true,detail);status();wake()}).catch(fail);
})();
