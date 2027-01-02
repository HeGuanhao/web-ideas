precision highp float;
uniform sampler2D picture, depths, logo, paper;
uniform vec2 pixel, aim;
uniform vec3 tap;
uniform vec4 lamps;
uniform float timeline, clockTime, rpm, head, intro, amount, rush, lamp, contact, hit, heat, stopMotion, freeView, selected, glide;
uniform float nearD, farD, focusDist, focusWidth, exposure, shade, band, divide, aspect;
uniform int act;
varying vec2 vUv;

const vec3 black=vec3(.053,.047,.049);
const vec3 ink=vec3(.02,.016,.017);
const vec3 red=vec3(1.,.168,.073);
const vec3 white=vec3(.974,.954,.891);
const float PI=3.14159265;
float grain, stain, pulp, hair, aa;
vec2 q, p; // q in the top-left trim box, p measured in canvas heights
float clamp1(float x){return clamp(x,0.,1.);}
float on(float t){return smoothstep(-aa,aa,t);}
float arc(float d,float y,float w){return 1.-smoothstep(w-aa,w+aa,abs(d-y));}
float inBand(float low,float high,float t){return on(t-low)*on(high-t);}
float rnd(float n){return fract(sin(n*19.153+6.789)*14738.475);}
float triangle(float x){return abs(fract(x)*2.-1.);}
mat2 rotate2(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float dotField(vec2 v,float contrast,float spacing){
  vec2 uv=rotate2(.46)*v/spacing;
  vec2 g=fract(uv)-.5;
  float r=clamp1(contrast)*.68;
  float pad=aa*.67/spacing;
  return 1.-smoothstep(r-pad,r+pad,length(g));
}
float check(vec2 v,float sz){
 vec2 wave=abs(fract(.5*v/sz)-.5)-.25;
 vec2 b=smoothstep(vec2(-aa*.49),vec2(aa*.49),wave*sz);
 return b.x*b.y+(1.-b.x)*(1.-b.y);
}
float sparkle(vec2 v,float width,float soft){
 vec2 a=sqrt(abs(v));
 return 1.-smoothstep(width-soft,width+soft,abs(a.x+a.y)*abs(a.x+a.y));
}
float mark(vec2 v,float sz){
  float a=atan(v.y,v.x),r=length(v);
  float outer=sz*(1.-.258*triangle(19.*a/(2.*PI)));
  return on(outer-r);
}
float drag(vec2 v,float k,float speed,float portion){
  float row=floor(v.y*k);
  float seed=rnd(row);
  float x=v.x*(.59+.87*rnd(row+14.))+.83*seed-speed*(.6+seed);
  return inBand(.5-portion*rnd(row-6.),.5+portion*.75,fract(x))*step(.61,seed);
}
vec3 burst(vec2 v,float turnVal,float flow,float weight){
  vec2 u=rotate2(turnVal)*v;
  float phi=atan(u.y,u.x),d=length(v),x=phi*12./PI;
  float b=triangle(x+sin(phi*12.)*.075)-.13;
  vec3 col=red;
  float rough=hair*(.0014+.003*pulp);
  col=mix(col,black,on(.26-b+.08*(.39-d)+rough));
  float ray=triangle(x*4.)-.057;
  col=mix(col,white,on(-ray+rough)*on(d-.341)*on(b-.32));
  float m=dotField(v,.42+.3*(.57-d),.0074);
  col=mix(col,black,.4*m*step(.26,b));
  float track=fract(d*.95-flow+floor(87.*phi)*.487);
  col=mix(col,white,weight*.78*on(.25-track)*step(.955,fract(21.*phi))*on(d-.42));
  return col;
}
float lettering(vec2 u){
  return texture2D(logo,clamp(u,0.,1.)).r*inBand(.0001,.9999,u.x)*inBand(.0001,.9999,u.y);
}
// A four-colour print using one red, a black key, bare paper and a dry overprint.
vec3 title(vec3 bg,vec2 uv,float wide){
  float bye=smoothstep(2.63,4.21,head);
  vec2 v=uv;
  v+=vec2(aim.x*.008,aim.y*.006);
  
  float row=floor(v.y*9.);
  float lag=(1.-intro)*(.36+.68*triangle(.15+row*.147));
  float slip=(lag+bye*bye*(.49+.67*rnd(row+12.)))*(step(.49,rnd(row*7.3))-.5);
  v.x+=slip+bye*.196;v.y+=bye*.71;
  float w=min(1.,1.97/aspect);
  vec2 letter;
  float scale=clamp(aspect*.273,.321,.412);
  float clip=1.;
  if(wide>.5){
     float z=(v.y-.33+(v.x-.5)*.079)/scale;
     letter=vec2((v.x-.5+z*.052)/(.922*w)+.5,z+.5);
  }else{
     float y=v.y+(v.x-.5)*.038;
     float unit=min(.201,aspect*.407);
     float part=step(.099+unit+.009,y);
     float j=(y-.099-part*.018)/unit-part;
     float x=(v.x-.5+.078*(j-.5))/.882+.5;
     letter=vec2(mix(x*.477,.478+x*.522,part),j);
     clip=inBand(.001,.997,x)*inBand(.001,1.126,j);
  }
  vec2 db=wide>.5?vec2(.0088,.045):vec2(.006,.061);
  vec2 rough=vec2(1.,2.)*(stain*.00035+hair*.00089+pulp*.00037);
  letter+=rough;
  float strike=lettering(letter-db);
  float mid=lettering(letter-db*.48);
  float msg=lettering(letter);
  float behind=lettering(letter-db*(1.7+2.4*bye));
  vec3 col=mix(bg,red,behind*dotField(p,.49,.006));
  col=mix(col,black,max(strike,mid));
  col=mix(col,red,msg);
  float wear=smoothstep(.461,.558,stain+.31*pulp);
  return mix(bg,mix(col,white,.36*msg*wear),clip);
}
vec3 cover(vec2 v){
   float wide=step(.859,aspect);
   vec2 page=vec2(v.x*aspect,v.y);
   float angle=v.y+(v.x-.5)*.162;
   float baseline=mix(.652,.627,wide);
   float y=angle-baseline;
   float f=.019*clockTime+.095*heat;
   float paperTear=.004*(stain+.43*pulp)+.009*hair;
   vec3 col=white;
   // Overprinted grain behind the fenders and a flag sliding out from under the type.
   col=mix(col,black,dotField(p,clamp1((v.y+.077*v.x-.36)*2.39),.0089)*.92);
   vec2 strip=vec2(page.x-.45*y+.11-f,.88*y);
   float flag=inBand(-.095,.053,y)*on(v.x-.664+.51*y);
   col=mix(col,mix(white,black,check(strip,.042)),flag);
   col=mix(col,black,inBand(-.16,-.15,y)*on(.244-v.x));
   col=mix(col,black,on(y+.032+paperTear));
   col=mix(col,red,on(y-.006+paperTear));
   col=mix(col,black,on(y-.264-paperTear));
   col=mix(col,white,inBand(.244,.252,y));
   float speed=drag(vec2(page.x+.15,y),153.,.251*clockTime+.49*heat,.18)*inBand(.018,.19,y);
   col=mix(col,black,.88*speed);
   float dry=dotField(p,.53+(.4-v.x)*.44,.0064);
   col=mix(col,black,dry*inBand(.193+paperTear,.243,y));
 
   float stripe=check(vec2(page.x-.64*y-.06*clockTime,y-.061),.052);
   float edge=.25-v.x-.61*y;
   col=mix(col,mix(white,black,stripe),inBand(.062,.219,y)*on(edge+.186));
   col=mix(col,white,inBand(.246,.254,y)*on(-edge));
   col=title(col,v-vec2(heat*.019,0.),wide);
   return col;
}
vec3 approach(){
  float cut=smoothstep(2.88,4.26,head);
  float sweep=q.x+.46*q.y+.03*stain+hair*.006;
  float b=on(sweep-1.56+1.7*cut);
  vec3 col=white;
  if(b<1.)col=cover(q);
  if(b>0.){
    vec2 v=p-vec2(0.,.054);
    vec3 inked=burst(v,-.19*head+.05*aim.x,head*.62,rush);
    // Make the moment of contact legible against a quieter studio.
    float stop=smoothstep(4.94,5.78,head);
    vec3 night=mix(vec3(.036,.011,.027),vec3(.495,.032,.041),exp(-3.43*dot(v,v)));
    night+=inked*vec3(.116,.035,.047);
    col=mix(col,mix(inked,night,stop),b);
  }
  float slice=arc(sweep,1.53-1.7*cut,.036)*step(.01,cut)*step(cut,.99);
  return mix(col,ink,slice);
}


// Speed lines stay in the world of the ink. The focus, specular and shadows
// on top of them are computed on the animated meshes.
vec3 stagePaper(){
 if(freeView>.5){
   float d=length(p-vec2(.0,.18));
   return mix(vec3(.041,.021,.027),vec3(.55,.025,.029),exp(-3.32*d*d));
 }
 if(act==0)return approach();
 if(act==1){
   float light=.86-.55*length(p-vec2(-.12,.03));
   vec3 col=mix(vec3(.092,.008,.014),vec3(.835,.031,.029),clamp1(light));
   float delta=p.y+.18*p.x-.11*aim.x;
   col+=vec3(.19,.047,.018)*exp(-pow(abs(delta+.04)*7.,2.));
   col=mix(col,black,dotField(p,clamp1(.21-delta*.3),.0068)*.46);
   return col;
 }
 if(act==4){
   float tail=amount;
   float scorch=.174*heat+.065*clockTime+glide;
   vec2 u=vec2(q.x*aspect,p.y+.104*p.x);
   vec3 col=mix(red,white,smoothstep(.156,.752,tail));
   float halftone=dotField(u,clamp1(.58+u.y*1.17),.009);
   col=mix(col,black,halftone*on(.082-u.y)*.83);
   float bar=on(.031-u.y)*on(u.y+.28);
   col=mix(col,mix(black,red,tail),bar);
   col=mix(col,black,arc(u.y,-.32,.008));
   float x=u.x-.65*u.y-.24*smoothstep(.06,.81,tail);
   float flag=check(vec2(x+scorch*.813,u.y-.079),.062)*inBand(-.411,-.29,u.y);
   col=mix(col,black,flag*smoothstep(.3,.7,tail));
   float slash=on(.039-triangle(.32+x*1.6+.34*clockTime))*.77;
   col=mix(col,white,slash*bar);
   col=mix(col,black,on(u.y-.064-.093*tail));
   col=mix(col,white,drag(u,163.,scorch,.36)*on(.31-u.y)*on(u.y+.31));
   float n=drag(u,84.,scorch,.27);
   col=mix(col,red,on(u.y-.123)*n*.89);
   float dim=smoothstep(22.93,24.16,timeline);
   if(dim>0.){
      vec2 v=p-vec2(.061,.037);
      float sky=1.-on(v.y);
      float haze=exp(-abs(v.y)*4.5);
      float phi=atan(v.y,v.x);
      float depth=.1/max(.002,abs(v.y));
      float lane=v.x*depth;
      float laneMask=arc(abs(lane),.36,.018)+arc(abs(lane),.41,.009);
      float marks=on(.29-abs(fract(depth*.69+timeline*1.97+heat*2.)-.5));
      float streak=on(.046-triangle(165.*phi))*on(abs(v.x)-.28);
      vec3 tunnel=vec3(.045,.021,.024)+vec3(.66,.046,.031)*haze;
      tunnel+=red*exp(-length(v)*7.)*.81;
      tunnel+=(white*.41*laneMask*(1.-sky)*marks+red*streak*.37)*smoothstep(.004,.095,abs(v.y));
      float beam=on(.036-abs(fract(16.*phi)-.5));
      tunnel+=red*(.38*beam)*smoothstep(.024,.66,length(v));
      col=mix(col,tunnel,dim);
   }
   return col;
 }
 return mix(black,vec3(.47,.035,.017),.6+.12*q.x-.31*q.y);
}
vec3 printGrade(vec3 v){
  v=max(v,vec3(.0));
  v=(v*(2.24*v+.075))/(v*(2.14*v+.783)+.204);
  vec3 y=pow(clamp(v,0.,1.),vec3(.45454));
  float l=dot(y,vec3(.26,.62,.12));
  y=mix(vec3(l),y,.922);
  return y+vec3(.021,.013,.023)*(1.-l)+vec3(.012,-.005,-.009)*l;
}
vec4 photograph(vec2 uv){
 vec4 image=texture2D(picture,uv);
 #ifndef DRAFT
 if(focusWidth>.001&&image.a>.37){
    float z=texture2D(depths,uv).r;
    float d=nearD*farD/max(.0001,farD+(nearD-farD)*z);
    float radius=smoothstep(.06,1.,abs(focusDist-d)/focusWidth)*max(.9,.0028/pixel.y);
    if(radius>.56){
      float weight=1.;
      for(int i=0;i<9;i++){
        float phi=float(i)*2.4;
        vec2 v=vec2(cos(phi),sin(phi))*sqrt((float(i)+.5)/9.);
        vec4 sc=texture2D(picture,uv+pixel*v*radius);
        float w=smoothstep(.1,.42,sc.a);
        weight+=w;image+=sc*w;
      }
      image/=weight;
    }
 }
 #endif
 vec3 glare=vec3(0.);
 #ifndef DRAFT
 if(image.a>.33){
  for(int i=0;i<8;i++){
    float k=float(i)+.7;
    vec2 d=vec2(cos(k*2.4),sin(k*2.4))*k*max(.00097,pixel.y*.65)*vec2(2./aspect,1.65);
    vec3 t=texture2D(picture,uv+d).rgb;
    glare+=clamp(t-.983,0.,3.14)*.017;
  }
 }
 #endif
 float ray=1.-smoothstep(.021,.213,abs(.5-q.y+.214*(q.x-.5)-band));
 float light=1.-shade*(1.-.844*ray);
 float vignette=1.-.39*dot(q-.5,q-.5);
 image.rgb=printGrade(image.rgb/max(image.a,.005)*exposure*light*vignette+glare*vec3(1.,.835,.756));
 return image;
}
vec3 inkEdge(vec3 bg,vec4 car,vec2 uv,float width){
  float e=max(aa*2.,.00432)*width;
  vec2 d=vec2(e/aspect,e);
  float edge=car.a;
  float shadow=0.;
  for(int i=0;i<8;i++){
    float a=.785398163*float(i);
    vec2 at=uv+d*vec2(cos(a),sin(a));
    edge=max(edge,texture2D(picture,at).a);
  }
  shadow=texture2D(picture,uv+d*vec2(-1.84,2.03)).a;
  bg=mix(bg,black,smoothstep(.51,.96,shadow));
  bg=mix(bg,white,smoothstep(.971,.995,edge));
  return mix(bg,car.rgb,car.a);
}
vec3 flare(vec3 col,vec2 at,float rear,float scale){
  vec2 delta=(q-at)*vec2(aspect,1.);
  float d=length(delta);
  float rad=mix(.139,.13,rear)*scale;
  float g=exp(-d*3.31/rad);
  float w=exp(-abs(delta.y)*211./max(1.,scale*.7))*exp(-2.21*abs(delta.x)/rad);
  vec3 c=mix(vec3(1.,.622,.359),vec3(1.,.043,.017),rear);
  float br=min(1.13,lamp);
  col+=c*(g*1.66+w*.73)*br;
  col+=white*(g*g*.67+sparkle(rotate2(.1)*delta,.076*scale,.009)*.58)*br;
  if(rear>.5){

    float target=q.y-at.y+.035*delta.x;
    float weight=clamp1(.4+2.*rush+.34*heat);
    float x=delta.x;
    float len=.27+.91*rush;
    float trace=exp(-abs(target)*216.)*(1.-smoothstep(.0,len,abs(x)))*on(x);
    col+=vec3(1.,.071,.018)*trace*1.08*weight;
    col+=vec3(1.,.62,.43)*weight*inBand(-.002,.002,target)*inBand(0.,len*.46,x);
  }
  return col;
}
vec3 sceneColor(){
 vec2 uv=vUv;
 if(act==2&&freeView<.5){
   // Fit each panel up to the torn edge, without repeating the outside pixels.
   bool vertical=aspect<.86;
   float cut=vertical?divide+.12*(q.x-.5):divide-.145*(q.y-.5);
   float x=vertical?q.y:q.x;
   float at=x<cut?x*divide/cut:divide+(x-cut)*(1.-divide)/(1.-cut);
   if(vertical)uv.y=1.-at;else uv.x=at;
 }
 vec3 bg=stagePaper();
 vec4 img=photograph(uv);
 vec3 col=mix(bg,img.rgb,img.a);
 if(freeView>.5)return col;
 if(act==0){
    float outline=1.-smoothstep(3.38,4.16,head);
    if(outline>.01)col=mix(col,inkEdge(bg,img,uv,1.12),outline);
 }
 if(act==4&&amount<1.){
   col=mix(col,inkEdge(bg,img,uv,.92),.86*smoothstep(.17,.8,glide)*(1.-amount));
 }
 if(act==0||act==4){
   if(lamp>.001){
     float rear=float(act==4);
     float sc=act==0?.817+2.23*rush+heat*.77:max(.15,1.03-rush*.68);
     sc*=mix(.551,1.,smoothstep(.45,1.44,aspect));
     col=flare(col,lamps.xy,rear,sc);
     col=flare(col,lamps.zw,rear,sc);
   }
 }
 return col;
}


// A rosette, cut out with nineteen points. The inverted centre is the brand on the steering boss.
float stamp(vec2 u){
  vec2 t=rotate2(-.29)*u;
  t.x+=.035*t.y;
  return inBand(-.031,.031,t.y)*inBand(-.041,.041,t.x)*on(.66-triangle((t.x+.39*t.y)*36.6));
}
vec3 rosette(vec3 col,vec2 at,float scale,float spin){
  vec2 u=(p-at)/scale;
  float l=length(u);
  vec2 t=rotate2(spin)*u;
  float sh=mark(t,.128);
  col=mix(col,black,mark(rotate2(spin)*(u-vec2(.006,.009)),.128));
  col=mix(col,white,sh);
  col=mix(col,black,on(.075-l));
  col=mix(col,red,arc(l,.066,.0033));
  col=mix(col,white,stamp(rotate2(.32*sin(spin*2.))*u));
  return col;
}
// Echo a crop of the actual animated eye. A coarse red halftone beside a full-colour portrait.
vec3 portrait(vec3 col){
  float gain=heat;
  if(gain>.0001){
     bool horizontal=aspect<1.048;
     float x=horizontal?1.-q.y-.071*(q.x-.5):q.x+.146*(q.y-.5);
     float offset=horizontal?.232:.286;
     float seam=x-(offset+.027*aim.x-.49*(1.-gain)+.006*hair+.002*stain);
     vec2 cut=horizontal?vec2(.512,.397)+(q-vec2(.5,.892))*vec2(.436,.402)
                        :vec2(.65,.415)+(vec2(q.x-.133,q.y-.442))*.33;
     vec4 frag=texture2D(picture,vec2(cut.x,1.-cut.y));
     vec3 sampleRGB=printGrade(frag.rgb*.815);
     float y=dot(sampleRGB,vec3(.28,.59,.13));
     float tone=dotField(p,.989-.843*y,.0076);
     vec3 split=mix(red,black,tone);
     split=mix(split,white,smoothstep(.79,1.,y)*.54);
     col=mix(col,black,1.-on(seam-.015));
     col=mix(col,white,1.-on(seam-.01));
     col=mix(col,split,1.-on(seam));
     vec2 centre=horizontal?vec2(-.298*aspect,.299+.487*(1.-gain)):vec2((.302-.50-.487*(1.-gain))*aspect,.196);
     float flash=sparkle(rotate2(.281)*(p-centre),horizontal?.058:.11,.003);
     col=mix(col,white,flash);
  }
  return col;
}
vec3 percussion(vec3 col){
 float thin=step(aspect,.859);
 float u=thin>.5?q.y-.12*(q.x-.5):q.x+.145*(q.y-.5);
 float edge=u-divide;
 float skew=thin>.5?q.x:q.y;
 float wiggle=hair*.005+pulp*.002;
 col=mix(col,black,on(.023-abs(edge)));
 col=mix(col,white,on(.015-abs(edge+wiggle)));
 col=mix(col,red,on(.007-abs(edge-.003)));
 float tick=inBand(-.064-.028*lamp,-.014,edge)*on(.46-triangle((skew+edge*.58)*24.));
 col=mix(col,white,tick*inBand(.139,.248,fract(skew-.045)));
 vec2 accent=thin>.5?vec2((skew-.78)*aspect,edge):vec2(edge*aspect,(skew-.797));
 float size=mix(.037,.061,step(.86,aspect))+mix(.017,.034,step(.86,aspect))*lamp;
 col=mix(col,black,mark(accent-vec2(.003,.005),size));
 col=mix(col,red,mark(rotate2(-.27*contact)*accent,size));
 col=mix(col,white,sparkle(rotate2(.14)*accent,size*.579,.002));
 if(tap.z>=0.){
    vec2 hitPoint=(q-tap.xy)*vec2(aspect,1.)*mix(2.,1.,smoothstep(.53,1.45,aspect));
    for(int i=0;i<3;i++){
      vec2 v=rotate2(-.19+float(i)*.61)*hitPoint;
      float dy=v.y-.069*tap.z;
      float size=.091-.022*abs(float(i)-1.);
      float stroke=on(.005*(1.-tap.z)+.035*(dy-.061)-abs(v.x))*inBand(.031,size,dy);
      col=mix(col,i==1?red:white,stroke*(1.-smoothstep(.54,.985,tap.z)));
    }
 }
 return col;
}
// On the accelerator shot the outside scale of the previous close-up
// is pulled right out to the edge of the print. It is linked to the
// physical rev needle even when the pedal is operated in place.
vec3 needles(vec3 col){
  if(selected<2.5)return col;
  float small=min(1.,aspect*1.35);
  vec2 d=(vec2(.5*aspect,.5)-p)/small;
  vec2 v=d+vec2(.019,.021);
  float r=length(v),a=atan(v.y,v.x);
  float zero=.152,peak=1.325;
  float sweep=mix(zero+.099,peak-.072,clamp1((rpm-.955)/1.60));
  float pen=.006*hair+.003*stain;
  float rim=.277+pen;
  float outer=on(rim-r);
  if(r>.31)return col;
  col=mix(col,ink,on(rim+.015-r));
  col=mix(col,white,on(rim+.009-r));
  col=mix(col,red,outer);
  col=mix(col,black,on(rim-.026-r));
  col=mix(col,ink,on(rim-.035-r)*dotField(v,.96,.0067));
  float stepA=(a-zero)*6./(peak-zero);
  float major=on(.035-abs(fract(stepA+.5)-.5));
  float minor=on(.095-abs(fract(5.*stepA+.5)-.5));
  float hot=on(a-peak+.214);
  vec3 enamel=mix(white,red,hot);
  col=mix(col,enamel,inBand(.221-.026*major,.241,r)*max(major,minor)*inBand(-.05,6.05,stepA));
  col=mix(col,red,inBand(.197,.241,r)*inBand(4.925,6.081,stepA)*.68);
  col=mix(col,white,inBand(.254,.274,r)*inBand(.11,peak-.216,a)*on(a-sweep+.035));
  float shade=inBand(.078,.183,r)*inBand(.02,sweep,a)*dotField(v,.968,.0094);
  col=mix(col,red,shade);
  vec2 shaft=rotate2(sweep)*v;
  float width=.019-.065*shaft.x;
  col=mix(col,ink,on(width+.006-abs(shaft.y))*on(.289-shaft.x));
  col=mix(col,red,on(width-abs(shaft.y))*on(.278-shaft.x));
  col=mix(col,white,mark(shaft-vec2(.261,0.),.017));
  col=mix(col,white,arc(r,.092,.004));
  return col;
}
// The last strip of the windshield follows the eyes and opens into the
// diagonal divide. Three short wipes protected by the scroll shelves.
vec3 eyelid(vec3 col){
   float t=timeline-11.88;
   if(abs(t)>.39)return col;
   float shut=1.-smoothstep(.016,.39,abs(t));
   float edge=q.y-.509+.129*(q.x-.5)+.008*stain+.004*hair;
   float dist=abs(edge)-.68*(1.-shut);
   col=mix(col,red,on(dist+.036));
   col=mix(col,white,on(dist+.015));
   col=mix(col,ink,on(dist));
   // A registration mark remains on the final photographer's black.
   float centre=abs(t);
   col=mix(col,red,arc(edge,0.,.004)*inBand(.005,.19,centre));
   return col;
}
vec3 wheelCut(vec3 col){
   float t=timeline-19.34;
   if(abs(t)>.36)return col;
   float close=1.-smoothstep(.0,.35,abs(t));
   vec2 v=p-vec2(.065*aspect,.026);
   float rad=length(v);
   float theta=atan(v.y,v.x)/PI;
   float r=rad-(1.-close)*(.73+.55*aspect)+.24*close;
   float tooth=theta*54.-t*25.;
   col=mix(col,red,on(r+.139));
   col=mix(col,black,on(r+.083));
   col=mix(col,white,on(r+.073)*on(.18-triangle(tooth))*on(-r-.016));
   col=mix(col,white,arc(r,-.004,.006));
   col=mix(col,red,on(r-.023));
   col=mix(col,black,on(r-.159));
   col=mix(col,red,on(r-.159)*on(.16-triangle(tooth/9.))*on(t+.22)*on(.22-t));
   return col;
}
vec3 wipe(vec3 col,float pos,float size,float signDir) {
   float k=clamp1(.5+(timeline-pos)/size);
   if(k<=0.||k>=1.)return col;
   float v=(q.x-.5)*signDir+(q.y-.5)*.43;
   float u=v+(k-.5)*3.72;
   col=mix(col,black,on(1.12-abs(u)));
   col=mix(col,red,on(.92-abs(u)));
   col=mix(col,white,on(.178-abs(u+.718)));
   col=mix(col,black,inBand(-.88,-.598,u)*check(vec2(u+.879,q.y),.07));
   return col;
}
void main(){
  q=vec2(vUv.x,1.-vUv.y);
  p=(q-.5)*vec2(aspect,1.);
  aa=max(.00041,pixel.y*.658);
  vec2 pos=gl_FragCoord.xy/512.;
  vec3 inkMap=texture2D(paper,pos).rgb-.5;
  grain=inkMap.r;stain=inkMap.b;
  pulp=texture2D(paper,pos*.41).g-.5;
  hair=texture2D(paper,pos*vec2(.069,.156)).r-.5;
  vec3 col=sceneColor();
  if(freeView<.5){
    if(act==0){
      float away=smoothstep(2.88,3.89,head);
      if(aspect>.859&&away<1.){
        vec2 h=vec2(.406*aspect+.33*(1.-intro)+away*.33,.219-aim.y*.013+.059*away);
        col=rosette(col,h,min(.96,.601*aspect),-.35+head*.227+clockTime*.065+heat*.62);
      }
    }
    if(act==1)col=portrait(col);
    if(act==2)col=percussion(col);
    if(act==3)col=needles(col);
    col=eyelid(col);
    col=wipe(col,15.08,.55,-1.);
    col=wheelCut(col);

    if(act==0&&heat>0.){
      vec3 over=mix(black,red,dotField(p,1.-dot(col,vec3(.23,.63,.14)),.0063));
      float v=q.x+q.y*.22;
      float swipe=on(v-heat*1.54+.23)*on(heat*1.54-v-.08);
      col=mix(col,over,swipe*heat);
    }
    if(hit>0.)col+=vec3(1.,.814,.711)*hit;
  }
  // Faster scrubbing leaves a dry ink trail at the trim instead of hiding
  // the centre of the shot behind a navigation layer.
  float skid=smoothstep(1.32,6.8,abs(stopMotion));
  if(freeView<.5&&skid>.001){
     vec2 track=vec2(p.x*sign(stopMotion),p.y+.072*p.x);
     float mask=smoothstep(.251,.533,abs(track.y));
     float v=drag(track,132.,.56*timeline,.183)*skid*mask;
     col=mix(col,mix(white,red,step(0.,p.y)),v);
  }
  float textureWeight=(act==0||act==4)?1.:.68;
  col+=textureWeight*(.039*grain+.018*pulp+.013*hair+.011*stain);
  gl_FragColor=vec4(clamp(col,0.,1.),1.);
}
