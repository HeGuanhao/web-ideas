const {chromium}=require('playwright-core')
const {resolve,join}=require('node:path')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const [source,out]=process.argv.slice(2)
async function main(){
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-default-apps']})
  const errors=[]
  try{
    const tab=await browser.newPage({offline:true,viewport:{width:1520,height:940},hasTouch:true})
    tab.setDefaultTimeout(9500)
    tab.on('pageerror',e=>errors.push(e.message))
    tab.on('requestfailed',r=>{if(!String(r.failure()?.errorText).includes('ERR_ABORTED'))errors.push(r.url())})
    tab.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
    await tab.goto(pathToFileURL(resolve(source)).href)
    const shots=await tab.evaluate(()=>Object.keys(window.REFIT))
    for (const k of shots){
      await tab.locator('[data-shot='+k+']').click()
      const paired=await tab.evaluate(async k=>{
        await document.getElementById('latest').decode()
        if(REFIT[k].before)await document.getElementById('first').decode()
        return !!REFIT[k].before
      },k)
      if(paired){
        await tab.click('[data-state=old]')
        assert.equal(await tab.locator('#first').isVisible(),true)
        await tab.click('[data-state=both]')
        const r=await tab.locator('#range').boundingBox()
        await tab.mouse.move(r.x+r.width/2,r.y+r.height/2)
        await tab.mouse.down()
        await tab.mouse.move(r.x+r.width*.7,r.y+r.height/2,{steps:4})
        await tab.mouse.up()
        assert.ok(Math.abs(Number(await tab.locator('#range').inputValue())-70)<2)
        if(k==='road'||k==='palm')await tab.screenshot({path:join(out,'refit-'+k+'.png')})
        await tab.click('#zoom')
        assert.equal(await tab.locator('#zoom').getAttribute('aria-pressed'),'true')
        await tab.click('[data-state=new]')
        await tab.click('#zoom')
      }
      assert.equal(await tab.locator('#first').isVisible(),false)
    }
    await tab.click('[data-shot=road]')
    for(const [width,height] of [[1280,720],[1112,720],[390,844],[320,594],[825,386]]){
      await tab.setViewportSize({width,height})
      await tab.waitForFunction(()=>document.querySelector('#frame').clientWidth<=innerWidth+1)
      const size=await tab.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight,document.querySelector('main').clientHeight])
      console.log(width,height,...size)
      assert.ok(size[0]<=width)
      if(width===390||width===1280)await tab.screenshot({path:join(out,'refit-'+width+'.png')})
    }
    assert.deepEqual(errors,[])
    console.log('PASS',shots.length,'views')
  }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
