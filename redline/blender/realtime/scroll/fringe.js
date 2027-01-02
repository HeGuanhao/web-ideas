import {BufferAttribute} from 'three'

// Distance from the actual open scalp edge, in millimetres. Taper the
// dark foundation back from the exposed part and temple. The wisps above
// the surface are still drawn past that contour, into the forehead.
function distance(g){
 const edge=new Map(),ids=g.index.array,p=g.attributes.position
 const count=p.count
 for(let j=0;j<ids.length;j+=3)for(let i=0;i<3;i++){
   const a=ids[j+i],b=ids[j+(i+1)%3]
   const k=Math.min(a,b)*count+Math.max(a,b)
   edge.set(k,(edge.get(k)||0)+1)
 }
 const distances=new Float32Array(count).fill(1)
 for(const [k,pairs] of edge)if(pairs===1)for(const a of [Math.floor(k/count),k%count]){
   for(let i=0;i<count;i++){
     const d=Math.hypot(p.getX(i)-p.getX(a),p.getY(i)-p.getY(a),p.getZ(i)-p.getZ(a))
     distances[i]=Math.min(distances[i],d/.014)
   }
 }
 g.setAttribute('depthAtRoot',new BufferAttribute(distances,1))
}
function roots(engine,m,before){
 const cap=m.name==='roots'
 const node=engine.names['Driver_'+m.name]
 if(cap)distance(node.geometry)
 node.renderOrder=cap?-8:-7
 m.transparent=true
 m.forceSinglePass=true
 m.depthWrite=true
 m.alphaTest=.026
 m.customProgramCacheKey=()=>'soft-part-'+m.name
 m.onBeforeCompile=(s,r)=>{
   before(s,r)
   const vary='varying float extent;\n'
   s.vertexShader=(cap?'attribute float depthAtRoot;\n':'')+vary+s.vertexShader.replace('#include <begin_vertex>',`
     #include <begin_vertex>
     float front=dot(position,vec3(-530.51174,-21.91303,-847.39423))+371.68741;
     float growth=${cap?'depthAtRoot':'uv.y*5.8'};
     extent=mix(1.,growth,smoothstep(-6.,56.,front));
   `)
   s.fragmentShader=vary+s.fragmentShader.replace('#include <alphatest_fragment>',`
     diffuseColor.a*=smoothstep(.054,.967,extent);
     #include <alphatest_fragment>
   `)
 }
}

// A physical eyebrow is thinner than a pixel at portrait distance.
// Retain the actual authored stroke, expanding coverage and attenuating
// opacity by the same factor rather than losing all subpixel samples.
function ribbon(mesh){
 const g=mesh.geometry,p=g.attributes.position
 if(p.count%2)throw Error('Incomplete follicle')
 const value=new Float32Array(4*p.count)
 for(let i=0;i<p.count;i++){
   const j=i^1
   value.set([.5*(p.getX(i)-p.getX(j)),.5*(p.getY(i)-p.getY(j)),.5*(p.getZ(i)-p.getZ(j)),(i%2)*2-1],4*i)
 }
 g.setAttribute('rimWidth',new BufferAttribute(value,4))
 mesh.renderOrder=-4
 mesh.castShadow=false
}
export function groom(engine){
 const height={value:720}
 for(const mesh of Object.values(engine.names)){
   if(mesh.isMesh&&/^Driver_(brow|lashes(_\d+)?)$/.test(mesh.name))ribbon(mesh)
 }
 for(const m of engine.materials){
   const before=m.onBeforeCompile.bind(m)
   if(m.name==='roots'||m.name==='locks'){roots(engine,m,before);continue}
   if(m.name!=='brow'&&m.name!=='lashes')continue
   m.transparent=true;m.depthWrite=false;m.forceSinglePass=true
   m.customProgramCacheKey=()=>'coverage-'+m.name
   const brow=m.name==='brow'
   m.onBeforeCompile=(s,r)=>{
      before(s,r)
      s.uniforms.rasterHeight=height
      const vary='varying vec2 coverage;\n'
      s.vertexShader=vary+'attribute vec4 rimWidth;\nuniform float rasterHeight;\n'+s.vertexShader.replace('#include <project_vertex>',`
        #include <project_vertex>
        vec2 w=(modelViewMatrix*skinMatrix*vec4(rimWidth.xyz,0.)).xy;
        float ppm=rasterHeight*.5*projectionMatrix[1][1]/max(.001,-mvPosition.z);
        float halfStroke=max(.0001,length(w)*ppm);
        float radius=max(halfStroke,.78);
        coverage=vec2(rimWidth.w,min(1.,halfStroke/radius*${brow?1.51:1.31}));
        mvPosition.xy+=w*(radius/halfStroke-1.);
        gl_Position=projectionMatrix*mvPosition;
      `)
      s.fragmentShader=vary+s.fragmentShader.replace('#include <alphatest_fragment>',`
        diffuseColor.a*=coverage.y*(1.-smoothstep(.45,1.,abs(coverage.x)));
        #include <alphatest_fragment>
      `)
   }
 }
 return ()=>{height.value=engine.r.domElement.height}
}
