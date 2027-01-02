// REDLINE — one spatial timeline. Scroll position, the seek control, and
// explicit playback sample the same camera, wheel distance and fracture age.
globalThis.RedlineCut=(()=>{
  'use strict';
  const {min,max,sin,cos,exp,hypot,atan2}=Math;
  const clamp=t=>max(0,min(1,t));
  const ease=t=>clamp(t)**2*(3-2*clamp(t));
  const ramp=(a,b,t)=>ease((t-a)/(b-a));
  const mix=(a,b,x)=>a+(b-a)*x;
  const duration=19.2;
  const impact=.232;
  const marks=[0,impact,.497,.806,1];
  // Shape-preserving cubic interpolation. A near-hold at contact gives
  // cracks time to travel right up to the edges before the camera trucks.
  function spline(rows){
    const slopes=rows.map((r,i)=>r.map((v,j)=>{
      if(!j)return 0;
      const left=rows[i-1],right=rows[i+1];
      const a=left?(v-left[j])/(r[0]-left[0]):0;
      const b=right?(right[j]-v)/(right[0]-r[0]):0;
      return a*b<=0?0:2*a*b/(a+b);
    }));
    return t=>{
      let i=0;
      while(i+2<rows.length&&t>rows[i+1][0])i++;
      const a=rows[i],b=rows[i+1],h=b[0]-a[0],s=clamp((t-a[0])/h),q=s*s*(3-2*s);
      return a.slice(1).map((v,j)=>mix(v,b[j+1],q)+h*s*(1-s)*((1-s)*slopes[i][j+1]-s*slopes[i+1][j+1]));
    };
  }
  // The glass solver uses constant travel near contact. Keep that clock
  // separate from the lens and from the car's longer run up and run out.
  const track=spline([[0,0],[.091,.062],[.177,.181],[impact,.276],[.267,.308],
    [.306,.375],[.382,.55],[.446,.737],[.497,.943],[.521,1],[1,1]]);
  // t, relative target x y z; angle, pitch, distance, height, min width,
  // roll about lens, horizontal gate shift. All distances in metres.
  const gate=spline([
    [0,     0,.933,-.012,.873,.089,8.67,3.068,5.57,-.018,.031],
    [.061,  0,.856,-.041,.73,.098,8.42,2.771,5.77,-.027,.078],
    [.115,  0,.778,-.17,.372,.102,7.783,2.545,5.055,-.018,.146],
    [.158,  0,.746,-.518,.237,.099,6.673,2.257,4.413,-.017,.142],
    [.204,  0,.653,-1.438,.118,.062,5.282,1.642,2.829,-.008,.037],
    [impact,0,.572,-1.913,.053,.038,4.175,.987,1.835,-.006,.0],
    [.271,  0,.579,-2.014,.059,.038,4.126,.912,1.727,-.005,.0],
    [.305,  0,.643,-1.891,.138,.061,4.351,1.186,2.069,-.033,.0],
    [.349,  0,.691,-1.115,.481,.084,5.244,2.097,3.872,-.063,-.038],
    [.391,  0,.793,-.574,.848,.098,6.521,2.876,5.317,-.049,-.076],
    [.435,  0,.831,-.287,1.09,.126,6.852,3.158,5.882,-.026,-.081],
    [.467,  0,.85,-.116,1.16,.124,6.153,2.71,5.356,-.014,-.032],
    [.511,-.363,.939,.228,1.24,.055,2.91,.907,.659,-.043,0.],
    [.535,-.391,.946,.251,1.294,.053,2.73,.802,.54,-.039,0.],
    [.556,-.793,.844,.184,1.758,.362,1.16,.358,.394,-.024,-.064],
    [.595,-.818,.823,.142,1.448,.297,.949,.251,.336,-.037,-.117],
    [.631,-.813,.822,.148,1.234,.244,.953,.262,.341,-.04,-.122],
    [.653,-.392,1.154,.449,.947,.009,1.524,.383,.382,-.052,.109],
    [.718,-.406,1.177,.428,.996,.033,1.635,.334,.294,-.04,.121],
    [.763,-.411,1.154,.423,1.068,.026,1.755,.414,.353,-.038,.098],
    [.798,-.409,.971,.28,1.341,.052,2.86,.837,.549,-.043,.0],
    [.826,-.098,.794,.153,1.778,.105,6.73,2.56,5.334,-.019,0.],
    [.864,0,.809,.093,2.463,.108,7.835,2.864,5.582,-.018,.008],
    [.889,0,.808,.078,2.658,.083,8.167,2.827,5.114,-.014,.046],
    [1,0,.808,.078,2.658,.083,8.167,2.827,5.114,-.014,.046]
  ]);
  function sample(time,aspect,travel=5.73,quiet=false){
    const t=clamp(time);
    const narrow=ramp(1.295,.672,aspect);
    const [p]=track(t);
    const [x,y,z,a,el,d,h,w,b,s]=gate(t);
    const inside=ramp(.479,.523,t)*(1-ramp(.795,.832,t));
    const sight=ramp(.639,.658,t)*(1-ramp(.764,.803,t));
    const hand=ramp(.535,.558,t)*(1-ramp(.631,.649,t));
    const face=t>.64;
    const pose=inside*(1.-hand);
    const rise=ramp(.188,impact,t);
    const advance=5.96*(1.-rise)*(1.-t/impact)**2;
    const exit=clamp((t-.868)/.132);
    const run=exit*exit*(12.7+19.2*exit);
    const road=travel*(1.-p)+advance-run;
    const shock=quiet?0:exp(-(((t-.25)/.026)**2));
    // On departure the camera is planted by the road. The distance and
    // framing derive from the vehicle position, not from shrinking the car.
    const fore=-d*cos(a)*cos(el)+run;
    const side=d*sin(a)*cos(el);
    const dist=run>0?hypot(fore,side,d*sin(el)):d;
    const pitch=run>0?atan2(d*sin(el),hypot(fore,side)):el;
    const theta=run>0?Math.PI-atan2(side,fore):a;
    const exitShift=exit>0?-.361*(1.-1./(1.+.187*run)):0.;
    const end=ramp(.951,.998,t);
    const cover=ramp(.026,.096,t);
    const az=theta+.006*shock*sin(t*578.)-.258*narrow*(1.-ramp(0,.158,t));
    const shift=s*(1.-.91*narrow)+exitShift*(1.-.43*narrow)
              +narrow*(.056*(1.-ramp(.11,.207,t))-.054*ramp(.806,.86,t));
    const phoneLift=narrow*(-.062*(1.-ramp(0,.156,t))-.105*ramp(.058,.127,t)*(1.-ramp(.15,.21,t))
              +.024*ramp(.553,.588,t)*(1.-ramp(.62,.64,t)));
    const compress=.185*(1.-ramp(0,.16,t))+.297*ramp(.034,.125,t)*(1-ramp(.12,.174,t))
      +.192*ramp(.173,.233,t)*(1.-ramp(.288,.342,t))+.10*ramp(.304,.405,t)*(1.-ramp(.463,.501,t))
      +.159*ramp(.817,.866,t);
    const minWidth=w*(1.-narrow*compress);
    const height=max(h,minWidth/aspect)*dist/d;
    const speed=(.92*ramp(.012,.202,t)*(1-ramp(.231,.286,t))+.753*ramp(.288,.39,t)*(1-ramp(.445,.524,t))+
      ramp(.805,.94,t))*(quiet?0:1);
    // The gesture starts just before the cut to the hand.
    return {t,p,road,travel,inside,hand,sight,pose,face,run,end,cover,speed,narrow,
      x,y:y+phoneLift,z,theta:az,pitch:pitch+shock*.003*cos(529.*t),distance:dist,
      roll:b+shock*.009*sin(517.*t),shift,height,
      gesture:(t-.533)*22.6,shock,quiet};
  }
  return {duration,impact,marks,sample};
})();


