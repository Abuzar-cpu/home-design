# Handoff: where the house tour stands

Read this at the start of a session, after `CLAUDE.md`. It holds what is live, what is waiting on Reis, and what was already decided or rejected, so nothing gets redone or re-asked.
Keep it current: `docs/MAINTAINING.md` says which section to update for each kind of change.

Last updated: 20 Dec 2026 (screen effects on the working copy).

## 1. Start-of-session checklist (about 2 minutes)
0. On the Mac, read `docs/MAC.md` first.
1. `git switch main && git pull`, then `trail build` (refreshes the code map; the cache is git-ignored). Check for open pull requests (`gh api repos/Abuzar-cpu/home-design/pulls --jq '.[].title'`): an unmerged one means its changes aren't on `main` yet, so ask Reis before stacking new work on it.
2. `. .venv/bin/activate` (every new shell). Tooling, if this is a fresh machine: `python3 -m venv .venv && .venv/bin/pip install playwright pillow numpy` (Ubuntu needs `python3-venv`; don't use Ubuntu's `python3-playwright`/`node-playwright`, their versions don't match), Chrome at `/usr/bin/google-chrome` (Google's `.deb`; else `playwright install chromium` and change `CHROME` in `tools/common.py`), `npm install --prefix tools` for the local three.js. Node 18+. For photoreal stills: Blender 5.0.1 (on Linux the official tarball from download.blender.org in `~/.local/opt/`; on the Mac the normal app), then `python3 -I tools/fetch_assets.py` once (see `CLAUDE.md` "Photoreal stills"). On the Mac, Chrome at `/Applications/Google Chrome.app` is found automatically.
3. `python3 tools/status.py`, then `list_files` on the working copy and public artifacts. The sha256 values should match §2. If they don't, the page was changed outside this repo: tell Reis. `main` is the source of truth, so the next publish overwrites it.
4. `python3 tools/check.py` should print `fit: 0 new finding(s)`, `walk tests: 17/17 pass` and a tour line with `0 collision frames`.
5. Read **Pending** below. Answer what Reis asks; don't reopen settled items.

## 2. What is live right now
Checked 20 Dec 2026 against commit `43c8af7` (branch `tour/screen-effects`):

| | Version | Content |
|---|---|---|
| Working copy | `1797714692-1a4c` | built from `tour/screen-effects` at `43c8af7`, sha256 `daacc3df…79f2d1` (20 Dec 2026). Link: https://claude.ai/artifact/1ZrJLsB7uP4sv5YGW3zBi3 |
| Public tour | `1794941693-1b70` | sha256 `fd1a5366…41728d8`: **not built from this repo** (matches no branch). `main` builds the public page to `c10f3833…c718fe`; the next publish replaces the live page with it. Link Reis shares: https://claude.ai/artifact/PRgJ1V4VBxPi5dmDQ8ZKkt |
| Backup | none | the old artifact returns "not found"; create a new one at the next publish |
| Kitchen Preview | `1795645736-d40e` | sha256 `b3a00d85…cb90fc`: the build of closed PR #8 (kitchen from his reference photo) |
| Living Room Colour Studio | `1795642989-760b` | sha256 `ac8b4d16…a6449`: from closed PR #6, source not on `main` |
| Kitchen Colour Studio | `1795645945-0fe0` | sha256 `97fe2062…f73e75cf`: not built from `main` (`main` builds `bb765787…`, likely the closed "Your photo" preset). Republish from `main` if it's updated |

Unpublished: screen effects (contact shadows, lamp glow; `src/js/53-effects.js`), on the working copy only, waiting for Reis to try it (also on his phone, for speed) and merge the PR. The live public page still holds changes that were dropped (see §5).

## 3. Pending (waiting on Reis)

### 3.1 Swap master bedroom and baby's room (sketched 17 Nov, awaiting "build it")
A plain swap would leave the walk-in wardrobe and en-suite opening off the baby's room, so the sketch also flips the suite. Build spec (metres, upper floor, x from the outside wall, z from the rear wall):

