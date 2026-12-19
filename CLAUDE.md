# House 3D tour

**Start here:** read `docs/HANDOFF.md` first. It has the start-of-session checklist, what is live, what is waiting on Reis (with build specs) and what was already decided or rejected.
**On the Mac:** also read `docs/MAC.md` (setup, GPU rendering, what to do next).
**Before you finish:** update the notes as `docs/MAINTAINING.md` says (which file, when, how), commit on a branch and open a pull request. Reis merges; never push to `main`.

Interactive Three.js walkthrough of Reis's two-storey house (Baku), built from his floor-plan photos for buyers.
The plan photos and every room's size are in `docs/ROOMS.md` (plans in `docs/plans/`).
The published tour is one self-contained page (three.js r149 from the jsDelivr CDN, procedural textures, no assets), built from `src/`:
- `src/index.template.html` page shell and UI markup, `src/style.css` UI styles
- `src/js/NN-*.js` the scene by area: `0x` setup/textures/materials/language/helpers, `1x` walls/floors/exterior/stair, `20` furniture pieces, `3x` ground-floor rooms, `4x` upper-floor rooms, `5x` lighting/time of day/rooms list/screen effects, `6x` player/views/input/guided tour/step lights/loop
- The js files are joined in file-name order into ONE classic `<script>`: they share one scope, so a file can use anything defined in an earlier one. Keep that order when adding a file.
- `python3 tools/build.py` writes `build/index.html` (git-ignored). Every tool builds first, so just edit `src/` and run the checks.
- Use `trail ask` / `trail skeleton src/js/<file>` to find code instead of reading whole files.

## How Reis works with this project
- **Copy first.** Every change goes to the *Working Copy* artifact. The *public* artifact is only updated when he says "publish".
- **Sketch first when he asks for it.** Plan sketches are inline SVG, to scale, with tight gaps flagged.
- **Before each publish**, overwrite the single backup artifact with the version that is currently public (he wants only the latest backup kept).
- Flag fit problems, tight gaps (< 0.9 m walkways) and things a builder must confirm, rather than silently working around them.
- After every change: update the notes (`docs/MAINTAINING.md` has the table of what to update when), commit on a branch with the `Co-Authored-By: Claude <model> <noreply@anthropic.com>` trailer, push the branch and open a pull request. **Reis reviews and merges; never push to `main`.**

## Artifacts
| What | Slug | Notes |
|---|---|---|
| Public tour | `b59b1dc7-6508-44b1-bab9-aca7d9fc5149` | title "Ground Floor 3D Tour", shared publicly: republish with `shared_live: "public"` and `artifact_title` |
| Working copy | `04962ea6-db9c-49de-923a-cb353b63361c` | title "Ground Floor 3D Tour Working Copy" (that is the `<title>` in `src/index.template.html`). Link: https://claude.ai/artifact/1ZrJLsB7uP4sv5YGW3zBi3. The old slug `1a8fe74b-…` returns "not found" |
| Backup (latest only) | *none yet* | retitle it "Ground Floor 3D Tour – Backup <date> (before <change>)" each time. The old one (`0ff45733-…`) returns "not found" since 19 Dec 2026: create a new one at the next publish |
| Kitchen Colour Studio | `e54df07d-4824-4971-885c-7dffe1c02292` | a standalone furniture-colour picker for the kitchen (see "Object studios" below); not part of the publish flow above |
| Living Room Colour Studio | `184bb646-d114-4440-8dfc-3445ac040a11` | from closed PR #6; its source is only in the backup bundle (see HANDOFF §5), not on `main` |
| Kitchen Preview | `b040edb7-12a0-456b-8812-cdc5215173b0` | "Ground Floor 3D Tour – Kitchen Preview": a one-off preview of closed PR #8; not part of any flow |

**`main` is the source of truth** (decided 19 Dec 2026). If a live artifact doesn't match a build from `main`, the next publish overwrites it; don't pull changes back from a live page.

