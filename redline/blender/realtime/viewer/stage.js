import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {decode,binary} from './decode.js'
import '../../../src/screen.js'
import {composite,shadowPlane} from './stock.js'

const V=(x,y,z)=>new T.Vector3(x,y,z)
const {PI,sin,cos,pow,min,max,abs}=Math
export const clamp=x=>max(0,min(1,x))
const norm=v=>new T.Vector3(...v).normalize()
function boxLight(w,h){
  // Long strip lights, an overhead silk and two coloured kicker walls. Bake
  // one in-memory HDR studio; only its orientation changes during a take.
  const d=new Uint16Array(w*h*4),half=T.DataUtils.toHalfFloat
  const fixtures=[
    [[-.97,.22,.21],.52,.054,6.2,5.5,5.3,.27],
    [[-.84,.82,-.84],1.21,.227,5.4,5.,4.78,-.152],
    [[.17,1.,.21],1.27,.098,2.13,2.19,2.42,.23],
    [[.71,.57,.44],.681,.125,4.65,4.51,4.87,.08],
    [[.99,.2,-.46],.938,.036,5.47,5.52,5.83,-.1],
    [[.52,.52,-1.],.41,.043,9.,8.,7.75,.0],
    [[.0,.21,1.],1.32,.043,3.87,3.48,3.22,.0],
    [[.89,-.17,-.2],1.4,.143,1.2,.091,.052,.098],
    [[-.99,-.1,.31],.87,.045,2.9,.121,.04,-.184],
    [[-.37,.25,-1.],.031,.29,5.58,5.24,5.,.08],
    [[.71,.01,.94],.024,.54,2.44,.96,1.06,.04],
  ].map(([dir,a,b,r,g,bl,tilt])=>{
    const z=norm(dir),x=V(0,1,0).cross(z).normalize().applyAxisAngle(z,tilt),y=z.clone().cross(x)
    return {x,y,z,a,b,r,g,bl}
  })
  const n=V()
  for(let j=0,i=0;j<h;j++){
    const phi=PI*(j/h-.5)
    for(let k=0;k<w;k++){
      const u=(k/w-.5)*2*PI
      n.set(cos(u)*cos(phi),sin(phi),sin(u)*cos(phi))
      const s=max(.0,n.y),a=.016+.073*s+.013*max(0,n.z)
      let r=a+.065*max(0.,-n.y),g=a*.891,b=a*1.023
      for(const t of fixtures){
        const angle=n.dot(t.z)
        if(angle<.30)continue
        const dx=abs(n.dot(t.x))/(angle*t.a),dy=abs(n.dot(t.y))/(angle*t.b)
        const z=max(dx,dy)
        if(z>2.7)continue
        const m=clamp(8.*(1.-z))+.17*Math.exp(-1.53*(dx*dx+dy*dy))
        r+=t.r*m;g+=t.g*m;b+=t.bl*m
      }
      d[i++]=half(r);d[i++]=half(g);d[i++]=half(b);d[i++]=half(1.)
    }
  }
  const t=new T.DataTexture(d,w,h,T.RGBAFormat,T.HalfFloatType)
  t.mapping=T.EquirectangularReflectionMapping;t.magFilter=t.minFilter=T.LinearFilter;t.needsUpdate=true
  return t
}

const lights={
  poster:[.94,1.,1.,1.45,.34],
  burst:[1.28,.73,.6,1.12,.37],
  look:[.71,1.21,.7,1.55,.14],
  hand:[1.,1.12,.97,1.33,.23],
  cabin:[.95,1.2,.92,1.02,.34],
  exit:[.63,.52,.42,1.85,.23],
  test:[1.,1.,1.,1.,.2],
  wall:[.99,1.,1.,1.36,.21],
}
function studio(scene,r,eco){
  const gen=new T.PMREMGenerator(r)
  const t=boxLight(768,384)
  const room=gen.fromEquirectangular(t)
  gen.dispose();t.dispose();scene.environment=room.texture
  const sun=(c,v,p)=>{
    const light=new T.DirectionalLight(c,v);light.position.set(...p)
    scene.add(light,light.target);return light
  }
  const key=sun(0xffe9db,1.63,[-3,5,-3])
  const fill=sun(0xd6e4ff,.91,[3,2,-2])
  const edge=sun(0xffb3a1,2.12,[1,2,2.7])
  const sky=new T.HemisphereLight(0xfff6f7,0x644346,.69)
  scene.add(sky)
  key.castShadow=true
  key.shadow.mapSize.setScalar(eco?1024:2048)
  Object.assign(key.shadow.camera,{left:-2.7,right:2.7,top:2.7,bottom:-2.7,near:.15,far:14})
  key.shadow.normalBias=.0023;key.shadow.bias=-.00033;key.shadow.radius=3.
  const bounce=new T.PointLight(0xff0d06,.43,2.13,2)
  scene.add(bounce)
  let previous=''
  return (cue,time,sweep)=>{
    const [env,direct,second,rim,red]=lights[cue]||lights.test
    const portrait=cue==='look',cabin=cue==='cabin'||cue==='hand'
    key.intensity=1.66*direct;edge.intensity=2.31*rim;fill.intensity=.615*second;sky.intensity=.61*second
    key.position.set(-3.15+1.71*sweep,portrait?3.76:4.78,-3.28+1.22*sweep)
    edge.position.set(.71-1.39*sweep,2.34,2.3+.05*sin(time))
    edge.color.setHex(cue==='exit'?0xff3622:portrait?0xffe4dc:0xffbaad)
    bounce.position.set(-1.59,.512,.657+1.47*sweep)
    bounce.intensity=red
    const c=key.shadow.camera
    if(cue!==previous){
      const size=portrait?.67:cabin?1.28:2.85
      c.left=c.bottom=-size;c.right=c.top=size;c.updateProjectionMatrix()
      key.target.position.set(portrait?-.32:0.,portrait?1.18:.67,portrait?.55:0.)
      key.shadow.normalBias=portrait?.00064:.0029;key.shadow.bias=portrait?-.000061:-.00038
      previous=cue
    }
    return env
  }
}

