// The character is sculpted in millimetres. Surface lines follow the same
// measurement function as the face so a profile view keeps its nose and jaw.
globalThis.RedlinePortrait=function(S,driver) {
  const {T,vec,group,mesh,box,oval,ring,tube,stick,patch,series,lathe,polygon,extrude,batch,surface,m}=S;
  const {sin,cos,sqrt,abs,max,min,PI,pow,exp}=Math, tau=2*PI;
  const {ink,ivory,chrome,red,glass}=m;
  const head=group(driver,0,.383,-.023,'Head');
  head.scale.setScalar(.001);
  const face=group(head,0,0,0,'Face'),frames=group(head,0,0,0,'Eyeglasses'),locks=group(head,0,0,0,'Swept hair');
  const skin=surface('Porcelain skin',0xf6c5aa,10),shade=surface('Under cheek',0xc68d76,10);
  const lensMat=surface('Clear optical glass',0xf7fafb,13);
  const frost=surface('White hair',0xfffaf8,11),silk=surface('Pearl white hair',0xf2e5e3,11);
  const grey=surface('Short undercut',0xaea0a1,11),hairLine=surface('Hair strokes',0x453638);
  const liner=surface('Ink brown',0x2b1616),crease=surface('Mouth',0x844c42),brow=surface('Brow',0x201416);
  const acetate=surface('Black acetate',0x110e11,12),sclera=surface('Eyes',0xfff6ed);
  const iris=surface('Iris',0x58362c),pin=surface('Catchlight',0xfffdf6);
  const contour=(x,a,b)=>max(a,min(b,x));
  const bell=(t,w)=>exp(-((t/w)**2));
  const lerp=(a,b,f)=>a+(b-a)*f;
  // Jaw, chin, vermilion, cheekbone, eyebrow and forehead profiles.
  // y, half width, z at centre line, z at ear, rear, nasal ridge, ridge width
  const curves=[
    [-111,12,-93,-83,-69,0,1],[-108,24,-97,-68,-51,0,1],[-103,31,-98,-48,-36,0,1],
    [-93,44,-98,-24,-13,0,1],[-77,59,-95,-11,11,0,1],
    [-72,63,-94,-8,17,0,1],[-67,66,-97,-6,20,0,1],
    [-63,68,-99,-5,29,0,1],[-59,70,-98,-5,37,0,1],[-55,71,-98,-5,44,0,1],
    [-49,73,-95,-4,51,1,11],[-44,75,-94,-3,59,7,13],
    [-39,77,-94,-3,66,20,16],[-35,78,-94,-3,70,29,15],
    [-32,79,-94,-3,73,28,13],[-24,80,-93,-3,81,23,11.5],[-14,81,-92,-3,87,17,11],
    [-4,81,-92,-3,93,10,10],[6,81,-94,-2,98,6,12],[13,81,-96,-1,101,3,13],
    [22,81,-96,0,103,1,16],[42,82,-92,1,103,0,1],[62,81,-85,1,99,0,1],
    [80,74,-72,2,90,0,1],[97,60,-53,4,76,0,1],[111,38,-38,5,56,0,1],[119,9,-9,6,26,0,1]
  ];
  function dims(y) {
    let i=1;while(i<curves.length-1&&curves[i][0]<y)i++;
    const a=curves[i-1],b=curves[i],t=contour((y-a[0])/(b[0]-a[0]),0,1);
    return a.map((v,k)=>lerp(v,b[k],t));
  }
  function zAt(x,y,d=dims(y)) {
    const r=abs(x)/d[1],depth=1-pow(max(0,1-r**(y< -68?2.9:2.44)),.58);
    const nose=d[5]*pow(max(0,1-abs(x/d[6])),1.45);
    const eye=4.7*bell(abs(x)-35,20)*bell(y-1,13);
    const cheek=2.2*bell(abs(x)-50,22)*bell(y+24,15);
    return lerp(d[2],d[3],depth)-nose+eye-cheek;
  }
  const rows=curves.flatMap((a,i)=>i?[dims((curves[i-1][0]+a[0])/2),a]:[a]);
  patch(face,skin,rows.map(d=>series(96,t=>{
    const q=t*PI-PI/2,x=d[1]*sin(q);
    return [x,d[0],zAt(x,d[0],d)];
  })));
  patch(face,skin,rows.map(d=>series(36,t=>[d[1]*cos(PI*t),d[0],d[3]+(d[4]-d[3])*sin(PI*t)])));
  patch(face,shade,series(8,t=>series(22,j=>[12*sin(PI*t)*cos(j*PI),-111,-82+13*cos(t*PI)])));
  const surf=(x,y,k=.55)=>[x,y,zAt(x,y)-k];
  function stroke(mat,fn,width,offset=.62,n=22) {
    return patch(face,mat,series(n,t=>{
      const [x,y]=fn(t),h=width(t)*.5;
      return series(3,k=>surf(x,y-h+2*k*h,offset));
    }));
  }
  const almond=t=>pow(max(.00001,sin(t*PI)),.82);
  for(const s of [-1,1]){
    const X=t=>s*(13+45*t),Y=t=>-5.1+8.55*t;
    const high=t=>Y(t)+3.95*almond(t),low=t=>Y(t)-5.35*almond(t);
    stroke(shade,t=>[X(t),high(t)+2.9],t=>7.8*almond(t),.54);
    // Individually shaped whites, irises and upper lash line.
    patch(face,sclera,series(42,t=>series(9,k=>surf(X(t),lerp(low(t),high(t),k),.91+.32*almond(t)*sin(k*PI)))));
    const center=.51-s*.066;
    const x0=X(center),y0=high(center)-.44;
    const eyeDisk=(radius,mat,off)=>{
      patch(face,mat,series(28,i=>{
        const x=x0+(i*2-1)*radius,h=sqrt(max(0,radius**2-(x-x0)**2));
        const t=(abs(x)-13)/45;
        return series(7,k=>surf(x,lerp(max(low(t),y0-h),min(high(t),y0+h),k),off));
      }));
    };
    eyeDisk(8.05,ink,1.51);eyeDisk(6.76,iris,1.87);eyeDisk(5.38,ink,2.14);
    oval(face,pin,...surf(x0-3.84,y0-3.04,2.59),1.28,1.15,.66,12);
    oval(face,pin,...surf(x0+2.42,y0-4.74,2.54),.5,.48,.49,9);
    stroke(ink,t=>[X(t),high(t)+.71],t=>1.2+2.15*almond(t)+.46*t,2.61);
    stroke(ink,t=>[X(t),low(t)-.16],t=>.45+1.22*t,1.55);
    stroke(ink,t=>[s*(55+6*t),3+2.5*t],t=>2.5*(1-t)+.05,2);
    stroke(crease,t=>[s*(18+33*t),-13.5+2*t-1.5*sin(t*PI)],t=>.95*(1-t)+.2,.91);
    stroke(crease,t=>[s*(9.25+t*6),-6-6*t],t=>.16+1.1*almond(t),.85);
    stroke(brow,t=>[s*(9+54*t),11.5+10.65*t+6.1*sin(t*PI)],t=>1.05+8.2*pow(1-t,.77)*pow(sin(t*PI),.34)+1.1*(1-t),1.8);
    stroke(ink,t=>[s*(12+t*42),11.1+13*t+3.7*sin(t*PI)],t=>.45+3.07*almond(t),2.12);
    stroke(crease,t=>[s*(4+t*9),-42.5+2.05*sin(PI*t)+1.3*t],t=>.18+2*almond(t),1.38);
    // Outer ear, helix, inner cartilage.
    const ear=group(face,s*82,-21,-4);ear.rotation.z=-.245*s;ear.rotation.y=-s*.84;
    oval(ear,skin,0,0,0,13.6,27,10.8,25);
    oval(ear,shade,0,1,-6.4,9.7,18.5,5,22);
    tube(ear,liner,[[s*-5,-11,-10.1],[s*2,-4,-11.24],[s*-2,7,-11.27],[s*4,13,-9.35],[s*9,8,-7.2]],1.21,20);
    tube(ear,skin,[[s*-8,-7,-7.5],[s*-7,5,-11],[s*1,17,-9.42],[s*7,14,-7.6]],2.4,20);
  }
  oval(face,ink,...surf(-54,-16,.99),1.73,1.8,1.32,14);
  stroke(crease,t=>[-51-13.1*t,-45+16.8*t],t=>.34+1.13*almond(t),.95);
  stroke(crease,t=>[-51.8-8*t,-42+11.3*t],t=>.58*almond(t),1.06);
  stroke(liner,t=>[t*56-29,-63.4+4.15*(1-t)**6-.54*t+sin(t*PI)*.95],t=>1.05+1.15*almond(t)+1.11*(1-t)**4,1.29,34);
  oval(face,liner,...surf(-28.7,-59.4,1.42),1.22,1.26,.79);
  stroke(crease,t=>[t*23-11,-72.5-1.17*sin(t*PI)],t=>2.01*almond(t),.97);
  tube(face,liner,[[0,-18,-113],[0,-31.5,-122.36],[0,-35,-123.65],[0,-37.5,-118.53]],.53,15);
  const stud=group(face,-81,-51,-12);stud.rotation.y=-.66;
  ring(stud,chrome,0,0,0,9.8,2.56,'x',40,12);
  ring(stud,red,0,0,0,6.76,1.9,'x',36,11);
  oval(stud,red,-1,5,-6,2.82,4.53,3.3);
  batch(face);

  // Acetate is extruded around an actual open lens, with a curved bridge and
  // temple pieces that taper around the ears.
  function eyepiece(inset) {
    const path=new T.Shape(),w=38-inset,h=29-inset;
    path.moveTo(-w+9,h);
    path.bezierCurveTo(-13,h+1,15,h+2,w-8,h);
    path.quadraticCurveTo(w+2,h-1,w,h-13);
    path.lineTo(w-3,-h+12);
    path.quadraticCurveTo(w-5,-h+1,w-16,-h+.3);
    path.bezierCurveTo(7,-h-1,-8,-h-1,-w+20,-h);
    path.quadraticCurveTo(-w+9,-h,-w+6,-h+11);
    path.lineTo(-w,h-13);
    path.quadraticCurveTo(-w-2,h-1,-w+9,h);
    return path;
  }
  for(const s of [-1,1]) {
    const lens=group(frames,s*41.3,-6.6,-104);
    lens.rotation.y=-s*.231;lens.rotation.z=s*.063;
    lens.scale.x=s;
    const rim=eyepiece(0);rim.holes.push(eyepiece(4.7));
    extrude(lens,acetate,rim,4.65,1.26,12);
    extrude(lens,lensMat,eyepiece(4.05),.26,0,12);
    tube(lens,chrome,[[27.7,26.66,-3.53],[32,25.9,-3.53],[35.46,22.77,-3.03]],.35,6);
    for(const x of [30.44,33.66])oval(lens,chrome,x,17.04,-3.61,1.15,.78,.45,12);
    tube(frames,acetate,[[s*76,12,-96],[s*82.76,12,-93],[s*85,11,-83]],5.7,12);
    const temple=series(30,t=>{
      const x=s*(84.8+3.1*sin(t*PI)-2*t);
      const y=11-6*t-21*t**6;
      const z=-91+122*t,w=7.18-4.95*t+.83*sin(t*PI);
      return [[x,y+w,z],[x+s*2.72,y+w*.86,z],[x+s*3.2,y-w*.84,z],[x,y-w,z],[x-s*3.15,y-w*.69,z],[x-s*3.3,y+w*.86,z],[x,y+w,z]];
    });
    patch(frames,acetate,temple);
    for(const j of [0,4])oval(frames,chrome,s*88.8,11,-78+j,1,1.3,.94,12);
    tube(frames,chrome,[[s*89.2,9,-69],[s*89.3,13,-67]],.67,3);
    tube(frames,chrome,[[s*89.4,9,-66],[s*89.5,13,-64]],.67,3);
  }
  tube(frames,acetate,[[-9,3,-112],[0,5.3,-113.2],[9,3,-112]],4.3,12,false,12);
  batch(frames);
  // The short cut has a high hairline at the temples and a low pointed nape.
  patch(locks,grey,series(72,t=>{
    const a=t*tau;
    const bottom=24+35*cos(a)-46*max(0,-cos(a))+.99*sin(23*a);
    return series(16,i=>{
      const y=bottom+(115-bottom)*i;
      const r=sqrt(max(.015,1-((y-18)/106)**2));
      return [88*r*sin(a),y,9-108*r*cos(a)];
    });
  }));
  oval(locks,silk,0,70,18,94,70,100,38);
  // Frame of each lock is constructed from an artist-selected outward vector.
  function tuft(a,b,c,d,w,depth,normal,mat=frost,inked=true) {
    const path=new T.CubicBezierCurve3(vec(...a),vec(...b),vec(...c),vec(...d));
    const norm=vec(...normal).normalize(),lines=[[],[],[]],N=16;
    const planes=series(N,t=>{
      const p=path.getPoint(t),fwd=path.getTangent(t);
      const ax=vec().crossVectors(norm,fwd).normalize();
      const up=vec().crossVectors(fwd,ax).normalize();
      const k=(.009+pow(1-t,.79))*(.71+sin(t*PI)*.95);
      const offset=(x,y)=>p.clone().addScaledVector(ax,x*k*w).addScaledVector(up,y*k*depth).toArray();
      lines[0].push(offset(-.916,.38));lines[1].push(offset(.914,.38));lines[2].push(offset(.55,.839));
      return series(12,u=>offset(cos(u*tau),sin(u*tau)));
    });
    patch(locks,mat,planes);
    if(inked) {
      tube(locks,hairLine,lines[0].slice(4),.55,14,false,4);
      tube(locks,hairLine,lines[1].slice(6),.53,12,false,4);
      tube(locks,ivory,lines[2].slice(4,10),.61,8,false,4);
    }
  }
  for(const s of [-1,1]){
    // Combed side layers
    for(let i=0;i<6;i++){
      const y=92-i*13;
      tuft([s*(47+4*i),y,-49+i*10],[s*(83+i*3),y+35-i*4,-22],[s*(115-3*i),y+16-i*4,64+i*6],
        [s*(88-6*i),y-15-i*8,113-i*2],23-i,15,[s,.36,.065],i%2?frost:silk);
    }
    tuft([s*70,55,-42],[s*92,39,-26],[s*92,32,-13],[s*85,23,21],14,12,[s,.25,-.3]);
    tuft([s*77,48,-36],[s*85,35,-37],[s*85,16,-27],[s*79,-3,-22],9,8,[s,.05,-.1],silk);
    for(let i=0;i<7;i++)tube(locks,hairLine,[[s*(75+i*.9),24+i*.6,-47+i*3],[s*(81+i*.8),12+i*1.8,-35+i*3.5],[s*81,6+i*2,-31+i*4]],.55,6,false,4);
  }
  for(let i=-4;i<=4;i++){
    const x=i*16.5;
    tuft([x*.73,88,61],[x*1.4,52,129-abs(x)*.32],[x*1.2,-11,138-abs(x)*.54],[x*.97,-69+abs(i)*6,75-abs(x)*.31],22,12,[x/95,.03,1],i%2?frost:silk);
  }
  tuft([-15,98,-53],[-72,156,-53],[-124,121,34],[-116,66,62],31,23,[-.6,.88,0]);
  tuft([1,97,-46],[-12,176,8],[30,143,76],[49,93,115],36,22,[0,1,0]);
  tuft([-22,82,-62],[26,164,-111],[101,134,-59],[113,84,12],33,23,[0,.94,-.23]);
  tuft([-22,99,-61],[-6,167,-58],[50,147,-12],[68,131,16],22,12,[0,1,.02]);
  // Asymmetric side part, with a narrow tip falling between the brows.
  tuft([-25,91,-70],[15,126,-112],[117,99,-96],[122,42,-37],25,19,[.25,.3,-1]);
  tuft([13,95,-80],[63,106,-114],[118,83,-94],[105,14,-72],23,13,[.59,.34,-1],silk);
  tuft([30,91,-81],[79,92,-119],[103,47,-96],[88,-2,-81],17,12,[.46,.07,-1]);
  tuft([-20,88,-83],[14,113,-129],[72,71,-149],[80,7,-117],28,16,[.13,.17,-1]);
  tuft([-23,90,-86],[-2,102,-120],[48,56,-135],[39,11,-127],22,16,[0,.04,-1]);
  tuft([-24,84,-85],[-50,76,-135],[-19,49,-139],[-17,12,-132],15,10,[-.26,.1,-1]);
  tuft([-24,82,-74],[-63,101,-92],[-87,62,-49],[-98,60,6],18,12,[-.59,.53,-.6],silk);
  batch(locks);
  return head;
};
