import {groom} from './fringe'
import {Vector3} from 'three'
import {smooth as ease} from '../viewer/cuts'
import {treatment} from '../cut/light'

// The two iris atlases are attached to the B2 gaze surfaces. The original
// glance leads the head. Correct the final fixation as the lens dollies in.
const integrated=`
  #include <uv_vertex>
  float halfEye=step(.5,vMapUv.y);
  vec2 centre=vec2(mix(.597,.583,halfEye),halfEye*.5+.2525);
  vec2 look=vec2(mix(fixation.x,fixation.y,halfEye),fixation.z);
  vec2 contact=centre+(vMapUv-centre+look)*1.045;
  contact=clamp(contact,vec2(.002,.002+halfEye*.5),vec2(.998,.498+halfEye*.5));
  vMapUv=contact;
  vEmissiveMapUv=contact;
`
const light=`
  float shine=1.-smoothstep(.095,.157,diameter);
  float around=atan(iris.y*.69,iris.x);
  float spokes=sin(around*73.+sin(around*41.)*6.8);
  float fire=shine*smoothstep(.0,.142,iris.y)*(1.-pupil);
  outgoingLight+=vec3(.064,.041,.014)*fire*(.78+.22*spokes);
  outgoingLight+=vec3(.019,.015,.014)*smoothstep(.131,.199,diameter);
  outgoingLight+=vec3(.095,.09,.102)*(1.-smoothstep(.012,.045,length(delta)));
  #include <opaque_fragment>
`
// Work in the approved head's local millimetres. Bind coordinates keep the
// mark and warmth attached to skin as the lids deform and the head turns.
const coordinates=`
  #include <begin_vertex>
  faceMM=vec3(dot(position,vec3(-833.70662,194.23443,516.92003))-829.73899,
    dot(position,vec3(-530.51174,-21.91303,-847.39423))+371.68741,
    dot(position,vec3(-153.26579,-980.71039,121.31268))+1167.96055);
`
const surface=`
  vec2 v=vec2(abs(faceMM.x)-31.,faceMM.z-16.);
  v.y+=.138*v.x;
  vec2 orbit=v*vec2(.061,.157);
  float area=smoothstep(64.,83.,faceMM.y);
  float warmth=exp(-dot(orbit,orbit))*area;
  float lowerLid=smoothstep(2.7,8.,v.y)*warmth;
  vec2 cheek=(v-vec2(6.,19.))*vec2(.039,.049);
  float bounce=exp(-dot(cheek,cheek))*area;
  // Softer eye trough, restrained warmth and a warm cheek bounce.
  outgoingLight*=vec3(1.018,1.012,1.009)+vec3(.042,-.039,-.047)*warmth;
  outgoingLight+=vec3(.016,.011,.009)*warmth+vec3(.019,.016,.012)*lowerLid;
  vec2 trough=(v-vec2(3.8,10.25))*vec2(.059,.239);
  float powder=exp(-dot(trough,trough))*area;
  float fill=1.-smoothstep(.12,.318,outgoingLight.r);
  outgoingLight+=mix(vec3(.022,.011,.006),vec3(.064,.039,.032),fill)*powder*1.33;
  outgoingLight+=vec3(.023,.008,.007)*bounce;
  // The small identifying beauty mark is missing in the simplified bake.
  vec2 mark=(faceMM.xz-vec2(41.65,24.34))*vec2(1.06,1.);
  float feather=clamp(.34+.56*length(fwidth(mark)),.29,2.);
  float freckle=area*(1.-smoothstep(.792-feather,.792+feather,length(mark)));
  outgoingLight=mix(outgoingLight,vec3(.027,.009,.012),.875*freckle);
  #include <opaque_fragment>
`
// The shoes have no authored UVs. Reuse the leather already carried
// by the gloves. Project onto the rest surface in metres and convert
// its tangent slopes with the actual on-screen partial derivatives.
function calfskin(m,before,leather){
 const vary='varying vec3 vamp,vampN;\n'
 m.customProgramCacheKey=()=>'nappa-'+m.name
 const amount=m.name==='burnish'?.28:.46
 m.onBeforeCompile=(program,r)=>{
   before(program,r)
   program.uniforms.pebble={value:leather.normalMap}
   program.vertexShader=vary+program.vertexShader.replace('#include <begin_vertex>',`
     #include <begin_vertex>
     vamp=position;vampN=normal;
   `)
   program.fragmentShader='uniform sampler2D pebble;\n'+vary+program.fragmentShader.replace('#include <normal_fragment_maps>',`
     #include <normal_fragment_maps>
     vec3 wt=abs(normalize(vampN));
     wt*=wt;wt*=wt;wt/=max(.001,wt.x+wt.y+wt.z);
     vec3 p=vamp*7.24;
     vec2 yz=texture2D(pebble,p.zy).xy*2.-1.;
     vec2 xz=texture2D(pebble,p.zx).xy*2.-1.;
     vec2 xy=texture2D(pebble,p.xy).xy*2.-1.;
     vec3 grad=(vec3(0.,yz.yx)*wt.x+vec3(xz.y,0.,xz.x)*wt.y+vec3(xy,0.)*wt.z)*${amount};
     vec3 a=cross(-dFdy(vViewPosition),normal),b=cross(normal,-dFdx(vViewPosition));
     float area=dot(-dFdx(vViewPosition),a);
     normal=normalize(normal+sign(area)*(a*dot(dFdx(vamp),grad)+b*dot(dFdy(vamp),grad))/max(abs(area),1.e-11));
     roughnessFactor=clamp(roughnessFactor+.032+grad.x*.56+grad.y*.26+grad.z*.54,.13,.56);
   `)
 }
}
export function portrait(engine){
 const apply=treatment(engine),follicles=groom(engine),focus={value:new Vector3()}
 for(const m of engine.materials){
    const before=m.onBeforeCompile.bind(m)
    if(m.name==='shoe'||m.name==='burnish')calfskin(m,before,engine.names.Driver_glace.material)
    if(m.name==='veil'){
      // Feather root cards into the scalp. A hard opacity threshold gave
      // the temple a row of rectangular ends in the closest shot.
      m.transparent=true;m.forceSinglePass=true;m.depthWrite=false
      m.alphaTest=.056;m.alphaToCoverage=false
      m.customProgramCacheKey=()=>'veil-six'
      m.onBeforeCompile=(s,r)=>{
         before(s,r)
         s.fragmentShader=s.fragmentShader.replace('#include <map_fragment>',`
           #include <map_fragment>
           float endFall=smoothstep(.009,.163,vMapUv.y);
           diffuseColor.a*=.91*endFall;
         `)
      }
    }
    if(m.name==='iris'){
      m.customProgramCacheKey=()=>'ivory-focus'
      m.onBeforeCompile=(s,r)=>{
        before(s,r);s.uniforms.fixation=focus
        s.vertexShader='uniform vec3 fixation;\n'+s.vertexShader.replace('#include <uv_vertex>',integrated)
        s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',light)
      }
    }
    if(m.name==='complexion'){
      m.customProgramCacheKey=()=>'driver-six'
      m.onBeforeCompile=(s,r)=>{
        before(s,r)
        const attribute='varying vec3 faceMM;\n'
        s.vertexShader=attribute+s.vertexShader.replace('#include <begin_vertex>',coordinates)
        s.fragmentShader=attribute+s.fragmentShader.replace('#include <opaque_fragment>',surface)
      }
    }
    if(m.name==='Auto_screen'){m.userData.env=.546;m.opacity=.072;m.roughness=.166}
 }
 for(const node of [engine.names.Driver_acetate,...engine.faces]){
   if(node.material.name==='acetate')node.castShadow=false
 }
 return (state,calm)=>{
   apply(state,calm);follicles()
   const {panel,t,burst,lookX,lookY,live,free}=state
   if(panel!==1||free){focus.value.set(0,0,0);return}
   const near=ease(8.19,9.25,t)
   const dx=live?-.022*lookX:0,dy=live?-.0098*lookY:0
   focus.value.set((.024+.033*burst+dx)*near,(.017+.026*burst+dx)*near,(-.008+dy)*near)
 }
}