export async function boot(canvas,options={}){
  const eco=!!options.eco
  const r=new T.WebGLRenderer({canvas,alpha:true,premultipliedAlpha:true,antialias:false,powerPreference:eco?'low-power':'high-performance'})
  r.info.autoReset=false
  r.outputColorSpace=T.SRGBColorSpace;r.shadowMap.enabled=true
  r.shadowMap.type=T.PCFSoftShadowMap
  r.setClearColor(0x000000,0)
  const renderScene=new T.Scene(),main=new T.PerspectiveCamera(22,1,.005,80)
  const rig=new T.Group()
  const control=new OrbitControls(main,canvas)
  Object.assign(control,{enabled:false,enableDamping:true,dampingFactor:.10,zoomSpeed:.75,panSpeed:.42,maxDistance:17,minDistance:.148,maxPolarAngle:Math.PI*.542})
  const data=JSON.parse(document.getElementById('lenses').textContent)
  const load=async ()=>{
    const blob=await decode(binary('geometry'))
    const model=await new GLTFLoader().parseAsync(blob,'')
    return model
  }
  const incoming=load(),runLights=studio(renderScene,r,eco)
  const film=(options.composite||composite)(r,eco,options)
  renderScene.add(rig)
  const car=await incoming;rig.add(car.scene)
  const floor=shadowPlane()
  rig.add(floor)
  const names={},materials=new Set(),projects=[],wheels=[],screen=[]
  const anim=new T.AnimationMixer(car.scene)
  anim.clipAction(car.animations[0]).play()
  car.scene.traverse(node=>{
    names[node.name]=node
    if(node.name.startsWith('Wheel_'))wheels.push(node)
    if(!node.isMesh)return
    const m=node.material,key=m.name,driver=node.name.startsWith('Driver')
    node.castShadow=!m.transparent&&!['veil','flyaway','lashes','links','brow'].includes(key)
    node.receiveShadow=!m.transparent&&!['lashes','brow','cornea'].includes(key)
    if(key==='Auto_screen')screen.push(m)
    if(node.isSkinnedMesh){node.frustumCulled=false;node.computeBoundingSphere()}
    if(materials.has(m))return
    materials.add(m)
    m.userData.env=driver?.716:.914
    if(key==='Auto_polish'){m.userData.env=.49;m.roughness=.175;m.metalness=.82;m.clearcoat=.87;m.clearcoatRoughness=.079}
    if(key==='Auto_screen'){
      m.transparent=true;m.depthWrite=false;m.side=T.DoubleSide;m.forceSinglePass=true
      m.opacity=.098;m.roughness=.119;m.metalness=.275;m.color.setRGB(.171,.074,.105)
      m.userData.env=1.56
    }
    if(m.transparent){m.depthWrite=false;m.forceSinglePass=true}
    if(key==='veil'){m.alphaTest=.346;m.alphaToCoverage=!eco}
    if(key==='complexion'){m.color.setRGB(1.31,1.399,1.457);m.userData.env=.96}
    if(key==='wrist')m.color.multiplyScalar(1.135)
    if(['locks','roots','flyaway','veil'].includes(key)){
      m.color.multiply(new T.Color(.905,.971,1.04))
      m.roughness=.671;m.userData.env=.42
    }
    if(key==='Auto_seat'){m.roughness=1.;m.color.multiplyScalar(.596);m.normalScale.multiplyScalar(.355)}
    if(key==='Auto_dash')m.normalScale.multiplyScalar(.59)
    if(key==='Auto_bulb')m.color.setRGB(.36,.322,.28)
    if(key==='cornea'||key==='optics'){m.opacity=key==='optics'?.033:.022;m.userData.env=.21}
    if(key==='iris'){
      m.emissiveIntensity=1.32;m.userData.env=.12;m.roughness=.47
      m.onBeforeCompile=program=>{
        // Pair of small, cropped catchlights reflected from the upper softbox.
        // Coordinates match the baked left/right stroma atlas, so the lids
        // actually occlude the highlights during the blink.
        program.fragmentShader=program.fragmentShader.replace('#include <emissivemap_fragment>',`
          #include <emissivemap_fragment>
          vec2 eye=vec2(vMapUv.x,fract(2.*vMapUv.y));
          vec2 iris=eye-vec2(vMapUv.y<.5?.597:.583,.505);
          float diameter=length(iris*vec2(1.,.696));
          float pupil=1.-smoothstep(.034,.065,diameter);
          diffuseColor.rgb*=1.-pupil*.755;
          totalEmissiveRadiance*=1.-pupil*.85;
          vec2 delta=(iris-vec2(-.031,-.039))*vec2(1.,.69);
          float sparkle=1.-smoothstep(.006,.017+fwidth(delta.y)*.55,length(delta));
          sparkle+=.73*(1.-smoothstep(.002,.007+fwidth(delta.x)*.4,length(delta-vec2(.032,-.003))));
          totalEmissiveRadiance+=vec3(1.03,.922,.785)*sparkle;
        `)
      }
    }
    if(m.map){m.map.anisotropy=eco?2:4}
    projects.push([m,key])
  })
  const stages={isWebGL2:r.capabilities.isWebGL2,gl:r.getContext()}
  const ext=stages.gl.getExtension('WEBGL_debug_renderer_info')
  const device=ext?stages.gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'WebGL'
  let ww,hh,cssAspect
  function resize(w,h,dpr){
    ww=Math.max(2,Math.round(w*dpr));hh=Math.max(2,Math.round(h*dpr));cssAspect=w/h
    r.setSize(ww,hh,false);film.size(ww,hh)
  }
  function camera(shot,ratio=cssAspect){
    let d=typeof shot==='string'?data[shot]:shot
    const p=d.position,q=d.target
    main.position.set(...p);main.up.set(0,1,0)
    control.target.set(...q);main.lookAt(control.target)
    if(d.roll)main.rotateZ(d.roll)
    main.aspect=ratio;main.near=Math.min(d.near||.012,main.position.distanceTo(control.target)/6.)
    const widen=d.fit&&ratio<d.aspect?d.aspect/ratio:1.
    main.fov=2*Math.atan(Math.tan(d.fov*PI/360)*(d.zoom||1.)*widen)*180/PI
    main.updateProjectionMatrix()
    main.projectionMatrix.elements[8]=2*(d.dx||0)*(d.fit?min(1,d.aspect/ratio):1.)
    main.projectionMatrix.elements[9]=2*(d.dy||0)/widen
    main.projectionMatrixInverse.copy(main.projectionMatrix).invert()
    main.updateMatrixWorld()
  }
  let prevWire=false
  function draw(props){
    const {shot='focus',frame=131,time=0,cue='test',free=false,move=0,sweep=0,wire=false} =props
    r.info.reset()
    if(free){control.update();main.aspect=cssAspect;main.updateProjectionMatrix()}
    else camera(shot)
    anim.setTime((((frame-61)%192+192)%192)/30)
    rig.position.z=props.dz||0
    wheels.forEach(w=>{w.rotation.x=-move/.356})
    floor.visible=props.ground!==false
    const env=runLights(cue,time,sweep)
    for(const [m,k] of projects){
      m.envMapIntensity=m.userData.env*env
      if(wire!==prevWire)m.wireframe=wire
      if(k==='Auto_bulb')m.emissiveIntensity=props.beam??1.35
      if(k==='Auto_stop')m.emissiveIntensity=props.stop??.86
    }
    prevWire=wire
    r.shadowMap.needsUpdate=true
    // Optional pose layer for the interactive cut. Return the captured
    // transforms before Mixer reuses an identical sample on the next draw.
    const restore=props.pose?.(props)
    try{film.paint(renderScene,main,props,camera)}
    finally{restore?.()}
    return r.info.render
  }
  return {r,main,control,scene:renderScene,rig,names,materials,resize,camera,draw,anim,clip:car.animations[0],device,data,film,eco}
}
