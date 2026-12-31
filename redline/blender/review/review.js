// A still-image review board. All angles come from Blender, including the manual turn.
'use strict';
const $ = id => document.getElementById(id);
const icon = name => '<svg aria-hidden="true"><use href="#' + name + '"/></svg>';
const art = ['00-driver', '01-redline', '02-close-up', '03-departure'].map(s => '../../art/' + s + '.png');
const labels = ['正面', '四分之三', '侧面'];
const angles = [0, 40, 90];
const views = ['front', 'three', 'profile'];
const styles = [
  ['完整造型', '', 'png'], ['去眼镜', 'open_', 'webp'], ['头颈', 'bare_', 'png'],
  ['单色', 'plain_', 'webp'], ['布线', 'bare_wire_', 'webp']
];
const seated = [
  ['近景', 'seated/close.png', 16/9, 2],
  ['驾驶位', 'seated/seat.png', 16/9, 2],
  ['整车', 'seated/car.png', 2.1, 1],
  ['车尾', 'seated/carRear.webp', 2.1, 3]
];
const details = [
  ['低机位肖像', 'studio/hero.png', .87, 0],
  ['眼神与镜框', 'studio/eyes.webp', 1.84, 0],
  ['眉毛走向', 'studio/open_brow.webp', 2.35, 0],
  ['眼睑与虹膜', 'studio/open_irismacro.webp', 1.92, 0],
  ['唇峰与口角', 'studio/smile.webp', 1.82, 0],
  ['下颌', 'studio/chin.webp', 1.6, 0],
  ['耳廓', 'studio/pinna.webp', .86, 0],
  ['颈后发束', 'studio/nape.webp', 1.24, 3],
  ['发旋', 'studio/crown.webp', 1.22, 3],
  ['车内特写', 'seated/facecrop.webp', 1.18, 2],
  ['握姿细节', 'seated/handcrop.webp', 1.58, 2],
  ['手背与指节', 'seated/knuckle.webp', 1.36, 2],
  ['眼口布线', 'studio/bare_loop.webp', 1.2, 0],
  ['立领与肩线', 'studio/collar.webp', 1.6, 0],
  ['坐姿', 'seated/pose.png', 1.13, 2],
  ['侧面伸臂', 'seated/reach.webp', 1.16, 2],
  ['肩背', 'seated/poseBack.webp', 1.18, 3],
  ['左手', 'seated/gloveL.webp', 1.3, 2],
  ['左手布线', 'seated/wire_glove.webp', 1.3, 2],
  ['右手', 'seated/gloveR.webp', 1.3, 2],
  ['握姿内侧', 'seated/driverPOV.webp', 1.52, 2],
  ['反侧', 'studio/other.webp', .855, 0],
  ['后脑', 'studio/rear.webp', .855, 3],
  ['俯视', 'studio/high.webp', .8, 0],
  ['仰视', 'studio/low.webp', .8, 0]
];
const turn = Array.from({length:72}, (_, i) =>
  [i*5+'°', 'turn/turn'+String(i*5).padStart(3, '0')+'.webp', .855, 0]);
const live = [
  ['车手', 'live/poster-12.webp', 16/9, 2],
  ['低机位肖像', 'live/portrait-12.webp', .8, 0],
  ['眼神', 'live/macro-12.webp', 1.3, 2],
  ['虹膜与镜片', 'live/eyes-12.webp', 1.84, 0],
  ['脸部轮廓', 'live/three-12.webp', .855, 0],
  ['侧后方', 'live/back-12.webp', .855, 3],
  ['颈后发束', 'live/napeview-12.webp', 1.11, 3],
  ['风起', 'live/napeview-35.webp', 1.11, 3],
  ['反射性眨眼', 'live/portrait-27.webp', .8, 2],
  ['迎风', 'live/portrait-35.webp', .8, 2],
  ['左手与袖口', 'live/drape-12.webp', 1.28, 2],
  ['握姿', 'live/gloveR-12.webp', 1.3, 2],
  ['驾驶位', 'live/interior-12.webp', 1.78, 2],
  ['中控', 'live/footwell-12.webp', 1.25, 2],
  ['俯视', 'live/topshot-12.webp', 1.68, 2],
  ['整车', 'live/car-12.webp', 2.1, 1],
  ['车尾', 'live/carRear-12.webp', 2.1, 3],
  ['竖版', 'live/cover-12.webp', 9/16, 2]
];
const modes = {
  study: ['正交视图　/　视幅 368 mm', '点击画面放大查看'],
  turn: ['72 个静态角度　/　每档 5°', '横向拖动环视　·　点击放大'],
  cabin: ['原车尺度　/　车长 4,665 mm', '切换机位　·　点击画面放大'],
  detail: ['局部校对　/　肩颈、眼口与握姿', '方向键切换　·　点击放大'],
  live: ['单手扶轮　/　彩色试渲', '方向键切换　·　点击放大']
};
const state = {mode:'study', style:0, study:1, turn:8, cabin:0, detail:0, live:0, guides:false};
const modal = $('viewer');
const wrap = (i, n) => ((i % n)+n)%n;
const clamp = (v, min, max) => Math.max(min, Math.min(v, max));
const pad = x => String(x).padStart(2, '0');
const tiny = matchMedia('(max-width:700px), (max-aspect-ratio:4/5)');

