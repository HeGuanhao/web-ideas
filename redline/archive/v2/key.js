(() => {
  'use strict';
  const id = name => document.getElementById(name);
  const frame = id('frame'), stage = id('stage'), art = id('art'), hint = id('hint');
  const handle = id('handle'), take = id('take');
  const views = [...document.querySelectorAll('nav button')];
  const files = ['00-driver.png', '01-take-the-key.png', '02-break-frame.png', '03-look-back.png'];
  const descriptions = ['车手设定 · 四分之三侧面 / 正面 / 侧面', '车手伸出手，钥匙悬在画框前', '车头与前轮越过画框的低机位构图', '近景的后视镜与远去的敞篷车'];
  let view = 1, inspect = false, pointer = null, drag = 0, rotate = 0, noClick = false;
  let engine;
  function select(index) {
    view = index;
    inspect = false;
    rotate = drag = 0;
    pointer = null;
    const live = index === 1 && !!engine;
    stage.hidden = handle.hidden = take.hidden = !live;
    art.alt = descriptions[index];
    art.src = live ? 'art-plate.png' : files[index];
    views.forEach((b, i) => b.setAttribute('aria-pressed', String(index === i)));
    hint.textContent = live ? '拖动钥匙看侧面 · 点击拿起' : descriptions[index] + (index === 1 ? '（静态预览）' : '');
    if (live) {
      handle.style.cssText = '';
      take.setAttribute('aria-label', '拿起钥匙');
      engine.start();
    }
  }
  views.forEach((b,i) => b.onclick = () => select(i));
  function toggle() {
    inspect = !inspect;
    rotate = drag = 0;
    handle.style.cssText = inspect ? 'left:26%;width:48%;top:8%;height:90%' : '';
    hint.textContent = inspect ? '左右拖动旋转 · 再点一次放回' : '拖动钥匙看侧面 · 点击拿起';
    take.setAttribute('aria-label', inspect ? '放回钥匙' : '拿起钥匙');
  }
  handle.onpointerdown = e => {
    if (pointer || e.button !== 0) return;
    handle.setPointerCapture(e.pointerId);
    pointer = {id:e.pointerId, x:e.clientX, start:rotate};
    noClick = false;
  };
  handle.onpointermove = e => {
    if (e.pointerId !== pointer?.id) return;
    const dist = e.clientX - pointer.x;
    if (Math.abs(dist)>4) noClick = true;
    drag = Math.max(-1, Math.min(1, dist/frame.clientWidth*7));
    rotate = pointer.start + dist/frame.clientWidth * (inspect ? 15 : 7);
  };
  handle.onlostpointercapture = () => { pointer = null; drag = 0; if(!inspect) rotate = 0 };
  handle.onclick = e => { if (!noClick || !e.detail) toggle(); noClick = false };
  take.onclick = toggle;
  handle.onkeydown = e => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      rotate += e.key === 'ArrowLeft' ? -.35 : .35;
    }
  };
  window.addEventListener('keydown', e => { if (e.key === 'Escape' && inspect) toggle() });
  function build(T) {
    const renderer = new T.WebGLRenderer({canvas:stage, antialias:true, alpha:true});
    const world = new T.Scene();
    const camera = new T.PerspectiveCamera(2*Math.atan(470.5/1200)*180/Math.PI,1672/941,10,3000);
    camera.position.z = 1200;
    const group = parent => { const result = new T.Group(); parent.add(result); return result };
    const rack = group(world);
    // The art uses a 1672 x 941 camera gate. Both links hang from the painted ring.
    rack.position.set(14,-85.5,0);
    const left = group(rack), right = group(rack);
    left.position.set(-39,8,0); right.position.set(29,0,0);
    function enamel(kind) {
      return new T.ShaderMaterial({
        uniforms:{kind:{value:kind}},
        vertexShader:`
          varying vec3 normalV, viewer, local;
          void main(){
            vec4 p = modelViewMatrix*vec4(position,1.);
            normalV=normalize(normalMatrix*normal);
            viewer=-p.xyz;
            local=position;
            gl_Position=projectionMatrix*p;
          }`,
        fragmentShader:`
          varying vec3 normalV,viewer,local;
          uniform float kind;
          float strip(float a,float x,float w) {return 1.-smoothstep(w,w+.022,abs(a-x));}
          void main(){
            vec3 n=normalize(normalV), v=normalize(viewer);
            vec3 r=reflect(-v,n);
            float a=dot(r,vec3(.64,.71,.30));
            float shine=strip(a,.60,.052)+.83*strip(a,-.32,.085)+.7*strip(r.y,.84,.09);
            float rim=pow(1.-max(0.,dot(n,v)),3.);
            float val=.14+.59*smoothstep(-.30,.18,a)+.23*sin(a*11.+.5);
            val-=.52*strip(a,.72,.049)+.17*strip(a,.06,.02);
            float grain=fract(sin(dot(floor(local.xy*vec2(1.4,4.)),vec2(3.7,42.8)))*332.12)-.5;
            vec3 c=vec3(val*1.01,val,val*1.01)+grain*.048+shine*.8;
            if(kind>.5 && kind<1.5) c=vec3(.82+.16*a,.01,.019)+shine*.26+rim*.2;
            if(kind>1.5 && kind<2.5) c=vec3(.036,.024,.027)+.04*shine;
            if(kind>2.5) c=vec3(.63,.615,.61)+.16*a+grain*.13+shine*.20;
            if(kind<.5) c+=vec3(.39,.014,0.)*strip(r.x,-.84,.06);
            gl_FragColor=vec4(mix(clamp(c,.025,1.),vec3(.028),smoothstep(.48,.99,rim)),1.);
          }`
      });
    }
    const silver = enamel(0), red = enamel(1), ink = enamel(2), satin = enamel(3);
    function mesh(parent,geo,mat,z=0) {
      const m = new T.Mesh(geo,mat);
      m.position.z=z; parent.add(m); return m;
    }
    function solid(parent,shape,mat,depth,bevel,z=0) {
      const geo = new T.ExtrudeGeometry(shape,{depth,bevelEnabled:!!bevel,bevelThickness:bevel,bevelSize:bevel,bevelSegments:4,curveSegments:24});
      return mesh(parent, geo, mat, z-depth/2);
    }
    const poly = points => new T.Shape(points.map(([x,y]) => new T.Vector2(x,y)));
    function ring(parent,x,y,r,w) {
      const obj=mesh(parent,new T.TorusGeometry(r,w,16,64),silver);
      obj.position.set(x,y,0);
      return obj;
    }
    function hole(shape,y,r) {
      const cut = new T.Path(); cut.absarc(0,y,r,0,Math.PI*2,true);
      shape.holes.push(cut);
    }
    const linkA=ring(left,0,-11,24,5.1), linkB=ring(right,0,-13,24,5.1);
    linkA.rotation.y=1.13; linkB.rotation.y=-1.12;
    const key=group(left), tag=group(right);
    key.position.y=-32; tag.position.y=-33;
    const head = new T.Shape();
    head.moveTo(0,17);head.bezierCurveTo(41,17,77,2,77,-35);
    head.lineTo(77,-54);head.bezierCurveTo(77,-84,56,-100,19,-100);
    head.lineTo(-19,-100);head.bezierCurveTo(-56,-100,-77,-84,-77,-54);
    head.lineTo(-77,-35);head.bezierCurveTo(-77,2,-41,17,0,17);
    hole(head,0,14);
    solid(key,head,silver,9,4.5);
    const blade = poly([[-23,-85],[23,-85],[23,-153],[16,-161],[23,-170],[23,-185],[10,-199],[21,-212],[21,-225],[14,-233],[20,-244],[20,-287],[3,-324],[-15,-316],[-22,-303],[-22,-117]]);
    solid(key,blade,silver,6,2.3);
    const panel = new T.Shape();
    panel.moveTo(-47,-22);panel.lineTo(47,-22);panel.quadraticCurveTo(60,-22,60,-39);
    panel.lineTo(60,-56);panel.quadraticCurveTo(60,-81,31,-81);panel.lineTo(-31,-81);
    panel.quadraticCurveTo(-60,-81,-60,-56);panel.lineTo(-60,-39);panel.quadraticCurveTo(-60,-22,-47,-22);
    for (const side of [-1,1]) {
      solid(key,panel,satin,1.8,2,side*9.7);
      solid(key,poly([[-14,-105],[-6,-105],[-6,-303],[-14,-295]]),ink,1,0,5.3*side);
      solid(key,poly([[-6,-105],[-3,-105],[-3,-304],[-6,-303]]),satin,1,.6,5.5*side);
      solid(key,poly([[-26,-101],[26,-101],[26,-111],[-26,-111]]),silver,1,1,6*side);
    }
    function fob(inset) {
      const s = new T.Shape(), w=62-inset;
      s.moveTo(0,20-inset);
      s.bezierCurveTo(20,20-inset,w,-76,w,-102);
      s.bezierCurveTo(w,-138,18,-225+inset,0,-225+inset);
      s.bezierCurveTo(-18,-225+inset,-w,-138,-w,-102);
      s.bezierCurveTo(-w,-76,-20,20-inset,0,20-inset);return s;
    }
    const body=fob(0);hole(body,0,12);
    solid(tag,body,silver,12,3);
    const face=fob(5);hole(face,0,11);
    solid(tag,face,red,18,1);
    for(const side of [-1,1]) {
      const stud=ring(tag,0,0,10,2);stud.position.z=side*10;
      for (const x of [-19,1]) {
        solid(tag,poly([[x-7,-128],[x+6,-128],[x+25,-76],[x+12,-76]]),ink,1,.25,10.5*side);
      }
    }
    const reduced=matchMedia('(prefers-reduced-motion: reduce)');
    let mouse=0, elevation=0, twist=0, speed=0, pend=0, vel=0, lift=0, last=0, raf;
    frame.addEventListener('pointermove',e=>{
      const b=frame.getBoundingClientRect();
      mouse=(e.clientX-b.left)/b.width-.5;
      elevation=(e.clientY-b.top)/b.height-.5;
    });
    frame.onpointerleave=()=>{mouse=elevation=0};
    const resize=()=>{
      const ratio=Math.min(2,window.devicePixelRatio||1,2200/frame.clientWidth);
      renderer.setSize(Math.round(frame.clientWidth*ratio),Math.round(frame.clientHeight*ratio),false);
    };
    new ResizeObserver(resize).observe(frame);resize();
    function paint(ms) {
      if(view!==1||!engine)return;
      const dt=Math.min(.035,Math.max(.001,(ms-last)/1000));last=ms;
      const rest=reduced.matches ? 0 : Math.sin(ms*.0022)*.027;
      const target=inspect ? 1:0;
      lift += (target-lift)*(reduced.matches?1:1-Math.exp(-dt*8));
      const aim = drag*.32+mouse*.23+rest;
      vel += dt*(80*(aim-pend)-7*vel); pend+=vel*dt;
      speed += dt*(65*(rotate+mouse*.82+rest*2-twist)-11*speed);twist+=speed*dt;
      const angle = inspect?twist:Math.max(-1.45,Math.min(1.45,twist));
      left.rotation.z=-.409+pend*.96;
      right.rotation.z=.439+pend*.74+rest*.8;
      key.rotation.y=.14+angle;
      tag.rotation.y=-.24+angle*.91;
      key.rotation.x=.045+elevation*.28+lift*.14;
      tag.rotation.x=-.09+elevation*.25;
      rack.position.set(14+lift*(mouse*55-14),-85.5+lift*250,lift*475);
      stage.style.setProperty('--dx',(3.35+lift*1.9+pend*3)+'cqw');
      stage.style.setProperty('--dy',(1.76+lift*2.7)+'cqw');
      stage.style.setProperty('--blur',(.4+lift*.65)+'cqw');
      renderer.render(world,camera);
      raf=requestAnimationFrame(paint);
    }
    return {start(){cancelAnimationFrame(raf);lift=pend=vel=twist=speed=0;last=performance.now();paint(last)}};
  }
  try {engine=build(window.THREE)} catch(error){console.warn('3D unavailable',error)}
  stage.addEventListener('webglcontextlost',()=>{engine=null;select(view)});
  select(1);
})();
