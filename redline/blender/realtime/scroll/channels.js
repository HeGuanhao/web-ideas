import * as T from 'three'

// The approved take is keyed on the Detail skin. Pull its existing samples
// with the registration triangle at each B2 vertex, instead of expanding
// forty-five dense buffers and then copying them again as GPU morph atlases.
// Position and normal displacements are linear, so the interpolation
// commutes with the weights. Apply before the standard bone transform.
export function correspondence(high,master,o){
 const donor=master.geometry.morphAttributes
 if(!donor.position?.length)return
 const count=donor.position.length
 const length=donor.position[0].count
 const width=1024,height=Math.ceil(length*2/width)
 const data=new Float32Array(width*height*4*count)
 for(let j=0;j<count;j++){
   const offset=j*width*height*4
   for(const [b,k] of ['position','normal'].entries()){
     const a=donor[k]?.[j]
     if(!a)continue
     for(let i=0,r=offset+b*4;i<length;i++,r+=8){
       data[r]=a.getX(i);data[r+1]=a.getY(i);data[r+2]=a.getZ(i)
     }
   }
 }
 const tex=new T.DataArrayTexture(data,width,height,count)
 tex.type=T.FloatType
 tex.needsUpdate=true
 high.geometry.setAttribute('address',new T.BufferAttribute(o.base,3))
 high.geometry.setAttribute('shares',new T.BufferAttribute(o.blend,2,true))
 const weights=master.morphTargetInfluences
 const preamble=`
  #ifndef USE_MORPHTARGETS
    uniform highp sampler2DArray take;
    uniform float weightB2[${count}];
    attribute vec3 address;
    attribute vec2 shares;
    vec3 pullB2(int offset){
      vec3 motion=vec3(0.);
      ivec3 ids=ivec3(address)*2+offset;
      ivec3 y=ids/${width};
      ivec3 x=ids-y*${width};
      for(int i=0;i<${count};i++){
         if(weightB2[i]!=0.){
           vec3 a=texelFetch(take,ivec3(x.x,y.x,i),0).xyz;
           vec3 b=texelFetch(take,ivec3(x.y,y.y,i),0).xyz;
           vec3 c=texelFetch(take,ivec3(x.z,y.z,i),0).xyz;
           motion+=(a*shares.x+b*shares.y+c*(1.-shares.x-shares.y))*weightB2[i];
         }
      }
      return motion;
    }
  #endif
 `
 function apply(material){
    const bake=material.onBeforeCompile.bind(material)
    const prev=material.customProgramCacheKey()
    material.customProgramCacheKey=()=>prev+'|B2-'+count
    material.onBeforeCompile=(shader,renderer)=>{
       bake(shader,renderer)
       shader.uniforms.take={value:tex}
       shader.uniforms.weightB2={value:weights}
       shader.vertexShader=preamble+shader.vertexShader
         .replace('#include <morphnormal_vertex>',`
           #include <morphnormal_vertex>
           #ifndef USE_MORPHTARGETS
              objectNormal+=pullB2(1);
           #endif
         `)
         .replace('#include <morphtarget_vertex>',`
           #include <morphtarget_vertex>
           #ifndef USE_MORPHTARGETS
              transformed+=pullB2(0);
           #endif
         `)
    }
 }
 if(high.castShadow){
   high.customDepthMaterial=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking})
   apply(high.customDepthMaterial)
 }
 apply(high.material)
 high.userData.samples={bytes:data.byteLength,count}
}
