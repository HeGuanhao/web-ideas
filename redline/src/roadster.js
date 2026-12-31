globalThis.RedlineCar = function(S) {
  'use strict';
  const {T,vec,group,mesh,box,oval,ring,tube,stick,patch,series,lathe,batch,surface,m}=S;
  const {sin,cos,sqrt,abs,PI,exp,max,min,acos}=Math,tau=PI*2;
  const {paint,chrome,alloy,rubber,black,ink,seam,red,lamp,tail,glass,hide,wood,ivory}=m;
  const root=group(null,0,0,0,'Roadster'),body=group(root,0,0,0,'Coachwork'),wheels=[];
  const bump=(z,c,r)=>exp(-(((z-c)/r)**2));
  const fx=-1.338,bx=1.372,r=.356,front=-2.108,rear=2.108;
  // The section rails run right through the doors and over both wheel arches.
  function section(z) {
    const f=bump(z,fx,.604),b=bump(z,bx,.528),q=abs(z)/rear,p=q**10;
    const taper=z<0?.128:.115;
    const w=.842+.062*f+.082*b-taper*p;
    const h=.795+.181*f+.181*b-(z<0?.081:live?.131:.199)*p+.032*bump(z,-.15,.8);
    const c=.789+.031*f-.057*p+.035*bump(z,-.06,1.06)+.031*b;
    const dz=min(abs(z-fx),abs(z-bx));
    const lower=dz<.408?.336+sqrt(.408**2-dz**2):.142+.036*p;
    const inner=min(.666,w*.812);
    return {f,b,w,h,c,lower,inner};
  }
  const lip=(z,k=0)=>{
    const {w,h,c,inner}=section(z);
    return [inner+(w-inner)*k,c+(h-c)*k,z];
  };
  function skin(s,z,u,offset=0) {
    const {w,h,lower}=section(z);
    return [s*(w*(1-.106*u*u)+offset),h-.145+(lower-h+.145)*u,z];
  }
  // Evaluate the normal along both surface directions, independently. Area-
  // weighted triangles used to kink the softbox reflection where a door line
  // introduced a short extra section between two longer ones.
  const live=!!globalThis.RedlineCoachwork;
  const wire=live?surface('Laced steel',0xbda9a1,22):chrome;
  const tire=live?surface('Tyres • cross plies',0x242127,21):rubber;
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
  const zList=series(156,q=>front+(rear-front)*q);
  for(const z of [fx,bx]){
    for(const d of [-1,1])zList.push(z+.40805*d,z+.40795*d,z+.4076*d,z+.405*d,z+.402*d);
  }
  zList.push(-.34,1.017);zList.sort((a,b)=>a-b);
  function shoulder(s,z) {
    const {w,h,c,lower,inner}=section(z);
    const e=h-c;
    const row=[
      [inner*s,c,z],[(inner*.65+w*.35)*s,c+e*.75+.005,z],
      [(inner*.46+w*.54)*s,h-.002,z],[w*s*.924,h-.009,z],
      [w*s*.957,h-.023,z],[w*s*.981,h-.048,z],[w*s*.995,h-.084,z],[w*s,h-.145,z]];
    for(let i=1;i<=8;i++)row.push(skin(s,z,i/8));
    return row;
  }
  const deck=(x,z)=>{
    const {c,inner}=section(z);
    const crown=c+(.056+.036*bump(z,fx,.87))*(1-x*x);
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
    fair(body,paint,rail);
    patch(body,black,rail.map(row=>[row.at(-1),[s*.62,row.at(-1)[1]-.033,row.at(-1)[2]]]));
    // Pinstripe rolls down the body at either end. It clears the wheel openings.
    tube(body,red,series(129,t=>{
      const z=front+.071+t*(rear-front-.135),{w,h,lower}=section(z);
      const target=(live?.675:.657)+(live?.098:.130)*bump(z,fx,.558)+(live?.115:.147)*bump(z,bx,.532)-(live?.167:.19)*(abs(z)/rear)**8;
      const u=max(.005,min(.91,(target-h+.145)/(lower-h+.145)));
      return skin(s,z,u,.003);
    }),.0055,200);
    tube(body,chrome,series(24,t=>[s*.671,section(-.34+1.357*t).c+.006,-.34+1.357*t]),.011,36);
    tube(body,chrome,series(20,t=>skin(s,-.92+1.866*t,.945,.003)),.009);
    const seamPath=[...series(14,t=>skin(s,-.257-.035*sin(PI*t)+.067*t,.02+.866*t,.0035)),
      ...series(19,t=>skin(s,-.184+.78*t,.895-.021*(2*t-1)**4,.004)),
      ...series(13,t=>skin(s,.614+.263*sin(t*1.57),.871-.846*t,.003))];
    tube(body,ink,seamPath,.005,70);
    tube(body,ink,series(12,t=>[s*(.67+.173*t),section(-.257).h-.142*t**4,-.257]),.003);
    tube(body,chrome,series(10,t=>skin(s,.568+.146*t,.165,.013+.012*sin(t*PI))),.012);
    oval(body,chrome,...skin(s,.737,.166,.009),.016,.018,.018);
    // Recessed, tapered side vents and their three slats.
    patch(body,ink,series(12,t=>series(6,u=>skin(s,-.86+.415*t+.043*u,.28+u*.29-.043*t,.005))));
    for(let i=0;i<3;i++)tube(body,alloy,series(14,t=>skin(s,-.833+.373*t+.009*i,.338+.086*i-.043*t,.012)),.006);
    for(const z of [fx,bx]){
      const arch=series(52,t=>{
        const az=PI*t,zz=z+.408*cos(az);
        return [s*(section(zz).w*.91+.005),.333+.401*sin(az),zz];
      });
      patch(body,black,arch.map(([x,y,zz])=>[[x,y,zz],[s*.59,y-.017,zz]]));
      tube(body,paint,arch,.015,52);
      const w=group(root,.795*s,r,z,(z<0?'Front':'Rear')+(s<0?' left':' right'));wheels.push(w);
      // Rounded tread profile, inset rim, two laced spoke banks, knock-off hub.
      const profile=[[-.115,.214],[-.122,.26],[-.116,.307],[-.096,.338],[-.081,.353],[-.075,.356],[.075,.356],[.083,.354],[.099,.345],[.117,.32],[.124,.28],[.121,.252],[.117,.23],[.097,.208],[-.115,.214]];
      fair(w,tire,series(live?144:72,t=>profile.map(([x,rad])=>[s*x,rad*cos(t*tau),rad*sin(t*tau)])),true);
      for(const [a,rad,width] of [[.12,.301,.0029],[.119,.315,.002],[.122,.265,.0025],[.121,.289,.0018]])ring(w,black,s*a,0,0,rad,width,'x',64,5);
      for(let i=-2;i<=2;i++)ring(w,ink,i*.034,0,0,.355,.0029,'x',64,5);
      stick(w,ink,[-s*.106,0,0],[s*.038,0,0],.227,.228,48);
      stick(w,black,[s*.035,0,0],[s*.051,0,0],.183,.183,48);
      for(const [a,rad,wid] of [[.11,.235,.012],[.118,.218,.005],[.077,.21,.01],[.113,.249,.0035]])ring(w,chrome,s*a,0,0,rad,wid,'x',64,9);
      for(let i=0;i<64;i++){
        const a=i*tau/64,d=a+(i%2===0?.87:-.87),offset=i%4<2?.112:.075;
        const A=[s*offset,.218*sin(a),.218*cos(a)],B=[s*(.15-(i%2)*.051),.045*sin(d),.045*cos(d)];
        stick(w,wire,A,B,.0026,.0021,live?7:5);
        if(live)stick(w,alloy,A,A.map((x,i)=>x+.072*(B[i]-x)),.0041,.0036,6);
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
    fair(body,paint,zList.filter(z=>z>=a&&z<=b).map(z=>series(40,t=>deck(t*2-1,z))));
    const edges=series(56,t=>{
      const z=a+.072+t*(b-a-.14);return deck(.89-.22*(1-t)**4,z);
    });
    for(const s of [-1,1])tube(body,ink,edges.map(([x,y,z])=>[x*s,y+.002,z]),.0035,50);
  }
  if(!globalThis.RedlineCockpit)box(body,ink,0,.301,0,1.321,.285,3.984);
  // Nose and trunk, including the radiused transitions to the quarters.
  for(const s of [-1,1]){
    if(live)RedlineCaps(S,body,s,rear,deck,shoulder,fair);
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
    tube(body,chrome,[[-.797,.296,s*1.99],[-.752,.304,s*2.145],[-.46,.314,s*2.242],[0,.316,s*2.277],[.46,.314,s*2.242],[.752,.304,s*2.145],[.797,.296,s*1.99]],.034,42,false,12);
    tube(body,black,[[-.762,.286,s*2.114],[-.48,.297,s*2.264],[0,.3,s*2.305],[.48,.297,s*2.264],[.762,.286,s*2.114]],.01,34);
    for(const k of [-1,1])oval(body,chrome,k*.431,.316,s*2.275,.034,.119,.058);
  }

  // Lamps, grille surround and dual exhaust.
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
    if(!globalThis.RedlineCoachwork){
    stick(body,chrome,[s*.74,.829,-.225],[s*.864,.939,-.187],.012);
    oval(body,chrome,s*.873,.966,-.187,.066,.064,.032);
    oval(body,alloy,s*.872,.966,-.169,.055,.052,.025);
    }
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
  if(!globalThis.RedlineCoachwork)for(const k of [-1,1])box(body,ivory,k*.026,.472,2.24,.023,.072,.004).rotation.z=-.39;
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
  const trim=globalThis.RedlineCoachwork?.(S,root,body,wheels,section);
  batch(body);
  body.children.forEach(o=>{if(o.material===glass)o.renderOrder=2});
  const driver=globalThis.RedlineDriver(S,root);
  return {root,body,wheels,driver,cockpit,trim};
};