- **En-suite moves to the back corner**, x .4–3.4, z .4–2.7 (3.0 × 2.3): bath along the rear wall (x .45–2.05, z .45–1.2), walk-in shower in the hall-side corner (glass at x ≈2.25, z .4–1.05), wall-hung WC on the outside wall (z 1.75–2.25), double vanity with lit mirror on the hall-side wall (z 1.4–2.55). Vent window 40 × 40 cm on the outside wall at z 1.3–1.7, top at 2.1 m, frosted.
- **Partition** at z 2.7–2.8 with the en-suite door at x 1.6–2.4, opening into the en-suite.
- **Walk-in wardrobe in the middle**, z 2.8–5.9, **no window, no island**: wardrobe runs along the outside wall (x .4–.96) and the hall-side wall (x 2.84–3.4), 3.1 m each, 1.88 m clear between. Downlights and shelf LEDs.
- **Wall** at z 5.9–6.1 with a doorless cased opening at x 1.45–2.35 into the new bedroom.
- **New master bedroom**, x .4–3.4, z 6.1–11.5 (3.0 × 5.4, 16.2 m²): bed head on the outside wall, bed x .4–2.5, z 8.3–9.9 (0.9 m left past its foot); nightstands z 7.8–8.25 and 9.95–10.4; dresser on the back wall at x .45–1.35; reading chair by the front window. Keeps its hall door (z 9.8–10.7, swings in; clears the bed corner) and both windows (outside wall z 6.4–8.0, front x 1.1–2.7).
- **Baby's room** in the old bedroom, x 3.6–8.2, z .4–4.4 (18.4 m²): wall up the doorless opening (wall x 3.4–3.6, z 1.35–2.25). Keep the two-door wardrobe (x 3.6–4.6, z .4–1.0). Crib on the right wall (x 7.5–8.2, z 1.0–2.3), changing dresser on the left wall (x 3.6–4.1, z 2.0–3.2), nursing chair by the rear window. Hall door x 3.8–4.7 stays.
- **Remove** the outside-wall windows `win(1.6, 3.2, -1)` and `win(4.5, 5.1, …frost)` in `src/js/40-upper-floor.js`.
- Update `rooms[]` labels/m²/dollhouse targets, the tour `ROUTE` stops and tips (+ `AZ` strings), and the walk tests `bedroom-wardrobe opening` and `en-suite door` in `tools/walk.py`.
- Tell Reis: the en-suite now sits above the living room, so the drain route changes; the builder must confirm it.

This also settles two older open items: the 15 Nov request (remove the wardrobe-room window, wardrobes instead; en-suite window → small vent only) and the island question (no island, because you walk through the middle to the en-suite).

### 3.2 Stair look from his reference photo (unanswered)
He sent a photo of under-stair pull-out storage with an oak handrail and spindles and said "I want the stair like this". The pull-out storage was built and he **rejected** it ("That's not what I wanted"), so it was removed and the reading nook restored. Offered instead: oak handrail and spindles, carpeted steps, white side panel. He hasn't answered. Ask what he liked before building anything stair-related.

## 4. Open items to mention, not to act on unless asked
- **Builder:** en-suite drain route (3–5 m to existing pipes, likely boxed in downstairs); en-suite extractor fan; no upstairs WC for the baby's and gaming rooms; under-stair pull-outs (if ever revived) need heavy-duty runners.
- **Plan reading doubts from the first review:** handwritten 1400 bathroom width; a blue pen mark; balcony door shown ~1.0 m (the 800 figure was part of a 3700+900+800 chain); porch drawn with full-depth walls; porch/balcony area labels look overstated; ceiling height 2.8 m is an assumption (shown in the tour); uneven stair goings; the 161 m² total.
- **Performance ideas offered, not requested:** draw only the current floor, merge static meshes, throttle shadow refreshes.