// Local wheel and touch input belong to the film only. The free camera keeps
// native orbit/dolly controls and can be revisited at any point in the film.
globalThis.RedlineStory=function(options){
  'use strict';
  const {editorial,stage,notes,reduced,wake,inspect,enter,blocked}=options;
  const {min,max,abs,exp}=Math;
  const {duration,marks}=RedlineCut;
  let active=location.hash!=='#look'&&!reduced.matches;
  let value=0,target=0,playing=false,from=0,stepTime=0,pointer=null,origin=0;
  let animation=0,jump=0,post=0,part=-1,ready=false;
  const clamp=t=>max(0,min(1,t));
  const smooth=(a,b,x)=>{const k=clamp((x-a)/(b-a));return k*k*(3.-2.*k)};
  const id=s=>document.getElementById(s);
  const box=document.createElement('div');
  box.id='picture';
  box.innerHTML=`
    <section id="filmBody" aria-label="破镜，滚动短片">
      <div id="scrim"></div>
      <div id="panels" aria-hidden="true">
        <div class="caption arrive">
          <small>01 &nbsp; / &nbsp; ROADSTER</small>
          <h2>双座敞篷</h2>
          <p>车长 4,665 mm <em></em> 轴距 2,710 mm</p>
        </div>
        <div class="caption collision">
          <small>02 &nbsp; / &nbsp; IMPACT</small>
          <h2>破镜</h2>
          <p><b id="pieces"></b> 块玻璃 <em></em> <b id="chips"></b> 枚飞屑</p>
        </div>
        <div class="caption rhythm">
          <small>03 &nbsp; / &nbsp; DETAIL</small>
          <h2>指尖轻叩</h2>
          <p>黑色皮手套 <em></em> 手背三道缝线</p>
        </div>
        <div class="caption look">
          <small>03 &nbsp; / &nbsp; DRIVER</small>
          <h2>回眸</h2>
          <p>银灰发丝 <em></em> 琥珀色眼睛</p>
        </div>
        <div class="caption rear">
          <small>04 &nbsp; / &nbsp; DEPARTURE</small>
          <h2>驶离</h2>
          <p>双圆尾灯 <em></em> 镀铬尾杠</p>
        </div>
      </div>
      <div id="endCard">
        <div class="endMark" aria-hidden="true"></div>
        <div><button id="again"><svg viewBox="0 0 24 24"><path d="M4 10a8 8 0 1 1 1.3 7M4 4v6h6"/></svg>重播短片</button>
        <button id="inspectEnd">自由取景<svg viewBox="0 0 24 24"><path d="M5 19 19 5M5 5h14v14"/></svg></button></div>
      </div>
      <div id="cues">
        <span class="prompt"><svg viewBox="0 0 19 28"><rect x="2" y="1" width="15" height="25" rx="7.5"/><path d="M9.5 7v5"/></svg><span>滚动推进</span></span>
        <button id="transport" title="播放短片 · 空格" aria-label="播放短片" aria-keyshortcuts="Space">
          <svg class="run" viewBox="0 0 24 24"><path d="M7 4 20 12 7 20Z" fill="currentColor" stroke="none"/></svg>
          <svg class="stop" viewBox="0 0 24 24"><path d="M8 5v14M16 5v14" stroke-width="3"/></svg>
        </button>
        <nav id="chapters" aria-label="短片章节">
          <button><i>01</i>驶来</button><button><i>02</i>破镜</button>
          <button><i>03</i>回眸</button><button><i>04</i>驶离</button>
        </nav>
        <div class="track">
          <div class="trackBar"><span></span></div>
          <input id="spool" type="range" min="0" max="10000" value="0" aria-label="短片进度">
        </div>
        <output id="clockFace" for="spool">00.0</output>
      </div>
    </section>`;
  editorial.appendChild(box);
  box.querySelector('.endMark').appendChild(editorial.querySelector('.brand').cloneNode(true));
  const button=document.createElement('button');
  button.id='mode';
  button.innerHTML=`<span>自由取景</span><svg viewBox="0 0 24 24"><path d="M5 19 19 5M5 5h14v14"/></svg>`;
  button.setAttribute('aria-keyshortcuts','F');
  const menu=editorial.querySelector('.lookControls')||id('open').parentElement;
  menu.insertBefore(button,id('open'));
  const lab=document.createElement('div');
  lab.className='movieLabel';lab.innerHTML='<strong>破镜</strong><span>SCROLL FILM</span>';
  editorial.querySelector('.edition').appendChild(lab);
  const prompts=box.querySelector('.prompt span');
  const spans=[...box.querySelectorAll('.caption')];
  const chapters=[...id('chapters').querySelectorAll('button')];
  const buttons=[0,.267,.703,.88];
  const transport=id('transport'),endCard=id('endCard'),slider=id('spool');
  const clock=id('clockFace');
  const stageDesc=stage.getAttribute('aria-label');
  const stageKeys=stage.getAttribute('aria-keyshortcuts');
  const titles=['驶来','破镜','回眸','驶离'];
  const scrollTip=()=>matchMedia('(pointer:coarse)').matches?'上滑推进':'滚动推进';
  const pad=n=>n.toFixed(1).padStart(4,'0');
  function caption(node,n,gate){
    const a=smooth(gate[0],gate[1],n),b=smooth(gate[2],gate[3],n);
    node.style.opacity=String(a-b);
    node.style.transform='translate3d(0,'+((1-a-b)*23).toFixed(2)+'px,0)';
    node.style.visibility=b===1||a===0?'hidden':'visible';
    node.style.setProperty('--p',a+'');
  }
  let last=-1;
  function paint(force=false){
    if(!force&&last===value)return;
    last=value;
    const n=value;
    const i=n<marks[1]?0:n<marks[2]?1:n<marks[3]?2:3;
    if(i!==part||force){
      part=i;
      for(let j=0;j<chapters.length;j++){
        if(i===j)chapters[j].setAttribute('aria-current','step');
        else chapters[j].removeAttribute('aria-current');
      }
      editorial.dataset.act=String(i);
    }
    const x=smooth(.966,.999,n);
    endCard.style.opacity=String(x);
    endCard.style.transform='translateY('+((1-x)*28).toFixed(1)+'px)';
    endCard.inert=x<.74;
    const finish=n>=.9995;
    box.classList.toggle('ended',finish);
    const label=playing?'暂停短片':finish?'重播短片':'播放短片';
    if(transport.getAttribute('aria-label')!==label){
      transport.title=label+' · 空格';transport.setAttribute('aria-label',label);
    }
    box.classList.toggle('runFilm',playing);
    prompts.textContent=finish?'向上回看':playing?'滚动接管':scrollTip();
    slider.value=Math.round(n*10000);
    slider.setAttribute('aria-valuetext',titles[i]+' '+Math.round(n*100)+'%');
    box.style.setProperty('--pos',String(n));
    box.style.setProperty('--out',String(smooth(.949,.988,n)));
    box.style.setProperty('--intro',String(1-smooth(.027,.097,n)));
    clock.textContent=pad(n*duration)+' / '+pad(duration);
    caption(spans[0],n,[.057,.093,.157,.2]);
    caption(spans[1],n,[.368,.407,.452,.487]);
    caption(spans[2],n,[.56,.577,.623,.641]);
    caption(spans[3],n,[.653,.673,.753,.782]);
    caption(spans[4],n,[.832,.864,.914,.946]);
    const lower=1-smooth(.936,.99,n);
    id('scrim').style.opacity=String(.85+.15*lower);
  }
  function configure(){
    editorial.classList.toggle('story',active);
    box.hidden=!active;
    id('lookMode')?.toggleAttribute('inert',active);
    button.querySelector('span').textContent=active?'自由取景':'滚动短片';
    button.title=(active?'自由取景':'滚动短片')+' · F';
    stage.setAttribute('aria-label',active?'红色摄影棚中的双座敞篷车。上下滚动或滑动控制驶来、破镜、回眸和驶离。按 F 自由取景。':stageDesc);
    stage.setAttribute('aria-keyshortcuts',active?'F ArrowLeft ArrowRight ArrowUp ArrowDown Space Home End':stageKeys);
    if(active)paint(true);
  }
  function exit(index=null,detail=0){
    if(!active)return;
    if(index===null){
      if(value>=.228&&value<.49)index=3;
      else if(value>=.553&&value<.64){index=4;detail=2}
      else if(value>=.64&&value<.787){index=4;detail=4}
      else if(value>=.812&&value<.954){index=0;detail=2}
      else index=1;
    }
    if(box.contains(document.activeElement))stage.focus({preventScroll:true});
    pointer=null;target=value;playing=active=false;animation=0;
    editorial.classList.remove('clean');configure();inspect(index,detail);wake();
  }
  function toggle(){
    if(blocked())return;
    if(active){exit();return}
    active=true;
    enter();configure();wake();
  }
  button.onclick=toggle;
  id('inspectEnd').onclick=()=>exit(1);
  function go(x,immediate=false){
    target=clamp(x);animation=0;playing=false;post=0;
    if(immediate||reduced.matches)value=target;
    paint(true);wake();
  }
  function chapter(j){
    playing=false;post=0;
    from=value;stepTime=0;target=buttons[j];
    animation=.32+.72*abs(target-value);
    if(reduced.matches)go(target,true);
    paint(true);wake();
  }
  chapters.forEach((el,i)=>el.onclick=()=>chapter(i));
  function play(restart=false){
    if(!active||blocked())return;
    if(restart||value>.9995){value=0;playing=false}
    animation=0;post=0;target=value;playing=!playing;
    paint(true);wake();
  }
  id('again').onclick=()=>play(true);
  transport.onclick=()=>play();
  slider.oninput=()=>go(+slider.value*.0001,true);
  function scroll(d){
    if(playing||animation)target=value;
    go(target+d);
  }
  // Keep scroll and orbit mutually exclusive, including on a precision
  // touchpad. A drag up on the image is a one-finger scrub.
  const enabled=()=>active&&ready&&!blocked()&&!notes.open;
  editorial.addEventListener('wheel',e=>{
    if(!enabled()||e.ctrlKey||e.metaKey)return;
    e.preventDefault();e.stopPropagation();
    const dy=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?innerHeight:1);
    const span=min(6380,max(4150,innerHeight*5.35));
    scroll(min(.077,max(-.077,dy/span)));
  },{capture:true,passive:false});
  function finger(e){
    if(!enabled()||pointer!==e.pointerId)return;
    const movement=origin-e.clientY;
    if(abs(movement)>0){
      scroll(movement/min(3220,max(1680,innerHeight*3.05)));
      origin=e.clientY;
    }
    e.stopImmediatePropagation();
  }
  stage.addEventListener('pointerdown',e=>{
    if(!enabled())return;
    e.stopImmediatePropagation();
    if(pointer!==null||e.button!==0)return;
    pointer=e.pointerId;origin=e.clientY;stage.setPointerCapture(pointer);
  },true);
  stage.addEventListener('pointermove',finger,true);
  for(const k of ['pointerup','pointercancel','lostpointercapture']){
    stage.addEventListener(k,e=>{if(pointer===e.pointerId)pointer=null},true);
  }
  stage.addEventListener('dblclick',e=>{if(enabled())e.stopImmediatePropagation()},true);
  function key(e){
    if(e.key.toLowerCase()==='f'){
      if(!e.repeat)toggle();return true;
    }
    if(!active)return false;
    if(e.target===slider&&/^Arrow/.test(e.key)){
      go(target+(['ArrowRight','ArrowUp'].includes(e.key)?.004:-.004),true);return true;
    }
    if(e.code==='Space'&&!e.target.closest('button')){if(!e.repeat)play();return true}
    switch(e.key){
      case 'ArrowUp':scroll(-.024);return true;
      case 'ArrowDown':scroll(.024);return true;
      case 'ArrowLeft':case 'PageUp':chapter(max(0,part-1));return true;
      case 'ArrowRight':case 'PageDown':chapter(min(3,part+1));return true;
      case 'r':case 'R':case 'Home':go(0,true);return true;
      case 'End':go(1,true);return true;
      case 'h':case 'H':editorial.classList.toggle('clean');return true;
      case 'Escape':
        if(editorial.classList.contains('clean'))editorial.classList.remove('clean');
        else exit(1);
        return true;
      case '0':case '1':exit(0);return true;
      case '2':exit(1);return true;
      case '3':exit(2);return true;
      case '4':exit(3);return true;
      case '5':exit(4);return true;
    }
    return false;
  }
  function tick(dt){
    if(!active)return;
    if(playing){
      target=value=min(1,value+min(.065,dt)/duration);
      if(value===1){playing=false;stage.focus({preventScroll:true})}
    }else if(animation){
      stepTime+=dt;
      value=from+(target-from)*smooth(0,animation,stepTime);
      if(stepTime>=animation){animation=0;value=target}
    }else{
      const increment=(target-value)*(1-exp(-dt*15.5));
      const maxStep=dt*(value>.19&&value<.36?.267:.544);
      value+=min(maxStep,max(-maxStep,increment));
      if(abs(value-target)<.00006)value=target;
    }
    post=playing||animation||abs(target-value)>.0001?0:post+dt;
    paint();
  }
  function readyScene(objects){
    ready=true;
    id('pieces').textContent=objects.sheetCount;
    id('chips').textContent=objects.chipCount;
    configure();
  }
  function frame(aspect,travel){
    const shot=RedlineCut.sample(value,aspect,travel,reduced.matches);
    shot.pause=post;
    return shot;
  }
  return {get active(){return active},get moving(){return active&&(playing||!!animation||value!==target)},
    frame,tick,key,readyScene,exit,play};
};
