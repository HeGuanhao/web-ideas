// Isolated, offline proof. Each swatch is drawn with the actual car material.
// Set aside the driver's distance field and the directional occluders, so that
// the two lighting conditions can be compared on matching unshadowed spheres.
(async()=>{
  'use strict';
  const T=window.THREE,at=id=>document.getElementById(id);
  const sets={
    leather:['座舱皮革',[
      ['Oxblood • pleated','酒红压褶','座椅正面与门板'],
      ['Oxblood • facing','深红侧围','靠背与坐垫侧面'],
      ['Rolled piping','酒红滚边','座椅包边与嵌条'],
      ['Dashboard • black hide','暖黑皮革','仪表台与门拉带'],
      ['Horn pad','棕黑皮革','喇叭垫与挡杆套'],
      ['Binding','红棕包边','脚垫外缘']
    ],'色号是皮革底色。六种皮革共用同一套纹理，光照和反射会改变画面中的颜色。'],
    trim:['内饰材质',[
      ['Burr walnut • console','红褐木饰','仪表台、门板与中控'],
      ['Oxblood • pleated','酒红皮革','座椅正面与门板'],
      ['Satin nickel','拉丝镍','手柄、踏板与仪表'],
      ['Seat back • woven facing','酒红织物','座椅背面']
    ],'木纹、皮纹与织纹均按实际车内材质取样。金属的明暗随环境反射变化。'],
    body:['车身与车轮',[
      ['Obsidian coachwork','黑色车漆','车身外板'],
      ['Vermilion enamel','朱红色','车身腰线与徽记'],
      ['Tyres • cross plies','轮胎橡胶','胎侧与胎肩'],
      ['Polished nickel','镀镍金属','保险杠和灯圈'],
      ['Rolled nickel • wire wheels','轮圈金属','轮圈与轮毂'],
      ['Laced steel','钢制辐条','轮圈交叉辐条']
    ],'球面用于比较材质。车身曲率、胎纹与地面的接触效果需要在整车上检查。']
  };
  const renderer=new T.WebGLRenderer({antialias:true,alpha:false});
  const atelier=RedlineAtelier(T,renderer);
  const S=RedlineStudio(T,{...atelier,contact:null});
  globalThis.RedlineDriver=()=>null;
  const car=RedlineCar(S);
  const materials=new Map();
  car.root.traverse(o=>{if(o.isMesh)materials.set(o.material.name,o.material)});
  await atelier.ready;
  const target=new T.WebGLRenderTarget(2,2);
  target.depthTexture=new T.DepthTexture(2,2,T.UnsignedIntType);
  target.depthTexture.compareFunction=T.LessEqualCompare;
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.setRenderTarget(null);
  atelier.rig.shadowMapStudio.value=target.depthTexture;
  S.lamp.value=.90;
  S.sweep.value=5.2;
  const test=new Map();
  function sample(name,neutral){
    const source=materials.get(name);
    if(!source)throw Error('Car material missing: '+name);
    if(!neutral)return source;
    if(!test.has(source)){
      test.set(source,new T.ShaderMaterial({
        uniforms:source.uniforms,defines:{...source.defines,REDLINE_NEUTRAL_STUDIO:1},
        side:source.side,vertexShader:source.vertexShader,fragmentShader:source.fragmentShader
      }));
    }
    return test.get(source);
  }
  const scene=new T.Scene();
  const rig=new T.OrthographicCamera(-.12,.12,.12,-.12,.035,28);
  rig.position.set(0,2.576,14.52);rig.lookAt(0,.806,.58);
  const light={value:0};
  const floor=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    depthWrite:false,depthTest:false,uniforms:{red:light},
    vertexShader:'varying vec2 q;void main(){q=uv;gl_Position=vec4(position.xy,1.,1.);}',
    fragmentShader:`varying vec2 q;
      uniform float red;
      void main(){
        vec2 a=q-.5;
        float k=.227+.127*exp(-2.52*(a.y-.23)*(a.y-.23))+.081*(1.-smoothstep(-.5,.045,a.y));
        float shade=exp(-23.*a.x*a.x-82.*(a.y+.37)*(a.y+.37));
        float ao=exp(-23.*a.x*a.x-911.*(a.y+.37)*(a.y+.37));
        vec3 bg=mix(vec3(1.,.99,1.),vec3(.857,.376,.413),red);
        gl_FragColor=vec4(bg*k*(1.-.37*shade-.61*ao),1.);
      }`
  }));
  floor.frustumCulled=false;floor.renderOrder=-50;scene.add(floor);
  const geo=new T.SphereGeometry(.093,128,96);
  const {uv,position:pos}=geo.attributes,sourceUV=uv.clone();
  const ball=S.mesh(scene,geo,S.m.black,0,.812,.58);
  const steps=S.group(scene,0,0,.58);
  S.stick(steps,S.m.black,[0,.714,0],[0,.719,0],.054,.055,96);
  S.stick(steps,S.m.chrome,[0,.719,0],[0,.721,0],.055,.055,96);
  S.stick(steps,S.m.black,[0,.721,0],[0,.73,0],.054,.051,96);
  S.ring(steps,S.m.chrome,0,.73,0,.05,.00067,'y',92,8);

  function expose(name,neutral){
    light.value=neutral?0:1;
    ball.material=sample(name,neutral);
    const type=ball.material.userData.kind??ball.material.defines.FINISH;
    for(let j=0;j<pos.count;j++){
      const u=sourceUV.getX(j),v=sourceUV.getY(j);
      const x=pos.getX(j),y=pos.getY(j),z=pos.getZ(j);
      if(type===18)uv.setXY(j,.35+(x-.16*z)/.64,.41+(y-.21*z)/.64);
      else if(type===17)uv.setXY(j,1,.84);
      else if(type===24)uv.setXY(j,u*2,v*1.104);
      else if(type===21)uv.setXY(j,.259-.244*v,.25+.208*(u-.25));
      else uv.setXY(j,u,v);
    }
    uv.needsUpdate=true;
    steps.children.forEach((o,i)=>{o.material=sample(i%2?'Polished nickel':'Black rubber',neutral)});
    renderer.render(scene,rig);
    return renderer.domElement.toDataURL('image/png');
  }
  const cache=new Map();
  function show(){
    const section=Object.hasOwn(sets,location.hash.slice(1))?location.hash.slice(1):'leather';
    const [title,rows,note]=sets[section];
    renderer.setSize(600,600,false);
    const page=Object.keys(sets).indexOf(section)+1;
    at('plate').style.setProperty('--count',rows.length);
    document.querySelector('h1').textContent=title;
    at('note').textContent=note;
    at('page').textContent='0'+page+' / 03';
    for(const a of document.querySelectorAll('nav a'))a.toggleAttribute('aria-current',a.hash==='#'+section);
    for(const neutral of [true,false]){
      const row=at(neutral?'neutral':'red');
      row.replaceChildren();
      for(const [name,label,part] of rows){
        const entry=document.createElement('div');
        const image=document.createElement('img');
        const k=name+':'+neutral;
        if(!cache.has(k))cache.set(k,expose(name,neutral));
        image.src=cache.get(k);
        image.alt=label+' · '+(neutral?'中性棚灯':'红色场景光');
        entry.appendChild(image);
        const tag=document.createElement('div');
        tag.className='label';
        const code='#'+materials.get(name).userData.color.toString(16).padStart(6,'0').toUpperCase();
        tag.innerHTML='<strong>'+label+'</strong><small>'+part+'</small>';
        if(section==='leather')tag.innerHTML+='<div class="paint"><i></i><code>'+code+'</code></div>';
        tag.style.setProperty('--swatch',code);
        if(neutral||matchMedia('(max-width:720px)').matches)entry.appendChild(tag);
        row.appendChild(entry);
      }
    }
    at('status').hidden=true;
    at('plate').hidden=false;
    document.documentElement.dataset.proof=section;
  }
  addEventListener('hashchange',show);
  matchMedia('(max-width:720px)').addEventListener('change',show);
  show();
})().catch(error=>{
  document.getElementById('status').textContent='材质载入失败，'+error.message;
  console.error(error);
});
