import * as T from 'three'

// Tight, square-shouldered lettering. The split between D and L is the cut
// for the stacked portrait setting. No system or web fonts on the screen.
const letters=[
  [77,'M0 0H61L75 12V46L63 56 79 100H49L36 61H28V100H0ZM28 20V42H43L47 38V24L43 20Z'],
  [60,'M0 0H60V21H28V39H56V59H28V79H60V100H0Z'],
  [76,'M0 0H57L75 15V85L57 100H0ZM28 21V79H41L47 74V26L41 21Z'],
  [57,'M0 0H28V78H57V100H0Z'],
  [28,'M0 0H28V100H0Z'],
  [78,'M0 0H30L52 51 51 0H78V100H49L26 48 27 100H0Z'],
  [60,'M0 0H60V21H28V39H56V59H28V79H60V100H0Z']
]
const wrap=(canvas,repeat=false)=>{
 const t=new T.CanvasTexture(canvas)
 t.colorSpace=T.NoColorSpace
 t.anisotropy=2
 t.flipY=false
 if(repeat)t.wrapT=t.wrapS=T.RepeatWrapping
 return t
}
export function typePlate(){
 const c=document.createElement('canvas')
 c.width=3072;c.height=768
 const g=c.getContext('2d',{alpha:false})
 g.fillStyle='#000';g.fillRect(0,0,c.width,c.height)
 g.fillStyle='#fff'
 g.scale(c.width/468,c.height/102)
 g.translate(3,1)
 for(const [l,p] of letters){
    g.fill(new Path2D(p),'evenodd')
    g.translate(l+4,0)
 }
 return wrap(c)
}

export function paperPlate(){
 const canvas=document.createElement('canvas');canvas.width=canvas.height=512
 const ctx=canvas.getContext('2d',{alpha:false}),texture=ctx.createImageData(512,512)
 let seed=17171
 const rand=()=>{seed=Math.imul(seed,1664525)+1013904223|0;return (seed>>>0)/4294967296}
 for(let i=0;i<texture.data.length;i+=4){
    texture.data[i]=rand()*255;texture.data[i+1]=rand()*255
    texture.data[i+2]=rand()*255;texture.data[i+3]=255
 }
 ctx.putImageData(texture,0,0)
 // Sparse inclusions and scuffs in the ink.
 for(let i=0;i<798;i++){
   ctx.lineWidth=.4+rand()*1.2;ctx.strokeStyle=rand()<.47?'#2c243da7':'#eadcdcb0'
   const x=rand()*512,y=rand()*512
   ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+(rand()-.48)*8,y+rand()*.85);ctx.stroke()
 }
 return wrap(canvas,true)
}
