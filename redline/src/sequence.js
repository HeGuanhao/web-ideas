// The impact slows into a short hold. Frame scrubbing and the seconds
// counter use the same time map as playback, independent of refresh rate.
globalThis.RedlineTime=(()=>{
  const steps=1000,times=new Float64Array(steps+1);
  for(let i=0;i<steps;i++){
    const t=(i+.5)/steps;
    times[i+1]=times[i]+4.56/steps*(1.+.92*Math.exp(-(((t-.352)/.138)**2)));
  }
  function elapsed(t){
    const p=Math.max(0,Math.min(t,1))*steps,j=Math.min(steps-1,Math.floor(p));
    return times[j]+(times[j+1]-times[j])*(p-j);
  }
  function frame(seconds){
    if(seconds<=0)return 0;
    if(seconds>=times[steps])return 1;
    let a=0,b=steps;
    while(b>a+1){
      const mid=(a+b)>>1;
      if(times[mid]>seconds)b=mid;else a=mid;
    }
    return (a+(seconds-times[a])/(times[b]-times[a]))/steps;
  }
  function settle(p){
    const ease=t=>t>=1?1:t<=0?0:t*t*(3-2*t);
    return ease((p-.348)/.22)*(1-ease((p-.573)/.24));
  }
  return {elapsed,frame,settle,still:.558};
})();

// label, target x y z, azimuth, elevation, distance, gate height, min width, bank
// Exterior presets use the automatic perspective fit in framing.js.
globalThis.RedlineShots={
  0:[['海报'],['车头',0,0,0,.319,.091,8.95],['车尾',0,0,0,2.41,.065,8.21],
     ['俯视',0,0,0,1.687,1.364,8.82]],
  4:[['肖像'],
     ['眼神',-.382,1.140,.349,1.137,.024,1.133,.189,.209,-.043],
     ['手套',-.846,.801,.116,1.327,.214,.865,.247,.263,-.047],
     ['后颈',-.311,1.169,.452,3.667,.341,.891,.36,.368,-.026]],
  2:[['全景'],
     ['仪表',.009,.741,-.084,3.432,.287,.624,.416,.608,-.01],
     ['脚舱',-.346,.304,-.376,3.291,.766,.305,.274,.414,.013],
     ['座椅',.231,.729,.427,-.394,.71,.735,.955,.918,-.022]]
};
