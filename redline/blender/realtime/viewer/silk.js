export function silver(stage,power=1){
 // A dedicated hair silk. The crease under the fringe stays dark while
 // the lifted fibres receive a cool edge and the opposite red bounce.
 for(const m of stage.materials){
   if(['roots','locks','flyaway','veil'].includes(m.name)){
     const base=m.name==='roots'
     m.color.multiplyScalar(1+(base?.165:.662)*power)
     m.roughness=.671-(base?.016:.157)*power
     m.userData.env=.42+(base?-.019:.185)*power
     if(!base)m.onBeforeCompile=program=>{
       program.fragmentShader=program.fragmentShader.replace('#include <opaque_fragment>',`
         float silk=pow(1.0-abs(dot(normal,normalize(vViewPosition))),2.75);
         vec3 panel=mix(vec3(.91,.69,.8),vec3(.9,.934,1.09),smoothstep(-.77,.56,normal.y));
         outgoingLight+=silk*${power.toFixed(3)}*(.735*diffuseColor.rgb+.119)*panel;
         #include <opaque_fragment>
       `)
     }
   }
 }
}
