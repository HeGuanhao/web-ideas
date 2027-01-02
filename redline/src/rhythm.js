// Driver performance in seconds. No wall clock or random state in the score:
// it is safe to move backwards during the close-up of the glove.
globalThis.RedlineRhythm=function(hand){
  'use strict';
  const {min,max}=Math;
  const ramp=(a,b,t)=>{const k=max(0,min(1,(t-a)/(b-a)));return k*k*(3-2*k)};
  // Little, ring, middle, index. A leisurely arpeggio, a pause, then
  // a lighter reply with a different fingering. No note repeats on a loop
  // until the hand has completely settled after the previous phrase.
  const notes=[
    [.447,0,.77],[.598,1,.96],[.774,2,.99],[.949,3,.93],
    [1.541,2,.83],[1.749,1,.78],[1.904,2,.82],[2.115,3,.71]
  ];
  const mcp=new Float32Array(4),pip=new Float32Array(4),dip=new Float32Array(4);
  const resting=new Float32Array(4),down=new Float32Array(4);
  const keys={mcp,pip,dip,roll:0};
  function tap(t){
    mcp.fill(0);pip.fill(0);dip.fill(0);down.fill(0);resting.fill(0);
    let weight=0,settle=0;
    for(const [beat,i,gain] of notes){
      const x=t-beat;
      if(x<-.392||x>=.412)continue;
      const attack=.091+(i===0?.017:0);
      const prep=ramp(-.338,-attack-.009,x)*(1-ramp(-attack,.004,x));
      const roll=ramp(-.346,-.143,x)*(1.-ramp(-.124,.008,x));
      const land=ramp(-attack,0.,x)*(1.-ramp(.035,.176,x));
      const rebound=ramp(.041,.192,x)*(1.-ramp(.192,.384,x));
      // Lift from the large joint first. During recovery the last two
      // joints curl inwards, so the nail follows a curved path.
      const curl=ramp(-.278,-.098,x)*(1-ramp(-.093,0.,x));
      const active=hand.lift[i]*gain;
      mcp[i]+=active*(prep+.31*rebound);
      // Carry the whole proximal phalanx from the metacarpal. Only a
      // trace of passive curl trails the lift. A second large flexion
      // here would make the middle joint look like the active hinge.
      pip[i]-=active*(.108*curl+.038*rebound);
      dip[i]-=active*(.058*curl+.024*rebound);
      down[i]=max(down[i],land);
      weight=max(weight,(.93*roll+.297*rebound)*gain);
      settle=max(settle,land);
      if(i>0)resting[i-1]+=active*.129*(prep+rebound*.65);
      if(i<3)resting[i+1]+=active*.117*(prep+rebound*.55);
    }
    for(let i=0;i<4;i++){
      const a=down[i],contact=hand.press[i]*a;
      mcp[i]=(mcp[i]+resting[i])*(1.-a)+contact;
      pip[i]=(pip[i]-.092*resting[i])*(1.-a)+contact*hand.pip[i];
      dip[i]=(dip[i]-.051*resting[i])*(1.-a)+contact*hand.dip[i];
    }
    keys.roll=weight*(1.-settle);
    return keys;
  }
  // The lid covers the eye much faster than it opens. A second, partial
  // blink sometimes follows a change in gaze.
  function blink(x){
    // A quick sweep followed by a long, soft tail. The iris is only
    // briefly covered, never held for several identical frames.
    if(x<-.124||x>.246)return 0;
    if(x<0){
      const t=(x+.124)/.124;
      return t*t*t*(4.-3.*t);
    }
    const u=max(0,(x-.009)/.237);
    // Most of the return happens in the first third. Start at rest so
    // even a paused/reversed blink doesn't snap at the closed position.
    const k=u*(1.+.801*(1.-u));
    return (1.-k)*(1.-k)*(1.+2.*k);
  }
  function action(a,b,t){
    const x=max(0,min(1,(t-a)/(b-a)));
    const y=x*(1+.43*(1-x));
    return y*y*y*(10+y*(-15+6*y));
  }
  // The eye picks up the observer while the chin still faces the road.
  // Deceleration, a late shoulder turn and an independent return keep
  // the performance reversible when scrubbing the cinematic cut.
  function glance(t){
    const head=action(.038,.912,t)*(1-action(2.178,3.098,t));
    const hold=action(.26,1.18,t)*(1-action(2.385,3.327,t));
    const bank=action(.22,1.003,t)*(1-action(2.113,3.24,t));
    const target=action(-.105,.096,t)*(1-action(2.015,2.231,t));
    const dip=action(-.107,.24,t)*(1-action(.243,.925,t));
    const leave=action(2.033,2.417,t)*(1-action(2.424,3.273,t));
    const soften=action(.53,1.47,t)*(1-action(2.243,3.095,t));
    return {
      yaw:.087+.586*head+.029*(head-hold)-.016*soften,
      pitch:.008+.091*soften+.054*dip+.031*leave-.012*hold,
      tilt:-.012+.154*bank+.052*soften-.037*dip-.025*leave,
      eyes:.323*target+.041*(target-head)-.008*soften,
      lift:-.018*target-.021*dip+.027*leave,
      ribs:.619*hold+.044*(head-hold),
      blink:max(.42*blink(t-.054),blink(t-2.14),.039*soften),
      head,soften,target
    };
  }
  function idle(t){
    const phase=t%17.38;
    return max(blink((phase-3.86)*.97),blink((phase-9.14)*1.05),blink(phase-14.02),.38*blink(phase-14.48));
  }
  return {tap,blink,idle,notes,glance};
};
