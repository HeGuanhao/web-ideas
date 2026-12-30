(()=>{
  const $=id=>document.getElementById(id),T=THREE,canvas=$('study'),renderer=new T.WebGLRenderer({canvas,antialias:true});
  const scene=new T.Scene(),S=RedlineStudio(T),pivot=S.group(scene),model=RedlineDriver(S,pivot);
  const {driver,head}=model,torso=driver.children[0];
  const target=head.getWorldPosition(S.vec());
  head.rotation.set(0,0,0);
  pivot.position.copy(target).negate();
  const cam=new T.OrthographicCamera(-1,1,1,-1,.05,7),dir=new T.DirectionalLight(0xfff7ed,2.38);
  const fill=new T.HemisphereLight(0xe5ebf0,0xc2b5b1,1.48),rim=new T.DirectionalLight(0xfff3e4,1.11);
  rim.position.set(0,1,2);scene.add(dir,fill,rim);
  const clay=new T.MeshStandardMaterial({color:0xd5cec7,side:T.DoubleSide,roughness:.76});
  const graphite=clay.clone();graphite.color.set(0x58575b);
  const shadow=clay.clone();shadow.color.set(0x958c88);
  const wire=new T.MeshBasicMaterial({color:0x222223,wireframe:true,side:T.DoubleSide});
  const all=[];
  pivot.traverse(o=>{if(o.isMesh)all.push([o,o.material])});
  renderer.autoClear=false;
  let mode=0,rot=0,zoom=1,start=null;
  const buttons=[...document.querySelectorAll('nav button')];
  function render(){
    const w=canvas.width,h=canvas.height;
    head.children[1].visible=$('frames').checked;head.children[2].visible=$('hair').checked;torso.visible=$('body').checked;
    for(const [o,mat] of all){
      o.visible=!mat.transparent||mode===1;
      const dark=/Eye|Iris|Brow|Ink|acetate|Mouth|Hair strokes|Carbon/.test(mat.name);
      o.material=mode===1?mat:mode===2?wire:dark?graphite:mat.userData.kind===14||mat.name==='Short undercut'?shadow:clay;
    }
    renderer.setScissorTest(true);
    const l=Number($('light').value)*Math.PI/180;
    for(const [j,theta] of [.606,0,Math.PI/2].entries()) {
      const x=Math.round(w*j/3),dw=Math.round(w*(j+1)/3)-x,ratio=dw/h;
      renderer.setViewport(x,0,dw,h);renderer.setScissor(x,0,dw-(j<2?1:0),h);
      renderer.setClearColor(j%2?0xeeeae4:0xe4dfda);renderer.clear();
      const a=theta+rot,hf=Math.max(.209,.183/ratio)/zoom;
      cam.left=-hf*ratio;cam.right=hf*ratio;cam.top=hf;cam.bottom=-hf;cam.updateProjectionMatrix();
      cam.position.set(-Math.sin(a)*1.5,-.029,-Math.cos(a)*1.5);cam.lookAt(0,-.029,0);
      dir.position.set(-Math.sin(a+l),.85,-Math.cos(a+l));rim.position.set(Math.sin(a+.6),.7,Math.cos(a+.6));
      renderer.render(scene,cam);
    }
  }
  const resize=()=>{const d=Math.min(2,devicePixelRatio);renderer.setSize(Math.round(canvas.clientWidth*d),Math.round(canvas.clientHeight*d),false);render()};
  buttons.forEach((b,i)=>b.onclick=()=>{mode=i;buttons.forEach((q,j)=>q.setAttribute('aria-pressed',String(i===j)));render()});
  for(const item of document.querySelectorAll('input'))item.oninput=render;
  $('reset').onclick=()=>{rot=0;zoom=1;$('light').value=-42;render()};
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);start=[e.clientX,rot]};
  canvas.onpointermove=e=>{if(start){rot=start[1]+(e.clientX-start[0])*6/canvas.clientWidth;render()}};
  canvas.onlostpointercapture=()=>{start=null};
  canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.55,Math.min(2.2,zoom*Math.exp(-e.deltaY*.001)));render()},{passive:false});
  window.addEventListener('resize',resize);resize();
})();
