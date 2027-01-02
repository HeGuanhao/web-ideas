'use strict';
const $ = s => document.querySelector(s);
const angles = ['030','090','150','210','270','330'];
const directions = ['驾驶侧前方','驾驶侧正侧','驾驶侧后方','副驾侧后方','副驾侧正侧','副驾侧前方'];
const ring = name => angles.map((a,i)=>[name+'-'+a,directions[i],Number(a)+'°']);
const seats = 'driver-v2-b2-roadster';
const assets = {
  orbit: ['人车全景',seats,ring('orbit'),'第三步已定版 · 第 131 帧','orbit-six'],
  driver: ['座舱近景',seats,ring('driver'),'同版近景 · 第 131 帧','driver-six'],
  car: ['整车','roadster-v2',[...ring('car'),['controls','仪表与中控','车舱'],['cabinet','换挡与内饰','内饰']],'第三步随附整车','car-six'],
  head: ['头模','driver-head-v2-athlete',[['head-three','头部三视图','三视图'],['head-front','头部正面','正面'],['head-30','头部侧前方','30°']],'头部灰模 · 已定版','head-three'],
  body: ['全身','driver-v2-standing-b-hands',[['body-three','全身三视图','三视图'],['body-front','全身正面','正面'],['body-32','全身侧前方','32°'],['hands','皮手套与指节','手部']],'全身灰模 B · 已保留','body-three']
};
const img=$('#shot'), frame=$('#view'),strip=$('#strip');
let tab='',index=0,timer=0,drag;
const path=name=>'previews/'+name+'.png';
function stop(){
  clearInterval(timer);timer=0;$('#play').textContent='轮播';$('#play').setAttribute('aria-pressed','false');
}
function zoom(enable){
  frame.classList.toggle('zoom',enable);
  if(enable)stop();
  $('#zoom').textContent=enable?'缩回':'放大';
  $('#zoom').setAttribute('aria-pressed',String(enable));img.style.transformOrigin='50% 50%';
}
function view(n,auto=false){
  if(!auto)stop();
  zoom(false);
  const [,model,items,meta,sheet]=assets[tab],len=items.length;
  index=(n+len)%len;
  const [id,desc,angle]=items[index];
  img.src=path(id);img.alt=desc;$('#original').href=img.src;$('#sheet').href=path(sheet);
  $('#num').textContent=String(index+1).padStart(2,'0')+' / '+String(len).padStart(2,'0');
  $('h1').textContent=angle.endsWith('°')?angle+' · '+desc:desc;
  $('#meta').textContent=meta;document.title=desc+' · REDLINE';
  $('#model').href='https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/'+model+'.blend';
  [...strip.children].forEach((b,k)=>b.setAttribute('aria-current',String(k===index)));
  const tip=tab==='driver'||tab==='orbit'?'第三步定版 · 第 131 帧固定姿态，六台相机间隔 60°':'Blender 高模渲染';
  $('#help').textContent=tip+'　·　左右拖动或按方向键切换，双击放大';
}
function openTab(k){
  if(!Object.hasOwn(assets,k))k='orbit';
  const keep=tab&&['car','driver','orbit'].includes(tab)&&['car','driver','orbit'].includes(k)&&index<6;
  tab=k;
  const items=assets[tab][2];
  strip.replaceChildren();strip.style.setProperty('--n',items.length);
  for(const b of $('#tabs').children)b.setAttribute('aria-pressed',String(b.dataset.key===tab));
  items.forEach(([id,label,angle],i)=>{
    const b=document.createElement('button'),t=document.createElement('img'),caption=document.createElement('span');
    b.setAttribute('aria-label',label+' '+angle);b.title=label;
    t.src=path(id);t.alt='';t.draggable=false;caption.textContent=angle;
    b.append(t,caption);b.onclick=()=>view(i);strip.append(b);
  });
  view(keep?index:0);
}
for(const [key,[label]] of Object.entries(assets)){
  const el=document.createElement('button');
  el.textContent=label;el.dataset.key=key;
  el.onclick=()=>{if(tab!==key)location.hash=key};
  $('#tabs').append(el);
}
window.addEventListener('hashchange',()=>openTab(location.hash.slice(1)));
$('#next').onclick=()=>view(index+1);
$('#prev').onclick=()=>view(index-1);
$('#play').onclick=()=>{
  if(timer){stop();return}
  zoom(false);
  $('#play').textContent='暂停';$('#play').setAttribute('aria-pressed','true');
  timer=setInterval(()=>view(index+1,true),1850);
};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
$('#full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
document.addEventListener('fullscreenchange',()=>$('#full').textContent=document.fullscreenElement?'退出全屏':'全屏');
const changeZoom=()=>zoom(!frame.classList.contains('zoom'));
$('#zoom').onclick=changeZoom;
frame.ondblclick=e=>{changeZoom();centre(e)};
function centre(e){
  const r=frame.getBoundingClientRect();
  img.style.transformOrigin=((e.clientX-r.x)*100/r.width)+'% '+((e.clientY-r.y)*100/r.height)+'%';
}
frame.onpointerdown=e=>{stop();drag=e.clientX;frame.setPointerCapture(e.pointerId)};
frame.onpointermove=e=>{
  if(frame.classList.contains('zoom')){centre(e);return}
  if(drag===undefined)return;
  const delta=e.clientX-drag;
  if(Math.abs(delta)>Math.min(107,frame.offsetWidth/6)){view(index-Math.sign(delta));drag=e.clientX}
};
frame.onlostpointercapture=()=>{drag=undefined};
document.onkeydown=e=>{
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();view(index+(e.key==='ArrowRight'?1:-1))}
  if(e.key==='Escape')zoom(false);
  if(e.key===' '&&e.target===document.body){e.preventDefault();$('#play').click()}
  if(/^[1-8]$/.test(e.key)&&Number(e.key)<=assets[tab][2].length)view(Number(e.key)-1);
};
openTab(location.hash.slice(1));
