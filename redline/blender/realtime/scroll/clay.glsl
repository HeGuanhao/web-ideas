varying vec3 norm,eye,facet;
varying vec4 local,variation;
uniform float tick;
void main(){
  vec3 n=normalize(norm);
  vec3 v=normalize(-eye);
  vec3 light=normalize(vec3(-.45,.74,.57));
  float w=clamp(.52+dot(n,light)*.42,0.,1.);
  float edge=min(1.,local.z/(.00063+fwidth(local.z)));
  float cavity=mix(.33,1.,edge);
  if(facet.z>.5&&facet.z<3.5)cavity=1.;
  float clay=(.33+.45*w)*cavity+.14*pow(max(0.,dot(n,normalize(light+v))),19.);
  gl_FragColor=vec4(vec3(clay)*(.78+.18*variation.x),1.);
}
