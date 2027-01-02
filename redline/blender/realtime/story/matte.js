// Read short transparent plates without shipping the Blender scene or a
// WebGL engine. Each AVC sample contains a colour pass and a half-height
// matte, so scrub can never select two different poses on one frame.
// One lazily acquired context and one full-bleed triangle for the whole reel.
const vertex=`
 attribute vec2 p;
 varying vec2 uv;
 void main(){gl_Position=vec4(p,0.,1.);uv=vec2(.5+.5*p.x,.5-.5*p.y);}
`
const fragment=`
 precision highp float;
 varying vec2 uv;
 uniform sampler2D reel;
 void main(){
   vec3 c=texture2D(reel,vec2(uv.x,uv.y*0.66666667)).rgb;
   float a=texture2D(reel,vec2(uv.x,0.66666667+uv.y*0.33333333)).r;
   a=a<.012?0.:(a>.987?1.:a);
   gl_FragColor=vec4(min(c,vec3(a)),a);
 }`
export function projector(){
 let canvas=null,gl=null,disabled=false,current=null,last=-1
 const init=()=>{
   canvas=document.createElement('canvas')
   canvas.className='matte'
   // Switching from the approach to the eye insert must not destroy and
   // reallocate the presentation buffer on the first frame of a cut.
   canvas.width=1408;canvas.height=792
   gl=canvas.getContext('webgl',{antialias:false,depth:false,stencil:false,alpha:true,premultipliedAlpha:true,preserveDrawingBuffer:true,powerPreference:'low-power'})
   if(!gl){disabled=true;return}
   canvas.addEventListener('webglcontextlost',()=>{
     disabled=true
     current?.parentElement?.classList.remove('running')
   })
   const shader=(type,src)=>{
     const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s)
     if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(s))
     return s
   }
   const p=gl.createProgram()
   gl.attachShader(p,shader(gl.VERTEX_SHADER,vertex))
   gl.attachShader(p,shader(gl.FRAGMENT_SHADER,fragment))
   gl.linkProgram(p);gl.useProgram(p)
   const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf)
   gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,-1,3,3,-1]),gl.STATIC_DRAW)
   const a=gl.getAttribLocation(p,'p')
   gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(a)
   gl.bindTexture(gl.TEXTURE_2D,gl.createTexture())
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
   gl.uniform1i(gl.getUniformLocation(p,'reel'),0)
 }
 return function paint(reel,seconds){
   if(disabled||reel.readyState<2||!reel.videoWidth||reel.seeking)return false
   if(!canvas)init()
   if(!gl||disabled)return false
   const frame=Math.round(seconds*30)
   if(current!==reel||!canvas.isConnected){
     current=reel;last=-1
     gl.viewport(0,0,canvas.width,canvas.height)
     reel.parentElement.append(canvas)
   }
   if(last===frame)return true
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,reel)
   gl.drawArrays(gl.TRIANGLES,0,3)
   last=frame
   return true
 }
}
