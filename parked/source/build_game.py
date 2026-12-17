import re, sys, pathlib

SRC = "/downloads/أسطورة_الساموراي_برج_الـ_٥٠_طابق-9970d475-22d3b9f5.html"
OUT = pathlib.Path("/workspace/build")
OUT.mkdir(exist_ok=True)
src = open(SRC, encoding="utf-8").read()

# ---- 1. close the keydown handler that swallowed the mouse listeners
a1 = "    if (e.code === 'Digit4') castSkill(4);\n"
assert src.count(a1) == 1
src = src.replace(a1, a1 + "  });\n")

# ---- 2. extract the stranded game-loop body out of the respawn click handler
start_marker = "  document.getElementById('btn-respawn-forest').addEventListener('click', () => {"
body_start = "    // Cooldowns & timers (with attack failsafe)"
body_end = "    renderer.render(scene, camera);"
sec9 = "   * 9. AUTO-LANDSCAPE & RESIZE"
i_start = src.index(start_marker)
i_body = src.index(body_start, i_start)
i_end = src.index(body_end, i_body) + len(body_end)
i_sec9 = src.index(sec9, i_end)
loop_body = src[i_body:i_end]
assert "renderer.render" in loop_body and "hero.pos.addScaledVector" in loop_body

NEW = r'''  document.getElementById('btn-respawn-forest').addEventListener('click', () => {
    document.getElementById('death-modal').classList.add('hidden');
    buildOverworld();
  });
  document.getElementById('btn-retry-floor').addEventListener('click', () => {
    document.getElementById('death-modal').classList.add('hidden');
    enterTowerFloor(currentFloor);
  });

  /* =========================================================================
   * 8b. DODGE & SKILLS (previously referenced but never defined)
   * ========================================================================= */
  function heroForward() {
    return new THREE.Vector3(Math.sin(hero.yaw), 0, Math.cos(hero.yaw)).normalize();
  }

  function performDodge() {
    if (!gameStarted || hero.hp <= 0) return;
    if (hero.dodgeTimer > 0 || hero.attackCooldown > 0.12) return;
    const f = heroForward();
    hero.dodgeTimer = 0.34;
    hero.vel.addScaledVector(f, 15);
    ensureAudio();
  }

  function updateSkillUI() {
    document.querySelectorAll('.skill-btn').forEach(btn => {
      const id = Number(btn.dataset.skill);
      const ov = btn.querySelector('.cd-overlay');
      const locked = !save.unlockedSkills.includes(id);
      const cd = skillCooldowns[id] || 0;
      btn.style.opacity = locked ? '0.4' : '1';
      if (!ov) return;
      if (cd > 0.05) {
        ov.classList.remove('hidden');
        ov.textContent = cd.toFixed(1);
      } else {
        ov.classList.add('hidden');
      }
    });
  }

  function castSkill(id) {
    if (!gameStarted || hero.hp <= 0) return;
    if (!save.unlockedSkills.includes(id)) { showToast('هذه المهارة مقفلة بعد'); return; }
    if ((skillCooldowns[id] || 0) > 0) return;
    const stats = calcStats();
    const f = heroForward();
    ensureAudio();

    if (id === 1) {
      // موجة الريح — a long cutting wave that travels and pierces
      spawnSlashWave(hero.pos.clone().addScaledVector(f, 1.1), f, 0x9fe4ff, 1.7, 11, 0.5, 1.6, 3.4);
      sfxSlash();
    } else if (id === 2) {
      // نصل الروح — 6s damage doubling aura
      hero.spiritBladeTimer = 6;
      showToast('نصل الروح: الضرر مضاعف 6 ثوانٍ');
    } else if (id === 3) {
      // ومضة البرق — dash through every enemy in front
      hero.dodgeTimer = 0.3;
      hero.vel.addScaledVector(f, 30);
      for (const e of enemies) {
        const d = hero.pos.distanceTo(e.pos);
        if (d < 8.5) {
          const dmg = Math.max(1, Math.round(stats.attack * 1.9));
          e.hp -= dmg;
          spawnFloatingDmg(e.pos.clone().add(new THREE.Vector3(0, 2, 0)), `-${dmg}`, '#7dd3fc');
        }
      }
      spawnSlashWave(hero.pos.clone().addScaledVector(f, 0.6), f, 0x7dd3fc, 2.1, 16, 0.3, 1.0, 4.2);
      sfxSlash();
    } else if (id === 4) {
      // تنفس القمر — heal 45%
      hero.hp = Math.min(stats.maxHp, hero.hp + stats.maxHp * 0.45);
      showToast('تنفس القمر: استعدت الصحة');
      updateHUD();
    }
    skillCooldowns[id] = SKILLS_DEF[id].cd;
    updateSkillUI();
  }

  /* =========================================================================
   * 8. GAME LOOP (rebuilt — was stranded inside a click handler)
   * ========================================================================= */
  let lastT = performance.now();
  function animate(now) {
    requestAnimationFrame(animate);
    const dt = Math.min(0.05, Math.max(0.0005, (now - lastT) / 1000));
    lastT = now;

''' + loop_body + r'''
    updateSkillUI();
  }

'''

