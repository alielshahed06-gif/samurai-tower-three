"""Rebuild hero.vrm keeping only the meshes the game actually shows.

Keeps: the 'head' and 'hair' mesh groups, the materials/textures they use,
every skeleton node, and the skins those meshes are bound to.
Drops: the wear/robo_arm meshes and all the textures only they used.
"""
import json, struct, sys, pathlib

SRC = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/workspace/build/hero.vrm')
DST = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else '/workspace/build/hero_light.vrm')
KEEP_MESH_NAMES = {'head', 'hair'}

raw = SRC.read_bytes()
magic, ver, length = struct.unpack('<III', raw[:12])
assert magic == 0x46546C67, 'not a glb'
off = 12
chunks = []
while off < len(raw):
    clen, ctype = struct.unpack('<II', raw[off:off + 8])
    chunks.append((ctype, off + 8, clen))
    off += 8 + clen
j = json.loads(raw[chunks[0][1]:chunks[0][1] + chunks[0][2]].decode('utf-8'))
BIN = raw[chunks[1][1]:chunks[1][2] and chunks[1][1] + chunks[1][2]] if len(chunks) > 1 else b''

# ---- what to keep -------------------------------------------------------
keep_meshes = [i for i, m in enumerate(j['meshes']) if m.get('name') in KEEP_MESH_NAMES]
keep_mats = sorted({p['material'] for i in keep_meshes for p in j['meshes'][i]['primitives'] if 'material' in p})

# keep EVERY skin: the game's rig drives the whole skeleton (hips, spine, arms, legs)
# even though only the head/hair meshes are drawn from this model.
keep_skins = sorted({n['skin'] for n in j['nodes'] if 'skin' in n})

keep_accessors = set()
for i in keep_meshes:
    for p in j['meshes'][i]['primitives']:
        for a in p.get('attributes', {}).values():
            keep_accessors.add(a)
        if 'indices' in p:
            keep_accessors.add(p['indices'])
        for t in p.get('targets', []):
            keep_accessors.update(t.values())
for s in keep_skins:
    if 'inverseBindMatrices' in j['skins'][s]:
        keep_accessors.add(j['skins'][s]['inverseBindMatrices'])

# textures/samplers/images reachable from the kept materials
keep_tex, keep_samp = set(), set()
for mi in keep_mats:
    mt = j['materials'][mi]
    refs = []
    pbr = mt.get('pbrMetallicRoughness', {})
    for k in ('baseColorTexture', 'metallicRoughnessTexture'):
        if k in pbr:
            refs.append(pbr[k])
    for k in ('normalTexture', 'occlusionTexture', 'emissiveTexture'):
        if k in mt:
            refs.append(mt[k])
    ext = mt.get('extensions', {})
    mtoon = ext.get('VRMC_materials_mtoon', {})
    for k in ('shadeMultiplyTexture', 'matcapTexture', 'rimMultiplyTexture', 'uvAnimationMaskTexture'):
        if k in mtoon:
            refs.append(mtoon[k])
    for r in refs:
        if 'index' in r:
            keep_tex.add(r['index'])
for t in keep_tex:
    if 'sampler' in j['textures'][t]:
        keep_samp.add(j['textures'][t]['sampler'])
keep_img = {j['textures'][t]['source'] for t in keep_tex if 'source' in j['textures'][t]}

keep_bv = set()
for a in keep_accessors:
    acc = j['accessors'][a]
    if 'bufferView' in acc:
        keep_bv.add(acc['bufferView'])
    if 'sparse' in acc:
        keep_bv.add(acc['sparse']['indices']['bufferView'])
        keep_bv.add(acc['sparse']['values']['bufferView'])
keep_bv = sorted(keep_bv)

# ---- remap tables -------------------------------------------------------
def remap(seq):
    return {old: new for new, old in enumerate(sorted(seq))}

m_bv, m_acc, m_tex, m_img, m_samp, m_mat, m_mesh, m_skin = (
    remap(keep_bv), remap(keep_accessors), remap(keep_tex), remap(keep_img),
    remap(keep_samp), remap(keep_mats), remap(keep_meshes), remap(keep_skins))

out = {k: v for k, v in j.items()}

# buffer views + new binary
new_bin = bytearray()
bufferViews = []
for old in keep_bv:
    bv = dict(j['bufferViews'][old])
    start = bv.get('byteOffset', 0)
    data = BIN[start:start + bv['byteLength']]
    while len(new_bin) % 4:
        new_bin.append(0)
    bv['byteOffset'] = len(new_bin)
    bv['buffer'] = 0
    new_bin.extend(data)
    while len(new_bin) % 4:
        new_bin.append(0)
    bufferViews.append(bv)
out['bufferViews'] = bufferViews
out['buffers'] = [{'byteLength': len(new_bin)}]

accessors = []
for old in sorted(keep_accessors):
    a = json.loads(json.dumps(j['accessors'][old]))
    if 'bufferView' in a:
        a['bufferView'] = m_bv[a['bufferView']]
    if 'sparse' in a:
        a['sparse']['indices']['bufferView'] = m_bv[a['sparse']['indices']['bufferView']]
        a['sparse']['values']['bufferView'] = m_bv[a['sparse']['values']['bufferView']]
    accessors.append(a)
out['accessors'] = accessors

