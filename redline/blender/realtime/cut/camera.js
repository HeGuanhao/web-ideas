// One take in seconds. All in-car inserts share the same B2 motion, 30 samples/s.
import {smooth as s,clamp,mix,lens} from '../viewer/cuts'
const {min,max,sin,cos,hypot,PI,exp,pow}=Math
export const length=28
export const shots=[1.94,4.5,6.04,7.25,9.49,11.35,13.41,15.68,16.98,18.02,18.96,19.86,21.17,23.52,25.03,27.99]
const pose=(position,target,fov,dx=0,dy=0,roll=0,zoom=1)=>({position,target,fov,dx,dy,roll,zoom})
const vary=(d,dx=0,dy=0,roll=0,zoom=1)=>({...d,position:[...d.position],target:[...d.target],dx,dy,roll,zoom})
const windowed=(a,b,c,d,t)=>s(a,b,t)*(1-s(c,d,t))
export const hitAt=5.68
export const drumming=[163,167,173,178,196,202,207,213]
const fingers=['Little','Ring','Middle','Index','Middle','Ring','Middle','Index']
const rightFrame=pose([.344,1.271,.206],[-.247,1.115,-.011],18.13,.004,.002,-.123)
const gauge=pose([.156,1.063,.342],[.12,.762,-.183],25.63,.025,.03,.038)
const lever=pose([.413,.955,.419],[.069,.606,.094],28.2,.022,.072,-.152)
const field=(a,desktop,mobile)=>mix(mobile,desktop,s(.73,1.49,a))
const squeeze=(a,ideal,top=2.15)=>max(1,min(top,ideal/a))
function moveCamera(d,rx,ry,offset){
  const a=d.position,b=d.target,dx=a[0]-b[0],dy=a[1]-b[1],dz=a[2]-b[2]
  const k=hypot(dx,dz)
  const angle=Math.atan2(dx,dz)+rx
  const phi=Math.atan2(dy,k)+ry
  const r=hypot(k,dy)*offset
  return {...d,position:[b[0]+r*cos(phi)*sin(angle),b[1]+r*sin(phi),b[2]+r*cos(phi)*cos(angle)]}
}
function effect(t,birth,duration,k=0){
  return birth>0&&t>=birth?s(0,.19,(t-birth)/duration)*(1-s(.51+k,1,(t-birth)/duration)):0
}
export function plan(cams,state){
  const {t,a,seconds,x,y,kick=0,pointer=[.49,.54],hold=false,calm=false,body=0,crack=-1,
     handTime=-1,selected=-1,arm=0,portraitTime=-1,free=false,velocity=0}=state
  const thin=a<.86, fit=(lo,hi)=>field(a,lo,hi)
  const rhythm=calm?0:sin(.89*seconds)
  const edge=calm?0:sin(1.32*seconds+.6)
  const intro=t>26.56?1.8:t
  let d
  const reveal=t>26.56?1:1-.42*windowed(.0,.31,.36,1.03,t)
  const r={cue:'poster',frame:131,sweep:.31*x+rhythm*.083,time:seconds,exposure:.715,grain:.014,move:0,ground:true,
    panel:0,glow:0,burst:0,flash:0,t,phase:intro,clock:seconds,px:x,py:y,reveal,vel:velocity,spoke:0,
    ease:0,hits:-1,dash:0,point:[pointer[0],1-pointer[1]],free,arm,action:0}
  let jolt=0
  // The impact belongs to the lens. A tap can relocate and replay the fracture.
  if((t>=hitAt&&t<7.72)||crack>=0){
    const delta=crack>=0?crack:t-hitAt
    jolt=sin(delta*76)*exp(-delta*8)
    r.hits=delta<0?-1:delta<.51?.001+s(.0,.31,delta)*.03+.012*delta:.03712+.203*s(.51,1.95,delta)
    if(delta>=1.95)r.hits=-1
    r.flash=.53*exp(-delta*10)
  }
  const glance=effect(seconds,portraitTime,1.8)
  // The push into the roadster avoids the straight interpolation through its bonnet.
  if(t<6.55||t>=26.56){
    r.panel=0
    const short=clamp(intro/1.28),enter=1-pow(1-short,3)
    const rush=s(2.55,5.79,intro),dolly=s(3.94,5.79,intro),kickback=s(5.68,5.98,intro)
    const slide=s(5.92,6.8,intro)
    const p=s(0,3,intro)
    const z=1.019+.009*rhythm-.032*p
    const wide=s(.83,1.68,a)
    const depart=1-enter
    const base=pose([-6.94-.49*p+depart*1.52,1.77+.26*p+.07*rhythm,-5.81+.68*p-1.21*depart],
        [.067,.609,-.145],20.67,fit(.009,-.019)-depart*fit(.129,.107),fit(.089,.119)-.031*depart,.032+.014*p,
        (.958+.16*depart)*z*squeeze(a,fit(1.69,1.51),6.1))
    if(a<1.43){
      base.position[0]+=1.62*(1-wide)
      base.position[1]+=(1-wide)*.26
      base.position[2]-=2.04*(1-wide)
    }
    const middle=pose([-3.73, .88, -5.93],[.115,.645,-.643],21.4,-.014,.021,-.069,squeeze(a,1.58,3.5))
    const close=pose([-.365+.39*dolly-1.49*slide,.97-.235*dolly+.421*slide,-4.49-.39*kickback+slide*.69],
       [.092,.631,-1.87],22.64,.008,.014-.007*dolly,-.078+.059*kickback+.127*slide,squeeze(a,1.594,2.28))
    d=lens(lens(base,middle,s(2.6,4.78,intro)),close,dolly)
    d.zoom*=1-kick*.038-.052*slide+.04*jolt
    r.move=1.81*enter+rush*4.23+2.26*dolly+.48*slide
    r.sweep+=-.65+.77*p+.68*rush
    r.frame=hold?body:131+103*s(1.96,5.61,intro)
    r.cue=intro>4.34?'burst':'poster'
    r.exposure=.684+.067*rush
    r.beam=1.26+1.18*rush+kick*5.2
    r.glow=.25+.361*rush+kick
    r.burst=rush
    r.spoke=rush*6+intro*.16
    r.action=kick
  }else if(t<11.88){
    r.cue='look';r.ground=false;r.panel=1
    const slide=s(6.55,9.77,t),drift=s(6.55,8.74,t),eyes=s(10.01,11.02,t)
    const tight=max(eyes,glance)
    const open=vary(cams.focus,fit(-.069,.063),fit(.053,-.041),-.04,fit(1.028,1.64))
    const cover=vary(cams.actor,fit(-.163,-.019),fit(.049,-.019),.036,fit(.923,1.335))
    const iris=vary(cams.irises,fit(-.008,.021),fit(.014,.058),.061,fit(1.055,2.21))
    d=lens(lens(open,cover,drift*.48+slide*.52),iris,tight)
    d.position[0]+=.03*slide+.011*rhythm
    d.position[2]-=.047*slide
    d.zoom*=1.-.09*s(11.03,11.9,t)
    r.frame=78+82*s(6.68,10.87,t)+7*s(10.87,11.9,t)
    if(hold)r.frame=body
    if(glance>0)r.frame=mix(r.frame,142+max(0,seconds-portraitTime)*23,glance)
    r.sweep+=-.58+.937*drift-.25*tight
    r.lowKey=.452+eyes*.08
    r.lightBand=.098+.073*x-.024*y-.073* tight+.157*(drift-1)+edge*.037
    r.exposure=.997+.027*slide+.085*glance
    r.focus=hypot(...d.position.map((p,i)=>p-[-.366,1.299,.539][i]))
    r.range=1.87-1.59*drift+.074*eyes
    r.ease=drift;r.burst=tight
    r.action=windowed(7.34,8.47,10.1,10.89,t)*(1.-glance)
  }else if(t<15.08){
    r.cue='hand';r.panel=2;r.ground=false
    const now=s(11.97,14.96,t)
    const base=vary(cams.knock,.006,-.025,.079,thin?1.22:1.041)
    d=moveCamera(base,.609+now*.493,.236+now*.144,1.11-now*.095)
    d.zoom*=thin?max(1,.577/a):squeeze(a,1.67,1.66)
    const second=moveCamera(rightFrame,.04-now*.034,.024-now*.035,1.01+now*.127)
    second.zoom=thin?1.23*squeeze(a,.583,1.55):1.215*squeeze(a,1.61,1.66)
    const anim=handTime>0?seconds-handTime:t-12.02
    const v=hold&&handTime<0?153+((body-61)%79):max(150,min(232,150+30*anim))
    r.frame=v
    const beat=drumming.map(f=>exp(-pow((v-f-.2)/1.33,2)))
    r.glow=max(...beat)
    r.spoke=beat.indexOf(r.glow)
    // Animated frame numbers are shared with the locked B2 contact sheet.
    const landed=drumming.findLastIndex(f=>v>=f)
    if(landed>=0&&v-drumming[landed]<4.01){
      r.finger=fingers[landed]
      r.after=(v-drumming[landed])/4.01
    }
    const split=fit(.577,.533)+.057*sin(now*PI*1.4)-.052*x+.083*arm
    r.duo={top:thin,at:split,shot:second}
    r.exposure=1.137+.065*r.glow
    r.sweep+=.516-.88*now
    r.lowKey=.218;r.lightBand=-.026+.085*sin(now*PI*3.)
    r.burst=now
  }else if(t<19.34){
    r.cue='cabin';r.panel=3;r.ground=false
    r.frame=hold?body:225+23*s(15.08,19.34,t)
    const auto=t<16.54?0:t<17.39?1:t<18.56?2:3
    const pick=selected>=0?selected:auto
    const start=[15.08,16.54,17.39,18.56],end=[16.54,17.39,18.56,19.34]
    const u=selected>=0?.5:s(start[pick]-.11,end[pick]+.079,t)
    const dashboard=vary(cams.controls,.027,-.008,-.069+.065*u,fit(1.089,1.54))
    d=[dashboard,{...gauge,zoom:fit(1.08,1.7)},{...lever,zoom:fit(1.02,1.68)},vary(cams.pedals,.003,.024,.018,fit(.958,2.19))][pick]
    d=moveCamera(d,(u-.5)*[.275,.173,-.237,-.085][pick],(u-.5)*.078,1.098-u*.167-kick*.042)
    r.lowKey=[.22,.31,.344,.12][pick]
    r.lightBand=-.163+.235*u+.069*x
    r.sweep+=-1.02+u*1.56
    r.dash=pick;r.burst=u;r.action=kick
    r.exposure=[.960,1.051,.916,1.081][pick]
    r.range=[1.,.275,.237,0][pick]
    r.focus=[1.39,.628,.554,.42][pick]

  }else{
    r.panel=4
    const centre=[-.725,.311,-1.413]
    const roll=s(19.34,21.69,t),wide=s(20.11,21.94,t)
    const reveal=s(21.75,23.58,t)
    const launch=s(23.06,26.57,t),distance=pow(max(0,(t-23.62)/2.98),2.35)
    const wheel=pose([-2.47,.53,-2.09],centre,26.53,fit(-.092,.034),.008,-.19,fit(1.,2.1))
    const side=pose([-8.4,1.36,-.34],[.105,.641,-.049],20.75,.011,.026,.054,squeeze(a,1.82,6.))
    const tail=pose([-5.98,1.55,6.72],[.119,.627,.18],19.76,.055,.039,-.043,squeeze(a,1.74,4.5))
    d=lens(lens(wheel,side,wide),tail,reveal)
    const fadeout=s(23.78,25.63,t)
    d=lens(d,pose([-.62,.622,7.71],[.1,.605,-3.72],15.56,-.017,.038,.013,fit(1,1.38)),launch)
    d.target[2]=mix(d.target[2],-.26-43.96*distance,fadeout)
    d.dx=mix(d.dx,0.,fadeout)
    d.zoom*=1.-.045*kick
    r.cue='exit';r.frame=hold?body:145+100*s(20.88,25.53,t)
    r.exposure=.803+.168*launch+.075*kick
    r.sweep+=-.892+roll*1.156-reveal*.87-.743*launch
    r.dz=-46*distance
    r.stop=.81+3.98*s(21.7,23.67,t)+3.86*kick
    r.glow=s(22.11,23.61,t)*(1-s(25.74,26.44,t))
    r.burst=launch;r.action=kick
    r.move=7.18+(t-19.34)*4.47+46*distance
    r.spoke=roll
    r.ease=reveal
  }
  d.roll=(d.roll||0)+jolt*.036+(calm?0:y*.009)
  d=moveCamera(d,(x+.126*rhythm)*(r.panel===0?.098:r.panel===4?.071:r.panel===1?.042:.038),(-y+.129*edge)*(r.panel===0?.049:.034),1)
  if(r.panel===0)d.dy+=.017*jolt
  if(thin&&r.panel===0)r.glow*=.76
  // Brief inertia on fast manual scrubs, with a firm stop when held still.
  if(!free&&!calm){
    const push=Math.sign(velocity)*Math.tanh(max(0,Math.abs(velocity)-1.14)*.174)
    d.roll+=push*(thin?.008:.025)
    d.zoom*=1-.037*Math.abs(push)
  }
  r.shot=d
  return r
}
