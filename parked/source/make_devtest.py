import pathlib, sys
b = pathlib.Path("/workspace/build")
src = (b / "index.html").read_text(encoding="utf-8")
src = src.replace("new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })",
                  "new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: true })")
HARNESS = r'''
<script>
(function(){
  const P = new URLSearchParams(location.search);
  const seq = P.get('seq') || 'idle';
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  function log(m){ try{ fetch('/log',{method:'POST',body:String(m)}); }catch(e){} }
  function shot(n){ const c=document.querySelector('#game-canvas-wrap canvas');
    if(!c){ log('no canvas'); return; }
    try{ fetch('/shot?name='+n,{method:'POST',body:c.toDataURL('image/png')}); }catch(e){ log('shot fail '+e); } }
  window.onerror = (m,s,l) => log('JSERR '+m+' @'+l);
  async function run(){
    await sleep(500);
    const btn = document.getElementById(seq === 'phone' ? 'btn-start-touch' : 'btn-start');
    if (btn) btn.click();
    await sleep(600);
    for (let i = 0; i < 80 && !window.__heroReady; i++) await sleep(100);
    await sleep(400);
    const G = window.__G;
    if (!G) { log('NO __G'); return; }
    log('mode='+G.getMode()+' started='+G.getStarted()+' hp='+G.hero.hp+' enemies='+G.enemies.length+' save='+JSON.stringify(G.getSave()));
    if (seq === 'idle') { await sleep(500); shot('idle'); }
    if (seq === 'walk') { G.keys['KeyW']=true; await sleep(1100); shot('walk1'); await sleep(450); shot('walk2'); G.keys['KeyW']=false; }
    if (seq === 'attack') { G.keys['KeyW']=true; await sleep(400); G.performAttack(); await sleep(130); shot('atk1'); await sleep(130); shot('atk2'); await sleep(200); G.performAttack(); await sleep(140); shot('atk3'); G.keys['KeyW']=false; }
    if (seq === 'skills') { G.castSkill(1); await sleep(160); shot('skill1'); await sleep(500); G.castSkill(3); await sleep(150); shot('skill3'); await sleep(600); shot('after'); }
    if (seq === 'tower') { G.enterTowerFloor(3); await sleep(900); shot('tower'); G.keys['KeyW']=true; await sleep(500); G.performAttack(); await sleep(160); shot('tower-atk'); G.keys['KeyW']=false; }
    if (seq === 'menu') { document.getElementById('btn-open-menu').click(); await sleep(400); shot('menu'); }
    if (seq === 'phone') {
      log('phone: start-touch exists=' + !!document.getElementById('btn-start-touch'));
      shot('phone-start');
      log('touch-controls hidden=' + document.getElementById('touch-controls').classList.contains('hidden'));
      const jb = document.getElementById('joystick-base');
      const r = jb.getBoundingClientRect();
      const p0 = G.hero.pos.clone();
      const mk = (x, y) => new Touch({ identifier: 7, target: jb, clientX: x, clientY: y, pageX: x, pageY: y });
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      jb.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, touches: [mk(cx, cy)], changedTouches: [mk(cx, cy)], targetTouches: [mk(cx, cy)] }));
      jb.dispatchEvent(new TouchEvent('touchmove', { bubbles: true, touches: [mk(cx, cy - 40)], changedTouches: [mk(cx, cy - 40)], targetTouches: [mk(cx, cy - 40)] }));
      await sleep(900);
      const moved = G.hero.pos.distanceTo(p0);
      log('joystick move distance=' + moved.toFixed(2));
      shot('phone-joy');
      const atk = document.getElementById('t-btn-attack');
      atk.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }));
      await sleep(200);
      shot('phone-attack');
      log('attack state=' + G.hero.isAttacking);
    }
    log('seq done '+seq);
    try{ fetch('/done',{method:'POST',body:'ok'}); }catch(e){}
  }
  run();
})();
</script>
'''
src = src.replace("</body>", HARNESS + "</body>")
(b / "devtest.html").write_text(src, encoding="utf-8")
print("wrote devtest", len(src))
