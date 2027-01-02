// One print atlas for all the enamel instruments. Angles are measured
// clockwise from the lower-left stop, in the driver's frame of reference.
globalThis.RedlineInstruments = function(S) {
  'use strict';
  const {T,mesh,patch,stick,oval,group,m,series}=S;
  const {sin,cos,PI}=Math, TAU=2*PI;
  const {chrome,alloy,ink,ivory,red}=m;
  const sweep=t=>PI*(1.24-1.48*t);
  const paper='#fff0d5',vermilion='#ff4636';
  const instruments=[
    ['KM/H',240,12,60,'006842'],['RPM × 1000',8,8,40,'REDLINE'],
    ['OIL',8,4,20,'bar'],['WATER',120,4,24,'°C'],['FUEL',1,4,20,'L']
  ];
  function atlas() {
    if(!S.dialCanvas&&typeof document==='undefined')return S.surface('Printed instrument faces',0x1d1b1c);
    const canvas=S.dialCanvas||document.createElement('canvas');
    canvas.width=canvas.height=2048;
    const c=canvas.getContext('2d');
    const text=(s,x,y,size,color=paper,weight='bold',family='Arial')=>{
      c.fillStyle=color;c.font=weight+' '+size+'px '+family;
      c.textAlign='center';c.textBaseline='middle';c.fillText(s,x,y);
    };
    const line=(x1,y1,x2,y2,w,color)=>{
      c.strokeStyle=color;c.lineWidth=w;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke();
    };
    const round=(r,col,w)=>{
      c.beginPath();c.arc(0,0,r,0,TAU);c.lineWidth=w;c.strokeStyle=col;c.stroke();
    };
    for(let i=0;i<9;i++){
      c.save();
      c.translate((i%3+.5)*2048/3,(Math.floor(i/3)+.5)*2048/3);c.scale(1.255,1.255);
      const gd=c.createRadialGradient(18,-45,11,0,0,254);
      gd.addColorStop(0,'#2e2828');gd.addColorStop(.76,'#141218');gd.addColorStop(1,'#070507');
      c.fillStyle=gd;c.fillRect(-265,-265,530,530);
      if(i<5){
        const [unit,maximum,majors,steps,legend]=instruments[i];
        const big=i<2;
        round(243,'#796e61',1.6);round(216,'#776c62',1.3);
        round(113,'#5b5249',2);round(108,'#383337',2);
        for(let j=0;j<=steps;j++){
          const t=j/steps,a=sweep(t);
          const hot=(i===1&&t>=.765)||(i===3&&t>.79)||(i===2&&t<.14)||(i===4&&t<.2);
          const col=hot?vermilion:paper,major=j%(steps/majors)===0;
          const r=major?191:big?216:209;
          line(r*cos(a),-r*sin(a),235*cos(a),-235*sin(a),major?6.8:3.1,col);
          if(major){
            const mark=i===4?['E','¼','½','¾','F'][Math.round(t*4)]:String(Math.round(maximum*t));
            text(mark,156*cos(a),-156*sin(a),big?28:39,col,'bold');
          }
        }
        if(i===1){
          c.beginPath();c.arc(0,0,226,-sweep(.765),-sweep(1));c.strokeStyle=vermilion;c.lineWidth=13;c.stroke();
          text(legend,0,68,23,paper,'italic 900');
        }else if(i===0){
          c.fillStyle='#080607';c.fillRect(-85,62,170,40);
          for(let j=0;j<6;j++){
            if(j===5){c.fillStyle='#f3e8d2';c.fillRect(56,63,27,38)}
            text(legend[j],-70+j*28,84,27,j===5?'#1d1415':paper,'bold','monospace');
            line(-85+j*28,63,-85+j*28,101,1.8,'#494240');
          }
        }else text(legend,0,75,28,'#e2c7a9');
        text(unit,0,-66,big?22:33,paper,'bold');
        for(const x of [-47,0,47]){
          c.fillStyle=x===0?'#8e211d':'#55442b';c.beginPath();c.arc(x,156,9,0,TAU);c.fill();
          c.strokeStyle='#857060';c.lineWidth=2;c.stroke();
        }
      }else if(i===5){
        // Recessed transmission diagram on the walnut lever knob.
        round(227,'#c5ae96',3);round(217,'#635649',2);
        line(-111,0,112,0,12,paper);
        for(let k=0;k<3;k++){
          const x=110*(k-1);
          line(x,-80,x,80,11,paper);
          text(String(k*2+1),x,-125,65);
          text(k===2?'R':String(k*2+2),x,128,65,k===2?vermilion:paper);
        }
      }else if(i===6){
        c.fillStyle='#1d1011';c.fillRect(-265,-265,530,530);
        // The window on the radio is 198 × 32 mm. Counter the square
        // atlas cell's anamorphic squeeze so the lettering prints upright.
        c.save();c.scale(1,198/32);
        const warm='#ceb492',foil='#fee5bf';
        for(let k=0;k<=50;k++){
          const x=(k-25)*9.08;
          line(x,-30.1,x,k%5===0?-17.6:-23.5,k%5===0?1.82:.94,foil);
          if(k%5===0)text(String(88+.4*k),x,-5.8,13.7,foil);
        }
        line(-227,9,227,9,.61,'#986d52');
        text('M H z',-209,21.5,10.9,warm);
        text('F M     /     S T E R E O',0,21.5,12.1,warm);
        text('R E D L I N E',192,21.5,11.9,warm,'italic 900');
        c.restore();
        line(86,-224,86,212,4.1,'#ff4421');
      }else if(i===7){
        // All five legends share one strip on the same atlas as the dials.
        c.fillStyle='#161215';c.fillRect(-265,-265,530,530);
        c.save();c.scale(1,218/12);
        const legends=['LIGHTS','WIPER','HEAT','PUMP','START'];
        legends.forEach((label,j)=>text(label,(j-2)*101.6,.14,15.1,'#dac5a9'));
        c.restore();
      }else{
        c.fillStyle='#9a0e19';c.fillRect(-265,-265,530,530);
        round(223,'#ed977b',5);
        for(let j=-1;j<=1;j++)line(76*j-36,99,76*j+36,-99,39,paper);
      }
      c.restore();
    }
    const tex=new T.CanvasTexture(canvas);
    tex.anisotropy=4;
    const mat=new T.ShaderMaterial({name:'Printed instrument faces',side:T.DoubleSide,uniforms:{plate:{value:tex},lamp:S.lamp},
      vertexShader:S.vertex,fragmentShader:S.common+`
      uniform sampler2D plate;
      uniform float lamp;
      void main(){
        vec3 v=normalize(cameraPosition-wp),n=facing(wn,v),r=reflect(-v,n);
        vec3 printColor=texture2D(plate,tex).rgb;
        float ripple=band(r.y-.095*r.x,.59,.015,.136);
        vec3 light=vec3(1.,.92,.83)*ripple*.105+.037*env(r,wp,1.);
        gl_FragColor=vec4(printColor*(.87+lamp*.18)+light,1.);
      }`});
    mat.userData={kind:0,color:0x1a1416};
    return mat;
  }
  const paperMat=atlas(),crystal=S.surface('Gauge crystal',0xe6ecef,13);
  function print(parent,x,y,z,r,i,height=0){
    const geo=height?new T.PlaneGeometry(r*2,height):new T.CircleGeometry(r,72);
    const attr=geo.attributes.uv;
    for(let k=0;k<attr.count;k++){
      const u=attr.getX(k),v=attr.getY(k);
      attr.setXY(k,(i%3+.5+(u-.5)*.925)/3,(2-Math.floor(i/3)+.5+(v-.5)*.925)/3);
    }
    return mesh(parent,geo,paperMat,x,y,z);
  }
  const needles=[];
  function dial(parent,rotors,i,x,y,z,r,position){
    const shell=group(parent,x,y,z),n=i<2?72:56;
    // Section through a spun bezel. Keep the movement behind the glass and
    // the index scale inside the seal, including at an oblique viewing angle.
    const turn=(mat,profile)=>patch(shell,mat,series(n,t=>{
      const a=TAU*t-PI*.5;
      return profile.map(([k,d])=>[r*k*cos(a),r*k*sin(a),d]);
    }));
    turn(ink,[[1.148,-.014],[1.148,.006],[1.135,.0086],[1.04,.0089],[1.04,.0128],[.0001,.0128]]);
    turn(alloy,[[1.132,.007],[1.13,.0125],[1.118,.014],[1.046,.0186]]);
    turn(chrome,[[1.113,.0141],[1.099,.0169],[1.082,.0209],[1.064,.0219],
      [1.018,.0221],[.998,.0215],[.985,.0202],[.979,.0181]]);
    turn(ink,[[1,.0187],[.98,.0203],[.965,.0205],[.956,.0198],[.956,.0144]]);
    turn(crystal,[[.961,.02023],[.789,.02204],[.566,.02381],[.339,.0248],[.138,.0254],[.0001,.0256]]);
    print(shell,0,0,.01485,r*.975,i);
    const needle=group(rotors,x,y,z+.018,'Dial pointer '+i);
    stick(needle,red,[-r*.244,0,0],[r*.866,0,0],r*.032,r*.011,10);
    stick(needle,ivory,[r*.208,0,r*.03],[r*.815,0,r*.012],r*.009,r*.0065,7);
    oval(shell,ink,0,0,.0185,.106*r,.106*r,.0036,16);
    oval(shell,chrome,0,0,.021,.059*r,.059*r,.0022,14);
    for(const s of [-1,1]){
      const x0=s*r*.73,y0=-r*.55;
      oval(shell,alloy,x0,y0,.01485,.031*r,.031*r,r*.018,10);
      stick(shell,ink,[x0-r*.02,y0,.01485+r*.015],[x0+r*.02,y0,.01485+r*.015],.005*r,.005*r,6);
    }
    needle.rotation.z=sweep(position);
    needles.push([needle,position,i]);
  }
  function update(p){
    for(const [ob,a,i] of needles){
      const motion=[.15,.32,.038,.012,.005][i];
      ob.rotation.z=sweep(a+motion*(.43-.47*cos(p*PI*1.39)+.14*sin(p*PI*4.2)+.037*sin(53*p+i)));
    }
  }
  return {print,dial,update,crystal};
};
