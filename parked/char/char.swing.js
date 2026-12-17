// Anime swordsman for the samurai tower game.
// Face + hair crown come from the VRM head; body, kimono, sash, katana are built here.
// Garments are SkinnedMeshes bound to the VRM skeleton so they deform with the animation.
// Pass {rigid:true} to bind them rigidly to single bones instead (comparison mode).
(function () {
  const KIMONO_TOP = '#17141d';
  const PLAIN = 0x171420;

  function makeGrad(THREE) {
    const c = document.createElement('canvas'); c.width = 4; c.height = 1;
    const x = c.getContext('2d');
    ['#3c3c48', '#8a8a98', '#c9c9d6', '#ffffff'].forEach((col, i) => { x.fillStyle = col; x.fillRect(i, 0, 1, 1); });
    const t = new THREE.CanvasTexture(c); t.minFilter = t.magFilter = THREE.NearestFilter; return t;
  }

  function crestTexture(THREE) {
    const c = document.createElement('canvas'); c.width = c.height = 512;
    const x = c.getContext('2d');
    x.fillStyle = KIMONO_TOP; x.fillRect(0, 0, 512, 512);
    const crest = (cx, cy, r) => {
      x.fillStyle = '#efe9dd';
      x.beginPath(); x.arc(cx, cy, r, 0, Math.PI * 2); x.fill();
      x.fillStyle = KIMONO_TOP;
      x.beginPath(); x.arc(cx + r * 0.42, cy - r * 0.34, r * 0.86, 0, Math.PI * 2); x.fill();
    };
    [[104,96,19],[168,150,13],[150,86,11],
     [318,268,17],[372,318,11],[344,232,9],
     [126,404,15]]
      .forEach(([a, b, r]) => crest(a, b, r));
    return new THREE.CanvasTexture(c);
  }

  function bandageTexture(THREE) {
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const x = c.getContext('2d');
    x.fillStyle = '#e9e2d2'; x.fillRect(0, 0, 64, 64);
    x.strokeStyle = '#bdb3a0'; x.lineWidth = 3;
    for (let i = -64; i < 128; i += 12) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i + 64, 64); x.stroke(); }
    return new THREE.CanvasTexture(c);
  }

  // Sweeps a tube through a polyline with a radius at each point.
  function sweepGeo(THREE, pts, radii, radial, squashZ) {
    const X = new THREE.Vector3(1, 0, 0);
    const SUB = 6;
    const samples = [], rs = [];
    for (let i = 0; i < pts.length - 1; i++) {
      for (let k = 0; k < SUB; k++) {
        const t = k / SUB;
        samples.push(pts[i].clone().lerp(pts[i + 1], t));
        rs.push(radii[i] * (1 - t) + radii[i + 1] * t);
      }
    }
    samples.push(pts[pts.length - 1].clone());
    rs.push(radii[radii.length - 1]);
    const verts = [], idxs = [], uvs = [];
    const dir = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3();
    for (let i = 0; i < samples.length; i++) {
      const a = samples[Math.max(0, i - 1)], b = samples[Math.min(samples.length - 1, i + 1)];
      dir.subVectors(b, a).normalize();
      right.crossVectors(dir, X);
      if (right.lengthSq() < 1e-8) right.set(0, 0, 1); else right.normalize();
      up.crossVectors(right, dir).normalize();
      const r = rs[i];
      for (let k = 0; k < radial; k++) {
        const ang = (k / radial) * Math.PI * 2;
        const v = samples[i].clone()
          .addScaledVector(right, Math.cos(ang) * r)
          .addScaledVector(up, Math.sin(ang) * r * (squashZ || 1));
        verts.push(v.x, v.y, v.z);
        uvs.push(k / radial, i / (samples.length - 1));
      }
    }
    for (let i = 0; i < samples.length - 1; i++) {
      for (let k = 0; k < radial; k++) {
        const a = i * radial + k, b = i * radial + (k + 1) % radial;
        const c = (i + 1) * radial + k, d = (i + 1) * radial + (k + 1) % radial;
        idxs.push(a, c, b, b, c, d);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.setIndex(idxs);
    g.computeVertexNormals();
    return g;
  }

  window.buildHero = function (THREE, gltfScene, opts) {
    opts = opts || {};
    const rigid = !!opts.rigid;
    const root = gltfScene;
    root.updateMatrixWorld(true);
    const B = {};
    root.traverse(o => { if (o.isBone) B[o.name] = o; });

    // ---------- 1. reshape the skeleton: taller, leaner, longer legs ----------
    const setWorld = (name, x, y, z) => {
      const b = B[name]; if (!b) return;
      b.parent.updateMatrixWorld(true);
      b.position.copy(new THREE.Vector3(x, y, z).applyMatrix4(new THREE.Matrix4().copy(b.parent.matrixWorld).invert()));
      b.updateMatrixWorld(true);
    };
    B['hips'].position.set(0, 0.95, -0.03);
    B['head_1'].scale.setScalar(0.95);
    root.updateMatrixWorld(true);
    setWorld('spine', 0, 1.10, -0.01);
    setWorld('chest', 0, 1.28, -0.01);
    setWorld('neck', 0, 1.52, -0.02);
    for (const s of ['L', 'R']) {
      const sx = s === 'L' ? 1 : -1;
      setWorld('shoulder' + s, sx * 0.055, 1.46, 0.0);
      setWorld('upper_arm' + s, sx * 0.17, 1.45, 0.0);
      setWorld('forearm' + s, sx * 0.44, 1.44, 0.0);
      setWorld('hand' + s, sx * 0.69, 1.43, 0.0);
      setWorld('thigh' + s, sx * 0.10, 0.94, 0.0);
      setWorld('shin' + s, sx * 0.10, 0.52, 0.0);
      setWorld('foot' + s, sx * 0.10, 0.09, 0.0);
    }

    // ---------- 2. lift the head group onto the new neck ----------
    const headGrp = root.getObjectByName('head');
    const hairGrp = root.getObjectByName('hair');
    for (const gp of [headGrp, hairGrp]) {
      if (!gp) continue;
      gp.position.y += 0.235;
      gp.updateMatrixWorld(true);
      B['neck'].attach(gp);
    }
    root.updateMatrixWorld(true);

    // ---------- 9. rest pose: arms down ----------
    const rotateWorld = (bone, axis, angle) => {
      const parentQ = new THREE.Quaternion(); bone.parent.getWorldQuaternion(parentQ);
      const bw = new THREE.Quaternion(); bone.getWorldQuaternion(bw);
      const q = new THREE.Quaternion().setFromAxisAngle(axis, angle);
      bone.quaternion.copy(parentQ.invert().multiply(q.multiply(bw)));
      bone.updateMatrixWorld(true);
    };
    const Z = new THREE.Vector3(0, 0, 1), X = new THREE.Vector3(1, 0, 0);
    rotateWorld(B['upper_armL'], Z, -1.30); rotateWorld(B['upper_armR'], Z, 1.30);
    rotateWorld(B['upper_armL'], X, 0.12); rotateWorld(B['upper_armR'], X, 0.12);
    rotateWorld(B['forearmL'], X, -0.35); rotateWorld(B['forearmR'], X, -0.35);
    rotateWorld(B['forearmL'], Z, -0.1); rotateWorld(B['forearmR'], Z, 0.1);
    root.updateMatrixWorld(true);


    // ---------- 3. keep only the head + crown hair from the VRM ----------
    root.traverse(o => {
      if (!o.isMesh) return;
      const mn = (o.material && o.material.name) || '';
      const keep = o.name.startsWith('head') || o.name === 'hair_1';
      if (!keep) { o.visible = false; return; }
      o.frustumCulled = false;
    });

    const grad = makeGrad(THREE);
    const toon = (color, map, extra) => new THREE.MeshToonMaterial(Object.assign({ color, gradientMap: grad, map: map || null }, extra || {}));
    const outlineMat = new THREE.MeshBasicMaterial({ color: 0x08060c, side: THREE.BackSide });

    root.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      const mn = (o.material && o.material.name) || '';
      if (mn === 'body_bake') o.material = toon(0xffe9dc, o.material.map);
      else if (mn === 'eye') o.material = new THREE.MeshBasicMaterial({ map: o.material.map });
      else if (mn === 'eye_trans') o.material = new THREE.MeshBasicMaterial({ map: o.material.map, transparent: true, alphaTest: 0.35 });
      else if (mn === 'hair') o.material = toon(0x0e0c13, o.material.map);
    });

    // ---------- 4. materials ----------
    const blackKimono = toon(0xffffff, crestTexture(THREE));
    const plainBlack = toon(PLAIN);
    const skin = toon(0xf3ddd0);
    const neckSkin = toon(0xf0d6c8);
    const cream = toon(0xd9d0b6);
    const legDark = toon(0x17161c);
    const glove = toon(0x1b1723);
    const darkCord = toon(0x241b22);
    const steel = new THREE.MeshBasicMaterial({ color: 0xdfe9f5 });
    const bandage = toon(0xcdc4b6, bandageTexture(THREE));

    const g = new THREE.Group();
    const P = n => { const v = new THREE.Vector3(); B[n].getWorldPosition(v); return v; };
    const outlineOf = (mesh, s) => { const o = new THREE.Mesh(mesh.geometry, outlineMat); o.scale.setScalar(s); mesh.add(o); };
    const attachTo = (mesh, bone, s) => {
      if (s) outlineOf(mesh, s);
      B[bone].attach(mesh);
      return mesh;
    };
    const limb = (a, b, r1, r2, mat, seg) => {
      const dir = new THREE.Vector3().subVectors(b, a); const len = dir.length();
      const m = new THREE.Mesh(new THREE.CylinderGeometry(r2, r1, len, seg || 10, 1), mat);
      m.position.copy(a).addScaledVector(dir, 0.5);
      m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
      return m;
    };

    // ---------- 5. body: limbs are rigid (one bone each, which is correct) ----------
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.11, 0.48, 14, 1), skin);
    torso.position.set(0, 1.21, -0.01); attachTo(torso, 'spine', 1.04);
    const pelvis = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.115, 0.2, 12), skin);
    pelvis.position.set(0, 0.99, -0.01); attachTo(pelvis, 'hips', 1.04);
    const neckM = new THREE.Mesh(new THREE.CylinderGeometry(0.040, 0.050, 0.10, 10), neckSkin);
    neckM.position.set(0, 1.485, -0.035); attachTo(neckM, 'neck', 1.05);

    for (const s of ['L', 'R']) {
      const sx = s === 'L' ? 1 : -1;
      const sh = P('upper_arm' + s), el = P('forearm' + s), wr = P('hand' + s);
      attachTo(limb(sh, el, 0.058, 0.046, skin), 'upper_arm' + s, 1.05);
      attachTo(limb(el, wr, 0.046, 0.036, s === 'R' ? bandage : skin), 'forearm' + s, 1.05);
      const hand = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.088, 0.072), glove);
      hand.position.copy(wr).add(new THREE.Vector3(sx * 0.028, -0.005, 0.005));
      attachTo(hand, 'hand' + s, 1.04);
      const th = P('thigh' + s), kn = P('shin' + s), an = P('foot' + s);
      attachTo(limb(th, kn, 0.075, 0.058, legDark), 'thigh' + s, 1.05);
      attachTo(limb(kn, an, 0.056, 0.040, legDark), 'shin' + s, 1.05);
      const foot = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.06, 0.22), darkCord);
      foot.position.set(an.x, an.y - 0.02, an.z + 0.06);
      attachTo(foot, 'foot' + s, 1.05);
    }

    // ---------- 6. garments (skinned to the skeleton) ----------
    const seg = (name, a, b, radius) => ({ name, a, b, radius });
    const SEGS = {
      spine: [seg('hips', P('hips'), P('spine'), 1.0), seg('spine', P('spine'), P('chest'), 1.0), seg('chest', P('chest'), P('neck'), 1.2)],
      skirt: [seg('hips', P('hips'), P('spine'), 1.15), seg('thighL', P('thighL'), P('shinL'), 0.95), seg('thighR', P('thighR'), P('shinR'), 0.95)],
      sleeveL: [seg('chest', P('chest'), P('neck'), 0.40), seg('upper_armL', P('upper_armL'), P('forearmL'), 1.25), seg('forearmL', P('forearmL'), P('handL'), 1.0)],
      sleeveR: [seg('chest', P('chest'), P('neck'), 0.40), seg('upper_armR', P('upper_armR'), P('forearmR'), 1.25), seg('forearmR', P('forearmR'), P('handR'), 1.0)]
    };
    const bonesFor = names => names.map(n => B[n]).filter(Boolean);
    const garment = (mesh, segs, bones, rigidBone) => {
      if (rigid) {
        if (rigidBone) B[rigidBone].attach(mesh);
        else g.add(mesh);
        return mesh;
      }
      return window.skinGarment(THREE, mesh, segs, bones, root);
    };

    // coat
    const coat = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.165, 0.52, 16, 4, true), blackKimono);
    coat.position.set(0, 1.24, -0.005);
    garment(coat, SEGS.spine, bonesFor(['hips', 'spine', 'chest', 'neck']), 'spine');

    // collar strips
    for (const sx of [1, -1]) {
      const strip = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.34, 0.035), plainBlack);
      strip.position.set(sx * 0.085, 1.31, 0.135);
      strip.rotation.z = sx * 0.30; strip.rotation.x = -0.12;
      garment(strip, SEGS.spine, bonesFor(['hips', 'spine', 'chest', 'neck']), 'chest');
    }

    // high collar: closes the jawline and plugs the coat's open top so no skin shows through
    const shoulderCap = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.150, 0.10, 16, 1, true), plainBlack);
    shoulderCap.position.set(0, 1.487, -0.005);
    garment(shoulderCap, SEGS.spine, bonesFor(['hips', 'spine', 'chest', 'neck']), 'chest');
    const collarBand = new THREE.Mesh(new THREE.CylinderGeometry(0.070, 0.086, 0.13, 12, 1, true), plainBlack);
    collarBand.position.set(0, 1.505, -0.03);
    garment(collarBand, SEGS.spine, bonesFor(['hips', 'spine', 'chest', 'neck']), 'neck');

    // sleeves: a cloth tube hugging the arm, weight at the cuff
    for (const s of ['L', 'R']) {
      const sx = s === 'L' ? 1 : -1;
      const sh = P('upper_arm' + s), el = P('forearm' + s), wr = P('hand' + s);
      const armDir = new THREE.Vector3().subVectors(wr, el).normalize();
      const upDir = new THREE.Vector3().subVectors(el, sh).normalize();
      const pts = [
        sh.clone().addScaledVector(upDir, -0.018),
        sh.clone().lerp(el, 0.45),
        el.clone(),
        wr.clone().addScaledVector(armDir, -0.02),
        wr.clone().addScaledVector(armDir, 0.055)
      ];
      const radii = [0.079, 0.072, 0.064, 0.060, 0.086];
      const sleeveGeo = sweepGeo(THREE, pts, radii, 14, 0.92);
      const sleeve = new THREE.Mesh(sleeveGeo, plainBlack);
      garment(sleeve, SEGS['sleeve' + s], bonesFor(['upper_arm' + s, 'forearm' + s, 'hand' + s]), 'upper_arm' + s);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.052, 12, 10), plainBlack);
      cap.position.copy(sh).add(new THREE.Vector3(sx * 0.002, 0.004, 0));
      attachTo(cap, 'upper_arm' + s, 1.06);
    }

    // sash + cord + knot
    const sash = new THREE.Mesh(new THREE.CylinderGeometry(0.163, 0.168, 0.13, 16), cream);
    sash.position.set(0, 1.07, -0.005);
    garment(sash, SEGS.spine, bonesFor(['hips', 'spine', 'chest']), 'hips');
    const cord = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.011, 6, 20), darkCord);
    cord.position.set(0, 1.07, -0.005); cord.rotation.x = Math.PI / 2;
    garment(cord, SEGS.spine, bonesFor(['hips', 'spine', 'chest']), 'hips');
    const knot = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.055, 0.035), cream);
    knot.position.set(0.03, 1.07, 0.16);
    garment(knot, SEGS.spine, bonesFor(['hips', 'spine', 'chest']), 'hips');

    // skirt: knee length, split at the centre front and back so the legs read
    const skirtTop = 1.10, skirtBot = 0.42;
    const skirtH = skirtTop - skirtBot;
    for (const side of [1, -1]) {
      const span = Math.PI - 0.16;
      const centre = side > 0 ? Math.PI / 2 : -Math.PI / 2;
      const g = new THREE.CylinderGeometry(0.172, 0.285, skirtH, 12, 5, true, centre - span / 2, span);
      const pa = g.attributes.position;
      for (let i = 0; i < pa.count; i++) {
        if (pa.getY(i) < -skirtH / 2 + 0.02) {
          const a = Math.atan2(pa.getZ(i), pa.getX(i));
          pa.setY(i, pa.getY(i) - (Math.sin(a * 6.1) * 0.5 + 0.5) * 0.055);
        }
      }
      g.computeVertexNormals();
      const panel = new THREE.Mesh(g, blackKimono);
      panel.position.set(0, (skirtTop + skirtBot) / 2, -0.01);
      garment(panel, SEGS.skirt, bonesFor(['hips', 'spine', 'thighL', 'thighR']), 'hips');
    }

    // ---------- 7. hair: high ponytail ----------
    const hairMat = toon(0x1e1b2b);
    const tailRoot = new THREE.Group();
    tailRoot.position.set(0, 1.80, -0.14);
    tailRoot.rotation.x = 0.30;
    B['head_1'].attach(tailRoot);
    const segs = [];
    const TAIL_N = 7, TAIL_SEG = 0.078;
    let node = tailRoot;
    for (let i = 0; i < TAIL_N; i++) {
      const n = rigid ? new THREE.Group() : new THREE.Bone();
      n.name = 'tail' + i;
      n.position.set(0, i === 0 ? 0 : -TAIL_SEG, 0);
      n.rotation.x = i === 0 ? 0.06 : -0.035;
      node.add(n); segs.push(n); node = n;
    }
    if (rigid) {
      segs.forEach((sg, i) => {
        const r = 0.072 - i * 0.0055;
        for (let k = 0; k < 3; k++) {
          const m = new THREE.Mesh(new THREE.ConeGeometry(r * (k === 0 ? 1 : 0.62), 0.19 - k * 0.02, k === 0 ? 8 : 6), hairMat);
          m.rotation.x = Math.PI;
          m.position.set((k - 1) * r * 0.55, -0.09, k === 1 ? 0.045 : 0);
          sg.add(m);
          const o = new THREE.Mesh(m.geometry, outlineMat); o.scale.setScalar(1.1); m.add(o);
        }
      });
    } else {
      // one continuous strand swept along the bone chain, skinned to it
      root.updateMatrixWorld(true);
      const pts = segs.map(b => b.getWorldPosition(new THREE.Vector3()));
      const lastDir = pts[pts.length - 1].clone().sub(pts[pts.length - 2]).normalize();
      pts.push(pts[pts.length - 1].clone().addScaledVector(lastDir, TAIL_SEG * 0.9));
      const radii = [0.050, 0.058, 0.056, 0.050, 0.042, 0.032, 0.021, 0.007];
      const tailGeo = sweepGeo(THREE, pts, radii, 10, 0.92);
      const tailMesh = new THREE.Mesh(tailGeo, hairMat);
      const tailSegs = segs.map((b, i) => seg('tail' + i, pts[i], pts[Math.min(i + 1, pts.length - 1)], 1.0));
      window.skinGarment(THREE, tailMesh, tailSegs, segs, root);
    }
    // face details: the VRM head is a blank oval without them
    const mouthMat = new THREE.MeshBasicMaterial({ color: 0x7d5a56 });
    const mouthG = new THREE.Group();
    for (let i = -2; i <= 2; i++) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(0.0072, 0.0030, 0.005), mouthMat);
      m.position.set(i * 0.0062, -Math.abs(i) * 0.0009, -Math.abs(i) * 0.0020);
      mouthG.add(m);
    }
    mouthG.position.set(0, 1.5835, 0.1235);
    B['head_1'].attach(mouthG);
    const nose = new THREE.Mesh(new THREE.ConeGeometry(0.0105, 0.019, 6), new THREE.MeshBasicMaterial({ color: 0xd7b3a3 }));
    nose.position.set(0, 1.601, 0.1295); nose.rotation.x = Math.PI;
    B['head_1'].attach(nose);
    const noseShadow = new THREE.Mesh(new THREE.BoxGeometry(0.020, 0.0032, 0.004), new THREE.MeshBasicMaterial({ color: 0xc7a191 }));
    noseShadow.position.set(0, 1.5895, 0.1265);
    B['head_1'].attach(noseShadow);

    const tie = new THREE.Mesh(new THREE.TorusGeometry(0.047, 0.011, 6, 14), darkCord);
    tie.position.set(0, 1.792, -0.095); tie.rotation.x = Math.PI / 2 + 0.42;
    B['head_1'].attach(tie);

    // ---------- 8. katana ----------
    const kat = new THREE.Group();
    const bladeG = new THREE.Group(); kat.add(bladeG);
    let by = 0.06, bz = 0;
    for (let i = 0; i < 7; i++) {
      const sgm = new THREE.Mesh(new THREE.BoxGeometry(0.026, 0.155, 0.05 - i * 0.003), steel);
      sgm.position.set(0, by, bz); sgm.rotation.x = 0.016 * i;
      bladeG.add(sgm); by += 0.152; bz += 0.0065 * i;
    }
    const tip = new THREE.Mesh(new THREE.ConeGeometry(0.028, 0.13, 4), steel);
    tip.position.set(0, by + 0.03, bz); tip.rotation.x = 0.28; bladeG.add(tip);
    const tsuba = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.018, 12), darkCord); kat.add(tsuba);
    const hilt = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.026, 0.3, 8), cream); hilt.position.y = -0.16; kat.add(hilt);
    kat.position.copy(P('handR')); kat.rotation.set(-0.22, 0.12, Math.PI * 0.90);
    B['handR'].attach(kat);

    root.add(g);
    return { root, bones: B, ponytail: segs, katana: kat, rigid };
  };

  // -------------------------------------------------------------------------
  // HeroRig: drives the bones from the game's hero state.
  // -------------------------------------------------------------------------
  window.HeroRig = function (THREE, gltfScene, opts) {
    const built = window.buildHero(THREE, gltfScene, opts);
    const B = built.bones;
    const rest = {};
    ['upper_armL','upper_armR','forearmL','forearmR','thighL','thighR','shinL','shinR','spine','chest','neck','head_1','hips']
      .forEach(n => { if (B[n]) rest[n] = B[n].quaternion.clone(); });

    const _pq = new THREE.Quaternion(), _restW = new THREE.Quaternion(), _q = new THREE.Quaternion();
    function wrot(name, ax, ay, az) {
      const b = B[name]; if (!b || !rest[name]) return;
      b.parent.getWorldQuaternion(_pq);
      _restW.copy(_pq).multiply(rest[name]);
      _q.setFromEuler(new THREE.Euler(ax, ay, az, 'XYZ'));
      _q.multiply(_restW);
      b.quaternion.copy(_pq.invert().multiply(_q));
    }

    let phase = 0, t = 0, swingW = 0, swingP = 0;
    const tail = built.ponytail;
    const tailPhase = tail.map((_, i) => i * 0.55);

    function update(hero, dt, now) {
      t += dt;
      const run = Math.min(1, hero.speed / 7.5);
      const moving = run > 0.06;
      if (moving) phase += dt * (5.2 + run * 7.4);
      const idle = Math.sin(t * 1.7);
      const swing = Math.sin(phase), swing2 = Math.sin(phase + Math.PI);

      if (moving) {
        wrot('thighL', swing * 0.56 * run, 0, 0);
        wrot('thighR', swing2 * 0.56 * run, 0, 0);
        wrot('shinL', -Math.max(0, -swing) * 0.85 * run, 0, 0);
        wrot('shinR', -Math.max(0, -swing2) * 0.85 * run, 0, 0);
        wrot('upper_armL', swing2 * 0.42 * run, 0, 0);
        wrot('upper_armR', swing * 0.30 * run, 0, 0);
        wrot('forearmL', -0.25 - run * 0.25, 0, 0);
        wrot('forearmR', -0.35 - run * 0.15, 0, 0);
        wrot('spine', 0.04 + run * 0.10, Math.sin(phase) * 0.05 * run, 0);
        wrot('chest', 0, -Math.sin(phase) * 0.06 * run, 0);
        wrot('neck', -run * 0.06, 0, 0);
      } else {
        wrot('thighL', 0, 0, 0); wrot('thighR', 0, 0, 0);
        wrot('shinL', 0, 0, 0); wrot('shinR', 0, 0, 0);
        wrot('upper_armL', idle * 0.03, 0, idle * 0.02);
        wrot('upper_armR', idle * 0.03, 0, -idle * 0.02);
        wrot('forearmL', -0.12, 0, 0); wrot('forearmR', -0.22, 0, 0);
        wrot('spine', idle * 0.02, 0, 0);
        wrot('chest', idle * 0.015, 0, 0);
        wrot('neck', -idle * 0.02, 0, 0);
      }

      if (hero.spiritBladeTimer > 0 && !hero.isAttacking) {
        wrot('upper_armR', -0.5, 0.2, -0.25);
        wrot('forearmR', -0.6, 0, 0);
        wrot('hips', 0, 0, 0);
      } else {
        wrot('hips', 0, 0, 0);
      }

      // ---- the cut: wind-up, fast arc, follow-through, then ease back to the stance ----
      if (hero.isAttacking && hero.attackTimer > 0) { swingW = 1; swingP = 1 - hero.attackTimer / 0.28; }
      else if (swingW > 0) swingW = Math.max(0, swingW - dt / 0.20);
      if (swingW > 0) {
        const p = Math.min(1, swingP);
        const side = hero.comboStep % 2 === 1 ? 1 : -1;
        const sm = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
        const eo = (x) => { x = Math.max(0, Math.min(1, x)); return 1 - Math.pow(1 - x, 3); };
        const mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
        const A  = { ua: [-0.35, side * 0.10, 0.35], fa: [-0.30, 0, 0], sp: [0.05, side * 0.12, 0], ch: [0, side * 0.08, 0], hp: [0, side * 0.04, 0], ul: [-0.30, 0, 0.30] };
        const Bw = { ua: [-2.45, side * 0.55, -0.75], fa: [-1.45, 0, 0], sp: [-0.10, side * 0.34, 0], ch: [0, side * 0.24, 0], hp: [0, side * 0.10, 0], ul: [-0.40, 0, 0.45] };
        const C  = { ua: [-0.55, -side * 0.75, 0.85], fa: [-0.25, 0, 0], sp: [0.18, -side * 0.42, 0], ch: [0.05, -side * 0.34, 0], hp: [0, -side * 0.16, 0], ul: [0.25, 0, 0.10] };
        const D  = { ua: [-0.12, -side * 0.55, 1.00], fa: [-0.12, 0, 0], sp: [0.10, -side * 0.30, 0], ch: [0.03, -side * 0.26, 0], hp: [0, -side * 0.10, 0], ul: [0.15, 0, 0.05] };
        let P;
        if (p <= 0.30) { const k = sm(p / 0.30); P = { ua: mix(A.ua, Bw.ua, k), fa: mix(A.fa, Bw.fa, k), sp: mix(A.sp, Bw.sp, k), ch: mix(A.ch, Bw.ch, k), hp: mix(A.hp, Bw.hp, k), ul: mix(A.ul, Bw.ul, k) }; }
        else if (p <= 0.50) { const k = eo((p - 0.30) / 0.20); P = { ua: mix(Bw.ua, C.ua, k), fa: mix(Bw.fa, C.fa, k), sp: mix(Bw.sp, C.sp, k), ch: mix(Bw.ch, C.ch, k), hp: mix(Bw.hp, C.hp, k), ul: mix(Bw.ul, C.ul, k) }; }
        else { const k = sm((p - 0.50) / 0.50); P = { ua: mix(C.ua, D.ua, k), fa: mix(C.fa, D.fa, k), sp: mix(C.sp, D.sp, k), ch: mix(C.ch, D.ch, k), hp: mix(C.hp, D.hp, k), ul: mix(C.ul, D.ul, k) }; }
        const SW = ['upper_armR', 'forearmR', 'upper_armL', 'spine', 'chest', 'hips'];
        const baseQ = {};
        SW.forEach(n => { if (B[n]) baseQ[n] = B[n].quaternion.clone(); });
        wrot('upper_armR', P.ua[0], P.ua[1], P.ua[2]);
        wrot('forearmR', P.fa[0], P.fa[1], P.fa[2]);
        wrot('upper_armL', P.ul[0], P.ul[1], P.ul[2]);
        wrot('spine', P.sp[0], P.sp[1], P.sp[2]);
        wrot('chest', P.ch[0], P.ch[1], P.ch[2]);
        wrot('hips', P.hp[0], P.hp[1], P.hp[2]);
        SW.forEach(n => {
          if (!B[n] || !baseQ[n]) return;
          const qs = B[n].quaternion.clone();
          B[n].quaternion.copy(baseQ[n]).slerp(qs, swingW);
        });
      }

      const lean = hero.isAttacking ? 0.5 : 0;
      tail.forEach((sg, i) => {
        const lag = Math.sin(t * (6.5 - i * 0.35) - tailPhase[i]) * (0.10 + run * 0.14) * (0.5 + i * 0.16);
        const drag = run * 0.30 + lean * 0.5;
        sg.rotation.x = (i === 0 ? 0.06 : -0.035) - drag * 0.35 + lag;
        sg.rotation.z = Math.sin(t * 2.1 - tailPhase[i]) * 0.06 * (0.4 + i * 0.2);
      });
    }

    const tipV = new THREE.Vector3();
    function tip() {
      const b = built.katana; b.updateMatrixWorld(true);
      tipV.set(0, 1.15, 0); b.localToWorld(tipV); return tipV;
    }

    return { root: built.root, update, tip, bones: B, rigid: built.rigid };
  };
})();
