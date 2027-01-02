const {chromium}=require('playwright-core')
const {resolve,join}=require('node:path')
const {mkdirSync}=require('node:fs')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const [source,output]=process.argv.slice(2)
async function run(){
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-default-apps']})
 try {
  mkdirSync(output,{recursive:true})
  const p=await browser.newPage({offline:true,viewport:{width:1512,height:960}})
  const errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  const url=pathToFileURL(resolve(source)).href
  await p.goto(url,{waitUntil:'load'})
  const nav=p.locator('nav button')
  const count=await nav.count()
  assert.ok(count>=7)
  const check=()=>p.evaluate(async()=>{
    for(const img of document.querySelectorAll('figure img'))await img.decode()
    return [document.documentElement.scrollWidth<=innerWidth,document.querySelector('h1').innerText]
  })
  for(let i=0;i<count;i++){
    await nav.nth(i).click()
    const [fits,title]=await check()
    assert.ok(fits)
    console.log(i,title)
    if(i===0||i===1||i===5)await p.screenshot({path:join(output,'desktop'+i+'.png')})
    await p.locator('#grid button').first().click()
    await p.locator('#in').click()
    assert.ok(await p.locator('dialog').isVisible())
    assert.ok(await p.locator('#large').evaluate(x=>x.style.transform.includes('1.42')))
    const one=await p.locator('#desc').textContent()
    await p.keyboard.press('ArrowRight')
    assert.notEqual(one,await p.locator('#desc').textContent())
    await p.keyboard.press('Escape')
    await p.locator('dialog').waitFor({state:'hidden'})
  }
  await p.setViewportSize({width:390,height:844})
  await nav.first().click()
  assert.ok((await check())[0])
  await p.screenshot({path:join(output,'mobile.png')})
  await p.setViewportSize({width:2958,height:1466})
  for(const [i,name] of [[0,'Faces'],[1,'Proportions'],[2,'Seated'],[6,'Reverse']]){
    await p.goto(url+'?print&group='+i)
    await check()
    await p.locator('#grid').screenshot({path:join(output,name+'.png')})
  }
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
