// Hold the same camera and exposure when auditioning a small sculpt edit.
// Embed the original, unscaled Cycles PNGs, including their colour information.
import { readFile,writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import assert from 'node:assert/strict';
const [base,next,out,...keys] = process.argv.slice(2);
const titles = { pair:'双眼', cover:'斜前', 0:'正面', windoweye:'左眼', window:'近景' };
const labels = { ...titles,part0:'美人尖',part35:'斜侧',stand:'立领',edging:'接缝',probebridge:'鼻托侧面',probesaddle:'鼻托斜侧',baretwobrows:'眉弓',probetwobrows:'戴镜',probewindoweye:'太阳穴',cheek:'面颊',bridge:'鼻托',saddle:'镜框内侧', 90:'左侧',180:'背面', face:'面部',direct:'五官', bareface:'肌理',specinspect:'眉尾', barebrow:'正视', bareridge:'斜侧', barecilium:'俯视', barelash:'睫毛' };
const views = [];
for (const k of keys.length ? keys : Object.keys(titles)) {
  const [a,b] = await Promise.all([base,next].map(dir=>readFile(join(dir,k+'.png'))));
  assert.ok(a.subarray(16,24).equals(b.subarray(16,24)), k+' has mismatched camera resolutions');
  views.push([labels[k]||k, a.toString('base64'), b.toString('base64')]);
}
const page = `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>REDLINE · 头部调整对照</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;font:14px system-ui,"Microsoft YaHei",sans-serif;background:#111214;color:#eee;height:100vh;height:100dvh;display:grid;grid-template-rows:auto minmax(0,1fr) auto;user-select:none}
header,footer,nav,#ab{display:flex;align-items:center;justify-content:center;gap:6px}header{padding:15px 24px;justify-content:space-between}
strong{font:bold italic 21px Arial,sans-serif;letter-spacing:-.05em}strong i,small{color:#ff5754}small{letter-spacing:.2em}nav{gap:4px;flex-wrap:wrap}
main{position:relative;overflow:hidden;background:#090a0b;touch-action:pinch-zoom;cursor:pointer}img{position:absolute;display:block;inset:0;width:100%;height:100%;object-fit:contain;pointer-events:none}
button{font:inherit;color:#aaa;background:none;border:0;border-radius:6px;padding:10px 16px;cursor:pointer}button[aria-pressed=true]{color:white;background:#323338}button:focus-visible{outline:2px solid #fff}
footer{flex-direction:column;padding:13px 0 17px;gap:9px}#ab{border:1px solid #fff2;border-radius:9px;padding:4px}#ab button{min-width:106px}#ab button[aria-pressed=true]{background:#ba2427}
p{margin:0;color:#a8a8a9;font-size:12px;text-align:center}#badge{position:absolute;top:14px;left:16px;display:block;padding:7px 12px;background:#151619bd;font-size:13px;border-radius:6px}
@media(max-width:630px){header{flex-direction:column;padding:8px 0}button{padding:8px 10px}strong{font-size:16px}footer{padding-bottom:24px}}
</style>
<header><strong><i>//</i> REDLINE <small>02</small></strong><nav aria-label="机位"></nav></header>
<main aria-label="按住暂时查看上一版"><img alt="微调后"><img alt="微调前"><b id="badge">微调后</b></main>
<footer><div id="ab"><button aria-pressed="false">上一版</button><button aria-pressed="true">微调后</button></div>
<p>按住画面或空格键看上一版，松开回到微调后。<br>也可以直接点按钮切换。</p></footer>
<script id="data" type="application/json">${JSON.stringify(views).replaceAll('<','\\u003c')}</script>
<script>
const $=s=>document.querySelector(s), stage=$('main'), [now,old]=stage.querySelectorAll('img');
const views=JSON.parse($('#data').textContent);
$('#data').remove();
let current=0, holding=false;
function show(before){
 old.style.opacity=before?'1':'0';
 $('#badge').textContent=before?'上一版':'微调后';
 [...$('#ab').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===+!before)));
}
function take(i){
 current=(i+views.length)%views.length;
 [...$('nav').children].forEach((b,j)=>b.setAttribute('aria-pressed',String(current===j)));
 const v=views[current];
 old.src='data:image/png;base64,'+v[1];
 now.src='data:image/png;base64,'+v[2];
 show(false);
}
views.forEach(([name],i)=>{const b=document.createElement('button');b.textContent=name;b.onclick=()=>take(i);$('nav').append(b)});
[...$('#ab').children].forEach((b,i)=>b.onclick=()=>show(i===0));
function down(){holding=true;show(true)}
function up(){if(holding)show(false);holding=false}
stage.onpointerdown=e=>{if(e.isPrimary){stage.setPointerCapture(e.pointerId);down()}};
stage.onpointercancel=stage.onlostpointercapture=stage.onpointerup=window.onblur=up;
window.onkeydown=e=>{
 if(e.key===' '){e.preventDefault();if(!e.repeat)down()}
 if(e.key==='ArrowLeft')take(current-1);
 if(e.key==='ArrowRight')take(current+1);
};
window.onkeyup=e=>{if(e.key===' ')up()};
take(0);
</script></html>`;
await writeFile(out,page,'utf8');
console.log(out,views.length);
