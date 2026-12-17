# Parked: light hero model + load-before-start gate + four-pose sword cut

Status: **not deployed, not merged.** `main` (v2.7.0) does not contain any of this.
Parked on 2026-12-18 because the user said the current model did load and asked for
nothing to change; the character work is on hold until the parent confirms what he
actually wants.

Verified working: rebuilt from this bundle on its own and ran in headless Chrome at
844x390 — start button disabled until the model is ready, primitives hidden from the
first frame, `__heroReady` true after 300 ms on localhost, one visible hero group after
start, badge "بطل أنمي", character renders correctly.

## What is here

| file | what it is |
| --- | --- |
| `char/hero_light.vrm` | the stripped model, 2,526,616 bytes (was 10,917,800). Keeps only the `head` and `hair` meshes plus the **whole** skeleton (all skins, so the game's rig can drive hips/spine/arms/legs). 5 textures re-encoded. |
| `char/char.swing.js` | `char.js` with the sword attack rewritten as a 4-pose keyframed cut (stance A -> overhead wind-up at 30% -> strike-through at 50% -> follow-through at 100%), slerped over a 0.20 s tail. Supersedes the swing in `main`. |
| `char/skin.js`, `char/GLTFLoader.js` | dependencies `inject_char*.py` inlines into the page. |
| `source/inject_char_gate.py` | `inject_char.py` plus the load-before-start gate (see below). Use this instead of `inject_char.py` for the parked build. |
| `source/inject_char.py` | the current (deployed) version, kept for reference. |
| `source/build_game.py` | the generator that patches the original Gemini file. Contains the portrait rotate gate that is live in v2.7.0. |
| `source/strip_vrm.py` | rebuilds `hero_light.vrm` from the full VRM. |
| `source/gemini-original.html` | the user's original Gemini export, so this branch rebuilds without `/downloads`. |
| `source/render.mjs`, `source/cdp.mjs`, `source/make_devtest.py` | the headless render/screenshot harness used for the evidence frames. |

## The gate (why the swap existed and what this fixes)

`main` loads `hero.vrm` (10.9 MB) asynchronously at startup. On a slow phone the download
takes a couple of seconds, so the player starts with Gemini's primitive figure and then
sees it swap to the VRM mid-play — which is the "second character / different character"
the user reported.

`inject_char_gate.py` instead:
- hides the primitive parts from the first frame,
- disables both start buttons (with a loading line if the page has `#hero-load-status`) until the GLB resolves,
- reveals the primitives and allows play only if the load actually fails,
- never swaps anything after play has started.

## Rebuild steps

1. Put `char/*.js` where `inject_char_gate.py` expects them (`lab/`, `lab/vendor/`) and `char/hero_light.vrm` at `build/hero.vrm`.
2. Edit the `SRC` and `OUT` paths at the top of `build_game.py` (they are hardcoded to `/downloads/...` and `/workspace/build`).
3. `python3 build_game.py && python3 inject_char_gate.py`
4. `node --check /tmp/check.js`

## Traps found the hard way (all fixed in `strip_vrm.py` here)

- The game inlines **GLTFLoader r128**. It throws on any out-of-range bufferView index, so a
  stripped GLB must keep every reference intact: **morph-target accessors** (`targets`),
  **sparse accessors** (`sparse.indices/values.bufferView`), and **all skins** (drop the body
  skin and the rig cannot find `hips`, which is a `TypeError` at `buildHero`). All three were
  missing in the first attempt and all three are fixed here.
- The VRM's own `animations` must be dropped; they point at accessors that no longer exist.
- `material.skinning = true` is needed on the game's own skinned garments under r128.

## Licence

The character is Seed-san (VRM), which requires credit to VirtualCast, Inc. Keep that
attribution wherever this model ships.
