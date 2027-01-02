// One offline file. Use the exact transport stream already checked against the B2 GLB.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const {buildSync}=require('esbuild')
const root=path.resolve(__dirname,'../../..')
const out=path.resolve(process.env.OUTPUT||path.join(root,'dist/REDLINE-V6'))
const read=p=>fs.readFileSync(p,'utf8')
function readEdition(level){
  const dir=path.join(root,'models/b2'),name=level==='tour'?'Tour.html':'Detail.html'
  const master=JSON.parse(read(path.join(dir,'manifest.json')))[level].files[name]
  const data=fs.readFileSync(path.join(dir,name))
  if(crypto.createHash('sha256').update(data).digest('hex')!==master.sha256)throw Error('B2 mismatch: '+name)
  const carrier=data.toString('utf8')
  const payload=key=>{
    const tag='id="'+key+'">',i=carrier.indexOf(tag),j=carrier.indexOf('</script>',i)
    if(i<0||j<0)throw Error('Missing '+key)
    return carrier.slice(i+tag.length,j)
  }
  return payload
}
function build(level='print'){
  if(!['print','lite','wallpaper'].includes(level))throw Error('Unknown edition')
  const full=level!=='lite',wall=level==='wallpaper'
  const payload=readEdition('tour')
  let packed=payload('geometry')
  {
    const closeups=readEdition('detail')
    packed=require('../cut/cast.cjs')(Buffer.from(packed,'base64'),Buffer.from(closeups('geometry'),'base64'),full?{
      id:'closeups',
      select:['complexion','iris','cornea','lid','lashline','lashes','lashes_2','lashes_3','brow','tear','roots','locks','veil','flyaway',
        'glace','suede','wrist','belt','belt_2','welt','gusset','jersey','stand','rib','ribbon','links','ruby','vest','piping','piping_2','piping_3','piping_4'],
      texture:['stroma','iris-light','undercoat','skin','skin-n','skin-r','veil','nappa','nappa-n','nappa-r','dial','jersey','jersey-n','walnut','walnut-r','walnut-n']
    }:{id:'lite'}).toString('base64')
  }
  const base=read(path.join(__dirname,'index.html'))
  const style=read(path.join(__dirname,'style.css'))
  const js=buildSync({entryPoints:[path.join(__dirname,wall?'wallpaper.js':'main.js')],platform:'browser',target:'chrome108',
    format:'iife',bundle:true,write:false,minify:true,legalComments:'inline',loader:{'.glsl':'text'},
    nodePaths:(process.env.NODE_PATH||'').split(path.delimiter).filter(Boolean),
  }).outputFiles[0].text.replace(/<\/script/gi,'<\\/script')
  const cover=name=>'data:image/webp;base64,'+fs.readFileSync(path.join(__dirname,'covers',name+'.webp')).toString('base64')
  const kit=key=>fs.readFileSync(path.join(__dirname,'geometry',key+'.r6')).toString('base64')
  const page=base.replace('/*styles*/',()=>style).replace('/*cover*/',()=>cover('wide'))
   .replace('/*small*/',()=>cover('portrait')).replace('/*square*/',()=>cover('square'))
   .replace('/*lenses*/',()=>payload('lenses')).replace('/*geometry*/',()=>packed)
   .replace('/*station*/',()=>kit('cockpit')).replace('/*portrait*/',()=>full?kit('portrait'):'')
   .replace('/*fibres*/',()=>full?kit('fibres'):'')
   .replace('/*notice*/',()=>payload('three-license')).replace('/*script*/',()=>js)
  fs.mkdirSync(out,{recursive:true})
  const file=path.join(out,wall?'Wallpaper.html':level==='print'?'REDLINE.html':'REDLINE-'+level+'.html')
  fs.writeFileSync(file,page)
  console.log(path.basename(file),fs.statSync(file).size,'bytes')
  return file
}
if(require.main===module)build(process.argv.includes('--wallpaper')?'wallpaper':process.argv.includes('--lite')?'lite':'print')
module.exports={root,out,build}
