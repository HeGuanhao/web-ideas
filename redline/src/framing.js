// A lightweight support cage in vehicle coordinates. Perspective frame fit
// at unit zoom is independent of the tessellation and the active paint pass.
globalThis.RedlineFrame=(()=>{
  'use strict';
  const {PI,max,min,sin,cos,abs}=Math;
  const points=[];
  function pin(x,y,z){points.push([x,y-.65,z])}
  for(const side of [-1,1]){
    for(const end of [-1,1]){
      const k=end===1?1.372:-1.338;
      for(let i=0;i<18;i++){
        const t=PI*i/9;
        pin(.898*side,.356-.36*cos(t),k+.36*sin(t));
      }
      pin(.957*side,.356,k);
      for(const [x,y,z] of [[.914,.825,1.355],[.817,.984,1.375],[.858,.853,1.802],
         [.772,.732,2.058],[.736,.192,2.086],[.814,.265,2.046],[.50,.188,2.33],
         [.16,.279,2.33],[.437,.29,2.31],[.631,.66,2.223],[.091,.716,2.204]])
        pin(x*side,y,z*end);
    }
    pin(.642*side,1.27,-.01);pin(.235*side,1.299,-.133);
    pin(.965*side,1.013,-.176);pin(.721*side,.819,.913);
    pin(.59*side,1.05,.704);pin(.884*side,.14,.07);
  }
  pin(-.357,1.325,.45);pin(-.248,1.28,.527);pin(-.443,1.243,.377);
  function ease(x){const u=max(0,min(1,x));return u*u*(3-2*u)}
  // Offset both axes in the view plane. A fixed target at the windscreen
  // could otherwise push the bumper below the bottom rail on the rear orbit.
  function fit(az,el,d,aspect,desktop=false){
    const sa=sin(az),ca=cos(az),se=sin(el),ce=cos(el);
    const high=ease((el-.11)/.85);
    const slim=ease((1.22-aspect)/.66);
    const rear=ease((-.26-ca)/.39);
    const top=desktop?.134:.333-.119*high-.044*slim-.063*rear*(1-high)+.074*slim*high;
    const low=desktop?.866:.853-.142*slim;
    const gate=desktop?.853:.896+.004*slim;
    let r=0,u=.23,h=3;
    for(let pass=0;pass<4;pass++){
      let left=1e3,right=-1e3,lower=1e3,upper=-1e3;
      for(let i=0;i<points.length;i++){
        const p=points[i],x=p[0],y=p[1],z=p[2];
        const along=x*sa+z*ca;
        const k=d/(d+ce*along-se*y);
        const a=(-ca*x+sa*z-r)*k;
        const b=(se*along+ce*y-u)*k;
        left=min(left,a);right=max(right,a);lower=min(lower,b);upper=max(upper,b);
      }
      h=max(desktop?2.23:2.62,(right-left)/(gate*aspect),(upper-lower)/(low-top));
      r+=(left+right)*.5;
      u+=(lower+upper+(top+low-1)*h)*.5;
    }
    if(!desktop&&slim>0){
      // When width limits a tall screen, put the extra space between the
      // title and the controls in equal parts around the actual silhouette.
      const portrait=ease((1.04-aspect)/.58);
      u+=portrait*(.052*rear*(1-high)+.031*high+.024)*h;
    }
    return {x:-ca*r+sa*se*u,y:.65+ce*u,z:sa*r+ca*se*u,h,high,rear};
  }
  return {fit,points};
})();
