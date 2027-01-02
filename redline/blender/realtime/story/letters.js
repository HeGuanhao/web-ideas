// The marque is drawn on a 100-unit cap grid. Its counters and uprights
// are shared by the action titles. The rake belongs to the lockup in CSS.
const g={
 R:[70,'M0 100V0H42Q68 0 68 26V38Q68 54 55 60L71 100H45L32 64H24V100ZM24 20V45H35Q44 45 44 36V29Q44 20 35 20Z'],
 E:[53,'M0 0H53V21H24V39H49V59H24V79H53V100H0Z'],
 D:[68,'M0 0H36Q68 0 68 33V67Q68 100 36 100H0ZM24 21V79H33Q44 79 44 67V33Q44 21 33 21Z'],
 L:[51,'M0 0H24V79H51V100H0Z'],
 I:[24,'M0 0H24V100H0Z'],
 N:[70,'M0 100V0H23L49 56L48 0H70V100H47L21 44L22 100Z'],
 B:[67,'M0 100V0H39Q65 0 65 24V31Q65 44 54 49Q67 53 67 68V76Q67 100 41 100ZM24 20V40H34Q42 40 42 32V28Q42 20 34 20ZM24 59V80H35Q43 80 43 72V67Q43 59 35 59Z'],
 A:[73,'M0 100L20 0H53L73 100H48L46 84H27L24 100ZM30 65H43L36.5 23Z'],
 K:[72,'M0 0H24V38L44 0H70L46 43L72 100H45L30 65L24 75V100H0Z'],
 T:[66,'M0 0H66V21H45V100H21V21H0Z'],
 P:[67,'M0 0H40Q67 0 67 27V40Q67 67 40 67H24V100H0ZM24 20V47H34Q43 47 43 37V30Q43 20 34 20Z'],
 S:[66,'M0 67H23V71Q23 81 33 81Q42 81 42 74Q42 68 32 63L18 55Q1 45 1 29Q1 0 33 0Q65 0 65 29V33H42V29Q42 19 33 19Q25 19 25 26Q25 32 34 36L49 44Q66 54 66 72Q66 100 33 100Q0 100 0 71Z'],
 H:[69,'M0 0H24V38H45V0H69V100H45V59H24V100H0Z'],
 F:[53,'M0 0H53V21H24V41H49V62H24V100H0Z'],
 G:[68,'M44 35V32Q44 20 34 20Q24 20 24 33V68Q24 81 34 81Q45 81 45 69V61H33V43H68V100H53L51 92Q44 100 30 100Q0 100 0 68V33Q0 0 34 0Q68 0 68 32V35Z'],
 O:[69,'M0 33Q0 0 34.5 0Q69 0 69 33V67Q69 100 34.5 100Q0 100 0 67ZM24 33V67Q24 80 34.5 80Q45 80 45 67V33Q45 20 34.5 20Q24 20 24 33Z']
}
export function type(word){
 let x=0,ink=''
 for(const [i,c] of [...word].entries()){
   const pair=word.slice(i-1,i+1)
   x+=i?({TA:-10,EA:2,AK:3,RE:5}[pair]??4.8):0
   ink+='<path transform="translate('+x+')" d="'+g[c][1]+'"/>'
   x+=g[c][0]
 }
 return '<svg xmlns="http://www.w3.org/2000/svg" fill="currentColor" fill-rule="evenodd" width="100%" height="100%" viewBox="0 0 '+x+' 100" preserveAspectRatio="none" role="img" aria-label="'+word+'">'+ink+'</svg>'
}
export function typeset(){
 document.querySelectorAll('[data-type]').forEach(el=>el.innerHTML=type(el.dataset.type))
}
// A small, fixed plate of silver grains. No per-frame noise jobs or animation
// in the background. Light and dark parts of the print respond differently.
export function stock(){
 const tile=document.createElement('canvas')
 tile.width=tile.height=180
 const ctx=tile.getContext('2d'),p=ctx.createImageData(180,180)
 let s=27538
 for(let i=0;i<p.data.length;i+=4){
    s=(s*1664525+1013904223)>>>0
    p.data[i]=p.data[i+1]=p.data[i+2]=s>>>24
    p.data[i+3]=255
 }
 ctx.putImageData(p,0,0)
 document.querySelector('.dust').style.backgroundImage='url('+tile.toDataURL()+')'
}
