// Chassis-relative attention. The observer can orbit the roadster repeatedly.
// Head limits are independent of the camera's unbounded orbit parameter.
globalThis.RedlineAttention=function(){
  'use strict';
  const {atan2,hypot,cos,sin,exp,min,max,abs,PI}=Math;
  const deg=PI/180;
  const clamp=(v,lo,hi)=>max(lo,min(hi,v));
  const ramp=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
  const follow=(x,target,k,t)=>x+(target-x)*(1-exp(-k*t));
  const out={yaw:0,pitch:0,eyes:0,lift:0,roll:0,lean:0,blink:0,interest:0};
  let active=false,facing=false,wait=0,blinkAge=2,neck=0,atlas=0,nod=0,axis=0,scapula=0;
  const neutral=()=>{
    active=false;wait=0;blinkAge=2;
    for(const key in out)out[key]=0;
    return out;
  };
  // Inputs are in car space, from the driver's eyes to the observer.
  // Positive yaw is towards the open door. Positive pitch lowers the chin.
  function sample(x,y,z,dt,enabled){
    if(!enabled)return neutral();
    const d=hypot(x,z);
    const az=atan2(-x,-z),el=atan2(y,d);
    // A quiet sector across the entire back of the car also hides the atan2 seam.
    const visible=ramp(-108,-39,az/deg)*(1-ramp(103,157,az/deg))*
                  (1-ramp(42,75,abs(el)/deg))*ramp(.11,.38,hypot(d,y));
    const road=6*deg;
    const yaw=road+visible*(clamp(.60*az+4*deg,-22*deg,54*deg)-road);
    const pitch=visible*clamp(-.43*el,-6.5*deg,6*deg);
    const initial=!active;
    if(initial){
      active=true;facing=visible>.53;
      atlas=neck=out.yaw=yaw;axis=nod=out.pitch=pitch;
      scapula=out.lean=out.yaw-road;out.interest=visible;
    }
    if(dt<=0&&!initial)return out;
    const step=clamp(dt,0,.1);
    wait=max(0,wait-step);blinkAge+=step;
    if(!initial&&((facing&&visible<.25)||(!facing&&visible>.72))){
      facing=!facing;
      if(wait<=0&&abs(yaw-out.yaw)>.085){blinkAge=0;wait=2.35}
    }
    // Exact response of three cascaded stages to a held target. Starting
    // at rest the chin has zero velocity AND acceleration. The gaze gets
    // a head start even on a display with a variable refresh rate.
    const a=10.65*step,b=9.15*step;
    out.yaw=yaw+exp(-a)*((out.yaw-yaw)+a*(neck-yaw)+.5*a*a*(atlas-yaw));
    neck=yaw+exp(-a)*((neck-yaw)+a*(atlas-yaw));atlas=follow(atlas,yaw,10.65,step);
    out.pitch=pitch+exp(-b)*((out.pitch-pitch)+b*(nod-pitch)+.5*b*b*(axis-pitch));
    nod=pitch+exp(-b)*((nod-pitch)+b*(axis-pitch));axis=follow(axis,pitch,9.15,step);
    out.interest=follow(out.interest,visible,7.2,step);
    // First catch the observer, then release a little as the head catches up.
    const eyes=visible*clamp(.63*(az-out.yaw),-12*deg,14*deg);
    const vertical=visible*clamp(-.53*(el+out.pitch),-5*deg,5*deg);
    out.eyes=initial?eyes:follow(out.eyes,eyes,22,step);
    out.lift=initial?vertical:follow(out.lift,vertical,20,step);
    // Scapula and thorax start to follow after the neck has committed.
    // Small corrections of the eyes need almost no shoulder motion.
    const turn=out.yaw-road;
    const load=turn*(.18+.82*ramp(.082,.51,abs(turn)));
    scapula=initial?load:follow(scapula,load,10.3,step);
    out.lean=initial?load:follow(out.lean,scapula,8.2,step);
    const tilt=clamp(.061*out.lean-.039*(yaw-out.yaw),-.030,.052);
    out.roll=initial?tilt:follow(out.roll,tilt,6.7,step);
    const open=clamp((blinkAge-.109)/.229,0,1);
    out.blink=ramp(0,.102,blinkAge)*(1-open)**2*(1+.93*open);
    return out;
  }
  return {sample,reset:neutral};
};
