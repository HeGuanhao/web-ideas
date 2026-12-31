// Convex cells of the breakaway pane. Coordinates are metres. The pane is
// chipped at two headlamp contacts and along the leading edge of the bumper.
// One deterministic construction is shared by the film and the QA tool.
globalThis.RedlineFracture=function(T){
  'use strict';
  const {min,max,abs,hypot,sin,cos,sqrt,PI,exp}=Math;
  let seed=673749;
  const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
  const range=(a,b)=>a+(b-a)*rand();
  const half=2.462,top=2.56,bottom=.009,hit=.276,travel=5.73;
  const pane=(1.-hit)*travel-2.329;
  const p0=[-half,bottom],p1=[half,bottom],p2=[half,top],p3=[-half,top];
  const seeds=[];
  function seedAt(x,y){
    if(abs(x)>half-.004||y<bottom+.006||y>top-.005)return;
    if(seeds.every(s=>hypot(x-s[0],y-s[1])>.016))seeds.push([x,y]);
  }
  // Offset fracture rings build fine wedges in the crush zone and broad
  // plates near the free edges instead of a uniform confetti pattern.
  for(const cx of [-.586,.577]){
    const phase=rand();
    seedAt(cx,.55);
    for(const [n,r] of [[7,.064],[13,.164],[17,.312],[19,.534],[18,.783]]){
      for(let i=0;i<n;i++){
        const a=(i+phase+range(-.24,.24))*PI*2/n,d=r*range(.796,1.16);
        seedAt(cx+cos(a)*d,.55+sin(a)*d*1.13);
      }
    }
  }
  for(let i=0;i<32;i++)seedAt(range(-.52,.52),range(.183,.58));
  for(let i=0;i<113;i++){
    const x=range(-half,half),y=range(bottom,top);
    if(hypot(abs(x)-.57,y-.55)>.72)seedAt(x,y);
  }
  function clip(poly,a,b,mid){
    const out=[];
    let x=poly[poly.length-1],u=x[0]*a+x[1]*b-mid;
    for(const y of poly){
      const v=y[0]*a+y[1]*b-mid;
      if((u>0)!==(v>0)){
        const t=u/(u-v);
        out.push([x[0]+t*(y[0]-x[0]),x[1]+t*(y[1]-x[1])]);
      }
      if(v<=0)out.push(y);
      x=y;u=v;
    }
    return out;
  }
  function cell(seed){
    let path=[p0,p1,p2,p3];
    for(const r of seeds){
      if(seed===r)continue;
      const a=r[0]-seed[0],b=r[1]-seed[1];
      path=clip(path,a,b,.5*((seed[0]+r[0])*a+(seed[1]+r[1])*b));
    }
    return path;
  }
  function areaOf(loop){
    let sum=0;
    for(let k=0;k<loop.length;k++){
      const a=loop[k],b=loop[(k+1)%loop.length];
      sum+=a[0]*b[1]-b[0]*a[1];
    }
    return sum*.5;
  }
  // Long radial faults intersect the shorter cell boundaries. A fault passes
  // through adjacent cells until another fault or the outer rail stops it.
  function radialCuts(){
    let plates=seeds.map(cell);
    for(const cx of [-.586,.577]){
      const cy=.55,sign=Math.sign(cx);
      const count=35;
      for(let ray=0;ray<count;ray++){
        const theta=(ray+range(.09,.907))*(PI*2/count);
        const dx=cos(theta),dy=sin(theta),threshold=dy*cx-dx*cy;
        const reach=range(.31,1.15);
        const next=[];
        for(const path of plates){
          let centreX=0,centreY=0;
          for(const p of path){centreX+=p[0];centreY+=p[1]}
          centreX/=path.length;centreY/=path.length;
          if((centreX-cx)*dx+(centreY-cy)*dy<0||centreX*sign<-.185||centreY>top*reach+.57){
            next.push(path);continue;
          }
          const a=clip(path,dy,-dx,threshold);
          const b=clip(path,-dy,dx,-threshold);
          if(areaOf(a)>.00038&&areaOf(b)>.00038)next.push(a,b);else next.push(path);
        }
        plates=next;
      }
    }
    // Break up the large peripheral panels into narrower, asymmetric facets.
    for(let j=0;j<3;j++){
      const next=[];
      for(const path of plates){
        const area=areaOf(path);
        if(area<.025*range(.86,1.88)){next.push(path);continue}
        const i=Math.floor(rand()*path.length),a=path[i],k=(i+Math.floor(path.length/2))%path.length;
        const u=range(.31,.66),b=path[k],c=path[(k+1)%path.length];
        const dx=a[0]-b[0]*(1-u)-c[0]*u,dy=a[1]-b[1]*(1-u)-c[1]*u;
        const mid=dy*a[0]-dx*a[1];
        const left=clip(path,dy,-dx,mid),right=clip(path,-dy,dx,-mid);
        if(areaOf(left)>.0011&&areaOf(right)>.0011)next.push(left,right);
        else next.push(path);
      }
      plates=next;
    }
    return plates;
  }
  const points=[],normals=[],rim=[],centres=[],launch=[],spin=[];
  const cells=[],footprint=[];
  function initial(x,y,chip=false){
    const dx=abs(x)-.57,dy=y-.566;
    const d=min(hypot(dx,dy),hypot(x*.79,y-.303)+.12);
    const delay=.013+d*range(.017,.024)+range(.0,.012);
    const impulse=exp(-.7*d);
    const side=x<0?-1:1;
    const vx=side*(range(1.09,4.27)+.57*impulse)+range(-1.22,1.3);
    const vy=range(-.34,2.83)+1.13*dy+(chip?range(-.9,2.33):.84*impulse);
    // Propagate most of the front fragments out ahead of the bonnet.
    const vz=-(range(1.78,5.2)+impulse*4.92+(chip?rand()*4.6:.18));
    const axis=new T.Vector3(range(-1,1),range(-1,1),range(-.74,.74)).normalize();
    const omega=range(4.14,16.4)*(chip?2.15:.9)*(.65+.77*impulse);
    return {origin:[x,y,pane],velocity:[vx,vy,vz,delay],axis:[...axis.toArray(),omega]};
  }
  // Art-directed initial impulses on the left edge of this seeded cut (m/s).
  // At the suspended take the glasses and eyes stay readable throughout the
  // desktop parallax arc. After release the flight is independent of the lens.
  const edgeCues=new Map([
    [604,[-0.24,0.48,0.32]],[606,[-0.16,-0.86,0.32]],[608,[-0.44,-0.3,0.88]],
    [611,[-0.08,0.7,0.04]],[612,[-0.56,0.8,0.52]],[613,[-0.16,1.54,0.16]],
    [614,[-0.76,0.6,0.56]],[615,[-0.08,-1.22,0.04]],[616,[0,1.26,0.28]],
    [617,[0.28,0.44,-0.12]],[618,[0.6,0.08,-0.36]],[619,[0.24,0.72,-0.12]],
    [620,[-0.44,-0.78,0.44]],[621,[0.12,0.22,-0.08]],[684,[-0.08,-0.8,0.08]],
    [686,[-0.4,0.56,0.56]],[759,[0.56,-1.28,-0.44]],[764,[0.16,0.06,-0.08]],
    [876,[0.6,-1.36,-0.72]],[877,[0.44,-1.22,-0.44]],[947,[0.68,-0.54,-0.48]],
    [948,[1.08,0.32,-0.72]],[1007,[-0.08,0.7,0.04]]
  ]);
  let areaSum=0;
  for(const raw of radialCuts()){
    // Several radial splits meet at each impact. Remove coincident corners
    // after clipping, so collision supports and bevel edges agree one-to-one.
    const path=raw.filter(([x,y],i)=>{
      const next=raw[(i+1)%raw.length];
      return hypot(next[0]-x,next[1]-y)>1e-8;
    });
    const n=path.length;
    let x=0,y=0,area=0;
    for(let i=0;i<n;i++){
      const p=path[i],q=path[(i+1)%n];
      const w=p[0]*q[1]-p[1]*q[0];
      area+=w;x+=(p[0]+q[0])*w;y+=(p[1]+q[1])*w;
    }
    if(area<=1e-9)continue;
    x/=area*3;y/=area*3;area*=.5;
    areaSum+=area;
    const piece=initial(x,y);
    const id=cells.length,cue=edgeCues.get(id);
    if(cue)for(let k=0;k<3;k++)piece.velocity[k]+=cue[k];
    const outline=path.map(p=>[p[0]-x,p[1]-y]);
    const radius=max(...outline.map(p=>hypot(...p)));
    cells.push({x,y,area,outline,radius,...piece});
    const size=sqrt(area),thick=.00288;
    const shoulder=1.-min(.08,.0033/size);
    function vertex(p,scale,z,normal,r){
      points.push((p[0]-x)*scale,(p[1]-y)*scale,z);
      normals.push(...normal);rim.push(r);
      footprint.push(id,n,radius);
      centres.push(...piece.origin);
      launch.push(...piece.velocity);
      spin.push(...piece.axis);
    }
    for(let j=0;j<n;j++){
      const a=path[j],b=path[(j+1)%n],d=hypot(b[0]-a[0],b[1]-a[1]);
      if(d<1e-8)continue;
      const vx=(b[1]-a[1])/d,vy=(a[0]-b[0])/d;
      for(const side of [1,-1]){
        const z=side*thick;
        const front=[0,0,side];
        for(const p of [a,b,[x,y]])vertex(p,shoulder,z,front,0);
        const normal=[vx*.8,vy*.8,side*.6];
        for(const [p,ext] of [[a,0],[b,0],[a,1],[a,1],[b,0],[b,1]]){
          vertex(p,ext?1:shoulder,ext?0:z,normal,ext?1.:.48);
        }
      }
    }
  }
  const geo=new T.BufferGeometry();
  for(const [k,a,d] of [['position',points,3],['normal',normals,3],['bevel',rim,1],['boundary',footprint,3],['centre',centres,3],['impulse',launch,4],['rotationRate',spin,4]])
    geo.setAttribute(k,new T.Float32BufferAttribute(a,d));
  // The much smaller debris consists of instances, with independent rigid motion.
  const count=456;
  const splints=new T.InstancedBufferGeometry();
  const flake=new T.OctahedronGeometry(1,0);
  splints.setAttribute('position',flake.attributes.position);
  splints.setAttribute('normal',flake.attributes.normal);
  const sizes=[],axes=[],loc=[],vel=[];
  for(let i=0;i<count;i++){
    const major=i%7===0;
    const x=range(-1.29,1.29),y=range(.18,1.354);
    const m=initial(x,y,true);
    const f=.00238+rand()**3*(major?.041:.019);
    sizes.push(f,range(1.46,3.87)*f,f*.21);
    loc.push(...m.origin);vel.push(...m.velocity);axes.push(...m.axis);
  }
  for(const [k,v,d] of [['chip',sizes,3],['centre',loc,3],['impulse',vel,4],['rotationRate',axes,4]])
    splints.setAttribute(k,new T.InstancedBufferAttribute(new Float32Array(v),d));
  splints.instanceCount=count;
  // The bottommost corner depends on the shard's current rotation. Storing
  // each small convex perimeter once lets the GPU raise the whole rigid piece
  // off the floor, without squashing individual vertices at the ground plane.
  const columns=max(...cells.map(c=>c.outline.length));
  const pairs=Math.ceil(columns/2);
  const xy=new Float32Array(cells.length*pairs*4);
  cells.forEach((cell,i)=>cell.outline.forEach((v,j)=>xy.set(v,4*pairs*i+2*j)));
  const support=new T.DataTexture(xy,pairs,cells.length,T.RGBAFormat,T.FloatType);
  support.needsUpdate=true;
  return {geo,splints,cells,support,areaSum,panelArea:2*half*(top-bottom),bounds:[half,bottom,top],pane,travel,hit};
};
