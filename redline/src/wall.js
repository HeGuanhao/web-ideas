// Same lens numbers in the tray, preview window, and browser. The dialog
// opens only on demand. No controls are painted behind desktop icons.
globalThis.RedlineWallPicker=function(stage,state,select,resume){
  'use strict';
  const names=['整车','车手','座舱','破镜','眼神','车尾','俯视','手套','后颈','脚舱'];
  let sheet,tiles;
  function create(){
    sheet=document.createElement('dialog');
    sheet.id='wallPicker';
    sheet.setAttribute('aria-label','壁纸取景');
    sheet.innerHTML=`
      <div class="wallTop">
        <span><b>REDLINE</b>　/　壁纸取景</span>
        <button aria-label="关闭取景册" type="button"><svg viewBox="0 0 20 20"><path d="M4 4l12 12M4 16 16 4"/></svg></button>
      </div>
      <div class="wallGrid"></div>
      <div class="wallTips"><span>移动鼠标，改变视线与角度</span><span>空格 暂停　·　O 载入原图　·　L C R 构图</span></div>`;
    document.body.append(sheet);
    const grid=sheet.querySelector('.wallGrid');
    sheet.querySelector('button').onclick=close;
    tiles=names.map((name,i)=>{
      const number=(i+1)%10;
      const tile=document.createElement('button');
      tile.type='button';
      tile.setAttribute('aria-label',name);
      tile.setAttribute('aria-keyshortcuts',String(number));
      const photo=new Image(320,180);
      photo.alt='';photo.draggable=false;
      photo.src='data:image/webp;base64,'+RedlineThumbs[i];
      const caption=document.createElement('span'),key=document.createElement('kbd');
      key.textContent=number;
      caption.append(key,name);
      tile.append(photo,caption);
      tile.onclick=()=>{close();select(i)};
      grid.append(tile);
      return tile;
    });
    sheet.onclose=resume;
    sheet.onclick=e=>{
      if(e.target!==sheet)return;
      const r=sheet.getBoundingClientRect();
      if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();
    };
    sheet.onkeydown=e=>{
      const n=tiles.indexOf(document.activeElement);
      if(n<0)return;
      const cols=getComputedStyle(grid).gridTemplateColumns.split(' ').length;
      const j={ArrowLeft:-1,ArrowRight:1,ArrowUp:-cols,ArrowDown:cols}[e.key];
      if(j){e.preventDefault();tiles[(n+j+tiles.length)%tiles.length].focus()}
    };
  }
  function close(){if(sheet?.open)sheet.close()}
  function toggle(){
    if(sheet?.open)return close();
    const {active,enabled}=state();
    if(!enabled)return;
    if(!sheet)create();
    tiles.forEach((t,i)=>t.setAttribute('aria-pressed',String(i===active)));
    sheet.showModal();
    (tiles[active]||tiles[1]).focus();
  }
  stage.addEventListener('click',toggle);
  stage.setAttribute('aria-haspopup','dialog');
  return {toggle,close,isOpen:()=>!!sheet?.open};
};