src = src[:i_start] + NEW + src[i_sec9 - len("  /* =========================================================================\n") :]

# ---- 3. build version
src = src.replace("const BUILD_VERSION = 'v1.2.3';", "const BUILD_VERSION = 'v2.7.0';")
src = src.replace('<div id="build-badge">BUILD v1.2.3</div>', '<div id="build-badge">BUILD v2.7.0</div>')

# ---- 3a. a cool rim light so the black kimono reads against the dark ground
src = src.replace("      document.getElementById('touch-controls').classList.remove('hidden');", "      document.getElementById('touch-controls').classList.remove('hidden');\n      document.getElementById('desktop-skills').classList.add('hidden');")
src = src.replace("      if (Math.abs(x) < 5 && z < 8 && z > -16) continue;", "      if (Math.abs(x) < 5 && z < 8 && z > -16) continue;\n      if (Math.hypot(x - 0, z - 11) < 12) continue;")
src = src.replace("scene.add(dirLight);", "scene.add(dirLight);\n  const rimLight = new THREE.DirectionalLight(0x9fb8ff, 0.55);\n  rimLight.position.set(-14, 10, -16);\n  scene.add(rimLight);")

# ---- 3b. tighter third-person camera so the hero reads
src = src.replace("const camDist = 8.2;", "const camDist = 4.9;")
src = src.replace("camera.lookAt(hero.pos.x, hero.pos.y + 1.45, hero.pos.z);", "camera.lookAt(hero.pos.x, hero.pos.y + 1.25, hero.pos.z);")
src = src.replace("let camPitch = 0.32;", "let camPitch = 0.30;")
src = src.replace("hero.pos.y + Math.sin(camPitch) * camDist + 1.8,", "hero.pos.y + Math.sin(camPitch) * camDist + 1.45,")

# ---- 3c. dusk palette: red horizon sky, near-black trees, dark ground, drifting petals
src = src.replace("scene.fog = new THREE.FogExp2(0x3a2438, 0.015);", "scene.fog = new THREE.FogExp2(0x2a1018, 0.027);")
src = src.replace("scene.fog.color.setHex(0x3a2438);", "scene.fog.color.setHex(0x2a1018);")
src = src.replace("scene.fog.density = 0.015;", "scene.fog.density = 0.027;")
src = src.replace("sgrad.addColorStop(0.0, '#090b1f');", "sgrad.addColorStop(0.0, '#07040a');")
src = src.replace("sgrad.addColorStop(0.38, '#1e1636');", "sgrad.addColorStop(0.34, '#170810');")
src = src.replace("sgrad.addColorStop(0.68, '#7a2e4d');", "sgrad.addColorStop(0.44, '#380d16');")
src = src.replace("sgrad.addColorStop(0.88, '#e87c4b');", "sgrad.addColorStop(0.50, '#8e2a20');")
src = src.replace("sgrad.addColorStop(1.0, '#f5b067');", "sgrad.addColorStop(0.54, '#c4502f');")
src = src.replace("toonMat(0x3d382d)", "toonMat(0x241c1a)")
src = src.replace("toonMat(0x3f2d22)", "toonMat(0x1a1210)")
src = src.replace("toonMat(i === 0 ? 0x1d4d3a : 0x266347)", "toonMat(i === 0 ? 0x13241d : 0x1a3026)")
src = src.replace("toonMat(0x6b6a72)", "toonMat(0x3a3a42)")
src = src.replace("toonMat(0x52515a)", "toonMat(0x2e2e36)")

