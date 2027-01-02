import {Vector3,Quaternion,Matrix4} from 'three'
import {bellows} from './bellows'
import {smooth as ease,clamp} from '../viewer/cuts'
const {sin,cos,PI,sqrt,abs,min,max}=Math
const V=(...args)=>new Vector3(...args),Q=()=>new Quaternion()
const X=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1)
const turn=(axis,angle)=>Q().setFromAxisAngle(axis,angle)
const pos=bone=>bone.getWorldPosition(V())
const rot=bone=>bone.getWorldQuaternion(Q())
const angle=(a,b)=>Q().setFromUnitVectors(a.clone().normalize(),b.clone().normalize())
function orientation(node,q){
 node.quaternion.copy(rot(node.parent).invert().multiply(q))
}
function rotate(node,axis,k){
 orientation(node,turn(axis,k).multiply(rot(node)))
}
function aim(bone,d){
 const q=rot(bone)
 orientation(bone,angle(Y.clone().applyQuaternion(q),d).multiply(q))
}
// Fixed-length analytical IK, pole expressed in world coordinates. The wrist
// orientation is independent of elbow swivel, the ankle independent of the knee.
function reach(first,target,pole,endQ){
 const middle=first.children[0],end=middle.children[0]
 const a=pos(first)
 const u=middle.position.length(),v=end.position.length()
 const vec=target.clone().sub(a)
 const len=vec.length(),d=Math.min(u+v-.000005,Math.max(Math.abs(u-v)+.000005,len))
 vec.normalize()
 const h=(u*u-v*v+d*d)/(2*d)
 const hint=pole.clone().sub(a)
 const z=hint.addScaledVector(vec,-vec.dot(hint)).normalize()
 const dir=vec.clone().multiplyScalar(h).addScaledVector(z,sqrt(max(0,u*u-h*h)))
 aim(first,dir)
 aim(middle,vec.multiplyScalar(d).sub(dir))
 orientation(end,endQ)
 return Math.abs(len-d)
}
const stationPivot=V(.086,.474,.061),knob=V(.062,.660,.088)
const gasPivot=V(-.212,.533,-.719),clutchPivot=V(-.447,.533,-.719)
const heelR=V(-.2375,.240,-.286),heelL=V(-.5374,.24,-.3284)
const W=V(0,.243527,.969893).normalize()
function rim(degrees){
 const a=degrees*PI/180
 const v=V(cos(a),W.z*sin(a),-W.y*sin(a))
 const u=V().crossVectors(v,W)
 return {hub:V(-.317,.9575,.01).addScaledVector(v,.19),u,v}
}
function frame(u,v){
 const x=u.clone().normalize(),z=V().crossVectors(x,v).normalize()
 return Q().setFromRotationMatrix(new Matrix4().makeBasis(x,V().crossVectors(z,x),z))
}
function actuators(groups){
 const flex=[]
 for(const item of groups.boot){
   const pos=item.geometry.attributes.position
   const bind=pos.array.slice(),mass=[]
   for(let j=0;j<pos.count;j++)mass.push(ease(.475,.539,pos.getY(j)))
   flex.push({pos,bind,mass,item})
 }
 let last=0
 const t=V()
 function set(name,axis,angle,pivot){
   const r=turn(axis,angle)
   for(const item of groups[name]){
     item.quaternion.copy(r)
     item.position.copy(pivot).applyQuaternion(r).negate().add(pivot)
   }
   return r
 }
 const centres=[[-.362,.7494,-.185],[-.163,.7494,-.185],[.048,.785,-.197],[.161,.785,-.197],[.275,.785,-.197]].map(p=>V(...p))
 const gauge=V(0,.114,.9935).normalize()
 return (gear,gas,clutch,revs,speed)=>{
   const r=set('stick',X,gear,stationPivot)
   set('throttle',X,gas,gasPivot);set('clutch',X,clutch,clutchPivot)
   for(const [i,swing] of [speed,revs,.011*revs,.043*revs,.012*revs].entries())set('dial'+i,gauge,-swing,centres[i])
   if(gear!==last){
     last=gear
     for(const {pos,bind,mass,item} of flex){
        for(let i=0;i<pos.count;i++){
          t.fromArray(bind,i*3)
          t.sub(stationPivot).applyAxisAngle(X,gear*mass[i]).add(stationPivot)
          pos.setXYZ(i,t.x,t.y,t.z)
        }
        pos.needsUpdate=true;item.geometry.computeVertexNormals()
     }
   }
   return knob.clone().sub(stationPivot).applyQuaternion(r).add(stationPivot)
 }
}
function plant(bone){
 return {target:pos(bone),q:rot(bone),pole:pos(bone.parent)}
}
function stroke(t,a,b,c,d){return ease(a,b,t)-ease(c,d,t)}
const right=rim(73),left=rim(137)
const wheelBasis=frame(right.u,right.v)
const leftBasis=frame(V(.15,.277,-.95),V(-.65,-.45,-.53))
const bindQ=b=>Q().setFromRotationMatrix(b.userData.bind)
const loose=V(-.235186,1.115745,.023452)
const Xrot=(p,q,theta)=>p.clone().sub(q).applyAxisAngle(X,theta).add(q)
function feet(n,gas,clutch,t){
 const shoe=plant(n.FootR)
 // Heel rolls against the floor while the fly-by lever swings from above.
 const press=gas/.164
 const angleR=-.183*press
 const targetR=Xrot(shoe.target,heelR,angleR)
 // Tangency of the high outsole to the rotating tread, in metres.
 targetR.z+=press*(.00385-.01012*press)
 targetR.y+=.00012*press
 const err=reach(n.ThighR,targetR,shoe.pole,turn(X,angleR).multiply(shoe.q))
 const l=stroke(t,16.12,17.06,18.86,19.97)
 if(l>0){
   const a=plant(n.FootL)
   const landing=sin(PI*l),k=clutch/.148
   const theta=-.218*l-.132*k
   const goal=Xrot(a.target,heelL,theta)
   goal.x+=.104*l;goal.y+=.039*landing+.0001*k
   goal.z+=.098*l+.047*landing-k*(.0153+.005*k)
   a.pole.x+=.051*l
   reach(n.ThighL,goal,a.pole,turn(X,theta).multiply(a.q))
 }
 return err
}
// Preserve bone lengths and the stitched seam positions. The calibrated
// wheel pose has two arcs about the rim. Lengthen the radius and unwrap
// each arc by the same surface distance to open the hand over the lever.
// A metacarpal stop keeps the wrist band and sleeve out of the fingers.
function fitGlove(meshes){
 const rows=[],arm=V(.409244,-.382511,.828374).normalize()
 const point=V(),axis=right.u,porta=V(-.705001,.824999,.287997),ulna=V(.026374,.111511,.993413)
 for(const mesh of meshes){
   if(!/^Driver_(glace|suede|wrist|welt|gusset|pin|brass|rib|seam|stitch|belt)/.test(mesh.name))continue
   const {position:p,normal,skinIndex,skinWeight}=mesh.geometry.attributes
   const ids=[]
   for(let i=0;i<p.count;i++){
     const d=point.fromBufferAttribute(p,i)
     if(d.x<-.561&&skinIndex&&d.z<.44){
       const reach=d.sub(porta).dot(ulna)
       if(reach>.013&&reach<.149){
         const forearm=ease(.013,.065,reach)
         skinIndex.setXYZW(i,7,6,0,0)
         skinWeight.setXYZW(i,1-forearm,forearm,0,0)
       }
       continue
     }
     if(d.x<-.364||d.y<.96||d.z>.208)continue
     const armD=d.sub(loose).dot(arm)
     // The sleeve terminates on the forearm. A long wrist blend used to
     // twist the rib cuff through the skin when the hand turned inwards.
     if(armD<.125&&armD>-.022&&skinIndex){
       const a=skinIndex.getX(i),b=skinIndex.getY(i)
       if((a===10||a===9)&&(b===10||b===9||skinWeight.getX(i)>.999)){
         const forearm=ease(.006,.05,armD)
         skinIndex.setXYZW(i,10,9,0,0)
         skinWeight.setXYZW(i,1-forearm,forearm,0,0)
       }
     }
     if(!/^Driver_(glace|suede|welt|gusset|pin|brass|stitch)/.test(mesh.name))continue
     d.fromBufferAttribute(p,i).sub(right.hub)
     const x=d.dot(axis),y=d.dot(right.v),z=d.dot(W)
     const grip=(1-ease(-.057,-.011,armD))*(1-ease(.043,.077,abs(x)))
     if(grip<1e-5)continue
     let theta=Math.atan2(-z,y)
     const gap=-.007+.017*ease(-.026,-.016,x)
     if(y<0){
       if(z<gap&&theta<0)theta+=2*PI
       if(z>=gap&&theta>0)theta-=2*PI
     }
     const radius=Math.hypot(z,y)
     const thumb=theta<0
     function unroll(open){
       const width=1-ease(.004,.055,abs(x))
       const gap=open?.036:.01365+.00958*width
       const angle=theta*.026/(.026+gap*(thumb?.43:1))
       const r=radius+gap
       const dy=r*cos(angle)-y-(open?.032:.021)
       const dz=-r*sin(angle)-z-.006
       const v=V().addScaledVector(right.v,dy*grip).addScaledVector(W,dz*grip)
       const N=V().fromBufferAttribute(normal,i)
       const n=N.clone().applyAxisAngle(axis,(theta-angle)*grip).sub(N)
       return [v,n]
     }
     const [o,m]=unroll(true),[f,k]=unroll(false)
     ids.push(i,p.getX(i),p.getY(i),p.getZ(i),o.x,o.y,o.z,f.x,f.y,f.z,
       normal.getX(i),normal.getY(i),normal.getZ(i),m.x,m.y,m.z,k.x,k.y,k.z)
   }
   if(ids.length)rows.push([p,normal,new Float32Array(ids)])
 }
 let prev=0,last=0
 return (free,on)=>{
   if(prev===free&&on===last)return
   prev=free;last=on
   for(const [p,n,b] of rows){
     for(let i=0;i<b.length;i+=19){
       const a=b[i]
       p.setXYZ(a,b[i+1]+b[i+4]*free+b[i+7]*on,b[i+2]+b[i+5]*free+b[i+8]*on,b[i+3]+b[i+6]*free+b[i+9]*on)
       n.setXYZ(a,b[i+10]+b[i+13]*free+b[i+16]*on,b[i+11]+b[i+14]*free+b[i+17]*on,b[i+12]+b[i+15]*free+b[i+18]*on)
     }
     p.needsUpdate=n.needsUpdate=true
   }
 }
}
function setLeft(n,s,w){
 const hub=left.hub.clone().addScaledVector(W,.07546).addScaledVector(left.v,.035).addScaledVector(left.u,-.026)
 const arc=sin(PI*w)
 const palm=ease(.001,.779,w),wrap=ease(.932,.9998,w)
 // The scapula advances as the elbow opens. Leave a little freedom so
 // neither the shoulder nor the metacarpals jump into a locked elbow.
 rotate(n.ClavicleL,Y,-.245*w)
 s.target.lerp(hub,w).add(V(-.016*arc,.122*arc,.026*arc)).addScaledVector(left.v,.021*stroke(w,.673,.906,.906,1))
 s.pole.lerp(V(-.614,.787,.299),w)
 const aimQ=frame(left.u,left.v.clone().multiplyScalar(.024).addScaledVector(W,-.97))
 const delta=aimQ.multiply(leftBasis.clone().invert())
 s.q.slerp(delta.multiply(bindQ(n.HandL)),palm)
 const err=reach(n.Upper_armL,s.target,s.pole,s.q)
 // Let the palm lead the transfer. It turns down only when the
 // forearm is level with the top of the wheel.
 const arcWeight=stroke(w,.01,.366,.513,.864)
 if(arcWeight>0){
   const line=pos(n.HandL).sub(pos(n.ForearmL)).normalize()
   const palm=V(-.05,-.037,-.048).applyQuaternion(bindQ(n.HandL).invert()).applyQuaternion(s.q)
   const follow=angle(palm,line)
   orientation(n.HandL,Q().slerp(follow,.681*arcWeight).multiply(s.q))
 }
 if(w>0)for(const [i,finger] of ['Little','Ring','Middle','Index'].entries()){
   const m=n[finger+'MCPL'],p=m.children[0],tip=p.children[0]
   const a=[.492,.746,.803,.591][i]
   for(const [joint,f,g] of [[m,-a,-sqrt(1-a*a)],[p,-.989,[-.056,.278,.372,.128][i]],[tip,-.598,.80]]){
     const v=left.v.clone().multiplyScalar(wrap*f-.185*(1-wrap)).addScaledVector(W,g*wrap+(-1)*(1-wrap)).normalize()
     const d=Y.clone().applyQuaternion(rot(joint))
     aim(joint,d.lerp(v,ease(.31,.937,w)))
   }
 }
 return err
}
function setRight(n,s,w,cap,gear){
 // Grip axis and hand are transported together from the approach to the detent.
 const target=turn(Y,-1.02).multiply(turn(X,-.576-.22*gear))
 const D=target.multiply(wheelBasis.clone().invert())
 const wrist=loose.clone().sub(right.hub).addScaledVector(right.v,.021).addScaledVector(W,.006).applyQuaternion(D).add(cap)
 const arc=sin(PI*w)
 const P=s.target.clone().lerp(wrist,w)
 P.y+=.101*arc;P.z+=.124*arc;P.x+=.041*arc
 s.pole.lerp(V(-.038,.834,.347),w)
 P.addScaledVector(right.v,.079*stroke(w,0,.126,.13,.445))
 P.x+=.0116*stroke(w,.858,.956,.956,1.)
 const grip=D.multiply(bindQ(n.HandR))
 s.q.slerp(grip,w)
 const err=reach(n.Upper_armR,P,s.pole,s.q)
 return {error:err,aim:P.toArray(),actual:pos(n.HandR).toArray()}
}
export function transmission(engine){
 const n=engine.names,mechanics=actuators(engine.station),fold=bellows(engine)
 const skeleton=n.Driver_glace.skeleton
 for(const b of [n.HandL,n.HandR])b.userData.bind=skeleton.boneInverses[skeleton.bones.indexOf(b)].clone().invert()
 const glove=fitGlove([...Object.values(n).filter(a=>a.isMesh),...(engine.faces||[])])
 function pose(state){
    const t=state.driveTime??state.t
    const leftWeight=stroke(t,14.93,16.27,19.54,21.16)
    const w=stroke(t,16.88,17.847,18.44,19.496)
    const cap=stroke(t,17.735,17.906,18.434,18.565)
    const opening=stroke(t,16.51,16.962,19.421,19.839)
    const select=ease(17.916,18.329,t)
    const gear=.364*select+.0127*stroke(t,18.226,18.322,18.331,18.459)
    const pedal=ease(18.643,19.008,t)
    const gas=.164*pedal
    const clutch=.148*stroke(t,17.09,17.68,18.27,18.91)
    const revs=2.72*ease(15.22,16.976,t)-1.765*ease(17.04,18.23,t)+1.6*pedal-.97*(state.blip||0)
    const knob=mechanics(gear,gas,clutch,revs,1.546*ease(18.92,22.578,t))
    fold(gas,clutch)
    glove(opening*(1-cap),cap)
    state.pedals={throttle:gas,clutch}
    state.gear={amount:gear,reach:w,cap:knob.toArray(),rpm:revs}
    if(t>=16.12)state.pedals.error=feet(n,gas,clutch,t)
    if(leftWeight>0||w>0||state.live){
      const l=hands?.left||plant(n.HandL),r=hands?.right||plant(n.HandR)
      if(leftWeight>0){
        rotate(n.Lumbar,X,-.123*w)
        rotate(n.Chest,X,-.094*w)
        rotate(n.Chest,Y,.205*w)
        rotate(n.ClavicleR,Z,-.188*w)
        rotate(n.ClavicleR,Y,.155*w)
        rotate(n.Neck,X,.129*w)
      }
      state.gear.leftError=setLeft(n,l,leftWeight)
      state.gear.right=setRight(n,r,w,knob,gear)
    }
    hands=null
 }
 let hands
 pose.pin=()=>{hands={left:plant(n.HandL),right:plant(n.HandR)}}
 return pose
}