## 5. Decided, so don't re-ask
- **Photoreal stills with Blender** (19 Dec 2026): the tour stays the source of truth; `tools/export_gltf.py` + `tools/blender_render.py` make stills from it. Reis renders the finals on his M5 Mac. First scene: living + dining from `living-wide`, with a real coffee table, two potted plants and six dining chairs from Poly Haven, his L-sofa kept (Poly Haven has only traditional sofas) with real herringbone upholstery, and a garden HDRI as the window view. Tried and dropped: `sofa_03` + `Ottoman_01` (traditional leather, wrong style) and `side_table_01` (rustic box; the tour's round side table stays).
- **`main` is the source of truth** (19 Dec 2026). Changes that were published to the live pages but never committed are dropped; the next publish overwrites them. Pull requests #6–#9 were closed unmerged and every branch except `main` was deleted, on Reis's request: the living-room colour studio (#6), the kitchen studio "Your photo" preset (#7), and the two kitchen redesigns from his reference photo (#8) and on the Loft base (#9). Also deleted without a PR: `tools/readable-refactor` (documented every helper and furniture piece, added a code guide), `tour/upper-floor-proposal` (Loft-only style, rebuilt living/dining), `docs/upper-floor-sketch` (four-room left side for the upper floor). Their commits are kept in a git bundle on Reis's laptop (`~/home-design-deleted-branches.bundle`, refs `refs/deleted/<branch>`); restore one with `git fetch <bundle> refs/deleted/<branch>:<branch>`. Don't rebuild any of them unless he asks.
- Built a Kitchen Colour Studio (26 Nov): a standalone page, separate from the tour's own publish flow, for trying furniture colours one piece at a time — cabinets, counters, island, stools, table, fridge, oven/hob, hardware — starting from any of the 4 styles. Link: https://claude.ai/artifact/VKJK7WgLMLrHKpbrbfuXV3 (slug `e54df07d-4824-4971-885c-7dffe1c02292`, see CLAUDE.md "Object studios"). Nothing from it is wired back into the house yet; its "Copy colours" button exports a `{materialKey: hex}` snippet for that.
- Ground floor: kitchen and guest/study swapped versus the paper plan (his first change).
- Styles: Modern, Scandinavian, Warm luxury, Loft, with a switch. He asked whether Loft-only would be easier; told him it barely saves work and he kept all four.
- Language switch English/Azerbaijani; areas in m².
- Stair flipped to start near the living-room door; reading nook under it; step lights that follow you.
- Guided tour with music, a full 360° turn in each room, ends in the dollhouse view.
- Upper floor: en-suite "option B" (walk-in wardrobe, then en-suite at its far end); clothing room's hall door removed; bedroom armchair replaced by a two-door wardrobe on the back wall facing the bedroom door.
- Living room: armchair and table lamp removed; L-sofa 3.65 m along the back wall with a short chaise on the dining side; coffee table 1.2 m; floor lamp and plant moved toward dining; glass display cabinet beside the TV unit, slatted panels stop at the TV unit.
- Kitchen rebuilt from his own drawing: oven tower + gas hob on the outside wall, sink under the front window, fridge by the hall wall, stair-wall cabinets stop 1.05 m short of the door, island 1.0 × 0.7 with open shelves facing the hob and 2 stools, table for two 0.5 × 0.7 on the island's end. Stools/chairs pushed in so the walkway works. Kitchen door opens **into the kitchen** (opening into the hall blocked it).
- Guest/study: computer removed, two single beds, small two-door wardrobe, plain writing desk.
- Backups: keep **only the latest** backup artifact; overwrite it before each publish.

## 6. Working with Reis
- Short messages, sometimes with typos. "Copy" = working copy; "publish" = push to the public link; "sketch first" = an inline SVG plan to scale, nothing built until he approves.
- He wants risks and tight spots stated plainly (walkways under 0.9 m, things that need a builder), and he decides. When a request is ambiguous, sketch the options (A/B) rather than guessing.
- After building: one or two renders (`tools/render.py`) are enough; don't send four unless asked. Batch small changes into one build-check-publish round to save tokens.
- Every git commit ends with the `Co-Authored-By: Claude <model> <noreply@anthropic.com>` trailer (plus the session link line when the session provides one). Changes go to a branch and a pull request; Reis merges them himself.
