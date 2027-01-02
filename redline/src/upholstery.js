// The backs and cushions use continuous, rounded cross sections.
// Pad edges, piping and recessed flutes share the underlying surface.
globalThis.RedlineUpholstery=function(S,kit){
  'use strict';
  const {group,oval,stick,tube,box,ring,series,patch,m}=S;
  const {rig,panel,perimeter,stitched,fastener,turns,trim}=kit;
  const {abs,max,min,pow,sqrt,sin,cos,exp,PI}=Math;
  const {chrome,alloy,ink}=m;
  const {cherry,welt,coal,hide,hideBlack,walnut,silver}=trim;
  const sq=x=>x*x, bump=(x,w)=>exp(-sq(x/w));
  const sat=x=>max(0,min(1,x)),soft=x=>sat(x)**2*(3-2*sat(x));
  // Each tuck is sewn down at its valley. Width and tension follow the cut
  // panel, so the grain can remain in metres across both bolsters and centre.
  function tuck(u){
    const t=.5+.5*cos(2*PI*u*3.5/.75);
    const valley=pow(1-t,5);
    return [.541*sqrt(t+.036)-.488*valley-.203,valley];
  }
  function pleat(frame,rows){
    const o=patch(frame,hide,rows.map(row=>row.map(p=>p.slice(0,3))));
    const uv=o.geometry.attributes.uv;
    let k=0;
    for(const row of rows)for(const p of row)uv.setXY(k++,p[3],p[4]);
    return o;
  }
  // Subdivide at the valley of every channel and the corner of each return.
  const cuts=[...series(12,t=>-.25*cos(PI*.5*t)-.75).slice(0,-1),
    ...series(98,t=>1.5*t-.75),...series(12,t=>.75+.25*sin(PI*.5*t)).slice(1)];
  const rise=[0,.012,.032,.058,.095,...series(17,t=>.135+.73*t),.91,.941,.958,.976,.988,.996,1];
  const length=[0,.009,.023,.044,.071,.104,...series(14,t=>.149+.666*t),.868,.91,.954,.983,1];
  function seat(sign){
    const x0=sign*.331,occupied=sign<0;
    const back=group(rig,x0,0,0,'Leather backrest');
    const height=u=>.871+.148*sqrt(max(0,1-u*u))-.068*u**6;
    function front(u,t,off=0){
      const a=abs(u),x=.253*u*(1-.023*bump(t-.39,.229));
      const y=.444+(height(u)-.444)*t;
      const dome=.032*bump(y-.518,.09);
      const z=.624+.194*(y-.7)+dome+.012*bump(y-.895,.089);
      const hold=.054*u*u+.041*bump(a-.882,.128)*(.6+.4*bump(y-.641,.217))*soft((1-t)/.22);
      const [rib,groove]=tuck(u);
      const end=soft((t-.015)/.097)*soft((1.-t)/.08);
      const flutes=end*soft((.816-a)/.071);
      const tension=1-.19*t-.09*u*u;
      const press=.0203*rib*flutes*tension;
      const top=.0275*(1-soft((1-t)/.066)*soft((1-a)/.061));
      // Light gathering where each pleat enters the bound top edge.
      const gather=.0017*sin(u*63.3+t*12)*bump(t-.954,.049)*sin(PI*flutes);
      const lower=soft((y-.47)/.064);
      const contact=occupied?1-.42*bump(x-.009,.173)*bump(y-.678,.246):1;
      const ao=(.48+.52*lower)*(1-.181*groove*flutes)*contact;
      return [x,y,z-hold-press+top+off+gather,ao,flutes*(.6+.4*tension)];
    }
    pleat(back,cuts.map(u=>rise.map(t=>front(u,t))));
    const frontPos=(u,t,z=0)=>front(u,t,z).slice(0,3);
    function rear(u,t){
      const [x,y]=frontPos(u,t);
      return [x,y,.775+.156*(y-.70)-.052*u*u-.019*bump(y-.97,.066)];
    }
    // A single rolled side wall wraps over the crown and meets a shaped rear.
    // Align the rim vertices with both skins, including at the top corners.
    const rim=[...cuts.map(u=>[u,1]),...rise.slice(0,-1).reverse().map(t=>[1,t]),
      ...cuts.slice(0,-1).reverse().map(u=>[u,0]),...rise.slice(1).map(t=>[-1,t])];
    const returnWall=rim.map(([u,t])=>{
      const [x,y,z]=frontPos(u,t),end=rear(u,t)[2];
      const dx=height(max(-1,u-.0001))-height(min(1,u+.0001));
      const ang=t===1?Math.atan2(.0000506,dx):t===0?-PI/2:u>0?0:PI;
      const leg=(offset,depth)=>[x+offset*cos(ang),y+offset*sin(ang),depth];
      return [leg(0,z),leg(.005,z+.009),leg(.008,z+.022),leg(.0085,.5*(end+z)),
        leg(.008,end-.022),leg(.005,end-.008),leg(0,end)];
    });
    patch(back,cherry,returnWall);
    const seatback=patch(back,trim.wool,cuts.map(u=>rise.map(t=>rear(u,t))));
    const {position,uv}=seatback.geometry.attributes;
    for(let j=0;j<position.count;j++)
      uv.setXY(j,position.getX(j)*3.78,position.getY(j)*3.78);
    const rimAt=(u,t)=>{const [x,y,z]=frontPos(u,t);return [x,y,z+.001]};
    const crown=[...rise.slice(1,-1).map(t=>rimAt(-1,t)),...cuts.map(u=>rimAt(u,1)),
      ...rise.slice(1,-1).reverse().map(t=>rimAt(1,t))];
    tube(back,welt,crown,.0039,128,false,9);
    stitched(back,series(84,t=>frontPos(sin(PI*(t-.5))*.945,.958,-.0009)),.0051,.00042);
    for(const k of [-1,1]){
      stitched(back,series(36,t=>frontPos(k*.946,.065+t*.894,-.0011)),.0051,.00038);
      // The two longer seams flank the seven pleated centre rolls.
      const seam=series(29,t=>frontPos(k*.75,.036+t*.915,-.001));
      tube(back,welt,seam,.00175,30,false,6);
      stitched(back,series(32,t=>frontPos(k*.796,.066+t*.865,-.0012)),.0054,.00036);
    }
    const bound=series(88,t=>{
      const [x,y,z]=rear(sin((t-.5)*PI)*.983,.963);
      return [x,y,z+.00075];
    });
    tube(back,welt,bound,.0022,62,false,7);
    for(const k of [-1,1])tube(back,welt,series(23,t=>{
      const [x,y,z]=rear(.983*k,.158+.805*t);
      return [x,y,z+.00075];
    }),.0022,22,false,7);

    // The two seats share a pattern. Only the driver's panel is compressed
    // under the thighs. The inside return clears the handbrake and buckle.
    function pad(u,t,off=0){
      const a=abs(u),x=u*(.239+.006*sign*u);
      const z=.04+.569*t+.041*u**6*(1.-t);
      const bolster=.042*bump(a-.878,.116)*(.57+.43*sin(PI*t))+.011*u*u;
      const pressure=bump(abs(x-.009)-.095,.069)*(.34+.66*bump(z-.171,.154));
      const compress=occupied?.0131*pressure:0;
      const crown=.023*bump(z-.111,.132)+.008*bump(z-.429,.13)-.003*bump(z-.266,.075);
      const [rib,groove]=tuck(u);
      const flutes=soft((.814-a)/.076)*soft(t/.108)*soft((1.-t)/.16);
      const lip=.034*soft((.095-t)/.095)+.024*soft((a-.94)/.06);
      const y=.462+bolster+crown-lip-compress-.016*soft((t-.795)/.205)
        +.0179*rib*flutes+off;
      const contact=occupied?1-.54*pressure-.13*bump(x-.009,.165):1;
      const rear=.498+.502*soft((.947-t)/.159);
      const sides=1-.128*soft((a-.88)/.12);
      return [x,y,z,contact*rear*sides*(1-.182*groove*flutes),flutes*.91];
    }
    const padPos=(u,t,h=0)=>pad(u,t,h).slice(0,3);
    pleat(back,cuts.map(u=>length.map(t=>pad(u,t))));
    const surround=[...cuts.map(u=>padPos(u,0)),...length.slice(1).map(t=>padPos(1,t)),
      ...cuts.slice(0,-1).reverse().map(u=>padPos(u,1)),...length.slice(0,-1).reverse().map(t=>padPos(-1,t))];
    patch(back,cherry,surround.map(([x,y,z])=>{
      const at=(f,h)=>[x*f,h,.343+(z-.343)*f];
      return [[x,y,z],at(1.014,y-.007),at(1.021,y-.017),at(1.024,.393),at(1.015,.361),at(.98,.345)];
    }));
    tube(back,welt,surround.slice(0,-1),.0033,156,true,8);
    const frontSeam=series(72,t=>padPos(2*t-1,.06,.00085));
    stitched(back,frontSeam,.005,.00041);
    for(const k of [-1,1]){
      tube(back,welt,series(24,t=>padPos(k*.75,.079+.736*t,.001)),.0014,20,false,6);
      stitched(back,series(35,t=>padPos(k*.79,.077+.729*t,.0017)),.0051,.00041);
      box(back,coal,k*.154,.278,.35,.047,.078,.587);
      box(back,alloy,k*.154,.336,.364,.053,.022,.571);
      oval(back,coal,k*.244,.439,.59,.014,.059,.055,22);
      oval(back,chrome,k*.258,.439,.59,.006,.042,.041,18);
      ring(back,ink,k*.262,.439,.59,.024,.002,'x',30,6);
      oval(back,alloy,k*.263,.439,.59,.007,.016,.016,14);
    }
    panel(back,hideBlack,0,.349,.343,.472,.565,.032,.035,'flat');
    const latch=group(back,-sign*.234,.481,.485);
    latch.rotation.z=-sign*.07;
    panel(latch,coal,0,0,0,.034,.063,.063,.007);
    panel(latch,ink,0,.031,0,.027,.049,.005,.006,'flat');
    panel(latch,m.red,0,.033,0,.021,.041,.006,.005,'flat');
    for(let k=-1;k<=1;k++)box(latch,cherry,0,.0363,k*.005,.014,.0011,.0017);
  }
  function door(sign){
    const side=group(rig,sign*.642,0,.342,'Door card');
    side.rotation.y=-sign*PI/2;
    // Door reveal in car space. The backing forks around the A-pillar and
    // the raised hide and veneer start behind the dashboard's return.
    panel(side,coal,-.518*sign,.701,-.02,.285,.201,.011,.005);
    // A padded return closes the shadow gap. Its edges clear the curved
    // black knee roll, the front of the dash and the moving door's lip.
    const jamb=series(22,t=>{
      const y=.312+t*.481,z=min(-.098,-.107-.083*(y-.742));
      const inset=.011*soft((y-.584)/.071);
      const at=(d,p)=>[sign*(d-.342),y,p];
      return [at(-.163,-.031),at(z,-.003),at(z+.008,.002+inset),
        at(-.081,.007+inset),at(-.073,.006+inset),at(-.067,-.0007+inset),at(-.065,-.017)];
    });
    patch(side,hideBlack,jamb);
    tube(side,coal,jamb.map(row=>row[5]),.0026,22,false,7);
    panel(side,coal,.122*sign,.511,-.004,1.091,.582,.041,.044);
    panel(side,hideBlack,.097*sign,.607,.022,.994,.354,.023,.046);
    panel(side,cherry,.05*sign,.606,.034,.873,.263,.011,.029);
    panel(side,hideBlack,-.388*sign,.624,.033,.017,.3,.011,.007);
    // A lower sill, a lightly pleated insert and a capped sill rail are three
    // separate returns. Their upper edge sweeps upwards towards the rear deck.
    const card=(u,t)=>{
      const x=.825*(u-.5)+.042,lo=.489+.02*soft((x-.211)/.172);
      const crown=.715+.018*soft((x+.194)/.476)-.01*bump(x+.37,.148);
      const g=.5+.5*cos(2*PI*u*13),fold=g**3.25;
      const stop=soft(t/.143)*soft((1-t)/.141);
      const lift=(.35+.65*stop)*(.9-.53*soft((x-.114)/.28));
      const shade=1-.27*fold-.189*(1-stop);
      return [x*sign,lo+(crown-lo)*t,.0404+.0132*lift*(1-.74*g-.26*fold),shade,.79];
    };
    pleat(side,series(156,u=>[0,.062,.134,.347,.664,.876,.954,1].map(t=>card(u,t))));
    for(const h of [0,1]){
      const path=series(28,t=>{
        const [x,y]=card(t,h);
        return [x,y,.044];
      });
      tube(side,welt,path,.0045,24,false,8);
      stitched(side,path.map(([x,y,z])=>[x,y+.0084*(h?1:-1),.0401]),.0054,.00042);
    }
    const cap=series(28,u=>{
      const x=sign*(-.408+1.078*u),z=.342+sign*x;
      return [x,.775+.041*bump(z-.1,1.07),.013];
    });
    tube(side,hideBlack,cap,.022,34,false,14);
    oval(side,hideBlack,...cap[0],.016,.022,.022,18);
    tube(side,alloy,cap.map(([x,y,z])=>[x,y-.023,z+.014]),.004,36);
    oval(side,alloy,cap[0][0],cap[0][1]-.023,cap[0][2]+.014,.004,.004,.004,12);
    const rail=series(30,u=>{
      const x=sign*((u-.5)*.864+.048),z=.342+sign*x;
      return [x,.743+.018*bump(z-.21,1.17),.035];
    });
    patch(side,walnut,rail.map(([x,y,z])=>[[x,y-.012,z],[x,y-.009,z+.003],[x,y+.009,z+.003],[x,y+.011,z]]));
    tube(side,silver,rail.map(([x,y,z])=>[x,y-.011,z+.002]),.0016,24,false,6);
    for(const k of [-1,1])fastener(side,sign*(.048+k*.412),k<0?.759:.756,.038,.0046,silver);

    // A bowed leather handle leaves a usable finger gap between the strap
    // and its shadowed recess. Two pressed ferrules wrap around the ends.
    const arm=group(side,sign*-.009,.579,.053);
    arm.rotation.z=sign*.051;
    panel(arm,welt,0,0,-.001,.36,.087,.012,.037);
    panel(arm,hideBlack,0,0,.002,.35,.08,.009,.036);
    panel(arm,ink,0,0,.006,.28,.056,.004,.027);
    const grip=(u,v,q)=>{
      const r=1-soft((abs(u)-.59)/.36);
      return [.155*u,v*(.84+.16*r)+.0085*r,.015+.043*r+q];
    };
    const section=perimeter(.056,.029,.01,3);
    patch(arm,hideBlack,series(28,t=>[...section,section[0]].map(([y,z])=>grip(t*2-1,y,z))));
    for(const k of [-1,1]){
      stitched(arm,series(30,t=>grip((2*t-1)*.843,k*.0184,.0149)),.0048,.00043);
      tube(arm,welt,series(26,t=>grip((2*t-1)*.879,k*.026,.0107)),.0014,24,false,6);
      panel(arm,coal,k*.151,0,.016,.048,.079,.029,.012);
      panel(arm,silver,k*.151,0,.032,.044,.075,.007,.011);
      panel(arm,silver,k*.151,0,.036,.036,.065,.004,.008);
      fastener(arm,k*.151,0,.039,.0062,silver);
    }
    // The two escutcheons sit against the door card. A turned return,
    // a recessed fibre washer and a slotted pivot screw are separate pieces.
    for(const [latch,along,h,dx,dy] of [[0,-.313,.598,.097,-.041],[1,.073,.68,-.135,.012]]){
      const hand=group(side,sign*along,h,.052,latch?'Door release':'Window winder');
      turns(hand,coal,[[.027,-.012],[.034,-.009],[.035,.001],[.033,.004],[.024,.006]]);
      turns(hand,silver,[[.033,.003],[.0328,.006],[.031,.0087],[.026,.0096],[.023,.009]]);
      ring(hand,chrome,0,0,.0088,.0303,.00117,'z',48,6);
      turns(hand,coal,[[.025,.008],[.024,.0095],[.022,.01],[.019,.008],[.016,.008],[.011,.013]]);
      turns(hand,silver,[[.014,.008],[.016,.011],[.016,.017],[.013,.026],[.012,.028],[.003,.028]]);
      ring(hand,chrome,0,0,.0112,.0162,.00083,'z',32,5);
      ring(hand,ink,0,0,.028,.0082,.00091,'z',30,5);
      fastener(hand,0,0,.028,.0068,silver);

      // Lift the lever away from the card to leave space for fingers. The
      // blade has a teardrop end and a narrow enamel insert over its crown.
      function lever(t,v,f){
        const end=latch?sqrt(max(.00001,1-sq(max(0,(t-.915)/.085)))):1;
        const width=latch?.0107-.005*soft(t/.399)+.0059*bump(t-.809,.161):.0088-.0032*soft(t/.601);
        const z=.0185+(latch?.034:.016)*soft(t/.687)-(latch?.0041:0)*soft((t-.83)/.17);
        const up=dy*t+(latch?.0095:.0034)*sin(t*PI);
        return [sign*dx*t,up+end*width*v,z+end*f*(latch?.0056:.0048)];
      }
      const power=x=>Math.sign(x)*pow(abs(x),.675);
      const stations=[...series(26,t=>t*.91),.933,.954,.972,.983,.994,.999,1];
      patch(hand,silver,stations.map(t=>series(16,k=>lever(t,power(cos(2*PI*k)),power(sin(2*PI*k))))));
      const midline=(u,s,extra=0)=>{
        const t=.173+u*(latch?.769:.69),a=sqrt(max(.0001,1-sq(2*u-1)));
        const k=(latch?.46:.27)*a*s,cube=pow(max(0,1-abs(k)**3),1/3);
        return lever(t,k,cube+.046+extra);
      };
      patch(hand,chrome,series(24,u=>series(4,t=>midline(u,2*t-1))));
      patch(hand,coal,series(24,u=>series(4,t=>midline(.016+u*.968,(2*t-1)*.782,.042))));
      if(latch){
        for(const k of [-1,1]){
          const edge=series(24,t=>lever(.138+.816*t,k*.829,.731));
          tube(hand,chrome,edge,.00076,24,false,6);
        }
        // Two short metal bars break the otherwise dark inlay at its nose.
        for(const u of [.79,.836])stick(hand,silver,midline(u,-.699,.085),midline(u,.699,.085),.00056,.00056,6);
      }else{
        const end=group(hand,...lever(1,0,0));
        turns(end,chrome,[[.0083,-.0051],[.0101,-.0022],[.0103,.007],[.0088,.012],[.0077,.014]],24);
        ring(end,ink,0,0,.012,.0095,.00128,'z',22,6);
        // Scalloped bakelite disc on a freely rotating chromed spindle.
        const profile=[[.0075,.009],[.013,.0096],[.0152,.012],[.0158,.014],
          [.0179,.026],[.0176,.029],[.0168,.031],[.0137,.0326],[.0084,.0335],[.004,.033]];
        patch(end,coal,series(96,t=>profile.map(([r,z])=>{
          const wave=1-.055*pow(.5+.5*cos(PI*48*t),1.58)*bump(z-.02,.0107);
          return [r*wave*cos(PI*2*t),r*wave*sin(PI*2*t),z];
        })));
        ring(end,silver,0,0,.033,.0082,.00077,'z',28,6);
        ring(end,chrome,0,0,.0318,.0147,.00057,'z',34,6);
        turns(end,ink,[[.0083,.031],[.0081,.0331],[.004,.0335]],24);
        fastener(end,0,0,.0334,.0059,silver);
      }
    }
    // Bound expandable map pocket, dark inner lining visible over its lip.
    panel(side,ink,-sign*.053,.391,.036,.61,.153,.012,.03);
    const pocket=(u,t)=>[sign*(-.053+.302*u),.321+.137*t-.014*(1-u*u)*t,.041+.028*t*(1-u**6)];
    patch(side,hideBlack,series(30,u=>series(6,t=>pocket(2*u-1,t))));
    tube(side,cherry,series(24,t=>pocket(2*t-1,1)),.0046,24,false,7);
    stitched(side,series(28,t=>pocket(2*t-1,.932)),.0054,.00044);
  }
  for(const sign of [-1,1]){if(!S.ensembleExport)seat(sign);door(sign)}
  // Match the shallow parabolic crown at the front of the boot lid. A leather
  // tonneau with a reinforced hem closes the opening above the rear bulkhead.
  box(rig,coal,0,.508,.982,1.35,.594,.071);
  function tonneau(u,t,off=0){
    const x=.666*u,lead=.804+.042*u**4,z=lead+(1.023-lead)*t;
    const crown=.8236+.056*(1-u*u);
    const gather=.0027*sin(10.85*PI*u+.71*t)*bump(t-.78,.19);
    const height=.827-.019*u*u;
    return [x,height+(crown-height)*soft(t)+.008*sin(PI*t)+gather+off,z];
  }
  const cover=series(82,u=>series(12,t=>tonneau(2*u-1,t)));
  patch(rig,hideBlack,cover);
  const apron=(x,y,z)=>[[x,y,z],[x,y-.019,z-.004],[x,.777,z-.008],[x,.45,.849]];
  patch(rig,hideBlack,cover.map(row=>apron(...row[0])));
  patch(rig,coal,cover.map(row=>apron(...row.at(-1))));
  for(const k of [0,82])patch(rig,hideBlack,cover[k].map(p=>apron(...p)));
  tube(rig,welt,series(46,t=>tonneau(2*t-1,0,.0009)),.0043,46,false,8);
  stitched(rig,series(56,t=>tonneau((2*t-1)*.987,.047,.001)),.0057,.00044);
  stitched(rig,series(72,t=>tonneau((2*t-1)*.987,.911,.001)),.0057,.00044);
  for(let k=-5;k<=5;k++){
    const u=k*.1775;
    const pin=group(rig,...tonneau(u,.797,.0018));
    pin.rotation.z=-.16*u;
    oval(pin,coal,0,0,0,.009,.0022,.009,10);
    oval(pin,alloy,0,.0018,0,.0076,.0028,.0076,12);
    ring(pin,ink,0,.0042,0,.0027,.00055,'y',13,4);
  }
};
