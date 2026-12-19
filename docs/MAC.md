# Working on the Mac (M5): setup and where to pick up

For a Claude session on Reis's M5 Mac. Read `CLAUDE.md` and `docs/HANDOFF.md` first; this file only adds what is different on the Mac and what to do next. The Mac is where the final Blender stills get rendered: Cycles uses the Apple GPU through Metal there, which the Linux laptop (CPU only) can't.

Last updated: 19 Dec 2026.

## 1. One-time setup (about 15 minutes)
Run from a terminal; ask Reis before installing anything he doesn't have yet.
1. **Command-line basics:** `xcode-select --install` (git), and Homebrew from brew.sh if it's missing. Then `brew install gh node python@3.12`.
2. **GitHub:** `gh auth login --web` (Reis approves the code in his browser), then `gh auth setup-git`. Set the git identity if `git config --global user.name` is empty: his GitHub name `Abuzar-cpu` with the `Abuzar-cpu@users.noreply.github.com` address (ask him before using another email).
3. **Repo:** `gh repo clone Abuzar-cpu/home-design ~/home-design && cd ~/home-design`.
4. **Python tools:** `python3 -m venv .venv && .venv/bin/pip install playwright pillow numpy`, then `. .venv/bin/activate` in every new shell.
5. **Chrome:** Google Chrome in `/Applications` is found automatically (`tools/common.py`). Without it: `playwright install chromium`, and the tools fall back to Playwright's own Chromium.
6. **three.js for the checks:** `npm install --prefix tools`.
7. **Blender 5.0.1:** the macOS Apple Silicon `.dmg` from download.blender.org/release/Blender5.0/, dragged to `/Applications`. The scripts were written against 5.0.1; a newer 5.x should work, but say which version you used if anything breaks. Shortcut for the commands below: `alias blender=/Applications/Blender.app/Contents/MacOS/Blender`.
8. **Assets:** `python3 -I tools/fetch_assets.py` (about 55 MB into `~/.cache/home-design-assets`, md5-checked). On the Mac `--res 4k` is affordable if Reis wants sharper close-ups.

## 2. Check the setup
1. `python3 tools/check.py` → `fit: 0 new finding(s)`, `walk tests: 17/17 pass`, `0 collision frames`.
2. `python3 tools/export_gltf.py` → `build/house.glb`, about 12 MB.
3. Quick preview, and **confirm the GPU is used**:
   `blender -b -P tools/blender_render.py -- --cam living-wide --res 960x540 --samples 32 --out build/render/prev.png`
   The last line must say `on METAL (Apple M5 …)`. If it says `on CPU`, open Blender › Settings › System › Cycles Render Devices, pick Metal, and try again; `--device cpu` forces the CPU on purpose.
4. Compare `build/render/prev.png` with the laptop's preview (in the PR #11 description): same framing, real dining chairs, plants and coffee table, herringbone sofa, garden view.

## 3. Render the final
`blender -b -P tools/blender_render.py -- --cam living-wide --res 1920x1080 --samples 256 --save-blend --out build/render/living.png`
- Note how long it took (the `RENDERED … N s` line) and replace the "expected 5–15× faster" estimate in `CLAUDE.md` "Photoreal stills" with the real number.
- Show Reis the image; `build/render/living.blend` opens in Blender if he wants to look around or move lights himself.
- Renders are git-ignored (`build/`). Send the PNG to Reis; don't commit it.

## 4. What to do next (Reis decides the order)
1. **Fix the framing:** the glass display cabinet still cuts into the right edge of `living-wide` by a few centimetres. Nudge the camera in `CAMS` (top of `tools/blender_render.py`) and preview.
2. **Real floor:** the tour's floor texture visibly repeats. Add a Poly Haven wood-floor texture to `textures` in `tools/assets.json` for the `floor` material, at a tile size that gives real plank widths.
3. **More rooms:** add cameras for the dining area (`dining` exists but hasn't been framed), the kitchen, the guest room, and the upper floor (`export_gltf.py --level 1`).
4. **Bigger outputs:** 4K stills, and 360° panoramas (Cycles panoramic camera, equirectangular) that could become "photo mode" stops in the tour.
5. **More real furniture:** Poly Haven has no modern sofa, floor lamp or TV unit. Other CC0 sources need an account (BlenderKit, Sketchfab); ask Reis before signing up anywhere.

## 5. Mac-specific notes
- Everything else follows `CLAUDE.md`: branch + pull request for every change, Reis merges, never push to `main`. `gh api repos/Abuzar-cpu/home-design/pulls -f …` works everywhere; `gh pr create` may work on the Mac too.
- Blender reads its script arguments after `--`, as in the commands above.
- The asset cache can live elsewhere: set `HOME_DESIGN_ASSETS` (both `fetch_assets.py` and `blender_render.py` read it).
- `tools/export_gltf.py` loads the tour in headless Chrome with software WebGL (SwiftShader), so it takes about 15 s even on a fast Mac. That's expected.