Publish flow: edit `src/` → `python3 tools/check.py` → `python3 tools/publish_prep.py` → publish `build/index.html` to the working copy → commit on a branch → open a pull request.
When he says publish: copy the live public page into the backup artifact, publish `build/public.html` to the public artifact, then `list_files` both to confirm the sha256.

## Object studios
A studio is a small standalone page, under `studio/<room>/`, for trying colours on one room's furniture without the rest of the house — Reis asked for one for the kitchen first. It reuses the house's own `src/js/01-textures.js`, `02-materials.js`, `04-helpers.js`, `20-furniture-pieces.js`, the room's own `src/js/NN-*.js` (unmodified — a studio never forks that code, so it never drifts from the real room) and `50-lighting.js`, plus a studio-only `00-setup.js` (scene/camera globals) and `90-ui.js` (context walls/floor, orbit camera, click-to-identify, the colour panel). Build with `python3 tools/build_kitchen_studio.py` → `build/kitchen-studio.html`; publish that file to its own artifact (not one of the three above). Adding a studio for another room: copy the `studio/kitchen/` pattern, point a new `tools/build_<room>_studio.py` at that room's `src/js/NN-*.js`, and re-centre `CX`/`CZ` and the context walls in `00-setup.js`/`90-ui.js` on that room.

## Checks (run from the repo root; output is only what changed)
Activate the project venv first: `. .venv/bin/activate` (each new shell), so `python3` below has Playwright, Pillow and numpy. Without it, only `build.py`, `publish_prep.py`, `rooms.py`, `status.py` and the studio builds work.
- `python3 tools/check.py` — furniture fit (overlaps, door swings, windows, wall cut-ins, 60 cm reachability), 17 walk tests, full guided-tour collision run.
- `python3 tools/check.py --accept` — record current fit findings as known (only after reviewing them).
- `python3 tools/render.py build/x.png "modern,15,x,z,yaw,pitch,y" ...` — 1–4 shots in one image; `"doll,1,tx,tz,dist"` for a top view. For before/after comparisons in your own Playwright script, wait for `!tour.busy()` and throw away the first shot after page load: it is framed slightly wider than later shots of the same pose.
- Walk tests live in `tools/walk.py` (`tests=[...]`); add one when a door or passage changes.
- `python3 tools/rooms.py` — rewrites the room-size table in `docs/ROOMS.md` from `rooms[]`; `check.py` fails if it's stale.
- `python3 tools/status.py` — commit plus the sha256 of the built working-copy and public pages; compare with `list_files` on the artifacts.
- Uses Playwright with `/usr/bin/google-chrome` (swiftshader). `tools/common.py` builds `build/test.html` with local three.js (`npm install --prefix tools` if missing).
- Full `check.py` takes about 36 s, one `render.py` shot about 28 s.

## Photoreal stills (Blender)
Three steps, run from the repo root (venv active for the first):
1. `python3 tools/export_gltf.py [build/house.glb] [--style modern] [--level 0|1|all]` — saves the scene as glTF from the tour's own code (about 15 s), so it never drifts from `src/`. Materials keep their `M.*` names; sky dome, halos, labels, stars and lights are left out. `--level 0` drops the upper floor and roof.
2. `python3 -I tools/fetch_assets.py` — once per machine, and again when `tools/assets.json` changes: downloads the Poly Haven (CC0) models, fabric texture and HDRI into `~/.cache/home-design-assets` (not the repo), md5-checked; files already there are skipped.
3. `<blender> -b -P tools/blender_render.py -- --cam living-wide [--res 1920x1080] [--samples 256] [--exposure 1.4] [--sun 18,-70] [--device auto|cpu] [--no-assets] [--save-blend]` — Cycles render to `build/render/<cam>.png`. Cameras live in `CAMS` at the top of the script, in tour coordinates.

What the render does: clear window glass (`glass`), glowing `led`/`glow`, a light portal on every window pane, a sun lamp (`--sun` elevation,azimuth; azimuth 0 = from the rear wall, negative = from the outside wall), and everything in `tools/assets.json`: tour pieces removed by box (optionally by material), real models placed at real size, the fabric texture on `sofa`/`cushion` (tinted by the style colour), the tour's own garden removed and the HDRI photo (`pretoria_gardens`) as the window view and sky light. `--no-assets` renders the plain tour under a generated sky. `--save-blend` also writes the `.blend`.