function sequence() {
  if (state.mode === 'study') {
    const [, prefix, ext] = styles[state.style];
    return views.map((view,i) =>
      [labels[i], 'studio/'+prefix+view+'.'+ext, .855, 0]);
  }
  return {cabin:seated, detail:details, turn, live}[state.mode];
}
function active() {return sequence()[state[state.mode]];}
function press(button, value) {button.setAttribute('aria-pressed', String(value));}
function button(title, choose) {
  const b = document.createElement('button');
  b.type='button';
  b.textContent=title;
  b.addEventListener('click',choose);
  return b;
}
function choices(where, titles, index, choose) {
  where.replaceChildren(...titles.map((label,i) => {
    const b=button(label, () => choose(i));
    press(b,i===index);
    return b;
  }));
}
function paintChoices(where,index) {
  Array.from(where.children).forEach((b,i) => press(b, i===index));
}
function caption(title,deg) {
  const tag = deg === undefined ? '' : '<span class="deg">'+deg+'°</span>';
  return '<span class="card-title">'+tag+'<span class="name">'+title+'</span>'+icon('expand')+'</span>';
}

function setupStudy() {
  const cards = labels.map((s, i) => {
    const b = button('', () => {select(i); show(false);});
    b.className='card';
    b.setAttribute('aria-label','放大'+s+'灰模');
    b.innerHTML='<img draggable="false" alt="'+s+'灰模">'+caption(s, angles[i]);
    return b;
  });
  // Vertical projection of the three landmarks in the shared portrait gate.
  const guides = [['眼线',0], ['鼻尖',-41.2], ['下颌',-112.1]].map(([name,z])=>{
    const g = document.createElement('span');
    g.className='line';
    g.style.top=(50-100*(z+31)*.855/368)+'%';
    g.innerHTML='<b>'+name+'</b>';
    return g;
  });
  $('sheet').replaceChildren(...cards, ...guides);
  choices($('variants'),styles.map(a=>a[0]),state.style,i=>{
    state.style=i;
    paintChoices($('variants'),i);
    updateStudy();
  });
  choices($('mobile'),labels,state.study,select);
  $('sheet').classList.toggle('with-guides',state.guides);
  updateStudy();
}
function updateStudy(){
  const group = sequence();
  $('sheet').querySelectorAll('.card').forEach((b,i)=>{
    const pic=b.querySelector('img');
    if(pic.getAttribute('src')!==group[i][1])pic.src=group[i][1];
    b.classList.toggle('active',i===state.study);
  });
  paintChoices($('mobile'),state.study);
}

