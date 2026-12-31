// Two-handed v4 study for the reference-only exporter.
globalThis.RedlineReferenceTrim=function(S,body){
  const {group,box,oval,stick,tube,ring,series,m}=S;
  const {sin,cos,PI}=Math,tau=2*PI;
  const {hide,alloy,black,ink,chrome,ivory,red,wood}=m;
  // Interior. The seats sit below the tops of the doors.
  box(body,black,0,.54,.312,1.358,.25,1.43);
  box(body,black,0,.744,.964,1.38,.16,.112);
  for(const s of [-1,1]){
    box(body,black,s*.641,.72,.344,.076,.157,1.39);
    const seat=group(body,s*.322,.739,.747);
    seat.rotation.x=.2;
    oval(seat,hide,0,0,0,.301,.29,.121,32);
    for(let j=-3;j<=3;j++)oval(seat,hide,j*.068,.055,-.073,.04,.212-.006*j*j,.053);
    for(const j of [-1,1])oval(seat,hide,j*.241,0,-.034,.062,.211,.086);
    tube(seat,black,series(38,t=>[.291*cos(PI*t),.283*sin(PI*t),-.026]),.008);
  }
  oval(body,black,0,.771,-.226,.712,.122,.214,28);
  for(const [x,r] of [[-.48,.048],[-.32,.057],[-.16,.048],[.03,.031],[.13,.031],[.23,.031]]){
    ring(body,chrome,x,.805,-.017,r,.005);
    oval(body,ink,x,.805,-.017,r,r,.008);
    stick(body,ivory,[x,.805,-.007],[x-.7*r,.805+.43*r,-.007],.0026);
  }
  stick(body,black,[-.322,.758,-.162],[-.322,.888,.074],.031);
  const steering=group(body,-.322,.88,.067);
  steering.rotation.x=-.401;
  ring(steering,wood,0,0,0,.19,.015);
  ring(steering,alloy,0,0,0,.188,.005);
  for(let j=0;j<3;j++){
    const a=j*tau/3-PI/2;
    stick(steering,alloy,[0,0,.033],[.19*cos(a),.19*sin(a),0],.017,.009);
  }
  oval(steering,chrome,0,0,.031,.044,.044,.022);
  oval(steering,red,0,0,.052,.023,.023,.005);
};
