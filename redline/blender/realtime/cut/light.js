import {Vector2} from 'three'
import {silver} from '../viewer/silk'

// Local to this edit. Never change the locked B2 materials or their textures.
export function treatment(stage){
  silver(stage,.912)
  const air={value:new Vector2()}
  for(const m of stage.materials){
    if(m.name==='Auto_screen'){
      m.userData.env=.74;m.opacity=.087;m.roughness=.132;m.color.setRGB(.167,.109,.113)
    }
    const base=m.onBeforeCompile.bind(m)
    if(['locks','veil','flyaway'].includes(m.name)){
      // Apply the breeze in bind space before the same head bone as the original.
      // Card V follows the root-to-tip direction. Flyaway tubes have no UV.
      const w=m.name==='flyaway'
        ? 'smoothstep(.087,.151,length(position-vec3(-.306,1.338,.594)))'
        : 'smoothstep(.054,.984,uv.y)'
      m.customProgramCacheKey=()=>'dry-brush-'+m.name
      m.onBeforeCompile=(program,renderer)=>{
        base(program,renderer)
        program.uniforms.air=air
        program.vertexShader='uniform vec2 air;\n'+program.vertexShader
          .replace('#include <begin_vertex>',`
          #include <begin_vertex>
          float tip=${w};
          float wave=air.x*4.32-28.7*position.z+9.23*position.x;
          float ripple=.64*sin(wave)+.36*sin(wave*1.94+position.y*11.);
          vec3 lift=vec3(.32*sin(.42*wave+9.*position.x),.43+.68*ripple,.73+.31*cos(wave));
          transformed+=.00652*tip*air.y*lift;
          `)
      }
    }
    if(m.name==='iris'){
      m.customProgramCacheKey=()=>'catchlight'
      m.onBeforeCompile=(program,renderer)=>{
        base(program,renderer)
        program.fragmentShader=program.fragmentShader.replace('#include <opaque_fragment>',`
          float outside=smoothstep(.146,.193,diameter);
          float lower=smoothstep(-.16,.21,iris.y);
          outgoingLight+=outside*vec3(.072,.061,.062)*(.59+.41*lower);
          outgoingLight+=vec3(.041,.016,.003)*lower*(1.-outside)*(1.-pupil);
          #include <opaque_fragment>
        `)
      }
    }
    if(m.name==='complexion'){
      m.customProgramCacheKey=()=>'skin-bounce'
      m.onBeforeCompile=(program,renderer)=>{
        base(program,renderer)
        program.fragmentShader=program.fragmentShader.replace('#include <opaque_fragment>',`
          float grazing=pow(1.-clamp(dot(normal,normalize(vViewPosition)),.0,1.),2.);
          outgoingLight+=diffuseColor.rgb*vec3(.064,.058,.051);
          outgoingLight+=vec3(.067,.045,.04)*grazing;
          #include <opaque_fragment>
        `)
      }
    }
  }
  return (shot,calm)=>{
    const wind=shot.panel===0?.27+.53*shot.burst+.56*shot.action
      :shot.panel===1?.52-.13*shot.burst
      :shot.panel===4?.67+shot.burst:.27
    air.value.set(shot.clock,calm?0:wind)
  }
}
