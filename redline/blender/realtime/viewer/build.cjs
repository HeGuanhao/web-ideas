const fs=require('fs'),path=require('path'),{buildSync}=require('esbuild')
const source=path.resolve(__dirname),out=path.join(process.env.REDLINE_TRANSFER,'release')
const dir=path.resolve(process.env.REDLINE_PROOFS)
const get=file=>fs.readFileSync(file,'utf8')
function pack(name,level,template='',css='',file=''){
  const {outputFiles}=buildSync({entryPoints:[path.join(source,name+'.js')],platform:'browser',target:'chrome108',format:'iife',minify:true,bundle:true,
    nodePaths:(process.env.NODE_PATH||'').split(path.delimiter),write:false,legalComments:'inline'})
  const script=outputFiles[0].text.replace(/<\/script/gi,'<\\/script')
  const data=fs.readFileSync(path.join(out,level+'.r4')).toString('base64')
  const shots=get(path.join(out,'cameras.json'))
  fs.mkdirSync(dir,{recursive:true})
  const content=template||'<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><style>*{margin:0}html,body{overflow:hidden;height:100%;background:linear-gradient(#240208,#6e0000 65%,#321714)}canvas{display:block;width:100%;height:100%}</style><canvas id="screen"></canvas>'
  const html=content.replace('/*STYLES*/',css)+'<script type="application/json" id="lenses">'+shots+'</script><script type="application/octet-stream" id="geometry">'+data+'</script><script>'+script+'</script></body></html>'
  const to=file||path.join(dir,name+'-'+level+'.html')
  fs.writeFileSync(to,html)
  console.log(path.basename(to),fs.statSync(to).size)
}
if(require.main===module)for(const level of process.argv.slice(2))pack('check',level)
module.exports={pack,get,dir,out,source}
