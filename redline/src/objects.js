globalThis.RedlineObjects=(S,scene,renderer)=>{
  const root=S.group(scene,0,0,0,'Suspended objects');
  return {root,resize(){},update(){},finish(){}};
};
