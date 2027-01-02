import * as T from 'three'
import {typePlate,paperPlate} from './plates'
import art from './print.glsl'
import fault from './fracture.glsl'
const vertexShader='varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}'
const lampXY=[
  [[-.525,.575,-2.265],[.683,.575,-2.265]],
  [[-.5326,.482,2.106],[.689,.482,2.106]]
]
export function printing(r,eco){
 const texture=new T.DepthTexture(2,2,T.UnsignedIntType)
 const fp=r.extensions.has('EXT_color_buffer_float')
 const target=new T.WebGLRenderTarget(2,2,{
    format:T.RGBAFormat,type:fp?T.HalfFloatType:T.UnsignedByteType,
    samples:eco?0:Math.min(4,r.capabilities.maxSamples),depthBuffer:true,depthTexture:texture
 })
 const points=[new T.Vector3(),new T.Vector3()]
 const flat=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,0,1)
 const uniforms={}
 const init={
  picture:target.texture,depths:texture,logo:typePlate(),paper:paperPlate(),
  pixel:new T.Vector2(),aim:new T.Vector2(),tap:new T.Vector3(0,0,-1),lamps:new T.Vector4(),
  timeline:0,clockTime:0,head:0,intro:0,amount:0,rush:0,lamp:0,contact:0,hit:0,heat:0,stopMotion:0,freeView:0,selected:0,glide:0,
  nearD:.012,farD:80,focusDist:0,focusWidth:0,exposure:.72,shade:0,band:0,divide:0,aspect:1,act:0
 }
 for(const [name,value] of Object.entries(init))uniforms[name]={value}
 const material=new T.ShaderMaterial({vertexShader,fragmentShader:art,uniforms,defines:eco?{DRAFT:1}:{},depthWrite:false,depthTest:false})
 const plate=new T.Mesh(new T.PlaneGeometry(2,2),material)
 plate.frustumCulled=false;flat.add(plate)
 const tick={value:0},contactPoint={value:new T.Vector2(.5,.5)}
 // Only the shatter needs a copy. Keep the other 26 seconds single-pass.
 const origin=new T.Vector2(0,0)
 const image={value:null}
 const glass=new T.Scene()
 const screen=globalThis.RedlineScreen(T,{tick,contactPoint,pixel:uniforms.pixel,image})
 screen.material.fragmentShader=fault
 glass.add(screen)
 let width=0,height=0,bones
 function follow(names){bones=names}
 const p=new T.Vector3(),d=new T.Vector3()
 function contact(state,camera){
   const g=state.duo
   if(!bones||!state.finger)return
   // Project along the distal phalanx of the moving glove, then account for
   // the oblique trim of the split. The accent stays attached on resize.
   bones[state.finger+'PIPL'].getWorldPosition(p)
   bones[state.finger+'DIPL'].getWorldPosition(d)
   p.lerp(d,1.645).project(camera)
   let x=p.x*.5+.5,y=.5-.5*p.y
   if(g.top)y*=g.at+.12*(x-.5)
   else x*=g.at-.145*(y-.5)
   uniforms.tap.value.set(x,y,state.after)
 }
 function size(w,h){
   width=w;height=h
   uniforms.pixel.value.set(1/w,1/h)
   uniforms.aspect.value=w/h
   target.setSize(w,h)
   if(image.value?.image.width!==w||image.value.image.height!==h){
     image.value?.dispose()
     image.value=new T.FramebufferTexture(w,h)
     image.value.magFilter=image.value.minFilter=T.LinearFilter
   }
 }
 function paint(scene,camera,state,frame){
    const {duo,hits=-1,point,shot}=state
    const params={timeline:state.t,clockTime:state.clock,head:state.phase,intro:state.reveal,amount:state.ease,
       rush:state.burst,lamp:state.glow,contact:state.spoke,hit:state.flash,
       heat:state.action,stopMotion:state.vel,freeView:state.free?1:0,selected:state.dash,glide:state.spoke,
       nearD:camera.near,farD:camera.far,focusDist:state.focus,focusWidth:state.range,
       exposure:state.exposure,shade:state.lowKey,band:state.lightBand,divide:duo?.at,act:state.panel
    }
    for(const name in params)uniforms[name].value=params[name]??0
    uniforms.aim.value.set(state.px,state.py)
    uniforms.tap.value.z=-1
    tick.value=hits;contactPoint.value.set(...point)
    screen.visible=!state.free&&hits>0&&hits<.24
    r.setRenderTarget(target)
    if(duo&&!state.free){
       // Both halves are rendered at their actual device aspect and share the shadow map.
       const draw=(x,y,w,h,lens)=>{
         // The shadow pass restores a target, including its viewport. Store the crop on the target itself.
         target.viewport.set(x,y,w,h);target.scissor.set(x,y,w,h)
         r.setRenderTarget(target)
         frame(lens,w/h);r.render(scene,camera)
       }
       target.scissorTest=true
       const a=duo.at,u=Math.round(width*a),v=Math.round(height*(1.-a))
       if(duo.top)draw(0,v,width,height-v,shot)
       else draw(0,0,u,height,shot)
       contact(state,camera)
       r.shadowMap.autoUpdate=false
       if(duo.top)draw(0,0,width,v,duo.shot)
       else draw(u,0,width-u,height,duo.shot)
       r.shadowMap.autoUpdate=true
       target.scissorTest=false
       target.viewport.set(0,0,width,height);target.scissor.set(0,0,width,height)
    }else{
       r.render(scene,camera)
       if((state.panel===0||state.panel===4)&&!state.free){
          const loc=lampXY[state.panel===0?0:1]
          for(let i=0;i<2;i++){
            const v=points[i].set(...loc[i]);v.z+=state.dz||0;v.project(camera)
          }
          const [l,h]=points
          uniforms.lamps.value.set(.5+.5*l.x,.5-.5*l.y,.5+.5*h.x,.5-.5*h.y)
       }
    }
    // Always draw the print in the same output colour space. Switching to an
    // offscreen target on impact would compile a second full shader mid-shot.
    r.setRenderTarget(null)
    r.setViewport(0,0,width,height);r.setScissorTest(false)
    r.render(flat,cam)
    if(screen.visible){
      r.copyFramebufferToTexture(origin,image.value)
      const clear=r.autoClear
      r.autoClear=false
      try{r.render(glass,cam)}finally{r.autoClear=clear}
    }
 }
 async function warm(scene,main){
   // Submit the two passes before waiting for driver compilation. Nothing is drawn into the page.
   const plateReady=r.compileAsync(flat,cam)
   const fracturesReady=r.compileAsync(glass,cam)
   r.setRenderTarget(target)
   const meshesReady=r.compileAsync(scene,main)
   r.setRenderTarget(null)
   await Promise.all([plateReady,meshesReady,fracturesReady])
 }
 return {paint,size,target,uniforms,warm,follow}
}