PET = """
  // drifting red petals
  let petalField = null;
  (function makePetals() {
    const N = 260;
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 46;
      pos[i * 3 + 1] = Math.random() * 9;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 46;
    }
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({ color: 0xd8453a, size: 0.16, transparent: true, opacity: 0.85, sizeAttenuation: true, depthWrite: false });
    petalField = new THREE.Points(geo, mat);
    petalField.frustumCulled = false;
    scene.add(petalField);
  })();
"""
HERO_HDR = "  /* =========================================================================\n   * 4. GENSHIN-STYLE SAMURAI HERO"
src = src.replace(HERO_HDR, PET + "\n" + HERO_HDR, 1)

PET_UPDATE = """    if (petalField) {
      const a = petalField.geometry.attributes.position;
      for (let i = 0; i < a.count; i++) {
        let y = a.getY(i) - dt * (0.45 + (i % 7) * 0.06);
        let x = a.getX(i) + Math.sin(now * 0.0006 + i) * dt * 0.35;
        if (y < -0.4) { y = 8 + Math.random() * 3; x = hero.pos.x + (Math.random() - 0.5) * 34; }
        a.setY(i, y); a.setX(i, x);
      }
      a.needsUpdate = true;
    }
    renderer.render(scene, camera);"""
src = src.replace("    renderer.render(scene, camera);", PET_UPDATE, 1)

# ---- 3d. palette pass 2: black trees, darker ground, in-palette enemies
src = src.replace("toonMat(i === 0 ? 0x13241d : 0x1a3026)", "toonMat(i === 0 ? 0x0b0f0c : 0x111713)")
src = src.replace("toonMat(0x241c1a)", "toonMat(0x1a1513)")
src = src.replace("toonMat(0x1a1210)", "toonMat(0x100c0a)")
src = src.replace("0x5c2c59", "0x1e1620")
src = src.replace("isBoss ? 0x22101e : 0x3b1d2e", "isBoss ? 0x1a0a12 : 0x140d12")
src = src.replace("boss: 0x8b1e4d", "boss: 0x2a0f16")
src = src.replace("boss: 0x1d4ed8", "boss: 0x101a2a")
src = src.replace("boss: 0xb91c1c", "boss: 0x2a0a0a")
src = src.replace("boss: 0x0f766e", "boss: 0x0f1a16")
src = src.replace("toonMat(pal.ground)", "toonMat(pal.ground)")
src = src.replace("ground: 0x3a2e3f", "ground: 0x1c1719")
src = src.replace("ground: 0x2a3b47", "ground: 0x141a20")
src = src.replace("ground: 0x452d2a", "ground: 0x201614")
src = src.replace("ground: 0x253d32", "ground: 0x121a16")

# ---- 3f. input: one finger drags the camera anywhere on the game view (over buttons too);
#           controls fire on release, and only when the finger stayed put
src = src.replace("""  renderer.domElement.addEventListener('pointerdown', (e) => {
    if (!gameStarted) return;
    if (e.button === 0) {
      e.preventDefault();
      e.stopPropagation();
      performAttack();
    }""", """  renderer.domElement.addEventListener('pointerdown', (e) => {
    if (!gameStarted) return;
    if (e.button === 0 && e.pointerType === 'mouse') {
      performAttack();
    }""")

# the per-button handlers are replaced by one delegated tap handler below
src = src.replace("""  atkBtn.addEventListener('pointerdown', (e) => { e.preventDefault(); e.stopPropagation(); performAttack(); });
  atkBtn.addEventListener('touchstart', (e) => { e.preventDefault(); e.stopPropagation(); performAttack(); }, { passive: false });
  const dodgeBtn = document.getElementById('t-btn-dodge');
  dodgeBtn.addEventListener('touchstart', (e) => { e.preventDefault(); performDodge(); }, { passive: false });
  dodgeBtn.addEventListener('click', performDodge);
  document.getElementById('t-btn-interact').addEventListener('click', triggerInteract);
  document.querySelectorAll('.skill-btn').forEach(btn => {
    btn.addEventListener('click', () => castSkill(Number(btn.dataset.skill)));
  });""", """  // controls are handled by the delegated tap handler further down""")

