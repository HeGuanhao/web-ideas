// New ink and fresh glass use different light. The fragments reflect the
// graded print, including both lamps and the paper, at the moment of impact.
uniform sampler2D image;
uniform float tick;
uniform vec2 pixel,contactPoint;
varying vec4 piece;
varying vec3 tint;
varying vec2 line,old;
void main(){
   float radius=length(old);
   float front=tick-.023*radius;
   float age=tint.x;
   float visible=smoothstep(.0,.0047,front)*(1.-smoothstep(.137,.238,tick));
   float px=line.x/max(.000001,fwidth(line.x));
   if(visible<.001)discard;
   float heavy=smoothstep(.44,1.17,line.y);
   float width=(.56+.66*heavy+.36*piece.w)*clamp(.00115/pixel.y,.81,1.64);
   float fracture=1.-smoothstep(.04*width,width,px);
   float bevel=1.-smoothstep(.47*width,2.1*width,px);
   float dust=1.-smoothstep(.004,.117,radius);
   float flare=exp(-abs(front-.004)*141.);
   vec3 n=piece.xyz;
   float tilt=1.-abs(n.z);
   vec2 ratio=vec2(pixel.x/pixel.y,1.);
   vec2 at=gl_FragCoord.xy*pixel;
   vec2 from=contactPoint+old*ratio;
   vec2 axis=vec2(cos(41.*piece.w),sin(41.*piece.w));
   vec2 inset=ratio*(axis*(.0013+.0054*piece.w+.0051*bevel)+.031*n.xy);
   vec2 grab=clamp(mix(at,from,.17+.33*step(.089,age))+inset,.001,.999);
   vec2 dispersion=inset*(.19+.25*bevel);
   vec3 face=texture2D(image,grab).rgb;
   face.r=texture2D(image,clamp(grab+dispersion,.001,.999)).r;
   face.b=texture2D(image,clamp(grab-dispersion,.001,.999)).b;
   float mirror=pow(max(0.,dot(n,vec3(.372,.581,.72))),12.);
   float dash=pow(max(0.,1.-abs(n.x*.49+n.y-.23)),18.)*smoothstep(.0,.21,age);
   vec3 light=vec3(.76,.92,1.);
   face*=.871+.273*piece.w-.36*tilt;
   face+=light*(.48*tilt+.67*mirror+.47*dash+.092*flare);
   face+=vec3(.48,.11,.045)*dust;
   // A dark bevel beneath a very narrow white specular. Radial faults catch
   // more light than the secondary rings.
   face*=1.-bevel*.79;
   float edge=min(.932, .478*heavy+.34+.4*piece.w+.45*tilt);
   face=mix(face,light*1.19,fracture*edge);
   face+=.33*fracture*flare+.47*dust*light;
   float fade=1.-smoothstep(.3+.13*piece.w,1.07,age);
   float intensity=clamp(.58+.34*fracture+.18*heavy+.42*tilt+.23*dust,0.,1.);
   gl_FragColor=vec4(face,visible*intensity*fade);
}
