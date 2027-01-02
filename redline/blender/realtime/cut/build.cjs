// One offline file. Use the exact transport stream already checked against the B2 GLB.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const {buildSync}=require('esbuild')
const root=path.resolve(__dirname,'../../..')
const out=path.resolve(process.env.OUTPUT||path.join(root,'dist/REDLINE-V5'))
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
  const payload=readEdition(level==='detail'?'detail':'tour')
  let packed=payload('geometry')
  if(level==='print'){
    const closeups=readEdition('detail')
    packed=require('./cast.cjs')(Buffer.from(packed,'base64'),Buffer.from(closeups('geometry'),'base64')).toString('base64')
  }
  const base=read(path.join(__dirname,'index.html'))
  const style=read(path.join(__dirname,'style.css'))
  const js=buildSync({entryPoints:[path.join(__dirname,'main.js')],platform:'browser',target:'chrome108',
    format:'iife',bundle:true,write:false,minify:true,legalComments:'inline',loader:{'.glsl':'text'},
    nodePaths:(process.env.NODE_PATH||'').split(path.delimiter).filter(Boolean),
  }).outputFiles[0].text.replace(/<\/script/gi,'<\\/script')
  let art=''
  const poster=path.join(__dirname,'cover.webp')
  if(fs.existsSync(poster))art='data:image/webp;base64,'+fs.readFileSync(poster).toString('base64')
  const page=base.replace('/*styles*/',()=>style).replace('/*cover*/',()=>art)
   .replace('/*lenses*/',()=>payload('lenses')).replace('/*geometry*/',()=>packed)
   .replace('/*notice*/',()=>payload('three-license')).replace('/*script*/',()=>js)
  fs.mkdirSync(out,{recursive:true})
  const file=path.join(out,level==='print'?'REDLINE.html':'REDLINE-'+level+'.html')
  fs.writeFileSync(file,page)
  console.log(path.basename(file),fs.statSync(file).size,'bytes')
  return file
}
if(require.main===module)build(process.argv.includes('--detail')?'detail':process.argv.includes('--tour')?'tour':'print')
module.exports={root,out,build}
