uniform float tick;
uniform float aspect;
uniform vec2 contactPoint;
attribute vec4 edge, hub, path, twist, profile;
attribute float layer;
varying vec3 sheet, eye, norm, facet;
varying vec4 local, variation;
void main(){
  float chip=hub.w;
  float dt=max(0.,tick-path.w);
  float age=dt*(.98+.17*hub.z);
  float tremor=sin(64.*tick+7.*hub.z)*.0021*exp(-tick*5.)*smoothstep(.048,.19,tick);
  // The central fragments are overtaken by the lens while the heavy
  // perimeter stays in the frame for the transition to the portrait.
  float depth=age*(path.z*(1.22+chip*.42)+.084*age);
  float rate=age*twist.w*(1.-.077*min(1.,age))+tremor;
  vec3 axis=normalize(twist.xyz);
  float c=cos(rate),s=sin(rate);
  vec2 side=normalize(edge.zw-edge.xy);
  vec3 rim=vec3(side.y,-side.x,0.);
  vec3 n=layer<.5?vec3(0.,0.,1.):layer>3.5?vec3(0.,0.,-1.):
    normalize(rim+vec3(0.,0.,(.7+hub.z*.48)*(2.-layer)));
  norm=n*c+axis*dot(axis,n)*(1.-c)+cross(axis,n)*s;
  vec3 up=vec3(0.,0.,1.);
  sheet=up*c+axis*dot(axis,up)*(1.-c)+cross(axis,up)*s;
  vec2 boundary=mix(edge.xy,edge.zw,position.y);
  vec2 source=hub.xy+boundary*position.x;
  float scale=1.-.022*smoothstep(.0,.19,age);
  float bevel=abs(position.z)>.94?profile.y:1.;
  vec3 v=vec3(boundary*position.x*bevel*scale,position.z*profile.x);
  v=v*c+axis*dot(axis,v)*(1.-c)+cross(axis,v)*s;
  float gravity=mix(.294,1.078,chip);
  vec2 motion=hub.xy+path.xy*age*(1.-.16*age)-vec2(0.,gravity)*age*age;
  vec3 p=v+vec3(motion,depth);
  // Leave the view in the direction of the impulse. Gravity takes
  // over as the larger pieces pass the near plane.
  p.xy+=.33*age*age*normalize(hub.xy+vec2(.000001));
  float z=1.-p.z;
  eye=vec3(p.xy,-z);
  vec2 xy=(2.*contactPoint-1.)*z+2.*p.xy/vec2(aspect,1.);
  gl_Position=vec4(xy,z*1.041-.128,z);
  float height=abs(dot(boundary,rim.xy));
  local=vec4(source,(1.-position.x)*height,age);
  variation=vec4(hub.z,profile.z,profile.w,chip);
  facet=vec3(rim.xy,layer);
  if(chip>.5&&tick<path.w)gl_Position=vec4(0.,0.,2.,1.);
}
