// End-to-end check of the offline still gallery, including camera lock
// between the two high-model crops and the equivalent car-only station.
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const index=path.resolve(__dirname,'../../masters/index.html');
const dst=path.resolve(process.argv[2]||path.join(__dirname,'../scratch/cues/qa'));
fs.mkdirSync(dst,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-gpu']});
 const errs=[];
 try{
   for(const [width,height] of [[1512,924],[390,844]]){
     const page=await browser.newPage({viewport:{width,height}});
     page.on('pageerror',e=>errs.push(String(e)));
     page.on('requestfailed',r=>errs.push(r.url()));
     await page.goto(pathToFileURL(index).href);
     const active=page.locator('#shot');
     const loaded=async()=>{
       await active.evaluate(img=>img.decode());
       assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);
     };
     await loaded();
     await page.screenshot({path:path.join(dst,'browser-'+width+'.jpg'),quality:91});
     await page.keyboard.press('ArrowLeft');
     assert.match(await active.getAttribute('src'),/orbit-330/);
     await page.keyboard.press('ArrowRight');
     await page.getByLabel('下一机位').click();await loaded();
     await page.locator('button[data-key="driver"]').click();
     await page.waitForFunction(()=>document.querySelector('#shot').src.includes('driver-090'));
     await loaded();
     await page.getByText('放大',{exact:true}).click();
     assert(await page.locator('#view.zoom').count());
     await page.keyboard.press('Escape');
     await page.getByText('轮播',{exact:true}).click();
     await page.waitForFunction(()=>document.querySelector('#shot').src.includes('driver-150'));
     await page.getByText('暂停',{exact:true}).click();
     for(const [key,num] of [['car',8],['head',3],['body',4],['orbit',6],['driver',6]]){
       await page.locator('button[data-key="'+key+'"]').click();
       await page.waitForFunction(k=>document.querySelector('button[data-key="'+k+'"]').getAttribute('aria-pressed')==='true',key);
       const items=page.locator('#strip button');
       assert.equal(await items.count(),num);
       await page.evaluate(async()=>Promise.all(Array.from(document.querySelectorAll('#strip img'),e=>e.decode())));
       for(let i=0;i<num;i++){await items.nth(i).click();await loaded()}
       for(const id of ['model','sheet']){
         const href=await page.locator('#'+id).getAttribute('href');
         assert(fs.existsSync(path.resolve(path.dirname(index),href)),href);
       }
     }
     await page.close();
     console.log('PASS',width,height);
   }
   assert.deepEqual(errs,[]);
 } finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});
