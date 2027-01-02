globalThis.RedlineCar = function(S) {
  'use strict';
  const {vec,group,box,oval,ring,tube,stick,patch,series,batch,surface,m}=S;
  const {sin,cos,sqrt,abs,PI,exp,max,min}=Math,tau=PI*2;
  const {paint,chrome,alloy,rubber,black,ink,red,lamp,tail,glass,ivory}=m;
  const root=group(null,0,0,0,'Roadster'),body=group(root,0,0,0,'Coachwork'),wheels=[];
  const bump=(z,c,r)=>exp(-(((z-c)/r)**2));
  const fx=-1.338,bx=1.372,r=.356,front=-2.108,rear=2.108;
  const fade=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
  const ends=z=>live?fade((abs(z)-1.778)/.323):0;
  const apron=z=>{
    const t=min(1,max(0,(abs(z)-1.775)/.333));
    return .142+.036*(z/rear)**10+(!live?0:z<0?.045:.012)*t*t*(3-2*t);
  };
  // The section rails run right through the doors and over both wheel arches.
  function section(z) {
    const f=bump(z,fx,.604),b=bump(z,bx,.528),q=abs(z)/rear,p=q**10;
    const taper=live?(z<0?.115:.088):(z<0?.128:.115);
    const w=.842+.062*f+.082*b-taper*p;
    const h=.795+(live?.146:.181)*f+.181*b-(z<0?.081:live?.066:.199)*p+.032*bump(z,-.15,.8);
    const c=.789+.031*f-(live&&z>0?.083:.057)*p+.035*bump(z,-.06,1.06)+.031*b;
    const dz=min(abs(z-fx),abs(z-bx));
    const lower=dz<.408?.336+sqrt(.408**2-dz**2):apron(z);
    const span=w*.812;
    const inner=min(.666,span)-(live?.0125*fade((abs(z)-1.65)/.19)*max(0,1-abs(span-.666)/.05)**2:0);
    return {f,b,w,h,c,lower,inner};
  }
  // Form the complete side before cutting the wheel opening. Along the
  // opening, 'lower' moves up by 60 cm. It must not pull the outer panel in.
  function flank(z,y){
    const {w,h}=section(z);
    const floor=apron(z);
    const u=(h-.145-y)/(h-.145-floor);
    // A shallow break at the valance returns below the bumper instead of
    // letting the quarters curl all the way inward like a continuous sphere.
    const side=.091*u*u+.015*u**4;
    const end=.044*u*u+.18*max(0,u-.707)**1.08;
    return w*(1-side+ends(z)*(side-end));
  }
  function skin(s,z,u,offset=0) {
    const {w,h,lower}=section(z);
    const y=h-.145+(lower-h+.145)*u;
    return [s*((live?flank(z,y):w*(1-.106*u*u))+offset),y,z];
  }
  // Evaluate the normal along both surface directions, independently. Area-
  // weighted triangles used to kink the softbox reflection where a door line
  // introduced a short extra section between two longer ones.
  const live=!!globalThis.RedlineCoachwork;
  const wire=live?surface('Laced steel',0xbda9a1,22):chrome;
  const tire=live?surface('Tyres • cross plies',0x252424,21):rubber;
  const rolling=live?RedlineWheels(S,fair,tire,wire):null;
  function fair(parent,mat,rows,closed=false){
    const part=patch(parent,mat,rows);
    if(!live)return part;
    const n=part.geometry.attributes.normal;
    const u=vec(),v=vec(),normal=vec(),pa=vec(),pb=vec(),pc=vec();
    const axis=(out,before,centre,after)=>{
      pa.fromArray(before);pb.fromArray(centre);pc.fromArray(after);
      pa.sub(pb);pc.sub(pb);
      const a=pa.length(),b=pc.length();
      if(a<1e-8)return out.copy(pc).normalize();
      if(b<1e-8)return out.copy(pa).normalize().negate();
      return out.copy(pc).multiplyScalar(a/b).addScaledVector(pa,-b/a).normalize();
    };
    const end=rows.length-1;
    for(let i=0;i<=end;i++){
      const prev=rows[i>0?i-1:closed?end-1:0];
      const next=rows[i<end?i+1:closed?1:end];
      const row=rows[i];
      for(let j=0;j<row.length;j++){
        const p=row[j];
        axis(u,prev[j],p,next[j]);
        axis(v,row[max(0,j-1)],p,row[min(row.length-1,j+1)]);
        normal.crossVectors(u,v);
        if(normal.lengthSq()<1.e-12)continue;
        normal.normalize();
        n.setXYZ(i*row.length+j,normal.x,normal.y,normal.z);
      }
    }
    return part;
  }
  const zList=series(156,q=>front+(rear-front)*q).filter(z=>
    !live||min(abs(z-fx),abs(z-bx))>.409);
  for(const z of [fx,bx]){
    if(live){
      zList.push(z-.40805,...series(56,t=>z-.4079997*cos(t*PI)),z+.40805);
    }else for(const d of [-1,1])zList.push(z+.40805*d,z+.40795*d,z+.4076*d,z+.405*d,z+.402*d);
  }
  zList.push(-.34,1.017);zList.sort((a,b)=>a-b);
  function shoulder(s,z) {
    const {w,h,c,lower,inner}=section(z);
    const e=h-c;
    const row=[
      [inner*s,c,z],[(inner*.65+w*.35)*s,c+e*.75+.005,z],
      [(inner*.46+w*.54)*s,h-.002,z],[w*s*.924,h-.009,z],
      [w*s*.957,h-.023,z],[w*s*.981,h-.048,z],[w*s*.995,h-.084,z],[w*s,h-.145,z]];
    if(live&&(z<=-.34||z>=1.017)){
      const k=min(1,(z<0?-.34-z:z-1.017)/.297);
      const t=k*k*(3-2*k);
      row[1][0]-=s*.09*(w-inner)*t;
      row[1][1]+=((.306-.75)*e-.005)*t;
      row[2][1]+=(.0012-.053*max(0,e))*t;
      row[3][1]+=.0069*t;
      // The crown rolls over a narrower radius towards the lamp buckets.
      const lift=fade((abs(z)-.936)/.988);
      row[3][0]+=s*.0075*lift;
      row[4][1]+=.0103*lift;
      row[5][0]+=s*.0081*lift;
      row[5][1]+=.0117*lift;
      row[6][0]+=s*.004*lift;
    }
    const inset=ends(z);
    for(let i=1;i<=8;i++){
      const shift=i===5?.047:i===6?-.018:i===7?-.029:0;
      row.push(skin(s,z,i/8+inset*shift));
    }
    return row;
  }
  const deck=(x,z)=>{
    const {c,h,inner}=section(z);
    const lead=live&&z<-.914?.078*((z+.914)/1.194)**2:0;
    const rise=.056+.036*bump(z,fx,.87)-lead-(live&&z>0?.025*fade((z-1.42)/.688):0);
    const roll=live?min(1,max(0,(z<0?-.34-z:z-1.017)/.28)):0;
    const returnSlope=roll*max(0,2*rise+.87*(h-c));
    // Shallow pressed shoulders on the hood, a flatter panel on the boot.
    const fold=roll*(z<0?.0098:.0046)*bump(abs(x),.683,.103)*(1-x**12);
    const crown=c+rise*(1-x*x)-returnSlope*(1-abs(x))*x**8+fold;
    if(live&&z>-.919&&z<0){
      const a=max(0,min(1,(z+.919)/.579)),k=a*a*(3.-2.*a);
      const at=x*inner;
      const lip=.849-.027*(at/.707)**2;
      return [at,crown+(lip-crown)*k,z+.107*k*x*x];
    }
    return [x*inner,crown,z-.056*(1-x*x)*bump(z,front,.2)];
  };
  for(const s of [-1,1]){
    const rail=zList.map(z=>shoulder(s,z));
    const panel=fair(body,paint,rail);
    if(live)panel.geometry.userData.shellEdge=true;
    if(live){
      // Derive the skin normal on the uncut panel, independent of the arc
      // sampling density. This also keeps the enamel highlights continuous.
      const {normal}=panel.geometry.attributes,delta=.00012;
      for(let i=0;i<rail.length;i++)for(let j=8;j<rail[i].length;j++){
        const [,y,z]=rail[i][j];
        const dy=(flank(z,y+delta)-flank(z,y-delta))/(2*delta);
        const dz=(flank(z+delta,y)-flank(z-delta,y))/(2*delta);
        const d=1/sqrt(1+dy*dy+dz*dz);
        normal.setXYZ(i*rail[i].length+j,d,-s*dy*d,-s*dz*d);
      }
    }
    patch(body,black,rail.map(row=>{
      const a=row.at(-1),dz=min(abs(a[2]-fx),abs(a[2]-bx));
      return [a,[s*.62,a[1]-(live&&dz<.409?.012:.033),a[2]]];
    }));
    // Pinstripe rolls down the body at either end. It clears the wheel openings.
    if(live){
      RedlineHardware(S,body,s,flank,rail,panel.geometry,fair);
      RedlineCoachline(S,body,panel.geometry,s,red);
    }
    else tube(body,red,series(129,t=>{
      const z=front+.071+t*(rear-front-.135),{w,h,lower}=section(z);
      const target=.657+.130*bump(z,fx,.558)+.147*bump(z,bx,.532)-.19*(abs(z)/rear)**8;
      const u=max(.005,min(.91,(target-h+.145)/(lower-h+.145)));
      return skin(s,z,u,.003);
    }),.0055,200);
    tube(body,chrome,series(24,t=>[s*.671,section(-.34+1.357*t).c+.006,-.34+1.357*t]),.011,36);
    const seamPath=[...series(14,t=>skin(s,-.257-.035*sin(PI*t)+.067*t,.02+.866*t,.0035)),
      ...series(19,t=>skin(s,-.184+.78*t,.895-.021*(2*t-1)**4,.004)),
      ...series(13,t=>skin(s,.614+.263*sin(t*1.57),.871-.846*t,.003))];
    if(live){
      const shoulderSeam=z=>shoulder(s,z).slice(0,8).map(([x,y,q],i)=>
        [x+s*.0012*min(1,i/5),y+.0013*min(1,(7-i)/3),q]);
      const door=seamPath.map(([x,y,z])=>[x-s*.0017,y,z]);
      tube(body,ink,[...shoulderSeam(-.257),...door,...shoulderSeam(.877).reverse()],.00287,114,false,6);
      // Rolled lower sill moulding dies into the panel short of each arch.
      fair(body,alloy,series(68,t=>{
        const z=-.898+t*1.824,k=min(1,13*t,13*(1-t));
        const [,y]=skin(s,z,.942);
        return [[-.003,-.002],[-.002,.001],[.001,.0016],[.003,-.0007]].map(([v,a])=>
          [s*(flank(z,y+v*k)+a*k),y+v*k,z]);
      }));
    }else{
      tube(body,chrome,series(20,t=>skin(s,-.92+1.866*t,.945,.003)),.009);
      tube(body,ink,seamPath,.005,70);
      tube(body,ink,series(12,t=>[s*(.67+.173*t),section(-.257).h-.142*t**4,-.257]),.003);
      tube(body,chrome,series(10,t=>skin(s,.568+.146*t,.165,.013+.012*sin(t*PI))),.012);
      oval(body,chrome,...skin(s,.737,.166,.009),.016,.018,.018);
      patch(body,ink,series(12,t=>series(6,u=>skin(s,-.86+.415*t+.043*u,.28+u*.29-.043*t,.005))));
      for(let i=0;i<3;i++)tube(body,alloy,series(14,t=>skin(s,-.833+.373*t+.009*i,.338+.086*i-.043*t,.012)),.006);
    }
    for(const z of [fx,bx]){
      if(live){
        // Turn the lip into the aperture, ending in a folded black return.
        const opening=rail.filter(row=>abs(row[0][2]-z)<.408).map(row=>row.at(-1));
        const curl=opening.map(([x,y,q])=>{
          const a=(q-z)/.408,b=(y-.336)/.408;
          return [[0,0],[.0012,.0011],[.0019,.0034],[.0007,.0058],[-.0038,.008],[-.014,.0096]]
            .map(([dx,d])=>[x+s*dx,y-b*d,q-a*d]);
        });
        fair(body,paint,curl);
        patch(body,ink,curl.map(row=>{
          const p=row.at(-1);return [p,[s*.611,p[1]-.008,p[2]]];
        }));
      }else{
        const arch=series(52,t=>{
          const az=PI*t,zz=z+.408*cos(az);
          return [s*(section(zz).w*.91+.005),.333+.401*sin(az),zz];
        });
        patch(body,black,arch.map(([x,y,zz])=>[[x,y,zz],[s*.59,y-.017,zz]]));
        tube(body,paint,arch,.015,52);
      }
      const w=group(root,.795*s,r,z,(z<0?'Front':'Rear')+(s<0?' left':' right'));wheels.push(w);
      if(live){
        rolling(w,body,s,z);
        continue;
      }
      // Original scale-reference wheel.
      const profile=[[-.115,.214],[-.122,.26],[-.116,.307],[-.096,.338],[-.081,.353],[-.075,.356],[.075,.356],[.083,.354],[.099,.345],[.117,.32],[.124,.28],[.121,.252],[.117,.23],[.097,.208],[-.115,.214]];
      fair(w,tire,series(72,t=>profile.map(([x,rad])=>[s*x,rad*cos(t*tau),rad*sin(t*tau)])),true);
      for(const [a,rad,width] of [[.12,.301,.0029],[.119,.315,.002],[.122,.265,.0025],[.121,.289,.0018]])ring(w,black,s*a,0,0,rad,width,'x',64,5);
      for(let i=-2;i<=2;i++)ring(w,ink,i*.034,0,0,.355,.0029,'x',64,5);
      stick(w,ink,[-s*.106,0,0],[s*.038,0,0],.227,.228,48);
      stick(w,black,[s*.035,0,0],[s*.051,0,0],.183,.183,48);
      for(const [a,rad,wid] of [[.11,.235,.012],[.118,.218,.005],[.077,.21,.01],[.113,.249,.0035]])ring(w,chrome,s*a,0,0,rad,wid,'x',64,9);
      for(let i=0;i<64;i++){
        const a=i*tau/64,d=a+(i%2===0?.87:-.87),offset=i%4<2?.112:.075;
        const A=[s*offset,.218*sin(a),.218*cos(a)],B=[s*(.15-(i%2)*.051),.045*sin(d),.045*cos(d)];
        stick(w,wire,A,B,.0026,.0021,5);
      }
      stick(w,chrome,[.044*s,0,0],[.139*s,0,0],.072,.057,28);
      oval(w,chrome,.146*s,0,0,.031,.058,.058,22);
      ring(w,alloy,.167*s,0,0,.037,.004,'x',32);
      oval(w,red,.176*s,0,0,.004,.021,.021);
      for(let j=0;j<3;j++){
        const a=j*tau/3;
        stick(w,chrome,[s*.153,.041*sin(a),.041*cos(a)],[s*.146,.095*sin(a+.19),.095*cos(a+.19)],.016,.009);
      }
      batch(w);
    }
  }
  for(const [a,b] of [[front,-.34],[1.017,rear]]){
    const cover=fair(body,paint,zList.filter(z=>z>=a&&z<=b).map(z=>series(40,t=>deck(t*2-1,z))));
    if(live)cover.geometry.userData.shellEdge=true;
    if(live){
      // A continuous shut line with pressed radii at the four corners.
      const lo=a+.072,hi=b-.068,radius=.048;
      const width=z=>.89-.22*((hi-z)/(hi-lo))**4;
      const half=[
        ...series(16,t=>[(width(lo)-.073)*t,lo-(a<0?.022:.01)*(1-t**5)]),
        ...series(6,t=>{
          const z=lo+radius*(1-cos(t*PI*.5));
          return [width(z)-.073*(1-sin(t*PI*.5)),z];
        }).slice(1),
        ...series(44,t=>{
          const z=lo+radius+(hi-lo-2*radius)*t;
          return [width(z),z];
        }).slice(1),
        ...series(6,t=>{
          const z=hi-radius*(1-sin(t*PI*.5));
          return [width(z)-.073*(1-cos(t*PI*.5)),z];
        }).slice(1),
        ...series(16,t=>[(width(hi)-.073)*(1-t),hi+(a>0?.022:.009)*(1-(1-t)**5)]).slice(1)
      ];
      const path=[...half,...half.slice(1,-1).reverse().map(([x,z])=>[-x,z])];
      tube(body,ink,path.map(([u,z])=>{
        const [a,b,c]=deck(u,z);
        return [a,b+.00162,c];
      }),.00251,191,true,6);
    }else{
      const edges=series(56,t=>deck(.89-.22*(1-t)**4,a+.072+t*(b-a-.14)));
      for(const s of [-1,1])tube(body,ink,edges.map(([x,y,z])=>[x*s,y+.002,z]),.0035,50);
    }
  }
  if(!globalThis.RedlineCockpit)box(body,ink,0,.301,0,1.321,.285,3.984);
  // Nose and trunk, including the radiused transitions to the quarters.
  const press=live?RedlineFront(S,body,fair):null;
  for(const s of [-1,1]){
    if(live)RedlineCaps(S,body,s,rear,deck,shoulder,fair,s<0?press:null);
    else{
      const z=s*rear, rows=series(52,t=>{
        const d=deck(t*2-1,z),k=1-(2*t-1)**2;
        return [d,[d[0]*1.051,d[1]-.02,d[2]+s*(.011+.015*k)],
          [d[0]*1.129,d[1]-.084,z+s*(.035+.055*k)],
          [d[0]*1.15,.473,z+s*(.042+.08*k)],[d[0]*1.1,.259,z+s*(.037+.065*k)],
          [d[0]*1.012,.18,z+s*.009],[d[0]*.993,.159,z-s*.124]];
      });
      patch(body,paint,rows);
      for(const k of [-1,1]){
        const a=shoulder(k,z),b=rows[k<0?0:52];
        patch(body,paint,series(a.length-1,(t,i)=>{
          const c=t*(b.length-1),j=min(b.length-2,Math.floor(c));
          const d=b[j].map((x,l)=>x+(b[j+1][l]-x)*(c-j));
          return series(5,u=>a[i].map((x,l)=>x+(d[l]-x)*u+(l===2?s*.017*sin(u*PI):0)));
        }));
      }
    }
    if(live){
      RedlineBumpers(S,body,fair,s);
      continue;
    }
    tube(body,chrome,[[-.797,.296,s*1.99],[-.752,.304,s*2.145],[-.46,.314,s*2.242],[0,.316,s*2.277],[.46,.314,s*2.242],[.752,.304,s*2.145],[.797,.296,s*1.99]],.034,42,false,12);
    tube(body,black,[[-.762,.286,s*2.114],[-.48,.297,s*2.264],[0,.3,s*2.305],[.48,.297,s*2.264],[.762,.286,s*2.114]],.01,34);
    for(const k of [-1,1])oval(body,chrome,k*.431,.316,s*2.275,.034,.119,.058);
  }

  if(live)RedlineFairing(S,body);
  if(live)RedlineRear(S,body,fair);
  else{
    // Keep the original low-resolution fitting cage reproducible.
    for(const s of [-1,1]){
      oval(body,paint,s*.608,.592,-2.02,.176,.203,.196,32);
      ring(body,chrome,s*.601,.587,-2.166,.139,.019,'z',52,12);
      ring(body,ink,s*.601,.587,-2.18,.123,.007);
      oval(body,lamp,s*.601,.587,-2.176,.121,.121,.049,32);
      ring(body,chrome,s*.626,.389,-2.166,.041,.009);
      oval(body,lamp,s*.626,.389,-2.171,.035,.035,.019);
      oval(body,paint,s*.607,.505,2.075,.142,.168,.112);
      ring(body,chrome,s*.611,.529,2.179,.079,.012);
      oval(body,tail,s*.611,.529,2.182,.072,.072,.04);
      ring(body,red,s*.611,.529,2.213,.046,.005);
      ring(body,chrome,s*.611,.401,2.17,.031,.006);
      oval(body,tail,s*.611,.401,2.174,.03,.03,.018);
      stick(body,chrome,[s*.5,.168,2.002],[s*.5,.171,2.264],.044,.044,22);
      oval(body,ink,s*.5,.171,2.266,.037,.037,.005,20);
      stick(body,chrome,[s*.74,.829,-.225],[s*.864,.939,-.187],.012);
      oval(body,chrome,s*.873,.966,-.187,.066,.064,.032);
      oval(body,alloy,s*.872,.966,-.169,.055,.052,.025);
    }
    oval(body,ink,0,.484,-2.229,.439,.17,.036,48);
    tube(body,chrome,series(68,t=>[.444*cos(t*tau),.484+.176*sin(t*tau),-2.248]).slice(0,-1),.012,68,true,10);
    for(let i=-3;i<=3;i++){
      const w=.429*sqrt(1-(i/4)**2);
      stick(body,chrome,[-w,.484+i*.042,-2.266],[w,.484+i*.042,-2.266],.006);
    }
    for(let i=-5;i<=5;i++){
      const q=.158*sqrt(1-(i/6)**2);
      stick(body,alloy,[i*.071,.484-q,-2.263],[i*.071,.484+q,-2.263],.0027);
    }
    oval(body,chrome,0,.716,-2.206,.062,.01,.017);
    oval(body,chrome,0,.63,2.197,.068,.012,.018);
    box(body,chrome,0,.472,2.226,.446,.128,.011);
    box(body,ink,0,.472,2.234,.436,.118,.006);
    for(const k of [-1,1])box(body,ivory,k*.026,.472,2.24,.023,.072,.004).rotation.z=-.39;
  }
  const shield=series(10,t=>series(30,u=>{
    const x=u*2-1;
    return [x*(.707-t*.063),.827+.425*t+.031*(1-x*x),-.373+.219*t+.142*x*x];
  }));
  fair(body,glass,shield);
  for(const row of [shield[0],shield[10],shield.map(r=>r[0]),shield.map(r=>r[30])])tube(body,chrome,row,.0145,28);
  if(live){
    for(const s of [-1,1])for(const t of [0,10]){
      const joint=shield[t][s<0?0:30];
      oval(body,chrome,...joint,.01465,.01465,.01465,22);
    }
    for(const row of [shield[0],shield[10],shield.map(r=>r[0]),shield.map(r=>r[30])]){
      const inside=row.map(([x,y,z])=>[x*.982,1.06+(y-1.06)*.937,z-.0019+.027*(1.06-y)-.0041*x*x]);
      tube(body,black,inside,.0043,30,false,8);
    }
  }
  if(!globalThis.RedlineCoachwork){
  stick(body,alloy,[0,1.276,-.149],[0,1.213,-.097],.007);
  oval(body,chrome,0,1.201,-.086,.084,.037,.022);
  }
  if(!live)for(const s of [-1,1]){
    stick(body,alloy,[s*.341,.87,-.322],[s*.1,.91,-.336],.004);
    stick(body,black,[s*.492,.888,-.29],[s*.094,.916,-.336],.006);
  }
  const cockpit=globalThis.RedlineCockpit?RedlineCockpit(S,root):RedlineReferenceTrim(S,body);
  const trim=globalThis.RedlineCoachwork?.(S,root,body,deck);
  batch(body);
  body.children.forEach(o=>{if(o.material===glass)o.renderOrder=2});
  const driver=globalThis.RedlineDriver(S,root);
  return {root,body,wheels,driver,cockpit,trim};
};