function preloadTurn() {
  // Only warm neighbouring angles. The orthographic frame remains fixed.
  for (const off of [-2,-1,1,2]) {
    const pic = new Image();
    pic.src=turn[wrap(state.turn+off,turn.length)][1];
  }
}
function makeDial(target) {
  const slider = document.createElement('input');
  slider.type='range';
  slider.min='0';
  slider.max='71';
  slider.step='1';
  slider.className='turn-dial';
  slider.setAttribute('aria-label','水平方位');
  slider.addEventListener('input',() => select(Number(slider.value)));
  const prev=button('',()=>step(-1)), next=button('',()=>step(1));
  prev.className='icon prev';
  next.className='icon';
  prev.innerHTML=next.innerHTML=icon('next');
  prev.setAttribute('aria-label','向左转 5 度');
  next.setAttribute('aria-label','向右转 5 度');
  const readout=document.createElement('output');
  readout.className='readout';
  $('rail').replaceChildren(prev,slider,next,readout);
  choices($('variants'),['正面','四分之三','侧面','背面','反侧'],-1,
    i => select([0,8,18,36,54][i]));

  // Drag the head, without rotating automatically or moving the camera in depth.
  let hold=null, travelled=false;
  target.addEventListener('pointerdown',e=>{
    if(e.button!==0 || !e.isPrimary)return;
    target.setPointerCapture(e.pointerId);
    hold={x:e.clientX, i:state.turn, id:e.pointerId};
    travelled=false;
  });
  target.addEventListener('pointermove',e=>{
    if(!hold || e.pointerId!==hold.id)return;
    const d=e.clientX-hold.x;
    if(Math.abs(d)>4)travelled=true;
    const increment=Math.max(7,target.clientWidth/40);
    const id=wrap(hold.i-Math.round(d/increment),turn.length);
    if(state.turn!==id)select(id);
  });
  target.addEventListener('lostpointercapture',()=>{hold=null;});
  target.addEventListener('click',e=>{if(!travelled || e.detail===0)show(false);});
}
function setupSingle(){
  const b=button('',()=>{if(state.mode!=='turn')show(false);});
  b.className='single-figure';
  b.innerHTML='<img draggable="false" alt=""><span class="shot-title"></span>';
  $('single').replaceChildren(b);
  const list=sequence();
  if(state.mode==='turn'){
    b.classList.add('orbit');
    makeDial(b);
  }else if(state.mode==='cabin'){
    choices($('variants'),list.map(item=>item[0]),state.cabin,select);
  }else{
    const label=document.createElement('span');
    label.className='detail-label';
    $('variants').replaceChildren(label);
    $('rail').replaceChildren(...list.map(([name,image],i)=>{
      const item=button('',()=>select(i));
      item.innerHTML='<span class="thumb" aria-hidden="true"></span>'+name;
      item.firstElementChild.style.backgroundImage='url("'+image+'")';
      return item;
    }));
  }
  updateSingle();
}
function updateSingle(){
  const b=$('single').firstElementChild;
  const [title,path,ratio]=active();
  b.style.setProperty('--aspect',ratio);
  b.setAttribute('aria-label', (state.mode==='turn'?'横拖环视，点击放大':'查看大图')+' · '+title);
  b.firstElementChild.alt=title;
  b.firstElementChild.src=path;
  b.lastElementChild.innerHTML=caption(state.mode==='turn'?'环视':title,state.mode==='turn'?state.turn*5:undefined);
  if(state.mode==='turn'){
    $('rail').querySelector('input').value=state.turn;
    $('rail').querySelector('output').textContent=title;
    paintChoices($('variants'),[0,8,18,36,54].indexOf(state.turn));
    preloadTurn();
  }
  if(state.mode==='cabin')paintChoices($('variants'),state.cabin);
  if(state.mode==='detail'||state.mode==='live'){
    const index=state[state.mode];
    $('variants').firstElementChild.textContent=pad(index+1)+'  /  '+pad(sequence().length)+'　　 '+title;
    paintChoices($('rail'),index);
    const selected=$('rail').children[index];
    const pos=selected.getBoundingClientRect(), area=$('rail').getBoundingClientRect();
    if(pos.right>area.right || pos.left<area.left)$('rail').scrollLeft+=pos.left-area.left-(area.width-pos.width)/2;
  }
}
function change(mode) {
  state.mode=mode;
  const isStudy=mode==='study', colour=mode==='live';
  const file=colour?'driver-live.blend':'driver.blend';
  $('source').download=file;
  $('source').href='../'+file;
  $('edition').textContent=colour?'车手试渲':'车手灰模';
  document.title='REDLINE　/　'+$('edition').textContent;
  $('model-label').textContent=colour?'Blender 彩色试渲':'Blender 灰模';
  $('variants').setAttribute('aria-label',colour?'彩色试渲':'灰模状态');
  $('tabs').querySelectorAll('button').forEach(b=>press(b,b.dataset.mode===mode));
  $('guides').hidden=!isStudy;
  $('sheet').hidden=!isStudy;
  $('single').hidden=isStudy;
  $('mobile').hidden=!isStudy;
  $('rail').hidden=isStudy || mode==='cabin';
  $('rail').classList.toggle('dial', mode==='turn');
  $('variants').classList.toggle('as-label', mode==='detail'||colour);
  $('rail').replaceChildren();
  $('rail').scrollLeft=0;
  $('variants').replaceChildren();
  document.body.dataset.mode=mode;
  [$('meta').textContent,$('instructions').textContent]=modes[mode];
  if(isStudy)setupStudy();
  else setupSingle();
}
function select(i) {
  state[state.mode]=i;
  if(state.mode==='study')updateStudy();
  else updateSingle();
  if(modal.open)loadFrame();
}
function step(direction) {
  select(wrap(state[state.mode]+direction,sequence().length));
}
$('tabs').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>change(b.dataset.mode)));
$('guides').addEventListener('click',()=>{
  state.guides=!state.guides;
  press($('guides'),state.guides);
  $('sheet').classList.toggle('with-guides',state.guides);
});
$('compare').addEventListener('click',()=>show(true));
let swipe=null;
$('sheet').addEventListener('touchstart',e=>{swipe=e.touches.length===1?e.touches[0].clientX:null;},{passive:true});
$('sheet').addEventListener('touchend',e=>{
  if(swipe===null || !tiny.matches)return;
  const dx=e.changedTouches[0].clientX-swipe;
  if(Math.abs(dx)>42)step(dx<0?1:-1);
  swipe=null;
},{passive:true});