- **Where to render:** the M5 Mac. `--device auto` picks Metal there (GPU + hardware ray tracing) and is expected to be 5–15× faster than this laptop. Blender on the Mac: `/Applications/Blender.app/Contents/MacOS/Blender`. On the Linux laptop use the official build (`~/.local/opt/blender-5.0.1-linux-x64`, linked as `~/.local/bin/blender-official`): Ubuntu's `blender` package has no OpenImageDenoise. The laptop renders on the CPU only (Cycles can't use Iris Xe): a 960×540 preview at 32 samples takes about 20 s, a 1920×1080 still at 256 samples about 10 min.
- **Swapping furniture:** add a `remove` box and a `place` entry to the room in `tools/assets.json` (ids from polyhaven.com/models, real size, `yaw` 0 = front faces +z), run `fetch_assets.py`, preview at 960×540 / 32 samples, then render the final.

## Model conventions (in `src/js/`)
- Metres. x 0–8.6 (gridlines 1→5), z 0–11.9 (rear wall A at z 0 → front F at 11.9; porch/balcony to 13.6). Ceiling H 2.8, upper floor at y 3.1, 18 risers.
- Exterior walls 0.4 m, interior 0.2 m. `wall(axis, t0, t1, a0, a1, ops)`: axis 'x' runs along x and is t0..t1 thick in z; ops are `win(a0,a1,out,{sill,head,frost})`, `door(a0,a1,hinge,swing)`, `{kind:'cased'}` openings.
- Upper floor is built with `PARENT = upG; YOFF = 3.1` (y values inside stay floor-relative).
- Helpers: `box`, `soft` (rounded), `cyl`, `sph`, `solid(x0,x1,z0,z1,y1)` collider, `wardrobe(axis,a0,a1,back,dir,seed)`, `chair(cx,cz,face)`, `curtains`, `plant`, `art`, `downlight`, `fill`.
- Materials in `M.*`; four styles in `STY` (modern, scandi, lux, loft) recolour them. Style-specific pieces go in `SG.<style>` groups.
- Screen effects (`53-effects.js`, WebGL 2 only): the scene is drawn untone-mapped into a half-float buffer, then ambient occlusion (contact shadows), a lamp glow and the ACES curve are applied in `fxRender()`. Settings in `FX` (`ao`, `bloom`, `lamp`, `n` samples, `rad` m). Materials with `toneMapped: false` get the curve undone in their shader, so they look as before; materials with `depthTest: false` stop writing depth. The quality fallback in `65-loop.js` drops to 8 samples, then turns the effects off. `tour.fx(false)` / `tour.fx(true, {ao: 0, dbg: 1})` from the console or Playwright: off, on with overrides, `dbg: 1` shows the occlusion buffer.
- Rooms list `rooms[]` (labels, m², dollhouse targets), tour `ROUTE` with `ST(name, m², tip, lookX, lookZ)`; every new label/tip needs an Azerbaijani entry in the `AZ` dictionary.

## Current layout (Nov 2026)
- Ground: L-shaped sofa 3.65 m on the living back wall with a short chaise; glass display cabinet beside the TV unit; reading nook under the stairs; kitchen with oven tower + gas hob on the outside wall, sink under the front window, fridge by the hall wall, island 1.0×0.7 with open shelves + 2 stools, table for two 0.5×0.7; kitchen door opens inward; guest room with two single beds, small wardrobe, writing desk.
- Upper: bedroom (4.6×4.0, top right) with a two-door wardrobe facing the door; doorless opening to a walk-in wardrobe (window on the outside wall); en-suite 3.0×2.3 at its far end (small frosted window); baby's room 3.0×5.4 at the front left; gaming room front right. A swap of bedroom and baby's room is sketched and pending: see `docs/HANDOFF.md`.
- Open builder items: en-suite drain route (3–5 m run to existing pipes), en-suite extractor fan, no upstairs WC for the other rooms.
