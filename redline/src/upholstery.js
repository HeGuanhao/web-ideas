// The backs and cushions use continuous, rounded cross sections.
// Pad edges, piping and recessed flutes share the underlying surface.
globalThis.RedlineUpholstery=function(S,kit){
  'use strict';
  const {T,group,oval,stick,tube,box,ring,series,patch,m}=S;
  const {rig,panel,stitched,trim}=kit;
  const {abs,max,min,pow,sqrt,sin,cos,exp,PI}=Math;
  const {chrome,alloy,black,ink}=m;
  const {cherry,welt,coal,hide,hideBlack,edge,twill,carpet}=trim;
  const sq=x=>x*x, bump=(x,w)=>exp(-sq(x/w));
  const sat=x=>max(0,min(1,x)),soft=x=>sat(x)**2*(3-2*sat(x));
  const stop=u=>soft((.987-abs(u))/.105);
  function roll(x,sep){
    const h=.5+.5*cos(2*PI*x/sep);
    return .41*pow(h,.78)-.59*pow(1-h,5.1);
  }
  function seat(sign){
    const x0=sign*.331;
    const back=group(rig,x0,0,0,'Leather backrest');
    function front(u,t,off=0){
      const x=.268*u;
      const yTop=.877+.147*sqrt(max(0,1-u*u))-.069*u**6;
      const y=.452+(yTop-.452)*t;
      const dome=.032*exp(-sq((y-.51)/.088));
      const z=.62265+.194*(y-.7)+dome+.012*bump(y-.895,.089);
      const turn=.039*u*u+.024*u**6;
      const quilt=.0148*roll(x,.058)*stop(u)*soft(t/.13)*soft((1.-t)/.066);
      const rollTop=.023*soft((t-.915)/.085)+.017*soft((abs(u)-.931)/.069);
      return [x,y,z-turn-quilt+rollTop+off];
    }
    const sweep=series(164,u=>series(35,t=>front(2*u-1,t)));
    patch(back,hide,sweep);
    // The padding wraps into a single box pleat beneath the outer cord.
    const profile=series(164,u=>{
      const v=2*u-1,[x,y,z]=front(v,1);
      return [[x,y-.001,z-.001],[x,y+.005,z+.012],[x,y+.007,z+.032],[x,y+.001,z+.062],
              [x,y-.018,z+.081],[x,.701,.81-.042*v*v],[x,.471,.763-.021*v*v],[x,.43,.739]];
    });
    patch(back,cherry,profile);
    for(const k of [-1,1]){
      const ix=k===-1?0:164;
      const edgeRow=sweep[ix];
      patch(back,cherry,edgeRow.map(([x,y,z],i)=>{
        const t=i/35,mid=.674+.094*t;
        return [[x,y,z],[x*1.016,y,z+.014],[x*1.022,y,mid-.08],[x*1.016,y,mid-.037],[x,y,mid]];
      }));
      // Seal the narrow outside return along the rear contour.
      const strip=[...edgeRow,...profile[ix].slice(1)];
      patch(back,cherry,strip.map(p=>[p,[k*.267,.683,.652]]));
      const cord=series(32,t=>front(k*.96,t,-.0028));
      tube(back,welt,cord,.0035,40,false,9);
      stitched(back,series(32,t=>front(k*.938,t,-.0014)),.0047,.00031);
    }
    tube(back,welt,series(64,u=>front(u*2-1,.977,-.0024)),.0042,88,false,12);
    stitched(back,series(128,u=>front(2*u-1,.954,-.0012)),.0048,.00035);
    for(let i=-4;i<=3;i++){
      const u=(i+.5)*.058/.268;
      const pts=series(22,v=>front(u,.047+v*.881,-.00048));
      tube(back,cherry,pts,.00123,32,false,6);
    }
    // Matching seat cushion, with relief under the driver's thighs.
    function pad(u,t,off=0){
      const x=u*.241;
      const z=.043+.592*t+.047*u**4*(1.-t);
      const bolster=.037*bump(abs(u)-.876,.164)+.013*u*u;
      const compress=sign<0?.0111*bump(abs(x)-.095,.079):-.002;
      const crown=.016*bump(z-.109,.168)+.009*bump(z-.431,.147);
      const y=.454+bolster+crown-.027*u**14-compress-.032*soft((.11-t)/.11)
        +.0095*roll(x,.056)*stop(u)*soft(t/.13)+off;
      return [x,y,z];
    }
    patch(back,hide,series(140,u=>series(24,t=>pad(2*u-1,t))));
    const surround=[...series(90,t=>pad(2*t-1,0)),...series(38,t=>pad(1,t)).slice(1),
      ...series(56,t=>pad(1-2*t,1)).slice(1),...series(38,t=>pad(-1,1-t)).slice(1)];
    patch(back,cherry,surround.map(([x,y,z])=>{
      const at=(f,h)=>[x*f,h,.343+(z-.343)*f];
      return [[x,y,z],at(1.023,y-.015),at(1.026,.394),at(1.011,.358),at(.95,.345)];
    }));
    tube(back,welt,surround.slice(0,-1),.0033,154,true,10);
    for(const k of [-1,1]){
      stitched(back,series(35,t=>pad(k*.78,t,.0017)),.0045,.00036);
      box(back,coal,k*.154,.278,.35,.047,.078,.587);
      box(back,alloy,k*.154,.336,.364,.053,.022,.571);
      oval(back,coal,k*.244,.439,.59,.014,.059,.055,24);
      oval(back,chrome,k*.258,.439,.59,.006,.042,.041,22);
      ring(back,ink,k*.262,.439,.59,.024,.002,'x',30,6);
      oval(back,alloy,k*.263,.439,.59,.007,.016,.016,14);
    }
    panel(back,hideBlack,0,.349,.343,.472,.565,.032,.035,'flat');
    // Recessed sash buckle at the inner bolster.
    const latch=group(back,-sign*.234,.482,.485);
    latch.rotation.z=-sign*.07;
    panel(latch,coal,0,0,0,.034,.063,.063,.007);
    panel(latch,m.red,0,.033,0,.021,.041,.008,.005,'flat');
  }
  function door(sign){
    const side=group(rig,sign*.642,0,.342,'Door card');
    side.rotation.y=-sign*PI/2;
    panel(side,coal,0,.511,-.004,1.371,.582,.041,.044);
    panel(side,hideBlack,0,.607,.022,1.217,.354,.023,.046);
    panel(side,cherry,-.013,.606,.035,1.04,.267,.013,.029);
    // Ribbed leather insert between the upper bolster and the door pocket.
    const roll=(s,t)=>[(s-.5)*.99-.018,.498+.215*t,.047+.0074*pow(.5-.5*cos(2*PI*s*15),.53)*(.4+.6*sin(t*PI))];
    patch(side,hide,series(152,u=>series(6,t=>roll(u,t))));
    for(const h of [.485,.723]){
      const path=series(14,t=>[(t-.5)*1.056-.003,h-.014*sq(2*t-1),.051]);
      tube(side,welt,path,.0045,20);
      stitched(side,path.map(([x,y,z])=>[x,y+.008,z+.001]),.005,.00042);
    }
    for(const u of [-1,1]){
      oval(side,alloy,u*.511,.61,.047,.009,.009,.0045,12);
      stick(side,ink,[u*.511-.004,.61,.051],[u*.511+.004,.61,.051],.00086);
    }
    const top=series(28,u=>{
      const x=(u-.5)*1.34, z=.342+sign*x;
      return [x,.775+.041*exp(-sq((z-.1)/1.07)),.013];
    });
    tube(side,hideBlack,top,.022,36,false,15);
    tube(side,alloy,top.map(([x,y,z])=>[x,y-.023,z+.014]),.004,38);
    const arm=group(side,sign*-.012,.588,.059);
    arm.rotation.z=-sign*.041;
    panel(arm,hideBlack,0,0,.027,.377,.069,.075,.031);
    panel(arm,coal,0,-.028,.023,.327,.05,.06,.021);
    const line=series(16,t=>[(t-.5)*.329,.015,.0651]);
    stitched(arm,line,.0045,.00036);
    tube(arm,alloy,line.map(([x,y,z])=>[x,y-.03,z-.001]),.0023,16);
    for(const x of [-.141,.141]){
      oval(arm,chrome,x,.005,.066,.006,.006,.002,14);
    }
    // Individual chrome window crank, latch, hidden underside return springs.
    for(const [j,along,h,d] of [[0,-.367,.588,.114],[1,.205,.708,.147]]){
      const hand=group(side,sign*along,h+.011,.049);
      for(const [r,z,mat] of [[.035,0,ink],[.03,.007,chrome],[.022,.012,coal],[.014,.017,chrome]]){
        stick(hand,mat,[0,0,z-.005],[0,0,z+.005],r,r,26);
      }
      const dx=sign*d*(j?-1:1),dy=j?.012:-.042;
      stick(hand,alloy,[0,0,.022],[dx,dy,.034],.011,.007,12);
      stick(hand,chrome,[dx,dy,.029],[dx,dy,.057],.008,.009,12);
      if(!j)oval(hand,coal,dx,dy,.058,.021,.021,.021,22);
      else tube(hand,chrome,[[0,0,.019],[dx*.48,dy*.62,.044],[dx,dy,.06]],.009,16);
    }
    panel(side,hideBlack,.043,.392,.044,.724,.16,.033,.036);
    tube(side,cherry,series(16,t=>[(t-.5)*.704+.044,.461,.06+.008*sin(PI*t)]),.005,24);
    stitched(side,series(16,t=>[(t-.5)*.679+.044,.452,.061]),.0046,.00043);
  }
  for(const sign of [-1,1]){seat(sign);door(sign)}
  // Finish the gap between the backrests and the rear deck.
  box(rig,coal,0,.508,.982,1.35,.594,.071);
  panel(rig,hideBlack,0,.807,.893,1.34,.244,.024,.028,'flat');
  tube(rig,welt,series(24,t=>[(t-.5)*1.29,.819,.826+.044*sq(t-.5)]),.0063,30);
  for(let k=-5;k<=5;k++)oval(rig,alloy,k*.118,.822,.944,.008,.003,.008,10);
};
