// Independent cabin in the same metre coordinates as the original car.
// The leading edge of the dashboard sits behind the lower windscreen rail.
globalThis.RedlineCockpit=function(S,car){
  'use strict';
  const {T,box,oval,stick,group,mesh,ring,tube,series,patch,extrude,surface,lathe,m}=S;
  const {chrome,alloy,red,ivory,ink,black,glass}=m;
  const {sin,cos,exp,pow,max,min,PI,abs,sqrt}=Math,tau=2*PI;
  const materials={
    hide:['Oxblood • pleated',0x97212a,17],cherry:['Oxblood • facing',0x63131c,17],
    hideBlack:['Dashboard • black hide',0x23191b,17],welt:['Rolled piping',0x66151b,17],
    coal:['Bakelite',0x19151a,16],carpet:['Footwell • Wilton',0x26171b,19],
    twill:['Heel pad',0x171316,19],edge:['Binding',0x471e25,17],
    walnut:['Burr walnut • console',0x572418,18],rim:['Walnut • handwheel',0x793016,15],
    horn:['Horn pad',0x2b2024,17],brass:['Amber brass',0xd18a55,2],
    silver:['Satin nickel',0xc4aca1,20],ivory:['Cream resin',0xe6d6b8,16]
  };
  const trim=Object.fromEntries(Object.entries(materials).map(([k,args])=>[k,surface(...args)]));
  const {hideBlack,welt,coal,carpet,twill,edge,walnut,rim,horn,brass,silver}=trim;
  const root=group(car,0,0,0,'Cockpit'),rig=group(root,0,0,0,'Cabinetry');
  const needles=group(root,0,0,0,'Instruments'),gauge=RedlineInstruments(S);
  const stitches=[];
  function panel(parent,mat,x,y,z,w,h,d,r,plane){
    const bevel=min(.0023,r*.47,d*.36),l=w/2-bevel,b=h/2-bevel;
    r=max(.0002,min(l,b,r-bevel));
    const shape=new T.Shape();
    shape.moveTo(-l+r,-b);shape.lineTo(l-r,-b);
    shape.quadraticCurveTo(l,-b,l,-b+r);shape.lineTo(l,b-r);
    shape.quadraticCurveTo(l,b,l-r,b);shape.lineTo(-l+r,b);
    shape.quadraticCurveTo(-l,b,-l,b-r);shape.lineTo(-l,-b+r);
    shape.quadraticCurveTo(-l,-b,-l+r,-b);shape.closePath();
    const obj=extrude(parent,mat,shape,max(.0001,d-bevel*2),bevel,5);
    obj.position.set(x,y,z);
    if(plane==='flat')obj.rotation.x=-PI/2;
    if(plane==='side')obj.rotation.y=PI/2;
    return obj;
  }
  function stitched(parent,path,pitch,radius){
    if(typeof document==='undefined'&&!S.trimExport)return;
    const curve=new T.CatmullRomCurve3(path.map(a=>new T.Vector3(...a)));
    const count=Math.max(2,Math.floor(curve.getLength()/pitch));
    const local=new T.Matrix4();
    for(let o=parent;o&&o!==root;o=o.parent){o.updateMatrix();local.premultiply(o.matrix)}
    for(let k=0;k<count;k++){
      const start=curve.getPointAt((k+.13)/count).applyMatrix4(local);
      const end=curve.getPointAt((k+.81)/count).applyMatrix4(local);
      const dir=end.clone().sub(start);
      const q=new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),dir.clone().normalize());
      const scale=new T.Vector3(radius,dir.length(),radius);
      stitches.push(new T.Matrix4().compose(start.lerp(end,.5),q,scale));
    }
  }
  function fastener(p,x,y,z,size=.006,material=alloy){
    oval(p,material,x,y,z,size,size,.31*size,12);
    stick(p,ink,[x-.53*size,y-.13*size,z+.25*size],[x+.53*size,y+.13*size,z+.25*size],size*.082,size*.082,5);
  }
  function cylinder(p,x,y,z,r,d,material,r2=r,n=48){
    return stick(p,material,[x,y,z-.5*d],[x,y,z+.5*d],r,r2,n);
  }
  function hCylinder(p,x,y,z,r,d,material,r2=r){
    return stick(p,material,[x,y-.5*d,z],[x,y+.5*d,z],r,r2,36);
  }
  function knob(p,x,y,z,r,fluted=true){
    cylinder(p,x,y,z,r*1.12,.009,alloy);
    cylinder(p,x,y,z+.011,r*.74,.027,ink);
    cylinder(p,x,y,z+.027,r,.021,coal);
    if(fluted){
      for(let i=0;i<24;i++){
        const a=i*tau/24,dx=x+r*cos(a),dy=y+r*sin(a);
        cylinder(p,dx,dy,z+.027,.00085,.018,black,.00086,5);
      }
    }
    ring(p,chrome,x,y,z+.036,r*.88,.0012,'z',36,7);
    oval(p,silver,x,y,z+.037,r*.83,r*.83,.003);
    stick(p,ink,[x,y+r*.21,z+.04],[x-.16*r,y+.72*r,z+.039],.0009);
  }
  function badging(p,x,y,z,size=1){
    for(const i of [-1,0,1]){
      const o=box(p,chrome,x+i*.009*size,y,z,.0057*size,.022*size,.0012);
      o.rotation.z=-.41;
    }
  }
  function floors(){
    // Low pan, inner sills, closed firewall, sloping toe board and rubber mats.
    box(rig,ink,0,.19,0,1.321,.063,3.984);
    box(rig,carpet,0,.221,.238,1.333,.013,1.632);
    box(rig,coal,0,.449,-.605,1.349,.458,.105);
    box(rig,coal,0,.686,-.422,1.335,.22,.245);
    patch(rig,carpet,series(34,t=>{
      const x=(t-.5)*1.328;
      return [[x,.227,-.439],[x,.242,-.478],[x,.311,-.512],[x,.475,-.551],[x,.626,-.548],[x,.71,-.167]];
    }));
    for(const sign of [-1,1]){
      box(rig,carpet,sign*.649,.467,.21,.054,.489,1.551);
      box(rig,coal,sign*.642,.283,.30,.078,.155,1.421);
      const x=.361*sign;
      panel(rig,edge,x,.23,-.151,.478,.631,.006,.047,'flat');
      panel(rig,twill,x,.233,-.151,.464,.617,.006,.041,'flat');
      // Contoured heel pad and bevelled flutes.
      panel(rig,coal,x,.237,-.154,.33,.327,.004,.026,'flat');
      for(let k=-12;k<=12;k++){
        const u=k/12,w=.142-.022*u**6;
        stick(rig,black,[x+u*.151,.240,-.158-w],[x+u*.151,.240,-.158+w],.0025,.0025,6);
      }
      for(const k of [-1,1])stitched(rig,[[x+k*.225,.236,-.416],[x+k*.225,.236,.114]],.006,.00048);
      for(let i=-1;i<=1;i++){
        const x1=x+i*.011;
        const embl=box(rig,silver,x1,.2368,.054,.006,.0018,.03);
        embl.rotation.y=-.44;
      }
    }
    // A shallow screwed escutcheon and three flexible rubber lips seal
    // the penetration of each pedal arm through the curved toe board.
    const arm=[[0,.02,-.017],[0,.136,-.038],[0,.218,-.052],[0,.278,-.081]];
    const path=new T.CatmullRomCurve3(arm.map(a=>new T.Vector3(...a)));
    const axis=new T.Vector3(1,0,0);
    function board(y){return y<.475?-.512-(y-.311)*.039/.164:-.551+(y-.475)*.003/.151}
    for(const [x,w,h,z] of [[-.452,.073,.082,-.419],[-.325,.069,.086,-.412],[-.212,.051,.134,-.4356]]){
      const p=group(rig,x,.308,z);
      p.rotation.x=-.41;
      tube(p,silver,arm,.01,18,false,12);
      let lo=0,hi=1;
      for(let j=0;j<14;j++){
        const t=(lo+hi)/2,pt=path.getPoint(t).applyAxisAngle(axis,p.rotation.x).add(p.position);
        if(pt.z>board(pt.y))lo=t;else hi=t;
      }
      const y=path.getPoint(lo).applyAxisAngle(axis,p.rotation.x).add(p.position).y-.014;
      const esc=group(rig,x,y,board(y)+.003);
      esc.rotation.x=Math.atan((board(y+.047)-board(y-.047))/.094);
      panel(esc,black,0,0,0,.074,.096,.014,.014);
      panel(esc,alloy,0,0,.006,.069,.091,.005,.012);
      panel(esc,coal,0,0,.008,.064,.086,.004,.01);
      for(const a of [-1,1])for(const b of [-1,1])fastener(esc,a*.025,b*.034,.0105,.0034,silver);
      const boot=[[0,.024],[.031,.024],[.039,.019],[.048,.022],[.057,.022],
                  [.068,.016],[.078,.019],[.087,.019],[.099,.014],
                  [.107,.016],[.115,.016],[.125,.012],[.142,.012],[.145,.01]];
      // Space the moulded lips along the arc of the arm.
      const lengths=path.getLengths(256),from=lengths[Math.round(lo*256)]/lengths[256];
      let start=path.getPoint(lo).toArray();
      for(let i=1;i<boot.length;i++){
        const end=path.getPointAt(from-boot[i][0]).toArray();
        stick(p,black,start,end,boot[i-1][1],boot[i][1],16);
        start=end;
      }
      panel(p,silver,0,0,0,w,h,.016,.01);
      for(let j=-2;j<=2;j++)box(p,black,j*w*.157,0,.01,w*.072,h*.84,.005);
      for(const j of [-1,1])fastener(p,0,j*h*.34,.013,.003);
    }
  }
  function tunnel(){
    const path=series(46,t=>{
      const z=-.553+1.43*t;
      const y=.432+.09*exp(-(((z+.482)/.36)**2))+.02*exp(-(((z-.476)/.224)**2));
      const w=.093+.026*exp(-(((z+.398)/.32)**2));
      return [[-w*1.18,.223,z],[-w,.289,z],[-w*.974,y-.042,z],[-w*.92,y-.02,z],[-w*.74,y-.003,z],
             [-w*.53,y,z],[w*.53,y,z],[w*.74,y-.003,z],[w*.92,y-.02,z],[w*.974,y-.042,z],[w,.289,z],[w*1.18,.223,z]];
    });
    patch(rig,hideBlack,path);
    for(const j of [4,7])stitched(rig,path.map(row=>[row[j][0],row[j][1]+.0015,row[j][2]]),.005,.00044);
    panel(rig,coal,0,.456,.196,.185,.541,.043,.04,'flat');
    panel(rig,silver,0,.476,.197,.178,.525,.008,.039,'flat');
    panel(rig,walnut,0,.48,.197,.167,.51,.009,.037,'flat');
    for(const k of [-1,1]){
      for(const d of [-.008,.418])hCylinder(rig,k*.067,.486,d,.004,.003,chrome);
    }
    // Pressed bezel, wrinkled gaiter, chromed shaft and recessed gear chart.
    const z=.135;
    hCylinder(rig,0,.487,z,.073,.008,coal);
    hCylinder(rig,0,.493,z,.068,.006,silver);
    ring(rig,chrome,0,.497,z,.065,.0026,'y',54,9);
    for(let j=0;j<8;j++)hCylinder(rig,.059*cos(tau*j/8),.498,z+.059*sin(tau*j/8),.0032,.003,ink);
    const profile=[[0,.054],[.004,.057],[.012,.054],[.014,.048],[.018,.044],[.026,.047],[.031,.043],
      [.034,.035],[.039,.028],[.044,.034],[.05,.032],[.054,.024],[.059,.018],[.066,.019],[.068,.012]];
    patch(rig,horn,series(52,t=>profile.map(([h,r])=>{
      const a=t*tau,R=r+.003*sin(a*6+h*81)*sin(h*47);
      return [R*cos(a)-h*.128,h+.496+.0015*sin(a*3)*sin(h*36),z+R*sin(a)+h*.141];
    })));
    stick(rig,chrome,[-.009,.561,z+.009],[-.023,.678,z+.027],.011,.009,20);
    ring(rig,chrome,-.009,.563,z+.009,.015,.0022,'y',28,8);
    const knob=group(rig,-.024,.681,z+.028);
    knob.rotation.x=-1.07;
    oval(knob,walnut,0,0,0,.037,.037,.041,40);
    cylinder(knob,0,0,.0383,.021,.0068,alloy);
    gauge.print(knob,0,0,.0421,.0194,5);
    ring(knob,chrome,0,0,.0421,.0198,.0011);
    // Leather-bound handbrake, release button, ashtray and padded elbow rest.
    panel(rig,coal,.009,.488,.345,.122,.148,.008,.015,'flat');
    panel(rig,alloy,.009,.494,.345,.112,.138,.006,.012,'flat');
    for(let j=-7;j<=7;j++)stick(rig,ink,[-.039,.498,.345+j*.008],[.057,.498,.345+j*.008],.0009);
    box(rig,chrome,.009,.502,.311,.08,.009,.014);
    const brake=group(rig,.076,.48,.442);
    brake.rotation.x=.24;
    stick(brake,chrome,[0,0,0],[0,0,-.206],.009,.011);
    stick(brake,hideBlack,[0,0,-.096],[0,0,-.244],.016,.0155,20);
    for(const d of [-.102,-.24])ring(brake,alloy,0,0,d,.015,.0013,'z',28);
    cylinder(brake,0,0,-.25,.007,.015,silver);
    stitched(brake,[[-.006,.015,-.105],[-.006,.015,-.235]],.004,.00046);
    panel(rig,hideBlack,0,.492,.608,.16,.278,.081,.047,'flat');
    for(const k of [-1,1])stitched(rig,[[.06*k,.534,.507],[.06*k,.534,.705]],.005,.00048);
  }
  function dashboard(){
    // Wrapped crash pad, separate veneer and under-dash knee roll.
    const inst=group(rig,0,.777,-.122),instruments=group(needles,0,.777,-.122);
    inst.rotation.x=instruments.rotation.x=-.114;
    panel(inst,hideBlack,0,-.006,-.034,1.346,.232,.057,.043);
    panel(inst,alloy,0,0,-.008,1.322,.213,.012,.033);
    panel(inst,walnut,0,0,.0004,1.314,.205,.013,.032);
    panel(inst,hideBlack,-.31,-.0005,.006,.477,.194,.012,.047);
    panel(inst,coal,-.31,-.0005,.011,.468,.184,.008,.045);
    const roll=u=>[.661*u,.111-.043*u**24+.011*exp(-(((u+.47)/.222)**2)),.007+.007*u*u];
    const top=series(88,t=>roll(t*2-1));
    // The scuttle ducks under the curved lower rail. Work in car space so
    // the sloping face of the instrument binnacle does not push through it.
    function padding(u,t,lift=0){
      const [x,y,z]=roll(u),q=(x/.707)**2;
      const high=.777+.99351*y+.11375*z;
      const nose=-.122-.11375*y+.99351*z;
      const shelf=.858-.031*q-.010;
      const reach=-.373+.142*q+.006;
      const e=max(0,min(1,(t-.23)/.77));
      return [x,high+.006+.0065*sin(PI*min(1.,t/.47))+
              (shelf-high-.006)*e*e*(3-2*e)+lift,nose+(reach-nose)*t];
    }
    const pad=series(88,t=>series(24,j=>padding(2*t-1,j)));
    patch(rig,hideBlack,pad);
    for(const row of [pad[0],pad.at(-1)]){
      patch(rig,hideBlack,row.map(([x,y,z])=>[[x,y,z],[x,y-.035,z],[x*.991,.776,z]]));
    }
    patch(rig,coal,pad.map(pts=>{
      const [x,y,z]=pts.at(-1);
      return [[x,y,z],[x,y-.047,z-.012],[x,.777,z+.023]];
    }));
    // Flush defroster slots. Each louvre lies on the leather's curvature.
    for(const sign of [-1,1]){
      const cut=(a,b,h)=>{
        const end=.041*(1.-sqrt(max(0.,1.-b*b)));
        const u=sign*(.453+a*(.192-end));
        return padding(u,.689+.068*b,h);
      };
      patch(rig,ink,series(24,t=>series(8,b=>cut(2*t-1,2*b-1,.00085))));
      for(const s of [-1,1]){
        tube(rig,coal,series(22,t=>cut(2*t-1,s,.0016)),.0017,24,false,8);
        tube(rig,silver,series(24,t=>cut(2*t-1,s*.483,.00156)),.00065,26,false,7);
      }
      for(let j=-3;j<=3;j++){
        tube(rig,coal,series(4,t=>cut(j*.23,t*1.84-.92,.0018)),.00094,6,false,6);
      }
    }
    tube(inst,hideBlack,top,.0175,64,false,18);
    tube(inst,welt,top.map(([x,y,z])=>[x,y+.003,z+.0166]),.00186,48,false,8);
    stitched(inst,top.map(([x,y,z])=>[x,y+.009,z+.0155]),.0047,.00039);
    tube(inst,hideBlack,[[-.66,-.074,-.023],[-.6,-.113,.005],[-.19,-.119,.005],[.17,-.119,.005],[.62,-.106,.005],[.66,-.076,-.01]],.015,44,false,13);
    const faces=[
      [-.418,.001,.015,.077,.246],[-.219,.001,.015,.077,.326],
      [-.008,.038,.007,.041,.48],[.105,.038,.007,.041,.675],[.219,.038,.007,.041,.795]];
    faces.forEach((q,i)=>gauge.dial(inst,instruments,i,...q));
    for(const i of [-.525,-.101,.284,.63]){
      for(const y of [-.077,.077])fastener(inst,i,y,.014,.0053);
    }
    // Radio dial, tuning knobs and piano keys.
    panel(inst,silver,.108,-.047,.011,.314,.089,.012,.014);
    panel(inst,black,.108,-.047,.018,.298,.08,.009,.01);
    panel(inst,chrome,.108,-.032,.022,.204,.039,.006,.006);
    gauge.print(inst,.108,-.032,.0256,.099,6,.032);
    for(let i=-2;i<=2;i++){
      panel(inst,i===1?ivory:coal,.108+.036*i,-.067,.032,.032,.021,.018,.0035);
      box(inst,alloy,.108+.036*i,-.061,.042,.019,.0015,.001);
    }
    for(const s of [-1,1])knob(inst,.108+s*.125,-.046,.025,.016);
    // Lower switch binnacle and a row of chrome toggle switches.
    panel(inst,hideBlack,.095,-.151,-.009,.362,.112,.076,.023);
    panel(inst,coal,.095,-.146,.028,.338,.089,.009,.015);
    for(let j=0;j<5;j++){
      const dx=.095+(j-2)*.044;
      cylinder(inst,dx,-.153,.037,.011,.009,alloy,.0087,8);
      const h=(j===1||j===3)?.012:-.012;
      stick(inst,chrome,[dx,-.153,.04],[dx,-.153+h,.061],.003,.004,10);
      oval(inst,ivory,dx,-.153+h,.063,.005,.005,.007,14);
      cylinder(inst,dx,-.122,.033,.0047,.003,ink);
      oval(inst,j%2===1?red:brass,dx,-.122,.035,.0034,.0034,.002,12);
    }
    for(const i of [0,1])knob(inst,-.046+.282*i,-.153,.035,.013,false);
    // Perforated vent, glove box and its escutcheon.
    for(const x of [-.592,.579]){
      cylinder(inst,x,0,.013,.048,.014,ink);
      ring(inst,alloy,x,0,.022,.046,.003);
      for(let j=-4;j<=4;j++){
        const y=j*.009,w=sqrt(.041**2-y*y);
        stick(inst,silver,[x-w,y,.019],[x+w,y,.019],.0015,.0015,7);
      }
    }
    panel(inst,ink,.407,-.002,.007,.226,.149,.008,.019);
    panel(inst,hideBlack,.407,-.002,.013,.218,.14,.009,.016);
    stitched(inst,[[.318,.056,.018],[.493,.056,.018]],.0045,.00042);
    panel(inst,chrome,.407,.028,.02,.068,.021,.008,.008);
    panel(inst,ink,.407,.028,.024,.052,.009,.004,.004);
    cylinder(inst,.407,.028,.03,.009,.009,silver);
    box(inst,ink,.407,.028,.035,.002,.009,.002);
    badging(inst,.407,-.021,.02,.86);
    for(const k of [-1,1])panel(inst,alloy,.407+k*.064,-.068,.017,.023,.008,.006,.002);
  }
  function steering(){
    // The centre, torus section and tilt are shared with the Blender grip.
    stick(rig,coal,[-.322,.776,-.172],[-.322,.888,.074],.037,.029,40);
    const steering=group(rig,-.322,.88,.067,'Walnut steering');
    steering.rotation.x=-.401;
    ring(steering,rim,0,0,0,.19,.015,'z',152,26);
    for(const z of [.008,-.008])ring(steering,brass,0,0,z,.202,.00105,'z',128,7);
    for(let i=0;i<12;i++){
      const a=(i+.54)*tau/12,x=.19*cos(a),y=.19*sin(a);
      oval(steering,brass,x,y,.0148,.0034,.0034,.0009,12);
    }
    cylinder(steering,0,0,-.035,.038,.067,coal,.049);
    ring(steering,alloy,0,0,-.032,.04,.003);
    for(const s of [-1,1]){
      stick(steering,alloy,[.027*s,.006,-.056],[s*.117,.027,-.043],.0032,.005,10);
      stick(steering,coal,[s*.108,.025,-.044],[s*.144,.035,-.041],.007,.01,14);
    }
    for(let j=0;j<3;j++){
      const a=j*tau/3-PI/2,b=group(steering);
      b.rotation.order="ZYX";b.rotation.z=a;b.position.z=.033;b.rotation.y=.176;
      // A milled, tapered spoke with drilled-through reliefs.
      const shape=new T.Shape();
      shape.moveTo(.017,-.026);shape.lineTo(.049,-.023);
      shape.bezierCurveTo(.083,-.019,.155,-.01,.176,-.014);
      shape.lineTo(.193,-.014);shape.lineTo(.193,.014);shape.lineTo(.176,.014);
      shape.bezierCurveTo(.155,.01,.083,.019,.049,.023);
      shape.lineTo(.017,.026);shape.closePath();
      for(const [x,r] of [[.067,.0125],[.104,.0097],[.137,.0078],[.164,.006]]){
        const hole=new T.Path();hole.absarc(x,0,r,0,tau,true);shape.holes.push(hole);
      }
      extrude(b,silver,shape,.004,.001,14);
      for(const k of [-1,1])tube(b,chrome,[[.044,k*.022,.002],[.097,k*.0161,.002],[.15,k*.0126,.002],[.18,k*.013,.002]],.00083,17);
    }
    cylinder(steering,0,0,.022,.045,.034,silver,.051);
    cylinder(steering,0,0,.042,.051,.01,chrome,.049);
    cylinder(steering,0,0,.048,.048,.007,horn,.047);
    ring(steering,alloy,0,0,.052,.046,.0028);
    for(let j=0;j<6;j++)fastener(steering,.037*cos(j*tau/6),.037*sin(j*tau/6),.052,.004,silver);
    oval(steering,red,0,0,.053,.025,.025,.004,28);
    ring(steering,chrome,0,0,.055,.025,.0025);
    gauge.print(steering,0,0,.0572,.0238,8);
  }
  floors();tunnel();dashboard();steering();
  RedlineUpholstery(S,{rig,panel,stitched,trim});
  S.batch(rig);
  if(stitches.length){
    const thread=surface('Saddle thread',0xc78e73,16);
    const ge=new T.CylinderGeometry(1,1,1,5,1,true);
    if(S.trimExport){
      // Preserve the topstitching in Blender's static glTF reference.
      const seam=group(root);
      for(const mtx of stitches)mesh(seam,ge,thread).applyMatrix4(mtx);
      S.batch(seam);
      return {root,update:gauge.update};
    }
    const running=new T.InstancedMesh(ge,thread,stitches.length);
    running.name='Hand stitching';
    stitches.forEach((mat,i)=>running.setMatrixAt(i,mat));
    running.computeBoundingSphere();root.add(running);
  }
  return {root,update:gauge.update};
};
