/* Browser-independent Khronos validation of the actual GLB bytes. */
const fs = require('node:fs')
const path = require('node:path')
const validator = require('gltf-validator')
async function check(dir) {
  for(const file of (process.argv.length>3?process.argv.slice(3):['Redline-tour.glb','Redline-detail.glb'])) {
    const bin = fs.readFileSync(path.resolve(dir,file))
    const result=await validator.validateBytes(new Uint8Array(bin),{uri:file, maxIssues:10000})
    const {numErrors,numWarnings,numInfos,messages}=result.issues
    console.log(file,{numErrors,numWarnings,numInfos})
    const counts={}
    for(const m of messages){
      if(!counts[m.code]){counts[m.code]=0; console.log(m.code,m.message,m.pointer)}
      counts[m.code]++
    }
    console.log(counts)
    fs.writeFileSync(path.join(dir,file+'.check.json'),JSON.stringify({numErrors,numWarnings,numInfos,counts,
      issues:messages.filter(m=>m.severity<2).slice(0,40),generator:result.validatorVersion,info:result.info},null,2))
    if(numErrors)process.exitCode=1
  }
}
check(process.argv[2]).catch(e=>{ console.error(e); process.exitCode=1 })