# images: re-encode each one small (they are only ever seen on a 20cm head)
import io
from PIL import Image as PILImage
images = []
for old in sorted(keep_img):
    src_img = j['images'][old]
    bv = j['bufferViews'][src_img['bufferView']]
    start = bv.get('byteOffset', 0)
    data = BIN[start:start + bv['byteLength']]
    im = PILImage.open(io.BytesIO(data))
    has_alpha = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
    if has_alpha:
        im = im.convert('RGBA')
        if max(im.size) > 512:
            im = im.resize((512, max(1, round(im.size[1] * 512 / im.size[0]))), PILImage.LANCZOS)
        im = im.quantize(colors=192, method=PILImage.FASTOCTREE)
        buf = io.BytesIO(); im.save(buf, format='PNG', optimize=True)
        mime, payload = 'image/png', buf.getvalue()
    else:
        im = im.convert('RGB')
        if max(im.size) > 640:
            im = im.resize((640, max(1, round(im.size[1] * 640 / im.size[0]))), PILImage.LANCZOS)
        buf = io.BytesIO(); im.save(buf, format='JPEG', quality=84, optimize=True)
        mime, payload = 'image/jpeg', buf.getvalue()
    while len(new_bin) % 4:
        new_bin.append(0)
    bufferViews.append({'buffer': 0, 'byteOffset': len(new_bin), 'byteLength': len(payload)})
    new_bin.extend(payload)
    while len(new_bin) % 4:
        new_bin.append(0)
    images.append({'name': src_img.get('name', 'img'), 'mimeType': mime, 'bufferView': len(bufferViews) - 1})
out['bufferViews'] = bufferViews
out['buffers'] = [{'byteLength': len(new_bin)}]
out['images'] = images
out['samplers'] = [dict(j['samplers'][old]) for old in sorted(keep_samp)]
out['textures'] = [{**{k: v for k, v in j['textures'][old].items() if k not in ('source', 'sampler')},
                    **({'source': m_img[j['textures'][old]['source']]} if 'source' in j['textures'][old] else {}),
                    **({'sampler': m_samp[j['textures'][old]['sampler']]} if 'sampler' in j['textures'][old] else {})}
                   for old in sorted(keep_tex)]

def remap_texinfo(d):
    d = dict(d)
    if 'index' in d:
        d['index'] = m_tex[d['index']]
    return d

materials = []
for old in sorted(keep_mats):
    mt = json.loads(json.dumps(j['materials'][old]))
    pbr = mt.get('pbrMetallicRoughness', {})
    for k in ('baseColorTexture', 'metallicRoughnessTexture'):
        if k in pbr:
            pbr[k] = remap_texinfo(pbr[k])
    for k in ('normalTexture', 'occlusionTexture', 'emissiveTexture'):
        if k in mt:
            mt[k] = remap_texinfo(mt[k])
    mtoon = mt.get('extensions', {}).get('VRMC_materials_mtoon', {})
    for k in ('shadeMultiplyTexture', 'matcapTexture', 'rimMultiplyTexture', 'uvAnimationMaskTexture'):
        if k in mtoon:
            mtoon[k] = remap_texinfo(mtoon[k])
    materials.append(mt)
out['materials'] = materials

meshes = []
for old in sorted(keep_meshes):
    m = json.loads(json.dumps(j['meshes'][old]))
    for p in m['primitives']:
        p['attributes'] = {k: m_acc[v] for k, v in p['attributes'].items()}
        if 'indices' in p:
            p['indices'] = m_acc[p['indices']]
        if 'material' in p:
            p['material'] = m_mat[p['material']]
        if 'targets' in p:
            p['targets'] = [{k: m_acc[v] for k, v in t.items()} for t in p['targets']]
    meshes.append(m)
out['meshes'] = meshes

nodes = json.loads(json.dumps(j['nodes']))
for n in nodes:
    if 'skin' in n and n['skin'] in m_skin:
        n['skin'] = m_skin[n['skin']]
    if 'mesh' in n:
        if n['mesh'] in m_mesh:
            n['mesh'] = m_mesh[n['mesh']]
        else:
            n.pop('mesh', None)
out['nodes'] = nodes

# the VRM's animation clips point at accessors that are no longer kept
out.pop('animations', None)

out['skins'] = []
for old in sorted(keep_skins):
    s = json.loads(json.dumps(j['skins'][old]))
    if 'inverseBindMatrices' in s:
        s['inverseBindMatrices'] = m_acc[s['inverseBindMatrices']]
    out['skins'].append(s)

# drop document extensions whose data now points at removed content
for k in ('VRMC_springBone', 'VRMC_vrm', 'VRMC_node_constraint'):
    out.get('extensions', {}).pop(k, None)
if not out.get('extensions'):
    out.pop('extensions', None)
out['extensionsUsed'] = [e for e in j.get('extensionsUsed', [])
                         if e in ('KHR_materials_unlit', 'VRMC_materials_mtoon',
                                  'KHR_texture_transform', 'KHR_materials_emissive_strength')]
for k in ('animations', 'cameras'):
    out.pop(k, None)

# ---- write glb ----------------------------------------------------------
js = json.dumps(out, separators=(',', ':')).encode('utf-8')
while len(js) % 4:
    js += b' '
while len(new_bin) % 4:
    new_bin.append(0)
total = 12 + 8 + len(js) + 8 + len(new_bin)
glb = bytearray()
glb += struct.pack('<III', 0x46546C67, 2, total)
glb += struct.pack('<II', len(js), 0x4E4F534A) + js
glb += struct.pack('<II', len(new_bin), 0x004E4942) + bytes(new_bin)
DST.write_bytes(glb)
print('kept meshes', [j['meshes'][i].get('name') for i in keep_meshes],
      'mats', [j['materials'][i].get('name') for i in keep_mats],
      'images', len(keep_img), 'accessors', len(keep_accessors))
print('wrote', DST, len(glb), 'bytes (was', len(raw), ')')
