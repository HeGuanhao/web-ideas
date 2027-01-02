// A self-contained viewer. Everything, including the orbit, is local.
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const data = JSON.parse($('media').textContent);
  $('media').remove();
  const { groups, pics, orbit } = data;
  const kinds = Object.keys(groups);
  const index = new Map(kinds.flatMap(g => groups[g].map(([id, title, note], i) =>
    [id, { id, title, note, group: g, i }])));
  const board = $('board'), frame = $('frame'), film = $('film'), app = $('app');
  const size = (n, m = 2) => String(n).padStart(m,'0');
  const clamp = (x,a,b) => Math.max(a, Math.min(b, x));
  const wrap = (x,n) => (x%n+n)%n;
  const pressed = (el, state) => el.setAttribute('aria-pressed', String(state));
  const ico = (el, key) => el.querySelector('use').setAttribute('href','#i-'+key);
  const checked = (id, state) => pressed($(id), state);
  const length = orbit.length;
  const alternates = new Map();
  for (const [a,b,first='摘下眼镜',back='戴上眼镜'] of [
    ['windoweye','freewindoweye'],['pair','freepair'],
    ['0','free0'],['30','free30'],
    ['eye','bareeye','看裸眼','戴镜查看'],['lash','barelash','看裸眼','戴镜查看'],
    ['barebrow','cleanbrow','隐藏眉毛','显示眉毛'],
    ['window','ref-face','对照原稿','返回灰模'],['trio','ref-head','对照原稿','返回灰模']
  ]) {
    if (!index.has(a) || !index.has(b)) continue;
    alternates.set(a,[b,first]);
    alternates.set(b,[a,back]);
  }
  let current = index.get('cover'), turning = false, yaw = 0, timer = 0;
  let zoom = 1, x = 0, y = 0, width = 0, height = 0;
  let cell = null, group = '', focused = false, request = 0;
  const touches = new Map();
  let grip = null, pinch = null, lastTap = null;

  // Store each large image in a browser-local blob on first use. Thumbnail
  // decoding remains independent. No file privileges, fetches or server.
  const sources = new WeakMap();
  function source(pic) {
    if (!sources.has(pic)) {
      const bytes = Uint8Array.from(atob(pic[2]), c => c.charCodeAt(0));
      sources.set(pic, URL.createObjectURL(new Blob([bytes],{type:'image/webp'})));
      pic[2] = null;
    }
    return sources.get(pic);
  }
  function pose() {
    if (!cell || !board.clientWidth || !board.clientHeight) return;
    const bw = board.clientWidth, bh = board.clientHeight;
    const fit = Math.min(bw/cell[0], bh/cell[1]);
    width = cell[0]*fit;
    height = cell[1]*fit;
    const dx = Math.max(0, (width*zoom-bw)*.5);
    const dy = Math.max(0, (height*zoom-bh)*.5);
    x = clamp(x,-dx,dx); y = clamp(y,-dy,dy);
    frame.style.width = width+'px';
    frame.style.height = height+'px';
    frame.style.transform = 'translate(-50%,-50%) translate('+x+'px,'+y+'px) scale('+zoom+')';
    $('reset').textContent = Math.round(zoom*100)+'%';
    $('in').disabled = zoom>=6;
    $('out').disabled = zoom<=1;
    board.classList.toggle('pan', zoom>1);
    board.classList.toggle('turn', zoom<=1 && turning);
  }
  const scaled = (val, ax=0, ay=0) => {
    const k = clamp(val,1,6);
    x = ax-(ax-x)*k/zoom;
    y = ay-(ay-y)*k/zoom;
    zoom = k;
    pose();
  };
  function home() { zoom = 1; x = y = 0; pose(); }
  function image(pic, title, keep) {
    const same = cell && Math.abs(cell[0]/cell[1]-pic[0]/pic[1])<.002;
    cell = pic;
    const token = ++request, src = source(pic);
    const preload = new Image();
    preload.onload = () => {
      if (token!==request) return;
      frame.src = src;
      frame.alt = title;
      frame.classList.add('ready');
      board.setAttribute('aria-busy','false');
    };
    preload.onerror = () => {
      if (token===request) {
        stop();
        board.setAttribute('aria-busy','false');
        $('shot').textContent = '无法读取本地预览图';
      }
    };
    board.setAttribute('aria-busy','true');
    if (!same) frame.classList.remove('ready');
    preload.src = src;
    if (keep && same) pose();
    else home();
  }
  // Keep the focused thumbnail inside its own scroller in both layouts.
  function reveal(el) {
    if (!el) return;
    const host = el.parentElement;
    const r = el.getBoundingClientRect(), h = host.getBoundingClientRect();
    if (r.left<h.left+4) host.scrollLeft -= h.left-r.left+6;
    else if (r.right>h.right-5) host.scrollLeft += r.right-h.right+8;
    if (r.top<h.top+4) host.scrollTop -= h.top-r.top+6;
    else if (r.bottom>h.bottom-6) host.scrollTop += r.bottom-h.bottom+12;
  }
  function tiles(g) {
    group = g;
    for (const el of $('groups').children) pressed(el,el.textContent===g);
    film.classList.toggle('wide', ['眉眼','材质','原稿'].includes(g));
    film.replaceChildren(...groups[g].map(([id,name,note]) => {
      const btn = document.createElement('button');
      const preview = document.createElement('img');
      const label = document.createElement('span');
      btn.dataset.id = id;
      btn.title = name+'　'+note;
      btn.setAttribute('aria-label', name+'，'+note);
      preview.alt = '';
      preview.decoding = 'async';
      preview.src = 'data:image/webp;base64,'+pics[id][3];
      label.textContent = g==='转面' && id!=='trio' ? name+' '+note.split(' · ').at(-1) : name;
      btn.append(preview, label);
      btn.onclick = () => still(id);
      return btn;
    }));
    film.scrollTop = film.scrollLeft = 0;
  }
  function setMode(on) {
    turning = on;
    checked('gallery',!on);
    checked('orbit',on);
    $('still').hidden = on;
    $('turn').hidden = !on;
    $('prev').setAttribute('aria-label',on?'向右旋转 5 度':'上一张');
    $('next').setAttribute('aria-label',on?'向左旋转 5 度':'下一张');
    $('prev').title = on?'向右旋转 5° (←)':'上一张 (←)';
    $('next').title = on?'向左旋转 5° (→)':'下一张 (→)';
  }
  function still(id, keep = false) {
    stop();
    setMode(false);
    current = index.get(id) || index.get('cover');
    if (group!==current.group) tiles(current.group);
    for (const el of film.children) pressed(el,el.dataset.id===current.id);
    reveal(film.children[current.i]);
    const pic = pics[current.id], alt = alternates.get(current.id);
    $('shot').textContent = current.title;
    $('angle').textContent = pic[0]+' × '+pic[1];
    $('count').textContent = size(current.i+1)+' / '+size(groups[group].length);
    $('note').textContent = current.note;
    $('switch').hidden = !alt;
    if (alt) {
      $('switch').querySelector('span').textContent = alt[1];
      $('switch').title = alt[1]+' (B)';
    }
    image(pic,current.title,keep);
  }
  function compare() {
    if (turning) return;
    const alt = alternates.get(current.id);
    if (alt) still(alt[0],true);
  }
  function angle(step, keep = true) {
    yaw = wrap(Math.round(step),length);
    $('degree').textContent = (yaw*5)+'°';
    $('yaw').value = yaw;
    $('yaw').setAttribute('aria-valuetext',yaw*5+' 度');
    $('angle').textContent = yaw*5+'°';
    $('count').textContent = size(yaw+1)+' / '+length;
    for (const btn of $('landmarks').children) pressed(btn,+btn.dataset.yaw===yaw);
    image(orbit[yaw],'车手头部环视 '+yaw*5+' 度',keep);
  }
  function turn(at) {
    if (!length) return;
    setMode(true);
    $('switch').hidden = true;
    $('shot').textContent = '360° 环视';
    $('note').textContent = '每张相隔 5°，可逐帧查看轮廓';
    angle(at??(group==='转面'?(current.id==='trio' ? 0 : Number(current.id)/5):yaw), false);
  }
  function advance(by) {
    stop();
    if (turning) angle(yaw+by);
    else {
      const items = groups[current.group];
      still(items[wrap(current.i+by,items.length)][0]);
    }
  }
  function stop() {
    if (timer) clearInterval(timer);
    timer = 0;
    ico($('play'),'play');
    checked('play',false);
    $('play').querySelector('span').textContent = '自动旋转';
  }
  function play() {
    if (!turning || timer) return stop();
    timer = setInterval(() => { if (board.getAttribute('aria-busy')!=='true') angle(yaw+1); }, 88);
    ico($('play'),'pause');
    checked('play',true);
    $('play').querySelector('span').textContent = '暂停';
  }
  document.addEventListener('visibilitychange',()=>{ if(document.hidden) stop(); });
  for (const g of kinds) {
    const key = document.createElement('button');
    key.textContent = g;
    key.onclick = () => still(groups[g][0][0]);
    $('groups').appendChild(key);
  }
  $('orbit').disabled = !length;
  $('orbit').onclick = () => { if (!turning) turn(); };
  $('gallery').onclick = () => { if (turning) still(current.id); };
  $('play').onclick = play;
  $('yaw').oninput = event => { stop(); angle(+event.target.value); };
  for (const btn of $('landmarks').children) btn.onclick = () => { stop(); angle(+btn.dataset.yaw); };
  $('prev').onclick = () => advance(-1);
  $('next').onclick = () => advance(1);
  $('in').onclick = () => scaled(zoom*1.33);
  $('out').onclick = () => scaled(zoom/1.33);
  $('reset').onclick = home;
  $('switch').onclick = compare;
  $('download').onclick = () => {
    stop();
    const a = document.createElement('a');
    a.href = source(cell);
    a.download = 'REDLINE-V2-'+(turning?'az'+size(yaw*5,3):current.id)+'.webp';
    a.click();
  };

  function focusedState(state) {
    focused = state;
    app.classList.toggle('focus',state);
    ico($('full'),state?'min':'max');
    const title = state?'退出全屏':'进入全屏';
    $('full').setAttribute('aria-label',title);
    $('full').title = title+' (F)';
    requestAnimationFrame(pose);
  }
  async function full() {
    if (focused) {
      if (document.fullscreenElement) await document.exitFullscreen().catch(()=>{});
      focusedState(false);
    } else {
      // CSS mode also works when the host disallows the fullscreen API.
      focusedState(true);
      if (app.requestFullscreen) await app.requestFullscreen().catch(()=>{});
    }
  }
  document.addEventListener('fullscreenchange',()=>focusedState(!!document.fullscreenElement));
  $('full').onclick = full;
  $('help').onclick = () => { stop(); $('guide').showModal(); };
  $('close').onclick = () => $('guide').close();
  $('guide').onclick = e => {
    const b = $('guide').getBoundingClientRect();
    if (e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom) $('guide').close();
  };

  const point = e => {
    const box = board.getBoundingClientRect();
    return { x:e.clientX-box.x-box.width/2, y:e.clientY-box.y-box.height/2 };
  };
  function center() {
    const [a,b] = touches.values();
    return {x:(a.x+b.x)*.5,y:(a.y+b.y)*.5,d:Math.max(8,Math.hypot(a.x-b.x,a.y-b.y))};
  }
  board.addEventListener('wheel',e => {
    e.preventDefault();
    const q = point(e);
    const delta = e.deltaY*(e.deltaMode===1?15:e.deltaMode===2?250:1);
    scaled(zoom*Math.exp(clamp(-delta*(e.ctrlKey ? .007 : .002),-.69,.69)),q.x,q.y);
  },{passive:false});
  board.onpointerdown = e => {
    if (e.button!==0 || touches.size>=2) return;
    stop();
    board.setPointerCapture(e.pointerId);
    const q = point(e);
    touches.set(e.pointerId,q);
    board.classList.add('drag');
    if (touches.size===1) {
      grip = { x,y,at:yaw,q,dist:0 };
    } else {
      grip = null;
      lastTap = null;
      pinch = { x,y,zoom,mid:center() };
    }
  };
  board.onpointermove = e => {
    if (!touches.has(e.pointerId)) return;
    const q = point(e);
    touches.set(e.pointerId,q);
    if (pinch && touches.size===2) {
      const mid = center();
      zoom = clamp(pinch.zoom*mid.d/pinch.mid.d,1,6);
      x = mid.x-(pinch.mid.x-pinch.x)*zoom/pinch.zoom;
      y = mid.y-(pinch.mid.y-pinch.y)*zoom/pinch.zoom;
      pose();
    } else if (grip) {
      const dx = q.x-grip.q.x, dy = q.y-grip.q.y;
      grip.dist = Math.max(grip.dist,Math.hypot(dx,dy));
      if (zoom>1) {
        x = grip.x+dx; y = grip.y+dy; pose();
      } else if (turning) {
        const next = wrap(grip.at-Math.round(dx/Math.max(6,width/55)),length);
        if (next!==yaw) angle(next);
      }
    }
  };
  function release(e) {
    if (!touches.has(e.pointerId)) return;
    const q = point(e);
    touches.delete(e.pointerId);
    if (grip && e.type==='pointerup') {
      const dx = q.x-grip.q.x, dy = q.y-grip.q.y;
      if (!turning && zoom===1 && Math.abs(dx)>42 && Math.abs(dx)>Math.abs(dy)*1.6) {
        advance(dx>0?-1:1);
        lastTap = null;
      } else if (grip.dist<6) {
        const t = performance.now();
        if (lastTap && t-lastTap.t<330 && Math.hypot(q.x-lastTap.x, q.y-lastTap.y)<26) {
          scaled(zoom>1?1:2.4,q.x,q.y);
          lastTap = null;
        } else lastTap = {...q,t};
      }
    }
    pinch = grip = null;
    if (!touches.size) board.classList.remove('drag');
    else {
      const pos = touches.values().next().value;
      grip = {x,y,at:yaw,q:pos,dist:30};
    }
  }
  board.onpointerup = board.onpointercancel = board.onlostpointercapture = release;
  document.addEventListener('keydown', e => {
    if (e.metaKey||e.altKey||e.ctrlKey||$('guide').open) return;
    const k = e.key.toLowerCase();
    if (e.target===$('yaw') && ['arrowleft','arrowright','home','end'].includes(k)) return;
    if (k===' ' && !turning) return;
    if (e.repeat && [' ', 'f', 'b', 'r'].includes(k)) { e.preventDefault(); return; }
    if (k==='arrowleft') advance(-1);
    else if (k==='arrowright') advance(1);
    else if (k==='+'||k==='=') scaled(zoom*1.33);
    else if (k==='-') scaled(zoom/1.33);
    else if (k==='0') home();
    else if (k===' ') play();
    else if (k==='r') turning?still(current.id):turn();
    else if (k==='b') compare();
    else if (k==='f') full();
    else if (k==='?') $('help').click();
    else if (k==='escape') {
      if (focused) full(); else if (timer) stop(); else home();
    } else if (/^[1-6]$/.test(k) && Number(k)<=kinds.length) still(groups[kinds[Number(k)-1]][0][0]);
    else return;
    e.preventDefault();
  });
  new ResizeObserver(pose).observe(board);
  function go() {
    const id = location.hash.slice(1);
    if (id==='360' && length) turn(0);
    else still(id);
  }
  window.addEventListener('hashchange',go);
  go();
})();
