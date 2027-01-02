// Cover glass after the print pass. The substrate in image is the actual
// lit framebuffer including the grille, headlights and printing ink.
uniform sampler2D image,behind,scars;
uniform vec2 pixel, contactPoint;
uniform float aspect,tick;
varying vec3 sheet, eye, norm, facet;
varying vec4 local, variation;
const vec3 ice=vec3(.846,.944,1.);
const vec3 key=vec3(1.,.916,.819);
const vec3 amber=vec3(1.,.26,.104);
float sat(float v){return clamp(v,0.,1.);}
vec3 readImage(vec2 uv){
  vec2 mirror=1.-abs(mod(uv,vec2(2.))-1.);
  return texture2D(image,clamp(mirror,pixel,1.-pixel)).rgb;
}
vec3 lights(vec3 dir){
  vec2 q=dir.xy;
  float north=abs(q.y-.718-.17*q.x);
  float left=abs(q.x+.735+.15*q.y);
  float back=abs(q.y+.59-.34*q.x);
  float bar=1.-smoothstep(.019,.045,north);
  float pin=1.-smoothstep(.008,.023,left);
  float low=1.-smoothstep(.033,.104,back);
  float point=pow(max(0.,dot(dir,normalize(vec3(.62,.47,.34)))),48.);
  return ice*(bar*1.27+pin*1.39+point*.75)+amber*low*.82
    +mix(vec3(.29,.058,.041),vec3(.068,.101,.16),smoothstep(-.6,.83,q.y));
}
void main(){
  vec2 q=gl_FragCoord.xy*pixel;
  vec2 stretch=vec2(1./aspect,1.);
  float radial=length(local.xy);
  float strength=variation.y,seed=variation.x,chip=variation.w;
  float delay=tick-.192*min(1.09,radial)-(1.-strength)*.106*min(1.,radial*4.);
  if(delay<=0.)discard;
  float formed=smoothstep(.0,.035,delay);
  float t=local.w;
  float lift=smoothstep(.0,.119,t);
  float fade=1.-smoothstep(1.06+seed*.18,1.59+seed*.14,tick);
  if(fade<.001)discard;
  vec3 view=normalize(-eye);
  vec3 n=normalize(norm);
  vec3 front=sheet*sign(dot(sheet,view));
  float facing=max(.0,dot(n,view));
  float fresnel=.044+.956*pow(1.-facing,4.7);
  float grazing=1.-abs(dot(front,view));
  float side=step(.5,facet.z)*step(facet.z,3.5);
  float lengthPx=local.z/max(.000004,length(vec2(dFdx(local.z),dFdy(local.z))));
  float size=(.512+strength*.92)*clamp(.000995/pixel.y,.68,1.43);
  float sharp=max(side,1.-smoothstep(.0,size,lengthPx));
  float flank=max(side,1.-smoothstep(size,size+1.27,lengthPx));
  float glow=1.-smoothstep(.0,size+3.75,lengthPx);
  float focus=exp(-radial*12.6)*(1.-smoothstep(.15,.72,tick));
  float wave=exp(-abs(delay-.026)*23.);
  float ripples=sin(287.*local.x-173.*local.y+28.*seed);
  float grit=.8+.2*sin(693.*local.x+96.*cos(82.*local.y));
  vec2 angle=vec2(cos(seed*58.),sin(seed*58.));
  vec2 ray=front.xy*(.021+.024*grazing)+
      (.0016+.009*lift+.002*strength+focus*.019)*angle;
  ray+=(.00058+.0022*strength)*facet.xy*flank;
  ray+=side*.029*n.xy+(.020+.092*lift)*chip*angle;
  ray=stretch*ray*(.53+1.13*seed)*formed;
  vec2 at=q+ray;
  vec2 off=ray*(.086+.06*side);
  vec3 transmitted=readImage(at);
  transmitted.r=readImage(at+off).r;
  transmitted.b=readImage(at-off).b;
  // Once detached, the same piece carries a fading impression of the
  // car AND bends the live image behind it. Closer edges catch more light.
  float dislodge=smoothstep(.001,.31,t)*smoothstep(.351,.50,tick);
  if(dislodge>.001){
    vec2 bend=ray*(1.012+.76*grazing);
    vec2 fresh=clamp(q+bend,pixel,1.-pixel);
    vec3 viewThrough=texture2D(behind,fresh).rgb;
    viewThrough.r=texture2D(behind,fresh+off).r;
    viewThrough.b=texture2D(behind,fresh-off).b;
    // A sliver keeps the brighter fragment of the originating image.
    vec3 saved=readImage(contactPoint+local.xy*stretch);
    vec3 seal=mix(transmitted,saved,.52);
    transmitted=mix(transmitted,mix(seal,viewThrough,.73-.35*grazing-.32*side),dislodge);
  }
  vec3 reflection=lights(reflect(-view,n));
  vec2 ghost=contactPoint+.89*local.xy*stretch+stretch*front.xy*.234;
  reflection+=readImage(ghost)*ice*.632;
  float distortion=seed-.5;
  transmitted*=vec3(.993,1.,1.)*(1.+distortion*(.185+.08*lift)-.068*lift);
  float mirror=sat(.735*fresnel+.062*lift+.22*side);
  vec3 glass=mix(transmitted,reflection,mirror);
  // Internal reflection is strongest on the narrow polished side, with a
  // dark line just inside it. Vary glints with the actual facet direction.
  float turn=dot(facet.xy,normalize(vec2(-.64,.82)));
  float hot=smoothstep(-.57,.68,turn+distortion+.21*ripples);
  float flash=pow(max(0.,dot(view,reflect(normalize(vec3(.347,-.531,-.778)),n))),49.);
  float silver=(.141+.539*strength+.274*lift+.54*wave);
  glass*=1.-flank*(.174+.49*(1.-hot));
  glass+=mix(ice,key,.3+.26*turn)*sharp*silver*grit*(.24+.865*hot);
  glass+=ice*(.049*glow+.12*flash+.341*focus*(.56+.68*seed));
  glass+=reflection*sharp*(.205+.115*hot);
  glass+=key*wave*(.145+.096*sharp);
  glass+=chip*ice*(.14+.51*seed*seed);
  vec3 bruise=texture2D(scars,contactPoint+local.xy*stretch).rgb*(1.-chip);
  float ground=bruise.r*.366+bruise.g*(.3+.48*hot);
  glass*=1.-bruise.b*.534;
  glass+=ice*ground*(.672+.41*strength+.319*wave)*(.958-.62*lift);
  glass+=key*focus*(.16+.46*seed*seed);
  vec3 under=readImage(q);
  float alpha=fade*mix(1.,formed,chip);
  gl_FragColor=vec4(mix(under,glass,formed),alpha);
}
