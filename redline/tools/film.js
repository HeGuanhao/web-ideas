// A local render of the real-time set, sampled on a fixed clock.
// tools/film.py supplies a private copy of setup() and calls this score.
globalThis.RedlineScore=async function({main,expose,width,height,hz,samples,seconds,first,send,progress}){
  const {renderer,cam,objects,set,develop}=main;
  cam.aspect=width/height;
  renderer.setSize(width,height,false);
  set.resize(width,height);
  objects.resize(width,height);
  develop.resize(width,height);
  const gl=renderer.getContext();
  const still=()=>new Promise((resolve,reject)=>renderer.domElement.toBlob(
    image=>image?resolve(image):reject(Error('No camera image')),'image/jpeg',.988));
  const ease=t=>(t=Math.min(1,Math.max(0,t)))*t*(3-2*t);
  const lerp=(a,b,u)=>a+(b-a)*u;
  const end=RedlineTime.elapsed(1);
  function shot(t){
    const part=(start,duration)=>{const v=(t-start)/duration;return .58*v+.42*ease(v)};
    // One uninterrupted movement from the front of the car to the driver's
    // left shoulder. Use the same variable-speed clock as the play button.
    if(t<7.60){
      const f=RedlineTime.frame(t);
      const u=ease((t-end)/(7.99-end));
      return [f<1?3:1,0,f,.036*u,.014*u,1+.076*u,-.59*u,.23*u];
    }
    if(t<9.80){
      const u=part(7.60,2.20);
      return [4,1,1,lerp(-.04,.052,u),.012-.025*u,1.10-.106*u,
         .21-.84*ease((t-7.87)/.62)+1.18*ease((t-8.86)/.49),.053-.19*u];
    }
    if(t<11.80){
      const u=part(9.80,2.);
      return [4,2,1,lerp(-.125,.112,u),.067-u*.089,1.031-.064*u,0,0];
    }
    if(t<14.20){
      const u=part(11.80,2.4);
      return [2,0,1,lerp(.106,-.127,u),-.057+.132*u,.947+.081*u,.31,.16];
    }
    if(t<16.80){
      const u=part(14.20,2.6);
      return [0,2,1,lerp(.218,-.13,u),.108-.083*u,1,-.52,.284];
    }
    const u=ease((t-16.14)/3.32);
    return [0,0,1,-.264*(1-u),.123*(1-u),1,.226*(1-u),.12*(1-u)];
  }
  for(let number=Math.max(0,first-hz);number<seconds*hz;number++){
    const t=number/hz, n=samples, span=.48;
    for(let j=0;j<n;j++){
      const stamp=t+(j+.5)/n*span/hz;
      const [lens,detail,p,yaw,pitch,zoom,x,y]=shot(stamp);
      expose({lens,detail,yaw,pitch,zoom,x,y,opacity:1/(j+1)});
      main.select(lens,true,RedlineShots[lens]?.[detail]?.[4]);
      main.draw(p,stamp+1.94,1/(hz*n));
    }
    if(gl.isContextLost())throw Error('WebGL context lost');
    if(number<first)continue;
    const err=gl.getError();
    if(err!==gl.NO_ERROR)throw Error('GL error '+err);
    await send(number,await still());
    progress(number+1,hz*seconds);
  }
};
