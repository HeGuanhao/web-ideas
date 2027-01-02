const {pack,get,out,source}=require('./build.cjs')
const path=require('node:path'),fs=require('node:fs')
const dst=process.env.REDLINE_MODELS
const license=get(path.resolve(source,'../../../vendor/three-LICENSE.txt'))
fs.mkdirSync(dst,{recursive:true})
for(const level of ['tour','detail']){
 const key='Redline-'+level
 if(!process.env.REDLINE_HTML_ONLY)for(const ext of ['.glb','.blend'])fs.copyFileSync(path.join(out,key+ext),path.join(dst,key+ext))
 const title=level==='tour'?'轻量版':'近景版'
 const stats=JSON.parse(get(path.join(out,level+'.json')))
 const other=level==='tour'?'Detail':'Tour'
 const meta={level,title,other:other+'.html',tris:stats.drawn}
 pack('inspect',level,get(path.join(source,'inspect.html'))+'<script type="text/plain" id="three-license">'+license+'</script><script type="application/json" id="config">'+JSON.stringify(meta)+'</script>','',path.join(dst,(level==='tour'?'Tour':'Detail')+'.html'))
}
