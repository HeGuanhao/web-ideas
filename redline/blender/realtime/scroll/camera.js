// Reversible photographic coordinates. Only the pose layer has a live clock.
import {smooth as s,clamp,mix,lens} from '../viewer/cuts'
const {min,max,sin,cos,hypot,PI,exp,pow}=Math
const pose=(position,target,fov,dx=0,dy=0,roll=0,zoom=1)=>({position,target,fov,dx,dy,roll,zoom})
const vary=(d,dx=0,dy=0,roll=0,zoom=1)=>({...d,position:[...d.position],target:[...d.target],dx,dy,roll,zoom})
const windowed=(a,b,c,d,t)=>s(a,b,t)*(1-s(c,d,t))
export const hitAt=5.68
export const imprint=6.029
export const drumming=[163,167,173,178,196,202,207,213]
const fingers=['Little','Ring','Middle','Index','Middle','Ring','Middle','Index']
const rightFrame=pose([.344,1.271,.206],[-.247,1.115,-.011],18.13,.004,.002,-.123)
const wheel=pose([.13,1.336,.566],[-.32,1.027,.042],33.3)
const gauge=pose([.145,.971,.267],[-.063,.752,-.184],22.03,-.004,-.01,.078)
const lever=pose([.452,.947,.412],[.053,.594,.094],27.83,.002,.061,-.115)
const heel=pose([-.378,.38,-.4],[-.247,.323,-.514],59,-.018,.013,-.137)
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
export function plan(cams,state){
  const {t,a,x,y,kick=0,pointer=[.485,.528],calm=false,arm=0,free=false,velocity=0,tap=-1}=state
  const seconds=t
  const thin=a<.86, fit=(lo,hi)=>field(a,lo,hi)
  const rhythm=calm?0:sin(.89*seconds)
  const edge=calm?0:sin(1.32*seconds+.6)
  const intro=t,reveal=1
  let d
  const r={cue:'poster',frame:131,sweep:.31*x+rhythm*.083,time:seconds,exposure:.715,grain:.014,move:0,ground:true,
    panel:0,glow:0,burst:0,flash:0,t,phase:intro,clock:seconds,px:x,py:y,reveal,vel:velocity,spoke:0,
    ease:0,hits:-1,dash:0,point:[pointer[0],1-pointer[1]],free,arm,action:0}
  let jolt=0
  if(t>=hitAt&&t<7.72){
    const delta=t-hitAt
    jolt=calm?0:sin(delta*47)*exp(-delta*7.1)
    r.hits=delta
    r.flash=(calm?.06:.33)*exp(-delta*10)
  }
  // The push into the roadster avoids the straight interpolation through its bonnet.
  if(t<=imprint){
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
    r.frame=131+115*s(1.96,5.61,intro)
    r.cue=intro>4.34?'burst':'poster'
    const dark=s(5.23,5.87,t)
    r.exposure=.684+.067*rush-.217*dark
    r.beam=1.26+1.18*rush+kick*5.2-1.63*dark
    r.glow=.25+.361*rush+kick-.516*dark
    r.burst=rush
    r.spoke=rush*6+intro*.16
    r.action=kick
  }else if(t<11.88){
    r.cue='look';r.ground=false;r.panel=1
    const slide=s(6.03,9.77,t),drift=s(6.11,8.74,t),eyes=s(10.01,11.02,t)
    const tight=eyes
    const open=vary(cams.focus,fit(-.069,.063),fit(.053,-.041),-.04,fit(1.028,1.64))
    const cover=vary(cams.actor,fit(-.163,-.019),fit(.049,-.019),.036,fit(.923,1.335))
    const iris=vary(cams.irises,fit(-.008,.021),fit(.014,.058),.061,fit(1.055,2.48))
    d=lens(lens(open,cover,drift*.48+slide*.52),iris,tight)
    d.position[0]+=.03*slide+.011*rhythm
    d.position[2]-=.047*slide
    d.zoom*=1.-.09*s(11.03,11.9,t)
    r.frame=78+53*s(6.76,9.51,t)+20*s(9.77,11.89,t)
    r.sweep+=-.58+.937*drift-.25*tight
    r.lowKey=.452+eyes*.08
    r.lightBand=.098+.073*x-.024*y-.073* tight+.157*(drift-1)+edge*.037
    r.exposure=.997+.027*slide
    r.focus=hypot(...d.position.map((p,i)=>p-[-.366,1.299,.539][i]))
    r.range=1.87-1.59*drift+.074*eyes
    r.ease=drift;r.burst=tight
    r.action=windowed(7.34,8.47,10.1,10.89,t)
  }else if(t<15.08){
    r.cue='hand';r.panel=2;r.ground=false
    const now=s(11.97,14.96,t)
    const base=vary(cams.knock,.006,-.025,.079,thin?1.22:1.041)
    d=moveCamera(base,.609+now*.493,.236+now*.144,1.11-now*.095)
    d.zoom*=thin?max(1,.577/a):squeeze(a,1.67,1.66)
    const second=moveCamera(rightFrame,.04-now*.034,.024-now*.035,1.01+now*.127)
    second.zoom=thin?1.23*squeeze(a,.583,1.55):1.215*squeeze(a,1.61,1.66)
    const f=150+80*s(11.865,15.128,t)
    // In-camera taps can be replayed locally. Return to the same hand pose.
    const beatWindow=windowed(0,.183,2.265,2.78,tap)
    const v=mix(f,Math.min(220,153+30*tap),beatWindow)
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
    r.frame=230+18*s(15.08,19.34,t)
    const pick=t<17.199?0:t<17.49?1:t<18.56?2:3
    const start=[15.08,17.199,17.49,18.56],end=[17.199,17.49,18.56,19.34]
    const u=s(start[pick]-.11,end[pick]+.079,t)
    const portrait=1-s(.47,1.,a)
    const dashboard=vary(wheel,fit(.034,.0)+portrait*u*.075,fit(-.032,-.017),.013+.078*u,fit(1.01,1.705))
    const counter={...gauge,target:[gauge.target[0]-.096*portrait,gauge.target[1],gauge.target[2]],zoom:fit(1.08,1.872)}
    const stick={...lever,dx:.002-portrait*(.018+.115*u),zoom:fit(1.02,1.942)}
    d=[dashboard,counter,stick,{...heel,zoom:fit(1.,1.63)}][pick]
    d.zoom*=max(1,.455/a)
    d=moveCamera(d,(u-.5)*[-.485,.173,-.237,.037][pick],(u-.5)*(pick===3?.018:.078),1.011+(pick===3?.031:.112)*(.5-u)-kick*.029)
    r.lowKey=[.22,.27,.273,.169][pick]
    r.lightBand=-.163+.235*u+.069*x
    r.sweep+=-1.02+u*1.56
    r.dash=pick;r.burst=u;r.action=kick
    r.exposure=[.960,1.051,.916,1.049][pick]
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
    r.cue='exit';r.frame=248-4*s(20.88,25.53,t)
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
  // Velocity is for the print streaks only. Never nudge a frozen camera.
  r.shot=d
  return r
}
