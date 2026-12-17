// Binds a garment mesh to skeleton bones with distance-based weights.
// The garment geometry is authored in WORLD space at bind pose; the skinned mesh is
// parented to `root` with an identity transform and bound with inverse(root.matrixWorld).
window.skinGarment = function (THREE, mesh, boneSegments, skeletonBones, root) {
  // bake the mesh's own transform into the geometry so vertices are in world space
  mesh.updateMatrix();
  const geom = mesh.geometry.clone();
  geom.applyMatrix4(mesh.matrix);
  mesh.geometry = geom;
  const pos = geom.attributes.position;
  const n = pos.count;
  const idx = new Uint16Array(n * 4);
  const wgt = new Float32Array(n * 4);

  const boneIndex = {};
  skeletonBones.forEach((b, i) => { boneIndex[b.name] = i; });

  const v = new THREE.Vector3(), tmp = new THREE.Vector3(), ab = new THREE.Vector3(), ap = new THREE.Vector3();
  const dists = [];
  for (let i = 0; i < n; i++) {
    v.fromBufferAttribute(pos, i);
    dists.length = 0;
    for (const sg of boneSegments) {
      if (boneIndex[sg.name] === undefined) continue;
      ab.subVectors(sg.b, sg.a);
      ap.subVectors(v, sg.a);
      const t = Math.max(0, Math.min(1, ap.dot(ab) / Math.max(1e-6, ab.lengthSq())));
      tmp.copy(sg.a).addScaledVector(ab, t);
      dists.push({ i: boneIndex[sg.name], d: tmp.distanceTo(v) / (sg.radius || 1) });
    }
    if (!dists.length) { idx[i * 4] = 0; wgt[i * 4] = 1; continue; }
    dists.sort((a, b) => a.d - b.d);
    const a0 = dists[0];
    const a1 = dists.length > 1 ? dists[1] : null;
    const w0 = 1 / Math.pow(Math.max(0.001, a0.d), 3);
    const w1 = a1 ? 1 / Math.pow(Math.max(0.001, a1.d), 3) : 0;
    const sum = w0 + w1;
    idx[i * 4] = a0.i; wgt[i * 4] = w0 / sum;
    idx[i * 4 + 1] = a1 ? a1.i : a0.i; wgt[i * 4 + 1] = a1 ? w1 / sum : 0;
    idx[i * 4 + 2] = 0; wgt[i * 4 + 2] = 0;
    idx[i * 4 + 3] = 0; wgt[i * 4 + 3] = 0;
  }

  geom.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(idx, 4));
  geom.setAttribute('skinWeight', new THREE.Float32BufferAttribute(wgt, 4));

  // three r13x needs the skinning flag on the material; clone so non-skinned
  // meshes sharing the material are unaffected
  const mat = mesh.material.clone();
  mat.skinning = true;
  mat.side = THREE.DoubleSide;
  const sm = new THREE.SkinnedMesh(geom, mat);
  sm.name = mesh.name || 'garment';
  sm.frustumCulled = false;
  // geometry is in world space: cancel the root's own transform so the mesh's
  // world matrix is identity, and bind with an identity bind matrix
  root.updateMatrixWorld(true);
  sm.matrixAutoUpdate = false;
  sm.matrix.copy(root.matrixWorld).invert();
  root.add(sm);
  root.updateMatrixWorld(true);
  sm.bind(new THREE.Skeleton(skeletonBones), new THREE.Matrix4());
  return sm;
};