src = src.replace("""  renderer.domElement.addEventListener('pointerdown', (e) => {
    if (!gameStarted) return;
    if (e.button === 0 && e.pointerType === 'mouse') {
      performAttack();
    }
    isDragging = true;
    lastMouseX = e.clientX;
    lastMouseY = e.clientY;
  });
  window.addEventListener('mouseup', () => { isDragging = false; });
  window.addEventListener('mousemove', (e) => {
    if (!isDragging || !gameStarted) return;
    camYaw -= (e.clientX - lastMouseX) * 0.006;
    camPitch = Math.max(0.12, Math.min(0.85, camPitch + (e.clientY - lastMouseY) * 0.005));
    lastMouseX = e.clientX;
    lastMouseY = e.clientY;
  });""", """  renderer.domElement.addEventListener('pointerdown', (e) => {
    if (!gameStarted) return;
    if (e.button === 0 && e.pointerType === 'mouse') {
      performAttack();
    }
  });
  // One finger anywhere on the game view turns the camera, including over a button.
  // A control only fires when the finger goes down and up without travelling.
  const TAP_SLOP = 12;
  const noDragZone = (el) => !!(el && el.closest && el.closest('#joystick-base, #menu-modal, #start-screen, input, textarea, select'));
  const fireControl = (el) => {
    if (!el || !el.closest) return false;
    const btn = el.closest('button');
    if (!btn) return false;
    if (btn.id === 't-btn-attack') { performAttack(); return true; }
    if (btn.id === 't-btn-dodge') { performDodge(); return true; }
    if (btn.id === 't-btn-interact') { triggerInteract(); return true; }
    if (btn.classList && btn.classList.contains('skill-btn')) { castSkill(Number(btn.dataset.skill)); return true; }
    return false;
  };
  let dragPointerId = null, dragMoved = 0, tapEl = null;
  window.addEventListener('pointerdown', (e) => {
    if (!gameStarted || noDragZone(e.target)) return;
    if (dragPointerId !== null) return;
    tapEl = e.target; dragMoved = 0;
    dragPointerId = e.pointerId;
    isDragging = true;
    lastMouseX = e.clientX; lastMouseY = e.clientY;
  }, { passive: true });
  window.addEventListener('pointermove', (e) => {
    if (!gameStarted || e.pointerId !== dragPointerId || !isDragging) return;
    const dx = e.clientX - lastMouseX, dy = e.clientY - lastMouseY;
    dragMoved += Math.abs(dx) + Math.abs(dy);
    camYaw -= dx * 0.006;
    camPitch = Math.max(0.12, Math.min(0.85, camPitch + dy * 0.005));
    lastMouseX = e.clientX; lastMouseY = e.clientY;
  }, { passive: true });
  const endDrag = (e) => {
    if (dragPointerId === null || (typeof e.pointerId === 'number' && e.pointerId !== dragPointerId)) return;
    dragPointerId = null; isDragging = false;
    if (e.type === 'pointerup' && dragMoved < TAP_SLOP && tapEl) fireControl(tapEl);
    tapEl = null;
  };
  window.addEventListener('pointerup', endDrag);
  window.addEventListener('pointercancel', endDrag);
  // a drag that ends on a button must not also press it
  window.addEventListener('click', (e) => {
    if (dragMoved >= TAP_SLOP && e.target && e.target.closest && e.target.closest('button')) {
      e.stopPropagation(); e.preventDefault();
    }
  }, true);""")

# ---- 3h. tell the player how to look around (Arabic first, English under it)
src = src.replace("""        <div class="mt-5 text-[11px] text-amber-100/60">""", """        <div class="mt-3 text-xs font-bold text-amber-100/90 leading-relaxed">
          على الموبايل: اسحب بإصبع واحد في أي مكان فاضي من الشاشة لتدوير الكاميرا
          <div class="text-[10px] font-normal text-amber-100/60 mt-1">On mobile: drag with one thumb anywhere on the screen to look around</div>
        </div>
        <div class="mt-4 text-[11px] text-amber-100/60">""")

