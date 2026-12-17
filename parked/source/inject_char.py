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
RIG = r"""  let heroRig = null;
  const PRIM_HERO = heroGroup.children.slice();
  (function loadHeroModel() {
    if (!window.HeroRig || !THREE.GLTFLoader) return;
    new THREE.GLTFLoader().load('hero.vrm', (gltf) => {
      try {
        const RIGID = /[?&]rigid=1/.test(location.search);
        heroRig = window.HeroRig(THREE, gltf.scene, { rigid: RIGID });
        heroRig.root.traverse(o => { if (o.isMesh || o.isSkinnedMesh) o.frustumCulled = false; });
        heroGroup.add(heroRig.root);
        for (const c of PRIM_HERO) c.visible = false;
        const badge = document.getElementById('build-badge');
        if (badge) badge.textContent = BUILD_VERSION + ' · بطل أنمي';
        window.__heroReady = true;
      } catch (err) {
        console.warn('hero rig failed, keeping primitives', err);
      }
    }, undefined, (err) => console.warn('hero model failed to load', err));
  })();

"""
src = src.replace(world_hdr, RIG + world_hdr, 1)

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
