// Independent cabin in the same metre coordinates as the original car.
// The leading edge of the dashboard sits behind the lower windscreen rail.
globalThis.RedlineCockpit=function(S,car){
  'use strict';
  const {T,box,oval,stick,group,mesh,ring,tube,series,patch,extrude,surface,m}=S;
  const {chrome,alloy,red,ivory,ink,black}=m;
  const {sin,cos,exp,max,min,PI,abs,sqrt}=Math,tau=2*PI;
  const materials={
    hide:['Oxblood • pleated',0x97212a,17],cherry:['Oxblood • facing',0x63131c,17],
    hideBlack:['Dashboard • black hide',0x23191b,17],welt:['Rolled piping',0x66151b,17],
    coal:['Bakelite',0x19151a,16],carpet:['Footwell • Wilton',0x26171b,19],
    twill:['Heel pad',0x171316,19],edge:['Binding',0x471e25,17],
    walnut:['Burr walnut • console',0x572418,18],rim:['Walnut • handwheel',0x793016,15],
    horn:['Horn pad',0x2b2024,17],brass:['Amber brass',0xd18a55,2],
    silver:['Satin nickel',0xc9c3b9,20],wool:['Seat back • woven facing',0x611922,24],
    ivory:['Cream resin',0xe6d6b8,16]
  };
  const trim=Object.fromEntries(Object.entries(materials).map(([k,args])=>[k,surface(...args)]));
  // For this leather the two UV channels store seam occlusion and pad tension.
  // Grain is sampled in metres, independently of the panel stitching.
  trim.hide.defines.PLEATED=1;
  trim.silver.defines.SATIN=1;
  const {hideBlack,welt,coal,carpet,twill,edge,walnut,rim,horn,brass,silver}=trim;
  const root=group(car,0,0,0,'Cockpit');
  let rig=group(root,0,0,0,'Cabinetry');
  const needles=group(root,0,0,0,'Instruments'),gauge=RedlineInstruments(S);
  const stitches=[];
  // Use one indexed return around each panel. Explicit radial normals keep the
  // rolled lip smooth without tessellating every flat face into bevel strips.
  function perimeter(w,h,r,n=4){
    const a=w*.5,b=h*.5,edges=[];
    r=max(.00001,min(a-.00001,b-.00001,r));
    for(let k=0;k<4;k++){
      const cx=(k===0||k===3?1:-1)*(a-r),cy=(k<2?1:-1)*(b-r);
      for(let i=0;i<=n;i++){
        const a=.5*PI*(k+i/n),u=cos(a),v=sin(a);
        edges.push([cx+r*u,cy+r*v,u,v]);
      }
    }
    return edges;
  }
  function panel(parent,mat,x,y,z,w,h,d,r,plane){
    const l=d/2,k=min(.00245,r*.53,d*.394,w*.21,h*.21);
    const q=r<.005?3:r>.35*min(w,h)?8:r<.02?4:6;
    const border=perimeter(w,h,r,q),count=border.length;
    const pos=[0,0,-l,0,0,l],norm=[0,0,-1,0,0,1],ix=[],uv=[.5,.5,.5,.5];
    for(let i=0;i<count;i++){
      const [xx,yy,nx,ny]=border[i],a=2+6*i,b=2+6*((i+1)%count);
      for(const side of [-1,1]){
        for(let j=0;j<=2;j++){
          const angle=PI*.25*(side>0?j:2-j),fr=cos(angle),fz=sin(angle);
          const x=xx+nx*k*(fr-1),y=yy+ny*k*(fr-1);
          pos.push(x,y,side*(l+k*(fz-1)));
          norm.push(nx*fr,ny*fr,side*fz);
          uv.push(.5+x/w,.5+y/h);
        }
      }
      ix.push(0,b,a,1,a+5,b+5);
      for(let j=0;j<5;j++)ix.push(a+j,b+j,b+j+1,a+j,b+j+1,a+j+1);
    }
    const g=new T.BufferGeometry();
    for(const [attr,array,size] of [['position',pos,3],['normal',norm,3],['uv',uv,2]])
      g.setAttribute(attr,new T.Float32BufferAttribute(array,size));
    g.setIndex(ix);
    const obj=mesh(parent,g,mat,x,y,z);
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
  function turns(p,material,profile,n=40){
    return patch(p,material,series(n,t=>profile.map(([r,z])=>[r*cos(t*tau),r*sin(t*tau),z])));
  }
  function bead(p,material,x,y,z,w,h,r,thick){
    const path=perimeter(w,h,r,10);
    return patch(p,material,[...path,path[0]].map(([a,b,c,d])=>series(6,t=>{
      const k=thick*cos(t*tau);
      return [x+a+c*k,y+b+d*k,z+thick*sin(t*tau)];
    })));
  }
  function fastener(p,x,y,z,size=.006,material=alloy){
    const cap=group(p,x,y,z);
    cap.rotation.z=.37*sin(44*x+19*y)+.12;
    const n=size>.004?18:12;
    turns(cap,material,[[.98,-.16],[1,0],[.86,.181],[.54,.242],[.0001,.27]]
      .map(a=>a.map(d=>size*d)),n);
    stick(cap,ink,[-.59*size,0,.239*size],[.59*size,0,.239*size],size*.059,size*.059,5);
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
  function gloveBox(p){
    const lid=group(p,.407,-.002,0,'Glove compartment');
    panel(lid,ink,0,0,.007,.226,.149,.008,.019);
    bead(lid,silver,0,0,.01,.224,.147,.018,.00087);
    panel(lid,hideBlack,0,0,.013,.218,.14,.009,.016);
    bead(lid,horn,0,0,.0174,.205,.127,.014,.00094);
    // Keep the tailor's stitch parallel to the large-radius corner arcs.
    const rim=perimeter(.197,.119,.011,5);
    const finish=[];
    rim.forEach(([x,y],i)=>{
      const [X,Y]=rim[(i+1)%rim.length];
      const count=Math.max(1,Math.ceil(Math.hypot(x-X,y-Y)/.013));
      for(let k=0;k<count;k++)finish.push([x+(X-x)*k/count,y+(Y-y)*k/count,.01783]);
    });
    stitched(lid,[...finish,finish[0]],.00465,.00034);

    // Recessed finger pull, rolled metal return and a drilled lock barrel.
    const catchPlate=group(lid,0,.03,.0173,'Push-button catch');
    panel(catchPlate,ink,0,0,.0012,.079,.031,.0036,.0149);
    panel(catchPlate,silver,0,0,.003,.076,.028,.0035,.0137);
    bead(catchPlate,chrome,0,0,.0048,.073,.025,.012,.00092);
    panel(catchPlate,coal,0,0,.005,.064,.017,.003,.0084);
    for(const sign of [-1,1]){
      const grip=series(17,t=>{
        const x=sign*(.0118+.0207*t),d=.0046+.0076*sqrt(max(0,1-t*t));
        const h=.0013*(1-t);
        return [[x,.005+h,d-.001],[x,.0059+h,d+.0011],[x,.0087+h,d+.0014],
          [x,.0101+h,d],[x,.0101+h,.0041],[x,.005+h,.0041],[x,.005+h,d-.001]];
      });
      patch(catchPlate,silver,grip);
      patch(catchPlate,silver,grip[0].map(pt=>[pt,[sign*.0118,.0087,.0071]]));
      tube(catchPlate,chrome,grip.map(row=>row[1]),.00084,16,false,6);
    }
    for(const s of [-1,1])fastener(catchPlate,.0331*s,0,.0048,.00215,silver);
    turns(catchPlate,ink,[[.014,.0061],[.014,.0091],[.0127,.0106],[.007,.0106]]);
    turns(catchPlate,chrome,[[.0128,.0082],[.0127,.0113],[.0113,.0125],[.0092,.0125],[.0088,.0115]]);
    cylinder(catchPlate,0,0,.012,.0093,.0024,ink);
    turns(catchPlate,silver,[[.0088,.011],[.0087,.0145],[.0077,.0156],[.0064,.0156]]);
    const face=new T.Shape();
    face.absarc(0,0,.0069,0,tau);
    const cut=new T.Path();
    const teeth=[[-.00097,.0047],[.00094,.0047],[.00094,.0011],[.00028,.00051],[.00028,-.00046],
      [.00121,-.0014],[.00121,-.0047],[-.0008,-.0047],[-.0008,-.00182],[-.00149,-.00112],
      [-.00149,.00039],[-.00097,.00092]];
    teeth.forEach(([x,y],i)=>i?cut.lineTo(x,y):cut.moveTo(x,y));
    cut.closePath();face.holes.push(cut);
    extrude(catchPlate,silver,face,.00154,.00018,17).position.z=.0147;
    ring(catchPlate,chrome,0,0,.01549,.00693,.00039,'z',38,6);
    for(const s of [-1,1])oval(catchPlate,ink,.0045*s,0,.01564,.00052,.00052,.00012,9);

    // Match the three debossed bars on the horn, with satin faces, bright
    // rolled edges and a slim black-enamel seat under the metalwork.
    const badge=group(lid,0,-.017,.0175,'Three-bar insignia');
    panel(badge,silver,0,0,.0009,.051,.024,.0023,.0114);
    panel(badge,ink,0,0,.00185,.049,.022,.0016,.01066);
    bead(badge,chrome,0,0,.00227,.049,.022,.0108,.00053);
    for(const k of [-1,0,1]){
      const line=group(badge,.0081*k,0,.00275);
      line.rotation.z=-.391;
      panel(line,chrome,0,0,.00043,.0057,.0166,.0012,.00092);
      panel(line,silver,0,0,.00103,.0047,.0156,.00071,.00068);
    }
    // Three interlocking knuckles around a recessed hinge pin.
    for(const k of [-1,1]){
      const hinge=group(lid,.064*k,-.069,.017);
      panel(hinge,coal,0,.0031,.00073,.03,.012,.003,.0034);
      panel(hinge,silver,0,.0033,.002,.028,.0106,.002,.0028);
      for(const s of [-1,1])fastener(hinge,.0087*s,.0055,.0032,.00197,silver);
      stick(hinge,black,[-.0147,0,.004],[.0147,0,.004],.00135,.00135,12);
      for(const n of [-1,0,1]){
        const h=.0091*n;
        stick(hinge,n?chrome:silver,[h-.00413,0,.004],[h+.00413,0,.004],.00262,.00262,14);
      }
      const tab=panel(hinge,silver,0,-.0063,-.0021,.008,.017,.0021,.00098);
      tab.rotation.x=.801;
      panel(hinge,coal,0,-.0147,-.0096,.014,.011,.0027,.0035);
      panel(hinge,silver,0,-.0147,-.0082,.0128,.0101,.002,.0032);
      fastener(hinge,0,-.0157,-.0072,.00217,silver);
    }
  }
  function floors(){
    // Low pan, inner sills, closed firewall, sloping toe board and rubber mats.
    box(rig,ink,0,.19,0,1.321,.063,3.754);
    const lamp=surface('Courtesy lens',0xffd69b);
    box(rig,carpet,0,.221,.238,1.333,.013,1.632);
    box(rig,coal,0,.449,-.605,1.349,.458,.105);
    box(rig,coal,0,.686,-.422,1.335,.22,.245);
    patch(rig,carpet,series(34,t=>{
      const x=(t-.5)*1.328;
      return [[x,.227,-.439],[x,.242,-.478],[x,.311,-.512],[x,.475,-.551],[x,.626,-.548],[x,.71,-.167]];
    }));
    for(const sign of [-1,1]){
      box(rig,carpet,sign*.649,.4105,.21,.054,.383,1.551);
      // A leather-covered inner sill rises out of the toe board. Its front
      // return tucks into the carpet instead of ending as a square box.
      const sill=series(40,t=>{
        const z=-.535+t*1.44, s=max(0,min(1,(z+.532)/.36)), k=s*s*(3-2*s);
        const x=.628-.025*k,y=.239+.098*k;
        return [[x+.012,.205],[x+.001,.217],[x,.229],[x,y-.01],[x+.001,y-.005],
          [x+.004,y-.0016],[x+.009,y],[x+.019,y+.0004],[x+.035,y-.0018]].map(([a,b])=>[a*sign,b,z]);
      });
      patch(rig,hideBlack,sill);
      tube(rig,edge,sill.map(row=>row[5]),.0016,40,false,6);
      stitched(rig,sill.slice(3,31).map(row=>[row[3][0],row[3][1]-.003,row[3][2]]),.0068,.00039);
      panel(rig,silver,sign*.616,.338,.187,.011,.413,.00275,.004,'flat');
      for(const side of [-1,1])stick(rig,coal,[sign*.616+side*.0025,.3394,-.01],
        [sign*.616+side*.0025,.3394,.384],.00052,.00052,5);
      const x=.361*sign;
      panel(rig,edge,x,.23,-.151,.478,.631,.006,.047,'flat');
      panel(rig,twill,x,.233,-.151,.464,.617,.006,.041,'flat');
      const mat=group(rig,x,.236,-.151);
      mat.rotation.x=-PI/2;
      bead(mat,edge,0,0,-.0014,.471,.623,.044,.0027);
      const bound=perimeter(.45,.6,.034,4).map(([x,y])=>[x,y,.00028]);
      for(let j=0;j<bound.length;j++){
        const next=bound[(j+1)%bound.length];
        stitched(mat,[bound[j],next],.00568,.00043);
      }
      for(const side of [-1,1])for(const end of [-1,1]){
        const fast=group(mat,.196*side,.266*end,0);
        turns(fast,coal,[[.011,-.001],[.011,.0009],[.0095,.0019],[.005,.0019]],16);
        turns(fast,silver,[[.00948,.0014],[.0088,.0024],[.0068,.0024],[.006,.0016]],20);
        fastener(fast,0,0,.00135,.0061,coal);
      }
      // Contoured heel pad and bevelled flutes.
      panel(rig,coal,x,.237,-.154,.33,.327,.004,.026,'flat');
      for(let k=-12;k<=12;k++){
        const u=k/12,w=.142-.022*u**6;
        stick(rig,black,[x+u*.151,.240,-.158-w],[x+u*.151,.240,-.158+w],.0025,.0025,6);
      }
      bead(mat,black,0,.003,.00225,.325,.322,.024,.00125);
      // The toe reinforcement ends ahead of the heel so the cloth between
      // them remains visible and the shoe can pivot at the ball of the foot.
      panel(mat,coal,0,.276,.001,.343,.041,.0028,.0098);
      for(let i=-1;i<=1;i++)stick(mat,black,[-.163,.276+.009*i,.0027],[.163,.276+.009*i,.0027],.00157,.00157,7);
      panel(mat,edge,0,-.205,.00077,.072,.044,.0025,.007);
      bead(mat,silver,0,-.205,.002,.068,.04,.006,.00079);
      for(let i=-1;i<=1;i++){
        const x1=x+i*.011;
        const embl=box(rig,silver,x1,.2384,.054,.006,.0018,.03);
        embl.rotation.y=-.44;
      }
      // The housings tuck into the undersides of the dash shelf.
      const light=group(rig,x,.575,-.348);
      light.rotation.x=PI/2;
      panel(light,coal,0,0,.0015,.128,.05,.014,.011);
      panel(light,silver,0,0,.008,.118,.041,.005,.009);
      panel(light,lamp,0,0,.0106,.085,.028,.004,.0068);
      for(let j=-5;j<=5;j++)box(light,brass,j*.007,0,.0129,.00082,.025,.00116);
      for(const k of [-1,1])fastener(light,.052*k,0,.011,.0034,alloy);
    }

    // The seated Blender rig brings its own foot controls and heel pad.
    if(S.ensembleExport)return;
    // A canted passenger footboard and driver's clutch footrest have
    // closed backs extending into the inclined firewall, with a rubber edge.
    for(const [x,y,z,w,h,pitch] of [[-.557,.334,-.458,.072,.152,-.435],
      [.365,.359,-.475,.31,.157,-.344]]){
      const rest=group(rig,x,y,z);
      rest.rotation.x=pitch;
      panel(rest,hideBlack,0,0,-.039,w+.014,h+.012,.082,.014);
      panel(rest,black,0,0,.002,w+.004,h+.003,.006,.011);
      panel(rest,silver,0,0,.0056,w,h,.004,.009);
      panel(rest,coal,0,0,.0079,w-.017,h-.03,.0027,.006);
      for(let i=-4;i<=4;i++){
        const a=(w-.031)*.5;
        stick(rest,black,[-a,.0121*i,.0092],[a,.0121*i,.0092],.00276,.00276,8);
      }
      for(const a of [-1,1])for(const b of [-1,1])
        fastener(rest,a*(w*.5-.009),b*(h*.5-.0081),.00779,.0036,silver);
    }
    // A shallow screwed escutcheon and three flexible rubber lips seal
    // the penetration of each pedal arm through the curved toe board.
    const arm=[[0,.02,-.017],[0,.136,-.038],[0,.218,-.052],[0,.278,-.081]];
    const path=new T.CatmullRomCurve3(arm.map(a=>new T.Vector3(...a)));
    const axis=new T.Vector3(1,0,0);
    function board(y){return y<.475?-.512-(y-.311)*.039/.164:-.551+(y-.475)*.003/.151}
    for(const [x,w,h,z] of [[-.447,.073,.082,-.40592],[-.325,.069,.086,-.412],[-.212,.051,.134,-.4356]]){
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
      patch(p,black,boot.map(([d,r])=>{
        const pt=path.getPointAt(from-d),tangent=path.getTangentAt(from-d);
        return series(16,k=>{
          const a=k*tau,h=r*sin(a);
          return [r*cos(a),pt.y+h*tangent.z,pt.z-h*tangent.y];
        });
      }));
      // Matched to the contact plane of the seated boots, including the
      // raised tread. Hardware sits below the rubber's 13 mm summit.
      panel(p,black,0,0,-.003,w+.004,h+.004,.014,.011);
      panel(p,silver,0,0,.0038,w,h,.0084,.0092);
      bead(p,alloy,0,0,.00795,w-.006,h-.006,.007,.00076);
      const gas=x>-.25,spacing=gas?.0109:w*.157;
      for(let j=gas?-1:-2;j<=(gas?1:2);j++){
        const off=j*spacing,length=j===0?h*.476:h-.017;
        panel(p,black,off,0,.01042,j===0?.0058:.00526,length,.00516,.00213);
      }
      for(const j of [-1,1]){
        const y=j*(h*.5-.0105);
        cylinder(p,0,y,.00838,.0043,.00115,ink,.004,14);
        fastener(p,0,y,.00894,.0035,silver);
      }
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
    const cover=group(rig,0,.485,0);
    cover.rotation.x=-PI/2;
    for(const k of [-1,1]){
      for(const d of [-.008,.424])fastener(cover,k*.067,-d,0,.004,chrome);
    }
    // Pressed bezel, wrinkled gaiter, chromed shaft and recessed gear chart.
    const z=.135;
    hCylinder(rig,0,.487,z,.073,.008,coal);
    hCylinder(rig,0,.493,z,.068,.006,silver);
    ring(rig,chrome,0,.497,z,.065,.0026,'y',54,9);
    for(let j=0;j<8;j++)fastener(cover,.0597*cos(tau*j/8),-z+.0597*sin(tau*j/8),.0115,.0034,alloy);
    const profile=[[0,.054],[.004,.057],[.012,.054],[.014,.048],[.018,.044],[.026,.047],[.031,.043],
      [.034,.035],[.039,.028],[.044,.034],[.05,.032],[.054,.024],[.059,.018],[.066,.019],[.068,.012]];
    const gaiter=(t,offset=0)=>profile.map(([h,r])=>{
      const a=t*tau+.27*sin(h*47),R=r+.0037*sin(a*6+h*81)*sin(h*47)+offset;
      return [R*cos(a)-h*.128,h+.496+.0015*sin(a*3)*sin(h*36),z+R*sin(a)+h*.141];
    });
    patch(rig,horn,series(48,t=>gaiter(t)));
    for(const side of [.075,.517]){
      tube(rig,hideBlack,gaiter(side,.00037),.00077,21,false,6);
      stitched(rig,gaiter(side+.013,.00056),.004,.00034);
    }
    stick(rig,chrome,[-.009,.561,z+.009],[-.023,.678,z+.027],.011,.009,20);
    ring(rig,chrome,-.009,.563,z+.009,.015,.0022,'y',28,8);
    const collar=group(rig,-.018,.637,z+.0205);
    collar.rotation.x=-1.419;collar.rotation.y=-.118;
    turns(collar,silver,[[.0102,-.014],[.012,-.013],[.0135,-.004],[.014,.001],[.018,.009],[.019,.014]],32);
    for(const y of [-.008,-.004,0])ring(collar,ink,0,0,y,.013+.125*y,.00064,'z',26,5);
    const knob=group(rig,-.024,.681,z+.028);
    knob.rotation.x=-1.07;
    oval(knob,walnut,0,0,0,.037,.037,.041,32);
    cylinder(knob,0,0,.0383,.021,.0068,alloy);
    gauge.print(knob,0,0,.0421,.0194,5);
    ring(knob,chrome,0,0,.0421,.0198,.0011);
    // Keep the rear-hinged ashtray clear of the brake pivot and its cuff.
    const tray=group(rig,-.011,.485,.338);
    panel(tray,coal,0,.002,0,.109,.138,.007,.012,'flat');
    panel(tray,silver,0,.005,0,.102,.131,.005,.01,'flat');
    panel(tray,ink,0,.008,0,.095,.123,.003,.009,'flat');
    panel(tray,alloy,0,.0096,0,.092,.12,.003,.008,'flat');
    for(let j=-5;j<=6;j++){
      const u=.00713*j;
      stick(tray,coal,[-.039,.01097,u],[.039,.01097,u],.00073,.00073,6);
    }
    panel(tray,chrome,0,.0135,-.045,.073,.009,.006,.0036,'flat');
    panel(tray,black,0,.0165,-.045,.056,.004,.001,.0016,'flat');
    for(const side of [-1,1])stick(tray,silver,[side*.039,.01,.059],[side*.019,.01,.059],.0031,.0031,14);
    stick(tray,chrome,[-.017,.01,.059],[.017,.01,.059],.0029,.0029,14);
    const mount=group(rig,.0705,.484,.421);
    panel(mount,black,0,.003,0,.037,.076,.009,.009,'flat');
    panel(mount,hideBlack,0,.013,.004,.034,.061,.025,.011,'flat');
    stick(mount,alloy,[-.011,.021,.008],[.012,.021,.008],.0138,.0138,17);
    stick(mount,coal,[-.013,.021,.008],[.014,.021,.008],.0078,.0078,16);
    const brake=group(mount,0,.021,.008);
    brake.rotation.x=.172;
    stick(brake,silver,[0,0,0],[0,0,-.168],.0089,.0097,16);
    turns(brake,hideBlack,[[.011,-.074],[.015,-.078],[.016,-.083],[.0155,-.144],
      [.0156,-.193],[.0146,-.21],[.011,-.214],[.007,-.214]],28);
    for(const d of [-.08,-.209])ring(brake,alloy,0,0,d,.0149,.00142,'z',28,6);
    cylinder(brake,0,0,-.216,.008,.006,ink,.008,18);
    cylinder(brake,0,0,-.222,.0067,.009,silver,.0069,18);
    oval(brake,alloy,0,0,-.226,.0067,.0067,.0019,12);
    for(const k of [-1,1])stitched(brake,[[.006*k,.0144,-.084],[.006*k,.0144,-.203]],.004,.00039);
    panel(rig,hideBlack,0,.492,.608,.16,.278,.081,.047,'flat');
    for(const k of [-1,1])stitched(rig,[[.06*k,.534,.507],[.06*k,.534,.705]],.005,.00048);
  }
  function dashboard(){
    // Wrapped crash pad, separate veneer and under-dash knee roll.
    const inst=group(rig,0,.777,-.122),instruments=group(needles,0,.777,-.122);
    inst.rotation.x=instruments.rotation.x=-.114;
    panel(inst,hideBlack,0,-.006,-.034,1.282,.232,.057,.043);
    panel(inst,alloy,0,0,-.008,1.264,.213,.012,.033);
    panel(inst,walnut,0,0,.0004,1.256,.205,.013,.032);
    panel(inst,hideBlack,-.299,-.0005,.006,.443,.194,.012,.047);
    panel(inst,coal,-.299,-.0005,.011,.434,.184,.008,.045);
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
    for(const i of [-.496,-.101,.284,.602]){
      for(const y of [-.077,.077])fastener(inst,i,y,.014,.0053);
    }
    // Radio dial, tuning knobs and piano keys.
    panel(inst,silver,.108,-.047,.011,.314,.089,.012,.014);
    panel(inst,black,.108,-.047,.018,.298,.08,.009,.01);
    panel(inst,chrome,.108,-.032,.022,.204,.039,.006,.006);
    gauge.print(inst,.108,-.032,.0256,.099,6,.032);
    bead(inst,coal,.108,-.032,.0262,.199,.0336,.002,.00114);
    mesh(inst,new T.PlaneGeometry(.198,.032),gauge.crystal,.108,-.032,.0271);
    for(let i=-2;i<=2;i++){
      panel(inst,i===1?ivory:coal,.108+.036*i,-.067,.032,.032,.021,.018,.0035);
      box(inst,alloy,.108+.036*i,-.061,.042,.019,.0015,.001);
    }
    for(const s of [-1,1])knob(inst,.108+s*.125,-.046,.025,.016);
    // Lower switch binnacle and a row of chrome toggle switches.
    panel(inst,hideBlack,.095,-.151,-.009,.362,.112,.076,.023);
    panel(inst,coal,.095,-.146,.028,.338,.089,.009,.015);
    panel(inst,silver,.095,-.113,.03265,.223,.0158,.0016,.003);
    gauge.print(inst,.095,-.113,.0337,.109,7,.012);
    const toggleY=-.157;
    for(let j=0;j<5;j++){
      const dx=.095+(j-2)*.044;
      cylinder(inst,dx,toggleY,.0332,.0117,.0024,ink,.0114,20);
      cylinder(inst,dx,toggleY,.0376,.0103,.0077,silver,.0096,6);
      cylinder(inst,dx,toggleY,.041,.0072,.0024,chrome,.0068,20);
      cylinder(inst,dx,toggleY,.042,.00555,.0008,ink,.00545,20);
      const h=(j===1||j===3)?.012:-.012;
      stick(inst,chrome,[dx,toggleY,.04],[dx,toggleY+h,.061],.003,.004,10);
      oval(inst,ivory,dx,toggleY+h,.063,.005,.005,.007,14);
      cylinder(inst,dx,-.132,.033,.0047,.003,ink,.0047,18);
      oval(inst,j%2===1?red:brass,dx,-.132,.035,.0034,.0034,.002,12);
    }
    for(const i of [0,1])knob(inst,-.046+.282*i,-.153,.035,.013,false);
    // The outer face of each vent ends at |x| = 608 mm. The door opens
    // beyond the front return of the dash instead of growing through it.
    for(const s of [-1,1]){
      const vent=group(inst,s*.569,0,.007,'Fresh air vent');
      cylinder(vent,0,0,.003,.039,.008,ink);
      cylinder(vent,0,0,.008,.0378,.009,silver,.0364);
      cylinder(vent,0,0,.011,.034,.004,coal);
      cylinder(vent,0,0,.013,.0317,.001,ink);
      ring(vent,chrome,0,0,.013,.0358,.00195,'z',50,8);
      ring(vent,silver,0,0,.0189,.0316,.00145,'z',54,7);
      for(let j=-3;j<=3;j++){
        const y=j*.00794,w=sqrt(.0306**2-y*y);
        const blade=group(vent,0,y,.0167);
        blade.rotation.x=-.323;
        box(blade,coal,0,0,0,2*w,.00205,.0037);
        stick(blade,silver,[-w,0,.0017],[w,0,.0017],.00081,.00081,7);
      }
      panel(vent,silver,0,0,.021,.017,.005,.004,.0023);
      panel(vent,coal,0,0,.023,.012,.0027,.002,.001);
    }
    gloveBox(inst);
  }
  function steering(){
    // The centre, torus section and tilt are shared with the Blender grip.
    stick(rig,coal,[-.322,.776,-.172],[-.322,.888,.074],.037,.029,40);
    const steering=group(rig,-.322,.88,.067,'Walnut steering');
    steering.rotation.x=-.401;
    ring(steering,rim,0,0,0,.19,.015,'z',140,22);
    for(const z of [.008,-.008])ring(steering,brass,0,0,z,.202,.00105,'z',128,7);
    for(let i=0;i<12;i++){
      const a=(i+.54)*tau/12,x=.19*cos(a),y=.19*sin(a);
      oval(steering,brass,x,y,.0148,.0034,.0034,.0009,12);
    }
    cylinder(steering,0,0,-.035,.038,.067,coal,.049);
    ring(steering,alloy,0,0,-.032,.04,.003);
    for(const s of [-1,1]){
      stick(steering,alloy,[.027*s,.006,-.056],[s*.117,.027,-.043],.0032,.005,10);
      const stalk=group(steering,s*.108,.0249,-.044);
      stalk.quaternion.setFromUnitVectors(new T.Vector3(0,0,1),new T.Vector3(s*.036,.0101,.003).normalize());
      turns(stalk,chrome,[[.0049,-.007],[.0061,-.006],[.0064,.001],[.0058,.002]],18);
      turns(stalk,coal,[[.006,.0008],[.007,.0013],[.0098,.031],[.01,.038],[.008,.039],[.0001,.039]],20);
      for(const z of [.026,.03,.034])ring(stalk,silver,0,0,z,.00936,.00072,'z',18,5);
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
      extrude(b,silver,shape,.004,.001,10);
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
  const upholstery=()=>RedlineUpholstery(S,{rig,panel,perimeter,stitched,fastener,turns,trim});
  if(S.ensembleExport){
    // Preserve each module's local adjustment and carry the stitches with it.
    for(const [name,build] of Object.entries({Floor:floors,Tunnel:tunnel,Dash:dashboard,Doors:upholstery})){
      rig=group(root,0,0,0,name);
      build();
      if(stitches.length){
        const thread=surface('Saddle thread',0xc78e73,16);
        const ge=new T.CylinderGeometry(1,1,1,4,1,true);
        for(const mtx of stitches.splice(0))mesh(rig,ge,thread).applyMatrix4(mtx);
      }
      S.batch(rig);
    }
  }else{
    floors();tunnel();dashboard();steering();upholstery();
    S.batch(rig);
  }
  // Unwrap once after the objects are in car coordinates. Each panel is a
  // separate cut from one board. Ring UVs use the unbroken sweep of the torus,
  // including both seam vertices, instead of interpolating across atan's jump.
  for(const part of (S.ensembleExport?root.children.flatMap(g=>g.children):rig.children)){
    if(part.material!==walnut&&part.material!==rim)continue;
    const {position:pos,uv}=part.geometry.attributes;
    for(let j=0;j<pos.count;j++){
      const x=pos.getX(j),y=pos.getY(j),z=pos.getZ(j);
      if(part.material===rim){
        const theta=tau*uv.getY(j);
        uv.setXY(j,2*uv.getX(j),.637+.0245*cos(theta)+.0097*sin(theta));
      }else if(z<-.079){
        const v=.99351*(y-.777)-.11375*(z+.122);
        uv.setXY(j,.53+x/.733,.421+v/.733);
      }else if(abs(x)>.49){
        uv.setXY(j,.25+z/.61,.74+(y-.756)/.61);
      }else if(y<.54){
        uv.setXY(j,.036+z/.58,.282+x/.58);
      }else{
        uv.setXY(j,.487+(x-.21*z)/.397,.386+(y-.681+.34*(z-.163))/.397);
      }
    }
  }
  if(stitches.length){
    const thread=surface('Saddle thread',0xc78e73,16);
    const ge=new T.CylinderGeometry(1,1,1,4,1,true);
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
