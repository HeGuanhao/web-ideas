globalThis.RedlineDriver=function(S,root) {
  const {T,vec,group,box,oval,ring,tube,stick,patch,lathe,batch,series,surface,m}=S;
  const {PI,sin,cos,sqrt,max,abs}=Math;
  const {chrome,red,ink,black,ivory,glass}=m;
  const jacket=surface('Track jacket',0x211922,6), piping=surface('Jacket seam',0x463237,6);
  const skin=surface('Skin',0xf0b898,7), shade=surface('Cel shade',0xc07965,7);
  const hair=surface('Silver white',0xfffaf8,7),ash=surface('Silver undercut',0xd6c9cd,7);
  const driver=group(root,-.322,.762,.441,'Pilot');
  const torso=group(driver,0,0,0,'Jacket');
  lathe(torso,jacket,[[-.14,.149,.106],[-.016,.19,.121],[.092,.212,.138],[.15,.198,.135],[.192,.152,.107],[.223,.105,.101],[.232,.062,.069]]);
  oval(torso,ivory,0,.151,-.106,.069,.069,.018);
  stick(torso,skin,[0,.2,.026],[0,.365,-.008],.063,.053,19);
  lathe(torso,jacket,[[.195,.108,.118,0],[.268,.103,.112,.011],[.271,.09,.103,.013],[.249,.072,.08,.012]]);
  ring(torso,piping,0,.264,.011,.104,.004,'y');
  for(const s of [-1,1]){
    const arm=[[s*.125,.142,.024],[s*.193,.128,.018],[s*.221,.076,-.021],
      [s*.237,.027,-.076],[s*.232,.044,-.166],[s*.197,.124,-.287],[s*.161,.196,-.393]];
    tube(torso,jacket,arm,.058,20,false,12);
    oval(torso,jacket,s*.19,.132,.018,.068,.071,.083);
    for(let i=0;i<2;i++){
      const q=.028*i-.018;
      tube(torso,ivory,[[s*.081,.211,.015+q],[s*.145,.198,.014+q],[s*.195,.2,.016+q],
        [s*.235,.183,.012+q],[s*.269,.134,-.015+q],[s*.28,.083,-.043+q],[s*.29,.046,-.084+q]],.0085);
    }
    tube(torso,piping,arm.slice(1).map(([x,y,z])=>[x+s*.014,y+.023,z-.047]),.004);
    const glove=group(torso,s*.154,.212,-.415);
    glove.rotation.z=-s*.62;
    oval(glove,black,0,.012,0,.045,.053,.045);
    for(let i=-1.5;i<=1.5;i++)oval(glove,jacket,i*.016,.016,-.025,.013,.033,.028);
    oval(glove,black,-s*.026,-.005,.007,.019,.025,.028);
  }
  box(torso,red,-.097,.239,-.039,.008,.027,.054).rotation.y=.32;
  oval(torso,chrome,-.101,.241,-.05,.006,.008,.008);
  batch(torso);
  const head=globalThis.RedlinePortrait(S,driver);
  head.rotation.set(-.045,.235,-.053);
  return {driver,head};
};
