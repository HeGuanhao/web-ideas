// All photograph operations run on this device. Motion is restored from the
// same camera record in the web preview, the drop target and the tray app.
globalThis.RedlinePrints=function(actions){
  'use strict';
  const {wallpaper,host,capture,preview,restore,freeze,resume}=actions;
  const el=name=>document.getElementById(name);
  const paper=el('print'),note=el('notice'),photo=el('printImage'),pending=el('waitPrint');
  const save=el('saveView'),demo=el('tryView'),load=el('restorePhoto'),measure=el('metrics');
  let timer=0,token=0,url='',view=null;
  function notice(text){
    clearTimeout(timer);
    note.textContent=text;note.hidden=false;
    timer=setTimeout(()=>{note.hidden=true},2650);
  }
  function clear(){
    token++;
    if(url)URL.revokeObjectURL(url);
    url='';view=null;
    photo.hidden=save.hidden=true;demo.disabled=true;
    pending.hidden=false;pending.textContent='正在冲印';
    photo.removeAttribute('src');save.removeAttribute('href');measure.textContent='';
  }
  function close(){
    if(paper.open)paper.close();
  }
  paper.onclose=()=>{clear();resume()};
  el('dismiss').onclick=close;
  paper.onclick=e=>{
    if(e.target!==paper)return;
    const rect=paper.getBoundingClientRect();
    if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)close();
  };
  demo.onclick=()=>{
    if(!view)return;
    const current=view;
    close();preview(current);
    notice('移动鼠标观察　·　点画面或按 Esc 返回');
  };
  async function shoot(){
    if(wallpaper||paper.open||!freeze())return;
    clear();
    const id=token;
    paper.showModal();
    try{
      const result=await capture();
      if(id!==token||!paper.open)return;
      const data=await RedlinePostcard.read(result.file);
      if(!data)throw Error('Camera record was lost');
      if(id!==token||!paper.open)return;
      view=data;
      url=URL.createObjectURL(result.file);
      photo.src=url;save.href=url;
      save.download='REDLINE-'+new Date().toISOString().slice(0,19).replace(/[:T]/g,'-')+'.png';
      await photo.decode();
      if(id!==token||!paper.open)return;
      pending.hidden=true;
      photo.hidden=save.hidden=demo.disabled=false;
      measure.textContent=photo.naturalWidth+' × '+photo.naturalHeight;
    }catch(error){
      if(id!==token||!paper.open)return;
      console.error(error);pending.textContent='冲印未完成，请复位取景后再试。';
    }
  }
  el('shutter').onclick=shoot;
  if(!host){
    async function accept(file){
      if(!file)return;
      try{
        const take=await RedlinePostcard.read(file);
        if(take){
          if(paper.open)close();
          if(el('notes').open)el('notes').close();
          restore(take);
          notice(wallpaper?'已载入取景　·　按 2 回到车手':'已载入取景　·　点画面或按 Esc 返回');return
        }
      }catch{}
      notice('请使用 REDLINE 网页保存的原始 PNG');
    }
    load.onchange=()=>{accept(load.files[0]);load.value=''};
    window.addEventListener('dragover',e=>{e.preventDefault();e.dataTransfer.dropEffect='copy'});
    window.addEventListener('drop',e=>{e.preventDefault();accept(e.dataTransfer.files[0])});
    window.addEventListener('keydown',e=>{
      if(!document.querySelector('dialog[open]')&&!e.repeat&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&e.key.toLowerCase()==='o')load.click();
    });
  }
  return {notice,shoot,isOpen:()=>paper.open};
};