// The drawing and the model can be magnified independently.
function loupe(img, model) {
  const area=img.parentElement;
  let x=0, y=0, k=1, pinch=0, shifted=false;
  const pointers=new Map();
  function render(){
    const dx=area.clientWidth*.5*(k-1);
    const dy=area.clientHeight*.5*(k-1);
    x=clamp(x,-dx,dx);
    y=clamp(y,-dy,dy);
    img.style.transform='translate('+x+'px,'+y+'px) scale('+k+')';
    area.classList.toggle('enlarged',k>1.001);
    if(model)$('ratio').textContent=Math.round(k*100)+'%';
  }
  function zoom(factor,px,py){
    const r=area.getBoundingClientRect();
    const a=(px===undefined?0:px-r.left-r.width/2);
    const b=(py===undefined?0:py-r.top-r.height/2);
    const next=clamp(k*factor,1,6);
    x=a+(x-a)*next/k;
    y=b+(y-b)*next/k;
    k=next;
    render();
  }
  function reset(){
    k=1; x=y=0;
    pointers.clear();
    render();
  }
  function distance(){
    const [a,b]=pointers.values();
    return Math.hypot(b.x-a.x,b.y-a.y);
  }
  area.addEventListener('wheel',e=>{
    e.preventDefault();
    zoom(Math.exp(-e.deltaY*(e.deltaMode===1 ? .07 : .0018)),e.clientX,e.clientY);
  },{passive:false});
  area.addEventListener('pointerdown',e=>{
    if(e.button!==0)return;
    if(!pointers.size)shifted=false;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    area.setPointerCapture(e.pointerId);
    if(pointers.size===2){pinch=distance();shifted=true;}
  });
  area.addEventListener('pointermove',e=>{
    const before=pointers.get(e.pointerId);
    if(!before)return;
    const xd=e.clientX-before.x, yd=e.clientY-before.y;
    if(Math.abs(xd)+Math.abs(yd)>1)shifted=true;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pointers.size===1 && k>1){x+=xd;y+=yd;render();}
    if(pointers.size===2){
      const [a,b]=pointers.values();
      const now=distance();
      if(pinch>0)zoom(now/pinch,(a.x+b.x)/2,(a.y+b.y)/2);
      pinch=now;
    }
  });
  area.addEventListener('lostpointercapture',e=>pointers.delete(e.pointerId));
  area.addEventListener('click',e=>{
    if(!shifted && k===1)zoom(1.8,e.clientX,e.clientY);
  });
  area.addEventListener('dblclick',reset);
  return {zoom,reset};
}
const proof=loupe($('proof'),true), drawing=loupe($('plate'),false);
// Frame a region of the original sheet at the same aspect ratio as the render.
// These coordinates are in the 1672 x 941 drawing. Its pixels are not changed.
const crops=[
  [590,75,676, [[684,0],[1165,0],[1165,590],[1210,696],[1210,813],[770,813],[700,727],[684,705]]],
  [-52,0,740, [[0,0],[676,0],[676,941],[0,941]]],
  [1092,74,676, [[1172,0],[1672,0],[1672,813],[1215,813],[1215,693],[1172,599]]]
];
let fullSheet=false;
function frameReference() {
  const hero=state.mode==='detail' && state.detail===0 || state.mode==='live' && state.live===1;
  const available=(state.mode==='study' || hero) && !$('art-panel').hidden;
  const crop=available && !fullSheet;
  $('show-sheet').hidden=!available;
  $('show-sheet').textContent=fullSheet?'对应视角':'查看全稿';
  $('ref-label').textContent=crop?'原稿局部':'原始设定';
  const area=$('cutout');
  area.classList.toggle('isolated',crop);
  if(crop){
    const [x,y,w,outline]=crops[hero?1:state.study];
    const pct=value=>value*100+'%';
    area.style.setProperty('--w',pct(1672/w));
    area.style.setProperty('--x',pct(-x/w));
    area.style.setProperty('--y',pct(-y*.855/w));
    const points=outline.map(([a,b]) => pct(a/1672)+' '+pct(b/941));
    area.style.setProperty('--region','polygon('+points.join(',')+')');
  }
  drawing.reset();
}
$('show-sheet').addEventListener('click',()=>{
  fullSheet=!fullSheet;
  frameReference();
});
function loadFrame(){
  const [name,path,,ref]=active();
  $('title').textContent=(state.mode==='study'?styles[state.style][0]+'　/　':'')+name;
  $('count').textContent=pad(state[state.mode]+1)+' / '+pad(sequence().length);
  $('proof').src=path;
  $('proof').alt=name;
  $('original').href=path;
  if($('reference').getAttribute('src')!==art[ref] && !$('art-panel').hidden){
    $('reference').src=art[ref];
  }
  frameReference();
  proof.reset();
}
function compare(on) {
  $('art-panel').hidden=!on;
  $('panes').classList.toggle('comparing',on);
  press($('toggle-art'),on);
  drawing.reset();
  loadFrame();
}
function show(on){
  fullSheet=false;
  modal.showModal();
  compare(on);
  $('dismiss').focus();
}
$('toggle-art').addEventListener('click',()=>compare($('art-panel').hidden));
$('dismiss').addEventListener('click',()=>modal.close());
$('plus').addEventListener('click',()=>proof.zoom(1.3));
$('minus').addEventListener('click',()=>proof.zoom(1/1.3));
$('ratio').addEventListener('click',()=>{proof.reset();drawing.reset();});
$('previous').addEventListener('click',()=>step(-1));
$('next-frame').addEventListener('click',()=>step(1));
$('artboard').addEventListener('wheel',e=>{
  const card=e.target.closest('button');
  if(!card || e.ctrlKey || e.deltaY>=0 || modal.open)return;
  e.preventDefault();
  if(state.mode==='study')select([...$('sheet').querySelectorAll('.card')].indexOf(card));
  show(false);
  proof.zoom(1.3);
},{passive:false});
document.addEventListener('keydown',e=>{
  if(e.altKey || e.ctrlKey || e.metaKey || e.target.matches('input'))return;
  if(e.key==='ArrowLeft' || e.key==='ArrowRight'){
    e.preventDefault();
    step(e.key==='ArrowRight'?1:-1);
  }
  if(e.key.toLowerCase()==='r'){
    if(modal.open)compare($('art-panel').hidden);
    else show(true);
  }
  if(!modal.open && /^[1-5]$/.test(e.key))change(Object.keys(modes)[Number(e.key)-1]);
  if(modal.open && (e.key==='+' || e.key==='='))proof.zoom(1.3);
  if(modal.open && e.key==='-')proof.zoom(1/1.3);
  if(modal.open && e.key==='0'){proof.reset();drawing.reset();}
});
function fromLink(){
  const mode=location.hash.slice(1);
  if(modal.open)modal.close();
  change(Object.hasOwn(modes,mode)?mode:'study');
}
window.addEventListener('hashchange',fromLink);
fromLink();
