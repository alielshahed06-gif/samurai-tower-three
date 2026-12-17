import pathlib
b = pathlib.Path("/workspace/build")
src = (b / "index.html").read_text(encoding="utf-8")

gltf_src = pathlib.Path("/workspace/lab/vendor/GLTFLoader.js").read_text(encoding="utf-8")
skin_src = pathlib.Path("/workspace/lab/skin.js").read_text(encoding="utf-8")
char_src = pathlib.Path("/workspace/lab/char.js").read_text(encoding="utf-8")

# 1. inline the loader + character module before the game script
marker = "  <!-- Google Font"
assert marker in src
src = src.replace(marker, "<script>\n" + gltf_src + "\n</script>\n<script>\n" + skin_src + "\n</script>\n<script>\n" + char_src + "\n</script>\n" + marker, 1)

# 2. hero rig loader, inserted just before the world builder
world_hdr = "  /* =========================================================================\n   * 5. WORLD & 50-FLOOR TOWER BUILDER"
assert world_hdr in src
GATE_JS = r"""  /* ---- anime hero rig, load-before-start gate (PARKED - not deployed). ---- */
  /* The blocky primitives are hidden from the first frame and the start buttons stay
     disabled until the GLB has loaded, so there is no visible swap two seconds into play.
     If the load fails, the primitives come back and play is allowed. */
  let heroRig = null;
  const PRIM_HERO = heroGroup.children.slice();
  for (const c of PRIM_HERO) c.visible = false;
  const heroStatus = document.getElementById('hero-load-status');
  const startBtns = ['btn-start', 'btn-start-touch'].map(id => document.getElementById(id)).filter(Boolean);
  const gateStart = (on) => startBtns.forEach(b => { b.disabled = !on; b.style.opacity = on ? '1' : '0.45'; b.style.pointerEvents = on ? 'auto' : 'none'; });
  gateStart(false);
  const heroFailed = (why) => {
    console.warn('hero model failed', why);
    for (const c of PRIM_HERO) c.visible = true;
    if (heroStatus) heroStatus.textContent = '\u062a\u0639\u0630\u0631 \u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0628\u0637\u0644 \u2014 \u062d\u062f\u0651\u062b \u0627\u0644\u0635\u0641\u062d\u0629';
    gateStart(true);
  };
  (function loadHeroModel() {
    if (!window.HeroRig || !THREE.GLTFLoader) { heroFailed('no loader'); return; }
    new THREE.GLTFLoader().load('hero.vrm', (gltf) => {
      try {
        const RIGID = /[?&]rigid=1/.test(location.search);
        heroRig = window.HeroRig(THREE, gltf.scene, { rigid: RIGID });
        heroRig.root.traverse(o => { if (o.isMesh || o.isSkinnedMesh) o.frustumCulled = false; });
        heroGroup.add(heroRig.root);
        for (const c of PRIM_HERO) c.visible = false;
        const badge = document.getElementById('build-badge');
        if (badge) badge.textContent = BUILD_VERSION + ' \u00b7 \u0628\u0637\u0644 \u0623\u0646\u0645\u064a';
        window.__heroReady = true;
        if (heroStatus) heroStatus.textContent = '';
        gateStart(true);
      } catch (err) { heroFailed(err); }
    }, (xhr) => {
      if (heroStatus && xhr.total) heroStatus.textContent = '\u062c\u0627\u0631\u064a \u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0628\u0637\u0644 ' + Math.round(xhr.loaded / xhr.total * 100) + '%';
    }, (err) => heroFailed(err));
  })();

"""
src = src.replace(world_hdr, GATE_JS + world_hdr, 1)

# 3. attack origin follows the katana when the rig is live
src = src.replace("      blade.getWorldPosition(bladeTip);",
                  "      if (heroRig) bladeTip.copy(heroRig.tip()); else blade.getWorldPosition(bladeTip);")

# 4. wrap the primitive animation block
a = "    // Smooth Genshin-style leg + hair + obi animation"
bm = "    obiTails.forEach((t, idx) => {\n      t.rotation.x = 0.18 + runRatio * 0.65 + Math.sin(now * 0.005 + idx) * 0.09;\n    });"
assert a in src and bm in src
i1 = src.index(a); i2 = src.index(bm) + len(bm)
src = src[:i1] + "    if (heroRig) {\n      heroRig.update(hero, dt, now);\n    } else {\n" + src[i1:i2] + "\n    }" + src[i2:]

(b / "index.html").write_text(src, encoding="utf-8")
s = src.rindex("<script>"); e = src.rindex("</script>")
pathlib.Path("/tmp/check.js").write_text(src[s+8:e], encoding="utf-8")
print("injected, total", len(src), "bytes")
