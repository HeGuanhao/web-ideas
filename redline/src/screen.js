// The front layer is the viewer's screen. Its faults grow from the point
// of contact, before its pieces separate. Sizes are in viewport heights.
// No glass, reflection or outline is rendered before the car makes contact.
globalThis.RedlineScreen=function(T,shared){
  'use strict';
  let seed=807119;
  const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
  const range=(a,b)=>a+rand()*(b-a);
  const {sin,cos,hypot,PI}=Math;
  const position=[],center=[],path=[],fault=[],spin=[];
  function emit(poly){
    const u=poly.reduce((s,p)=>s+p[0],0)/poly.length;
    const v=poly.reduce((s,p)=>s+p[1],0)/poly.length;
    const r=hypot(u,v),t=Math.atan2(v,u)+range(-.34,.34);
    const release=.033+Math.min(.084,.053*r)+range(-.012,.026);
    const speed=range(.36,1.16)*(1.4-.54*Math.min(1,r));
    const drift=[cos(t)*speed,sin(t)*speed+.125,range(.4,1.36),release];
    const a=range(-PI,PI),motion=[cos(a),sin(a),range(-2.21,2.21),rand()];
    for(let j=0;j<poly.length;j++){
      const l=poly[j],m=poly[(j+1)%poly.length];
      const rad=Math.abs(hypot(...l)-hypot(...m))/Math.max(.0001,hypot(l[0]-m[0],l[1]-m[1]));
      const intensity=range(.18,.69)+.52*rad;
      for(const [x,y,d] of [[l[0],l[1],0],[m[0],m[1],0],[u,v,1]]){
        position.push(x-u,y-v,0);center.push(u,v);
        path.push(...drift);spin.push(...motion);
        fault.push(d,intensity);
      }
    }
  }
  // A fan of radial splits. Fork a fraction of the long cracks, taper the
  // others and interrupt the ring edges with independent diagonal breaks.
  const count=21;
  let prev=Array.from({length:count},(_,i)=>({t:2*PI*(i+range(-.29,.29))/count,p:[0,0]}));
  for(const [index,size] of [.009,.019,.036,.064,.102,.171,.266,.407,.587,.868,1.244,1.85,2.82,4.1].entries()){
    const next=prev.map(({t},i)=>{
      const b=prev[(i+1)%prev.length].t+(i===prev.length-1?2*PI:0);
      const a=prev[(i+prev.length-1)%prev.length].t-(i===0?2*PI:0);
      const angle=t+range(-.143,.139)*Math.min(b-t,t-a);
      const r=size*range(.759,1.21);
      return {t:angle,p:[r*cos(angle),r*sin(angle)]};
    });
    const chain=[];
    for(let i=0;i<prev.length;i++){
      const j=(i+1)%prev.length;
      const a=prev[i].p,b=prev[j].p,c=next[j].p,d=next[i].p;
      chain.push(next[i]);
      if(!index){emit([a,d,c]);continue}
      const alpha=next[i].t,delta=next[j].t-alpha+(j?0:2*PI);
      if(index>1&&index<10&&delta>.132&&rand()<.24){
        const angle=alpha+delta*range(.25,.74),r=size*range(.848,1.106);
        const m=[r*cos(angle),r*sin(angle)];
        chain.push({t:angle,p:m});
        emit([a,d,m]);emit([a,m,c,b]);
      }else if(rand()<(index<=4?.54:.29)){
        if(rand()>.5){emit([a,d,c]);emit([a,c,b])}
        else{emit([a,d,b]);emit([b,d,c])}
      }else emit([a,d,c,b]);
    }
    prev=chain;
  }
  const geo=new T.BufferGeometry();
  for(const [name,buffer,size] of [['position',position,3],['hub',center,2],['launch',path,4],['fault',fault,2],['spin',spin,4]]){
    geo.setAttribute(name,new T.Float32BufferAttribute(buffer,size));
  }
  const material=new T.ShaderMaterial({
    name:'Screen / radial fracture',side:T.DoubleSide,depthWrite:false,depthTest:false,transparent:true,
    uniforms:shared,
    vertexShader:`
      uniform float tick;
      uniform vec2 pixel,contactPoint;
      attribute vec2 hub,fault;
      attribute vec4 launch,spin;
      varying vec4 piece;
      varying vec3 tint;
      varying vec2 line,old;
      void main(){
        vec2 span=vec2(pixel.y/pixel.x,1.);
        old=hub+position.xy;
        vec2 screen=contactPoint+old/span;
        float age=max(0.,tick-launch.w);
        float t=age*7.4;
        float theta=spin.z*t*1.79;
        float c=cos(theta),s=sin(theta);
        vec3 axis=vec3(spin.xy,0.);
        vec3 local=position*(1.-.024*smoothstep(.0,.018,age));
        local=local*c+axis*dot(axis,local)*(1.-c)+cross(axis,local)*s;
        vec2 travel=hub+launch.xy*(t-.125*t*t);
        travel.y-=.295*t*t;
        float depth=max(.087,1.-.56*t*launch.z-.54*local.z);
        vec2 xy=contactPoint+(travel+local.xy)/span/depth;
        piece=vec4(s*spin.y,-s*spin.x,c,spin.w);
        tint=vec3(t,launch.w,length(hub));
        line=fault;
        gl_Position=vec4((2.*xy-1.)*depth,0.,depth);
      }`,
    fragmentShader:`
      uniform sampler2D image;
      uniform float tick;
      uniform vec2 pixel;
      varying vec4 piece;
      varying vec3 tint;
      varying vec2 line,old;
      void main(){
        vec2 q=gl_FragCoord.xy*pixel;
        float spread=length(old);
        float front=tick-.029*spread;
        float visible=smoothstep(.0,.006,front)*(1.-smoothstep(.112,.235,tick));
        float age=tint.x;
        float thickness=.44+1.04*line.y+clamp(.07/(spread+.031),0.,.8);
        float px=line.x/max(fwidth(line.x),.000001);
        float cut=1.-smoothstep(.0,thickness,px);
        float halo=1.-smoothstep(.0,thickness*2.95,px);
        float hit=exp(-spread*14.)*(1.-smoothstep(.018,.083,tick));
        vec3 n=piece.xyz;
        vec2 side=vec2(sin(30.*piece.w),cos(30.*piece.w));
        vec2 pull=(side*(.001+.00098*cut)+n.xy*.019)*(1.+.6*piece.w);
        vec2 at=clamp(q+pull,.001,.999);
        vec3 col=texture2D(image,at).rgb;
        col.r=texture2D(image,clamp(at+pull*.21,.001,.999)).r;
        col.b=texture2D(image,clamp(at-pull*.21,.001,.999)).b;
        float glint=pow(max(0.,dot(normalize(vec3(-.34,.53,.82)),n)),24.);
        float shine=1.-abs(n.z);
        vec3 cool=vec3(.86,.931,1.);
        float flash=exp(-abs(front-.004)*147.);
        float light=.045+.275*piece.w+.276*flash;
        float edge=clamp(cut*.84*line.y+.135*halo,.0,1.);
        col*=.934-.224*shine+.124*piece.w;
        col+=cool*(edge*(light+.52*shine)+.37*shine+.54*glint+.48*hit);
        col+=vec3(.175,.063,.039)*flash;
        float fade=1.-smoothstep(.24+.15*piece.w,.96,age);
        float alpha=visible*(.29+.53*edge+.28*hit+.28*shine+.12*flash)*fade;
        gl_FragColor=vec4(col,clamp(alpha,0.,.967));
      }`

  });
  const mesh=new T.Mesh(geo,material);
  mesh.name=material.name;mesh.renderOrder=6;mesh.frustumCulled=false;
  return mesh;
};