# HUD hint, touch mode only, fades after a few seconds
src = src.replace("""    <div id="touch-controls" class="fixed inset-0 z-25 pointer-events-none hidden flex items-end justify-between p-4 sm:p-6">""",
"""    <div id="look-hint" class="fixed left-1/2 -translate-x-1/2 z-30 pointer-events-none hidden" style="top: 74px;">
      <div class="anime-panel rounded-full px-4 py-2 text-xs font-bold text-amber-100/90">اسحب بإصبعك لتدوير الكاميرا · drag to look</div>
    </div>
    <div id="touch-controls" class="fixed inset-0 z-25 pointer-events-none hidden flex items-end justify-between p-4 sm:p-6">""")

src = src.replace("""      document.getElementById('touch-controls').classList.remove('hidden');
      document.getElementById('desktop-skills').classList.add('hidden');""",
"""      document.getElementById('touch-controls').classList.remove('hidden');
      document.getElementById('desktop-skills').classList.add('hidden');
      const lh = document.getElementById('look-hint');
      if (lh) { lh.classList.remove('hidden'); setTimeout(() => lh.classList.add('hidden'), 6000); }""")

# ---- 4. expose internals for the dev harness (inert in normal play)
hook = """  window.__G = { hero, keys, performAttack, performDodge, castSkill, buildOverworld, enterTowerFloor,
    getSave: () => save, scene, camera, renderer, heroGroup, worldGroup, enemies, getStarted: () => gameStarted,
    getMode: () => currentMode, getFloor: () => currentFloor, setCamYaw: v => { camYaw = v; } };

  // Initial world preview behind start screen
"""
src = src.replace("  // Initial world preview behind start screen\n", hook, 1)


# ---- 3i. portrait rotate gate: an unmissable Arabic prompt while the phone is upright
CSS_GATE = """    #rotate-gate { position: fixed; inset: 0; z-index: 9000; display: none; align-items: center; justify-content: center; flex-direction: column; gap: 16px; background: radial-gradient(circle at 50% 40%, #2c0c13 0%, #08050a 74%); color: #fde9c8; text-align: center; padding: 28px; }
    body.show-rotate-gate #rotate-gate { display: flex; }
    #rotate-gate .rg-icon { width: 132px; height: 132px; animation: rg-turn 2.4s ease-in-out infinite; }
    #rotate-gate .rg-title { font-size: 34px; font-weight: 900; line-height: 1.3; color: #ffe6b8; text-shadow: 0 0 20px rgba(255,140,60,0.45); }
    #rotate-gate .rg-sub { font-size: 15px; font-weight: 700; color: #f4b183; letter-spacing: 0.4px; }
    #rotate-gate .rg-note { font-size: 13px; color: #d9b48c; opacity: 0.85; }
    @keyframes rg-turn { 0%, 18% { transform: rotate(0deg); } 55%, 100% { transform: rotate(90deg); } }
"""
CSS_ANCHOR = """    #game-canvas-wrap {
      position: absolute;"""
assert CSS_ANCHOR in src, 'css anchor missing'
src = src.replace(CSS_ANCHOR, CSS_GATE + CSS_ANCHOR, 1)

GATE_HTML = """<div id="rotate-gate" role="alert">
  <svg class="rg-icon" viewBox="0 0 100 100" fill="none" aria-hidden="true">
    <rect x="31" y="17" width="38" height="66" rx="9" stroke="#ffcf9b" stroke-width="5"/>
    <rect x="43" y="74" width="14" height="4" rx="2" fill="#ffcf9b"/>
    <path d="M19 64a38 38 0 0 1 7-45" stroke="#ff8f4d" stroke-width="5" stroke-linecap="round"/>
    <path d="M12 50l9 15 13-8" stroke="#ff8f4d" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>
  <div class="rg-title">\u0644\u0641\u0651 \u0627\u0644\u0645\u0648\u0628\u0627\u064a\u0644 \u0623\u0641\u0642\u064a</div>
  <div class="rg-sub">Rotate your phone to landscape</div>
  <div class="rg-note">\u0627\u0644\u0644\u0639\u0628\u0629 \u0628\u062a\u0634\u062a\u063a\u0644 \u0628\u0627\u0644\u0639\u0631\u0636 \u0628\u0633</div>
</div>
</body>"""
assert src.count('</body>') == 1, 'body tag count'
src = src.replace('</body>', GATE_HTML, 1)

