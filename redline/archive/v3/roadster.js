// The driver and car share the same coordinate system. One unit is a metre.
window.roadster = function(T,env) {
  const {sin,cos,sqrt,abs,PI,exp}=Math, V=(...a)=>new T.Vector3(...a);
  const group = (parent,x=0,y=0,z=0) => { const g=new T.Group(); if(parent)parent.add(g); g.position.set(x,y,z);return g };
  const full=group(), body=group(full), wheels=[];
  const alloy=(color,ref=0)=>new T.MeshPhongMaterial({color,envMap:env,reflectivity:ref,combine:T.MixOperation,specular:0x484344,shininess:54,side:T.DoubleSide});
  const solid=color=>new T.MeshBasicMaterial({color,side:T.DoubleSide});
  const chrome=alloy(0xbfbebd,.88),rubber=alloy(0x171419,.045),voidM=solid(0x070609),edge=solid(0x35232a),leather=alloy(0x8c1117,.10),paint=alloy(0x090810,.35),red=solid(0xfa171b),white=solid(0xfff6e6);
  paint.specular.set(0xb18c84);paint.shininess=140;
  const mesh=(p,geo,m,x=0,y=0,z=0)=>{const a=new T.Mesh(geo,m);a.position.set(x,y,z);p.add(a);return a};
  const box=(p,m,x,y,z,w,h,d)=>mesh(p,new T.BoxGeometry(w,h,d),m,x,y,z);
  function oval(p,m,x,y,z,w,h,d,count=16) {
    const b=mesh(p,new T.SphereGeometry(1,count,Math.max(6,count>>1)),m,x,y,z);b.scale.set(w,h,d);return b;
  }
  function ring(p,m,x,y,z,r,t,xAxis=false,n=48) {
    const a=mesh(p,new T.TorusGeometry(r,t,8,n),m,x,y,z);
    if(xAxis)a.rotation.y=PI/2;return a;
  }
  function tube(p,m,coords,r,steps=20) {
    const path=new T.CatmullRomCurve3(coords.map(a=>V(...a)));
    return mesh(p,new T.TubeGeometry(path,steps,r,7,false),m);
  }
  function stick(p,m,a,b,r,r2=r,n=8){
    const start=V(...a),end=V(...b),center=start.clone().lerp(end,.5);
    const g=mesh(p,new T.CylinderGeometry(r2,r,start.distanceTo(end),n),m,...center.toArray());
    g.quaternion.setFromUnitVectors(V(0,1,0),end.sub(start).normalize());return g;
  }
  function patch(p,m,rows) {
    const pos=[],indices=[],cols=rows[0].length;
    rows.forEach((row,i)=>row.forEach((pt,j)=>{
      pos.push(...pt);const k=i*cols+j;
      if(i*j)indices.push(k-cols-1,k-1,k,k-cols-1,k,k-cols);
    }));
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(indices);geo.computeVertexNormals();
    return mesh(p,geo,m);
  }
  // Batch all static components of like material, including the wire spokes.
  function batch(g) {
    g.updateWorldMatrix(true,true);
    const inv=g.matrixWorld.clone().invert(),parts=new Map();
    g.traverse(obj=>{
      if(!obj.isMesh)return;
      const geo=obj.geometry.clone().applyMatrix4(inv.clone().multiply(obj.matrixWorld));
      if(!parts.has(obj.material))parts.set(obj.material,{p:[],n:[],i:[],u:[]});
      const b=parts.get(obj.material),offset=b.p.length/3;
      for(const v of geo.attributes.position.array)b.p.push(v);
      for(const v of geo.attributes.normal.array)b.n.push(v);
      if(geo.attributes.uv)for(const v of geo.attributes.uv.array)b.u.push(v);
      else for(let k=0;k<geo.attributes.position.count;k++)b.u.push(0,0);
      if(geo.index)for(const v of geo.index.array)b.i.push(v+offset);
      else for(let k=0;k<geo.attributes.position.count;k++)b.i.push(k+offset);
      geo.dispose();obj.geometry.dispose();
    });
    g.clear();
    for(const [m,b] of parts){
      const geo=new T.BufferGeometry();
      for(const [attr,list,size] of [['position',b.p,3],['normal',b.n,3],['uv',b.u,2]])geo.setAttribute(attr,new T.Float32BufferAttribute(list,size));
      geo.setIndex(b.i);mesh(g,geo,m);
    }
  }
  const zs=Array.from({length:141},(_,i)=>-2.12+4.24*i/140);
  const bump=(z,c,r)=>exp(-(((z-c)/r)**2));
  function section(z) {
    const front=bump(z,-1.38,.57), rear=bump(z,1.36,.55);
    const w=.846+.075*front+.089*rear-.155*(abs(z)/2.12)**12;
    const h=.787+.152*front+.156*rear-.065*(abs(z)/2.12)**10;
    const dz=Math.min(abs(z-1.38),abs(z+1.38));
    const lower=dz<.395?.327+sqrt(.395**2-dz**2):.167;
    const center=.76+.045*front+.041*rear-.074*(abs(z)/2.12)**8;
    return {w,h,lower,center};
  }
  for(const s of [-1,1]){
    const strip=[],redline=[],sill=[],topEdge=[];
    for(const z of zs) {
      const {w,h,lower,center}=section(z),x=w*s;
      const peak=h-.01;
      const row=[[.615*s,center+.012,z],[x*.81,h-.028,z],[x*.88,peak,z],[x*.935,h-.019,z],[x*.975,h-.051,z],[x*.997,h-.114,z]];
      for(let i=0;i<=6;i++){
        const a=i/6;
        row.push([x*(1-.068*a*a),h-.13+(lower-h+.13)*a,z]);
      }
      strip.push(row);
      redline.push([x*1.002,h-.134,z]);sill.push([x*.934,lower,z]);
      if(z>=-.3&&z<=.99)topEdge.push([s*.615,center+.015,z]);
    }
    patch(body,paint,strip);tube(body,red,redline,.0065,100);tube(body,chrome,topEdge,.014);
    tube(body,chrome,[[-.01+s*.8,.183,-.95],[s*.8,.183,0],[s*.8,.183,.96]],.014);
    tube(body,edge,[[s*.856,.769,-.29],[s*.862,.56,-.32],[s*.819,.25,-.29],[s*.807,.222,.5],[s*.862,.34,.78],[s*.884,.695,.81]],.0045);
    stick(body,chrome,[s*.862,.615,.39],[s*.876,.618,.58],.014);
    for(let j=-1;j<=1;j++)stick(body,chrome,[s*.886,.46+.037*j,-.88],[s*.866,.46+.037*j,-.58],.009);
    for(const z of [-1.38,1.38]){
      const arch=[];
      for(let i=0;i<=42;i++){
        const a=i*PI/42,zz=z+.396*cos(a);
        arch.push([s*section(zz).w*.953,.322+.396*sin(a),zz]);
      }
      tube(body,paint,arch,.025,40);
      const w=group(full,.814*s,.348,z);wheels.push(w);
      stick(w,rubber,[-.099,0,0],[.099,0,0],.335,.335,52);
      for(const a of [-1,1]){
        ring(w,rubber,.069*a,0,0,.301,.046,true);
        ring(w,rubber,.077*a,0,0,.272,.046,true);
      }
      for(const r of [.239,.223,.217])ring(w,chrome,s*.12,0,0,r,.0075,true);
      stick(w,voidM,[0,0,0],[s*.101,0,0],.219,.219,44);
      for(let i=0;i<44;i++){
        const a=i*PI/22,b=a+(i%2===0?.83:-.83);
        stick(w,chrome,[s*.12,.218*sin(a),.218*cos(a)],[s*.151,.064*sin(b),.064*cos(b)],.003,.003,4);
      }
      oval(w,chrome,s*.144,0,0,.044,.069,.069);
      ring(w,chrome,s*.174,0,0,.043,.005,true,22);
      for(let j=0;j<3;j++){
        const a=j*2*PI/3;
        stick(w,chrome,[s*.186,0,0],[s*.185,.088*sin(a),.088*cos(a)],.018,.009);
      }
      batch(w);
    }
  }
  for(const [a,b] of [[-2.12,-.31],[.99,2.12]]){
    const rows=[];
    for(let i=0;i<=45;i++){
      const z=a+(b-a)*i/45;
      rows.push(Array.from({length:23},(_,j)=>{const x=(j-11)/11;return [x*.615,section(z).center+.012+.025*(1-x*x),z]}));
    }
    patch(body,paint,rows);
  }
  for(const s of [-1,1]){
    const end=section(2.12*s);
    const rows=[];
    for(let i=0;i<=20;i++){
      const x=i/10-1;
      rows.push([[x*.675,.178,s*2.08],[x*.691,.32,s*(2.12+.068*(1-x*x))],[x*.69,.54,s*(2.12+.052*(1-x*x))],[x*.673,end.center+.034*(1-x*x),s*2.119]]);
    }
    patch(body,paint,rows);
    tube(body,chrome,[[-.82,.313,s*1.99],[-.748,.315,s*2.149],[-.48,.326,s*2.212],[0,.33,s*2.236],[.48,.326,s*2.212],[.748,.315,s*2.149],[.82,.313,s*1.99]],.029,35);
    for(const k of [-1,1])oval(body,chrome,k*.455,.327,s*2.223,.036,.118,.052);
    oval(body,paint,s*.646,.528,2.076,.119,.192,.102);
    ring(body,chrome,s*.654,.571,2.167,.076,.012);
    oval(body,red,s*.654,.571,2.168,.072,.04*1.8,.037);
    ring(body,solid(0xffada2),s*.654,.571,2.191,.053,.006);
    ring(body,chrome,s*.654,.419,2.161,.031,.006);
    oval(body,red,s*.654,.419,2.16,.03,.03,.018);
    stick(body,chrome,[s*.524,.206,2.026],[s*.524,.207,2.244],.045);
    oval(body,voidM,s*.524,.207,2.246,.038,.038,.005);
    oval(body,paint,s*.645,.568,-2.047,.153,.194,.177);
    ring(body,chrome,s*.64,.586,-2.18,.117,.017);
    oval(body,white,s*.64,.586,-2.183,.115,.115,.036);
    stick(body,chrome,[s*.74,.776,-.24],[s*.853,.861,-.225],.013);
    oval(body,chrome,s*.858,.885,-.225,.057,.057,.035);
  }
  oval(body,voidM,0,.473,-2.17,.488,.161,.031,32);
  for(let i=-3;i<=3;i++){
    const w=.481*sqrt(1-(i/4)**2);
    stick(body,chrome,[-w,.473+i*.038,-2.2],[w,.473+i*.038,-2.2],.007);
  }
  box(body,voidM,0,.4,0,1.32,.38,4.06);
  box(body,rubber,0,.638,.32,1.34,.157,1.34);
  tube(body,edge,[[-.54,.778,1.018],[-.49,.8,1.66],[-.46,.77,1.92],[.46,.77,1.92],[.49,.8,1.66],[.54,.778,1.018]],.006);
  tube(body,chrome,[[-.64,.785,.98],[0,.795,.986],[.64,.785,.98]],.014);
  oval(body,chrome,0,.624,2.178,.084,.013,.017);
  // Curved glass and chrome trim.
  const shield=[];
  for(let i=0;i<=12;i++) {
    const t=i/12;
    shield.push(Array.from({length:17},(_,j)=>{const x=(j-8)/8;return [x*(.705-t*.067),.774+.431*t+.033*(1-x*x),-.308+.205*t+.112*x*x]}));
  }
  patch(body,new T.MeshPhongMaterial({color:0xc6c8d5,envMap:env,reflectivity:.65,transparent:true,opacity:.22,side:T.DoubleSide,depthWrite:false}),shield);
  for(const row of [shield[0],shield[12],shield.map(r=>r[0]),shield.map(r=>r[16])])tube(body,chrome,row,.014);
  for(const s of [-1,1]){
    const seat=group(body,s*.321,.749,.747);
    seat.rotation.x=.21;
    oval(seat,leather,0,0,0,.283,.275,.109);
    for(let j=-3;j<=3;j++)oval(seat,leather,j*.063,.053,-.053,.047,.211-.004*j*j,.047);
    tube(seat,rubber,[[-.245,-.084,0],[-.247,.134,0],[-.19,.219,0],[0,.26,0],[.19,.219,0],[.247,.134,0],[.245,-.084,0]],.009);
  }
  ring(body,alloy(0x62240f,.15),-.321,.825,.073,.193,.015).rotation.x=-.32;
  // Sloped back, driver anchored between the steering column and the seat.
  const driver=group(body,-.321,.745,.411),jacket=alloy(0x110e13,.095),skin=alloy(0xd49979),hair=alloy(0xfffffc,.08);
  oval(driver,jacket,0,.071,.04,.215,.235,.147,22);
  for(const s of [-1,1]){
    tube(driver,jacket,[[s*.128,.158,.044],[s*.204,.106,.01],[s*.238,.016,-.113],[s*.21,.048,-.214],[s*.153,.159,-.318]],.064);
    for(let i=0;i<2;i++){
      const o=i*.022;
      tube(driver,white,[[s*.07,.229,-o+.044],[s*.174,.213,-o+.044],[s*.233,.17,-o+.024],[s*.273,.091,-.081-o]],.008);
    }
    oval(driver,jacket,s*.153,.159,-.318,.046,.059,.043);
  }
  stick(driver,skin,[0,.2,.037],[0,.34,.009],.06);
  stick(driver,jacket,[0,.202,.037],[0,.274,.03],.105,.1);
  box(driver,red,-.095,.25,.048,.015,.024,.039);
  const head=group(driver,0,.376,.01);
  oval(head,skin,0,.003,0,.085,.115,.093);oval(head,skin,0,-.035,-.042,.072,.077,.072);
  oval(head,hair,0,.046,.025,.105,.104,.113,24);
  for(let i=0;i<17;i++){
    const a=i*2*PI/17;
    const root=[.063*cos(a),.075+.022*sin(a),.026+.069*sin(a)];
    const tip=[.117*cos(a)+.016,.014+.043*cos(4*a),.111*sin(a)+.071];
    if(sin(a)<-.36){tip[1]+=.015;tip[2]-=.076}
    stick(head,hair,root,tip,.046,.002,8);
  }
  for(const s of [-1,1]){
    oval(head,skin,s*.081,-.02,.004,.017,.026,.014);
    stick(head,voidM,[s*.085,.007,.012],[s*.079,.009,-.103],.008);
    tube(head,voidM,[[s*.005,.013,-.12],[s*.072,.011,-.104],[s*.067,-.029,-.106],[s*.013,-.029,-.12],[s*.005,.013,-.12]],.006);
    oval(head,voidM,s*.037,-.003,-.106,.016,.005,.006);
  }
  ring(head,red,-.092,-.046,0,.01,.003,true,14);
  batch(body);
  return {full,body,wheels};
};
