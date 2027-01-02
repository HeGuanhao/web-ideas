import * as T from 'three'
import {binary} from '../viewer/decode'

// Head-local ribbons with a physical diameter, sub-pixel coverage and
// directional sheen. Winding follows the animated tangent in camera space.
const vertexShader=`
 attribute vec3 strand;
 attribute vec4 fibre;
 uniform vec2 breeze;
 uniform float screenHeight;
 varying vec4 dye;
 varying float side;
 void main(){
   float phase=breeze.x*4.32-28.7*position.z+9.23*position.x;
   float ripple=.64*sin(phase)+.36*sin(phase*1.94+position.y*11.);
   float u=fibre.w;
   vec3 wind=vec3(.32*sin(.42*phase+9.*position.x),.43+.68*ripple,.73+.31*cos(phase));
   vec3 local=position+.00652*smoothstep(.054,.984,u)*breeze.y*wind;
   vec4 pos=modelViewMatrix*vec4(local,1.);
   vec3 t=normalize(mat3(modelViewMatrix)*strand);
   vec3 d=normalize(-pos.xyz);
   vec2 normal=normalize(vec2(-t.y,t.x)+vec2(.000001));
   float scale=screenHeight*.5*projectionMatrix[1][1]/max(.001,-pos.z);
   float radius=fibre.y*scale;
   side=fibre.x;
   pos.xy+=side*normal*max(.735,radius)/scale;
   vec3 panel=normalize(vec3(-.34,.73,.52)+d);
   float fresnel=pow(1.-abs(dot(t,d)),.82);
   float sheen=pow(max(.001,1.-abs(dot(t,panel))),9.);
   float a=fibre.z;
   vec3 tint=vec3(.297,.274,.31)*a;
   tint+=vec3(.174,.171,.209)*sheen*a;
   tint+=vec3(.087,.078,.102)*a*fresnel;
   float alpha=smoothstep(.0,.15,u)*smoothstep(.0,.171,1.-u);
   dye=vec4(tint,alpha*clamp(1.15*radius,.115,.783));
   gl_Position=projectionMatrix*pos;
 }`
const fragmentShader=`
 varying vec4 dye;
 varying float side;
 void main(){
   float feather=1.-smoothstep(.33,1.,abs(side));
   gl_FragColor=vec4(dye.rgb,dye.a*feather);
 }`
export async function strands(engine){
 const el=document.getElementById('fibres')
 if(engine.eco||!el.textContent.trim()){el.remove();return null}
 const stream=new Blob([binary('fibres')]).stream().pipeThrough(new DecompressionStream('gzip'))
 const buf=await new Response(stream).arrayBuffer()
 const offset=new DataView(buf).getUint32(0,true)
 const {runs,samples:n,origin,scale}=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,offset)))
 const v=new Uint8Array(buf,4+offset)
 if(v.length!==n*8)throw Error('Incomplete B2 groom')
 const positions=new Float32Array(n*6),directions=new Float32Array(n*6)
 const fibres=new Float32Array(n*8)
 const tri=new Uint32Array(6*runs.reduce((c,[num,m])=>c+num*(m-1),0))
 let k=0,p=0
 for(const [num,m] of runs)for(let i=0;i<num;i++){
   const row=k
   const val=[0,0,0]
   for(let j=0;j<m;j++,k++){
      for(let a=0;a<3;a++){
        const z=v[k+2*a*n]|v[k+(2*a+1)*n]<<8
        val[a]=(val[a]+z)<<16>>16
        positions[6*k+a]=positions[6*k+a+3]=val[a]/scale+origin[a]
      }
      for(let b=0;b<2;b++){
         const off=8*k+4*b
         fibres[off]=2*b-1;fibres[off+1]=v[n*6+k]/1100000
         fibres[off+2]=v[n*7+k]/148;fibres[off+3]=j/(m-1)
      }
      if(j===0)continue
      const a=k*2
      tri[p++]=a-2;tri[p++]=a-1;tri[p++]=a
      tri[p++]=a;tri[p++]=a-1;tri[p++]=a+1
   }
   for(let j=row;j<k;j++){
     const low=6*Math.max(j-1,row),high=6*Math.min(k-1,j+1)
     for(let a=0;a<3;a++)directions[6*j+a]=directions[6*j+3+a]=positions[high+a]-positions[low+a]
   }
 }
 if(k!==n)throw Error('B2 groom strand count')
 const g=new T.BufferGeometry()
 g.setIndex(new T.BufferAttribute(tri,1))
 g.setAttribute('position',new T.BufferAttribute(positions,3))
 g.setAttribute('strand',new T.BufferAttribute(directions,3))
 g.setAttribute('fibre',new T.BufferAttribute(fibres,4))
 const breeze={value:new T.Vector2()},screenHeight={value:1080}
 const m=new T.ShaderMaterial({vertexShader,fragmentShader,transparent:true,depthWrite:false,
   side:T.DoubleSide,uniforms:{breeze,screenHeight}})
 m.forceSinglePass=true
 const hair=new T.Mesh(g,m)
 hair.name='B2_fibres'
 const {Head,Driver_veil}=engine.names
 hair.matrix.copy(Driver_veil.skeleton.boneInverses[Driver_veil.skeleton.bones.indexOf(Head)])
 hair.matrixAutoUpdate=false;hair.frustumCulled=false
 hair.renderOrder=1
 Head.add(hair)
 engine.names.B2_fibres=hair
 return state=>{
   const on=state.free||state.panel===1
   hair.visible=on
   engine.names.Driver_flyaway.visible=!on
   if(!on)return
   screenHeight.value=engine.r.domElement.height
   breeze.value.set(state.live?state.air:state.t,state.live?.52-.13*state.burst:0)
 }
}
