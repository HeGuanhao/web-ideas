(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const main = $('experience'), target = $('cinema'), action = $('action'), auto = $('auto');
  const sound = $('sound'), labels = ['整车全景','驾驶位近景','驶离'];
  const nav = [...main.querySelectorAll('nav button')], shots = [...main.querySelectorAll('.shot')];
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const fx = $('light'), glow = fx.getContext('2d');
  const dial = $('dial').getContext('2d'), pi = Math.PI;
  fx.width=1672; fx.height=941;
  const clamp = t => Math.max(0, Math.min(1,t));
  const smooth = t => {t=clamp(t);return t*t*(3-2*t)};
  const power = 'M22 10V22M15 14A11 11 0 1 0 29 14';
  const launch = 'M13 12L23 22 13 32M23 12L33 22 23 32';
  const replay = 'M13 16A11 11 0 1 1 12 27M12 9V17H20';
  let current=0, entered=0, started=0, control=null, autoplay=false, driveAt=0;
  let sweep=null, messageTimer=0, audio=null, enabled=false, cue='', rpm=0;
  let drive=null,driveFailed=false,driveState=null,boostID=null;
  const race=$('race');
  function readyDrive(){
    if(drive || driveFailed || reduced.matches)return;
    try {
      drive=window.buildDrive(window.THREE);
      drive.restart();drive.draw(performance.now());
    }catch(e){driveFailed=true;drive=null;console.error('3D scene unavailable',e)}
  }
  function crash(type) {
    if(!enabled || !audio)return;
    const ac=audio.ac,now=ac.currentTime;
    // A short low thump plus separate high-frequency fragments, synthesized locally.
    const noise=ac.createBuffer(1,ac.sampleRate*.7,ac.sampleRate),data=noise.getChannelData(0);
    for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
    const glass=type==='glass';
    for(let i=0;i<9;i++){
      const start=now+(i===0?0:Math.random()*.32),src=ac.createBufferSource(),filter=ac.createBiquadFilter(),vol=ac.createGain();
      src.buffer=noise;
      filter.type=i?'bandpass':'lowpass';filter.frequency.value=i?(glass?2300+Math.random()*6200:270+Math.random()*1500):350;
      filter.Q.value=i?7:1;
      vol.gain.setValueAtTime(i?.055:.29,start);vol.gain.exponentialRampToValueAtTime(.0001,start+(i?.23:.6));
      src.connect(filter);filter.connect(vol);vol.connect(ac.destination);src.start(start);src.stop(start+.65);
    }
  }

  // A real-time instrument in front of the stills. The dial face is cached once.
  const face=document.createElement('canvas');face.width=face.height=660;
  const pen=face.getContext('2d');
  const at = v => (.77+v*1.46)*pi;
  function path(c,pts,color,width) {
    c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));
    c.strokeStyle=color;c.lineWidth=width;c.stroke();
  }
  function disk(c,r,paint) {
    c.beginPath();c.arc(0,0,r,0,2*pi);c.fillStyle=paint;c.fill();
  }
  function gradient(g,...colors) {
    colors.forEach((s,i)=>g.addColorStop(i/(colors.length-1),s));return g;
  }
  pen.translate(330,330);
  disk(pen,314,'#0f0708');
  disk(pen,308,gradient(pen.createLinearGradient(-180,-286,160,299),'#722b2b','#fff','#675856','#180812','#fff7e7','#471a18','#aaa','#fed4ce','#310403'));
  disk(pen,292,'#1a0f0c');disk(pen,284,'#a68d8a');
  disk(pen,280,gradient(pen.createRadialGradient(-96,-135,0,0,0,306),'#3a3638','#181516','#0e0d0d','#070707'));
  pen.textAlign='center';pen.textBaseline='middle';
  pen.beginPath();pen.arc(0,0,254,at(6.5/8),at(1));pen.strokeStyle='#ee1f1e';pen.lineWidth=15;pen.stroke();
  for(let i=0;i<=40;i++) {
    const a=at(i/40), x=Math.cos(a), y=Math.sin(a),r=i%5?238:215;
    const color=i>32?'#ff4539':'#fff5e8';
    path(pen,[[x*r,y*r],[x*257,y*257]],color,i%5?3.5:8);
    if(!(i%5)){pen.fillStyle=color;pen.font='italic 700 46px Arial';pen.fillText(String(i/5),x*179,y*179)}
  }
  pen.fillStyle='#f4ece5';pen.font='italic 900 31px Arial';pen.fillText('REDLINE',0,-85);
  pen.font='21px monospace';pen.fillText('RPM × 1000',0,118);
  function needle(value) {
    dial.clearRect(0,0,660,660);dial.drawImage(face,0,0);
    dial.save();dial.translate(330,330);dial.rotate(at(value/8000));
    dial.shadowColor='#000';dial.shadowBlur=10;dial.shadowOffsetY=7;
    dial.beginPath();dial.moveTo(-66,12);dial.lineTo(244,3);dial.lineTo(244,-3);dial.lineTo(-66,-12);dial.closePath();
    dial.fillStyle='#ff321b';dial.fill();dial.shadowBlur=dial.shadowOffsetY=0;
    path(dial,[[20,-4],[239,-2]],'#ff9875',3);dial.rotate(-at(value/8000));
    disk(dial,36,'#000');disk(dial,30,gradient(dial.createLinearGradient(-18,-30,17,30),'#e8d3bc','#645557','#ddd','#382121'));disk(dial,22,'#161414');
    dial.fillStyle='#fff2e6';dial.font='bold 39px monospace';dial.textAlign='center';
    dial.fillText(String(Math.round(value/10)*10).padStart(4,'0'),0,196);dial.restore();
  }
  // Original synthesized combustion pulses, silent until the sound button is used.
  function ignition() {
    const ac = new AudioContext(), gain=ac.createGain(), low=ac.createBiquadFilter();
    low.type='lowpass';low.Q.value=1;low.connect(gain);gain.gain.value=0;gain.connect(ac.destination);
    const oscillators=[.5,1,2.01,3.007].map((ratio,i)=>{
      const osc=ac.createOscillator(),mix=ac.createGain();
      osc.type=i===0?'triangle':'sawtooth';mix.gain.value=[.34,.55,.18,.08][i];
      osc.connect(mix);mix.connect(low);osc.start();return {osc,ratio};
    });
    return {ac, update(value) {
      const now=ac.currentTime;
      for(const {osc,ratio} of oscillators) osc.frequency.setTargetAtTime(Math.max(28,value/20)*ratio,now,.044);
      low.frequency.setTargetAtTime(170+value*.21,now,.07);
      gain.gain.setTargetAtTime(enabled && !document.hidden && value>60 ? .032+value*.000009:0,now,.055);
    }};
  }
  sound.onclick=async()=>{
    try {
      if(!audio)audio=ignition();
      await audio.ac.resume();enabled=!enabled;
      const name=enabled?'关闭引擎声':'开启引擎声';
      sound.setAttribute('aria-pressed',String(enabled));sound.title=name;sound.setAttribute('aria-label',name);
      audio.update(rpm);
    }catch{sound.hidden=true;$('status').textContent='当前浏览器不支持引擎声'}
  };
  function halo(x,y,s,strength,color) {
    const g=glow.createRadialGradient(x,y,0,x,y,s);
    g.addColorStop(0,'rgba('+color+','+strength+')');g.addColorStop(.23,'rgba('+color+','+strength*.44+')');
    g.addColorStop(1,'rgba('+color+',0)');glow.fillStyle=g;glow.fillRect(x-s,y-s,2*s,2*s);
  }
  function effects(t,amount) {
    glow.clearRect(0,0,fx.width,fx.height);
    if(reduced.matches)return;
    if(current===2 && driveState){
      const {flash,boost,slow,impact}=driveState;
      if(flash>.01){glow.fillStyle='rgba(255,215,188,'+flash*.5+')';glow.fillRect(0,0,1672,941)}
      glow.save();
      for(let i=0;i<93;i++){
        const a=i*2.4,r=(t*.0014*(.72+boost)+i*.623)%1;
        const x=Math.cos(a)*1050,y=Math.sin(a)*620;
        glow.globalAlpha=(.11+boost*.29+impact*.52)*r;
        path(glow,[[836+x*(.62+r*.58),390+y*(.62+r*.58)],[836+x*(.69+r*.58+boost*.14),390+y*(.69+r*.58+boost*.14)]],'#ffceb7',i%4===1?2:1);
      }
      glow.restore();return;
    }
    if(current===0){
      const k=.1+.04*Math.cos(t*.002)+amount*.85;
      halo(132,549,128,k,'255,125,68');halo(387,543,165,k,'255,143,80');
    }else if(current===1){
      const k= Math.sin(pi*clamp((t-entered)/1200));
      halo(879+165*k,330-26*k,27,k*.54,'255,228,201');
      halo(465+165*k,527-320*k,63,k*.48,'255,142,88');
    }else{
      const k=.18+.72*Math.exp(-Math.max(0,t-entered)/1170);
      for (const [x,y] of [[1181,599],[1497,568]]) {
        halo(x,y,135,k,'255,23,6');
        glow.save();glow.translate(x,y);glow.scale(1,.04);
        halo(115,0,420,k*.8,'255,54,32');glow.restore();
      }
      const phase=(t-entered)/1000;
      glow.save();
      for(let i=0;i<14;i++){
        const v=(phase*(.65+.085*i)+i*.236)%1;
        const x=1020+v*960,y=282+Math.sin(i*674)*128-88*v;
        glow.globalAlpha=(.13+.23*k)*Math.sin(v*pi);
        path(glow,[[x-220,y+20],[x,y]],'#ff3327',i%3+1);
      }
      glow.restore();
    }
  }
  function prompt(text,icon) {
    if(text===cue)return;
    cue=text;$('instruction').textContent=text;$('symbol').setAttribute('d',icon);
    action.setAttribute('aria-label',text);$('status').textContent=labels[current]+'，'+text;
  }
  function setAuto(on) {
    autoplay=on;
    const label=on?'停止播放':'自动播放';
    auto.title=label;auto.setAttribute('aria-label',label);auto.querySelector('span').textContent=label;
    auto.querySelector('path').setAttribute('d',on?'M5 5H19V19H5Z':'M6 4 20 12 6 20Z');
  }
  function show(index,now=performance.now(),cut=false) {
    current=index;entered=now;main.dataset.scene=String(index);
    document.title='REDLINE — '+labels[index];
    nav.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
    shots.forEach((s,i)=>s.setAttribute('aria-hidden',String(i!==index)));
    sweep?.cancel();
    if(cut && !reduced.matches) {
      sweep=$('cut').animate([{transform:'translateX(74%)',opacity:.1},{transform:'translateX(3%)',opacity:.94,offset:.33},{transform:'translateX(-78%)',opacity:0}],{duration:index===2?310:235,easing:'ease-out'});
    }
    boostID=null;drive?.accelerate(false);
    if(index===2){
      control=null;driveAt=0;setAuto(false);readyDrive();
      race.hidden=!drive||reduced.matches;
      if(!race.hidden){
        drive.restart();driveState=drive.draw(performance.now());
      }
    }else driveState=null;
  }
  function seek(i){
    clearTimeout(messageTimer);control=null;started=driveAt=0;setAuto(false);show(i);
  }
  nav.forEach((b,i)=>b.onclick=()=>seek(i));
  auto.onclick=()=>{
    if(autoplay){seek(0);return}
    seek(0);setAuto(true);started=performance.now()+320;
  };
  function press(source) {
    if(control!==null)return;
    if(current===2 && driveState){
      boostID=source;drive.accelerate(true);return;
    }
    if(autoplay || current===2){seek(0);return}
    clearTimeout(messageTimer);control=source;driveAt=0;started=performance.now();
  }
  function release(source,cancel=false) {
    if(source===boostID){boostID=null;drive.accelerate(false);return}
    if(source!==control)return;
    control=null;const now=performance.now();
    if(cancel){seek(0);return}
    if(current===1){driveAt=Math.max(now,entered+540);return}
    if(now-started>=690) {show(1,now,true);driveAt=now+850;return}
    started=0;prompt('再按久一点',power);
    messageTimer=setTimeout(()=>{if(current===0 && !control)prompt('按住点火',power)},1100);
  }
  for(const el of [target,action]){
    el.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0)return;
      el.setPointerCapture(e.pointerId);press(e.pointerId);
    };
    el.onpointerup=e=>release(e.pointerId);
    el.onlostpointercapture=el.onpointercancel=e=>release(e.pointerId,true);
    el.oncontextmenu=e=>e.preventDefault();
  }
  target.onpointermove=e=>{
    if(current===2&&driveState){
      const rect=frameRect();
      drive.steer(Math.max(-1,Math.min(1,(e.clientX-rect.left)/rect.width*2-1)));
    }
  };
  function frameRect(){return target.getBoundingClientRect()}
  target.onpointerleave=()=>drive?.steer(0);
  action.onclick=e=>{
    if(e.detail===0) {
      if(current===2 && driveState){drive.restart();return}
      if(autoplay || current===2)seek(0);
      else if(current===1)show(2,performance.now(),true);
      else auto.click();
    }
  };
  window.addEventListener('keydown',e=>{
    if(e.code==='Space' && (!e.target.closest('button') || e.target===action)){
      e.preventDefault();if(!e.repeat)press('space');
    }else if(e.key==='Escape')seek(0);
    else if(e.key==='ArrowRight'||e.key==='ArrowLeft')seek((current+(e.key==='ArrowRight'?1:2))%3);
  });
  window.addEventListener('keyup',e=>{if(e.code==='Space'){e.preventDefault();release('space')}});
  function quiet(){if(control!==null || autoplay)seek(0);boostID=null;drive?.accelerate(false);audio?.update(0)}
  window.addEventListener('blur',quiet);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)quiet()});
  let previous=0;
  function frame(t) {
    requestAnimationFrame(frame);
    if(t-previous<1000/50)return;previous=t;
    let progress=0;
    const held=control!==null || autoplay;
    if(current===0){
      progress=held?clamp((t-started)/720):0;
      if(held)prompt(autoplay?'点火中':'继续按住',power);
      else if(cue!=='再按久一点')prompt('按住点火',power);
      rpm=1100*smooth(progress);
      if(progress===1){show(1,t,true);if(autoplay)driveAt=t+2350}
    }
    if(current===1){
      const dt=Math.max(0,t-entered);
      progress=held||driveAt ? smooth(dt/1640):0;
      rpm=1050+Math.sin(t*.027)*48+progress*6050+Math.sin(t*.055)*progress*85;
      needle(rpm);prompt(autoplay?'蓄力中':held?'松开出发':driveAt?'准备出发':'按下再松开',launch);
      if(driveAt && t>=driveAt)show(2,t,true);
    }
    if(current===2){
      const dt=Math.max(0,t-entered);
      if(driveState){
        driveState=drive.draw(t,crash);
        const {slow,boost,d}=driveState;
        rpm=(3650+1800*((d%34)/34)+boost*1900)*(.67+slow*.33);
        progress=boost;prompt(boostID!==null?'加速中':'按住加速',launch);
      }else{
        rpm=(5500+Math.min(dt,760)*2.4-2350*smooth((dt-780)/210))*clamp((3800-dt)/2650);
        progress=0;prompt('再来一次',replay);
      }
    }
    main.style.setProperty('--fill',progress.toFixed(3));effects(t,progress);audio?.update(rpm);
  }
  show(0);requestAnimationFrame(frame);
  window.addEventListener('load',()=>setTimeout(readyDrive,120));
})();