JS_GATE = """  const orientState = { fullscreen: 'none', lock: 'none' };
  function rotateGateShouldShow() {
    const touch = touchModeEnabled || ('ontouchstart' in window) || navigator.maxTouchPoints > 0;
    return touch && window.innerHeight > window.innerWidth;
  }
  function updateRotateGate() {
    document.body.classList.toggle('show-rotate-gate', rotateGateShouldShow());
    window.__orient = { fullscreen: orientState.fullscreen, lock: orientState.lock,
      portrait: window.innerHeight > window.innerWidth,
      gate: document.body.classList.contains('show-rotate-gate'),
      cssRotated: document.body.classList.contains('force-landscape-fallback') };
  }
  window.addEventListener('resize', updateRotateGate);
  window.addEventListener('orientationchange', updateRotateGate);
  document.addEventListener('fullscreenchange', updateRotateGate);
  if (screen.orientation && screen.orientation.addEventListener) screen.orientation.addEventListener('change', updateRotateGate);
  updateRotateGate();

  function applyLandscapeFallbackIfNeeded() {
    const isPortrait = window.innerHeight > window.innerWidth;
    document.body.classList.toggle('force-landscape-fallback', isPortrait);
    resizeViewport();
    updateRotateGate();
  }

  function enableAutoLandscape() {
    touchModeEnabled = true;
    updateRotateGate();
    const el = document.documentElement;
    const lockIt = () => {
      if (screen.orientation && screen.orientation.lock) {
        return screen.orientation.lock('landscape').then(() => {
          orientState.lock = 'ok';
          document.body.classList.remove('force-landscape-fallback');
          resizeViewport(); updateRotateGate();
        }).catch((e) => {
          orientState.lock = 'failed:' + ((e && e.name) || 'error');
          applyLandscapeFallbackIfNeeded();
        });
      }
      orientState.lock = 'unsupported';
      applyLandscapeFallbackIfNeeded();
      return Promise.resolve();
    };
    const req = el.requestFullscreen || el.webkitRequestFullscreen;
    if (req) {
      let pr = null;
      try { pr = req.call(el, { navigationUI: 'hide' }); } catch (e) { orientState.fullscreen = 'denied'; }
      if (pr && pr.then) {
        pr.then(() => { orientState.fullscreen = 'ok'; return lockIt(); })
          .catch(() => { orientState.fullscreen = 'denied'; lockIt(); });
        return;
      }
    } else {
      orientState.fullscreen = 'none';
    }
    lockIt();
  }
"""
OLD_JS = """  function applyLandscapeFallbackIfNeeded() {
    const isPortrait = window.innerHeight > window.innerWidth;
    document.body.classList.toggle('force-landscape-fallback', isPortrait);
    resizeViewport();
  }

  function enableAutoLandscape() {
    touchModeEnabled = true;
    const el = document.documentElement;
    try {
      const req = el.requestFullscreen || el.webkitRequestFullscreen;
      if (req) req.call(el).catch(() => {});
    } catch (e) {}
    try {
      if (screen.orientation && screen.orientation.lock) {
        screen.orientation.lock('landscape').then(() => {
          document.body.classList.remove('force-landscape-fallback');
          resizeViewport();
        }).catch(() => {
          applyLandscapeFallbackIfNeeded();
        });
      } else {
        applyLandscapeFallbackIfNeeded();
      }
    } catch (e) {
      applyLandscapeFallbackIfNeeded();
    }
  }
"""
assert OLD_JS in src, 'js anchor missing'
src = src.replace(OLD_JS, JS_GATE, 1)

open(OUT / "index.html", "w", encoding="utf-8").write(src)
print("wrote", OUT / "index.html", len(src), "bytes")

# syntax check the inline script
s = src.rindex("<script>"); e = src.rindex("</script>")
open("/tmp/check.js", "w", encoding="utf-8").write(src[s+8:e])
