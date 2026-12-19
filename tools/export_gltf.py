"""Export the tour's 3D scene to a glTF file for Blender.

Usage: python3 tools/export_gltf.py [out.glb] [--style modern|scandi|lux|loft] [--level 0|1|all]

Builds the tour, loads it in headless Chrome, and saves the scene through three.js's
own GLTFExporter, so the export always matches src/. Each material keeps its M.* key
as its name (tools/blender_render.py relies on that). Left out: the sky dome, sprites
(light halos, room labels), stars, the dollhouse-only group and all lights; Blender
lights the scene itself. --level 0 (default) drops the upper floor and roof.
"""
import argparse, base64, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import BUILD, TOOLS, build_test, url, CHROME
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('out', nargs='?', default=str(BUILD / 'house.glb'))
ap.add_argument('--style', default='modern', choices=['modern', 'scandi', 'lux', 'loft'])
ap.add_argument('--level', default='0', choices=['0', '1', 'all'])
a = ap.parse_args()

# The scene lives inside the tour's closure: expose it in a copy of the test build.
ANCHOR = 'window.tour = {'
page = build_test().read_text()
assert page.count(ANCHOR) == 1, 'export anchor not unique: ' + ANCHOR
page = page.replace(ANCHOR, 'window.__exp = { scene, M, upG, roofTop, dollOnly }; ' + ANCHOR)
(BUILD / 'export.html').write_text(page)

# GLTFExporter ships as an ES module importing from 'three'; turn it into a classic
# script that reads the global THREE the tour already loaded.
src = (TOOLS / 'node_modules/three/examples/jsm/exporters/GLTFExporter.js').read_text()
src, n = re.subn(r"import\s*\{([^}]*)\}\s*from\s*'three';", r'const {\1} = THREE;', src, count=1)
assert n == 1, 'GLTFExporter import line not found'
src = src.replace('export { GLTFExporter };', 'window.GLTFExporter = GLTFExporter;')

PREP = """(o) => {
  const E = window.__exp, keep = [];
  tour.setStyle(o.style);
  Object.entries(E.M).forEach(([k, m]) => { m.name = k; });
  E.dollOnly.visible = false;
  if (o.level === '0') { E.upG.visible = false; E.roofTop.visible = false; }
  if (o.level === '1') { E.roofTop.visible = true; }
  E.scene.traverse(x => {
    const sky = x.isMesh && x.material && x.material.side === THREE.BackSide && x.geometry &&
      (x.geometry.computeBoundingSphere(), x.geometry.boundingSphere.radius > 100);
    if (x.isLight || x.isSprite || x.isPoints || x.isLine || sky) { if (x.visible) keep.push(x); x.visible = false; }
  });
  E.scene.fog = null;
  return keep.length;
}"""

EXPORT = """() => new Promise((ok, bad) => {
  new GLTFExporter().parse(window.__exp.scene, buf => {
    const b = new Uint8Array(buf); let s = '';
    for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
    ok(btoa(s));
  }, bad, { binary: true, onlyVisible: true, maxTextureSize: 2048 });
})"""

with sync_playwright() as p:
    b = p.chromium.launch(**CHROME); pg = b.new_page(viewport={'width': 800, 'height': 500}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url(BUILD / 'export.html')); pg.wait_for_function('() => window.tour && !tour.busy()', timeout=120000)
    pg.add_script_tag(content=src)
    hidden = pg.evaluate(PREP, {'style': a.style, 'level': a.level})
    data = base64.b64decode(pg.evaluate(EXPORT))
    b.close()

out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(data)
print(f'saved {out} ({len(data) / 1e6:.1f} MB, style {a.style}, level {a.level}, {hidden} non-mesh objects left out)'
      + (' page errors: ' + str(errs[:3]) if errs else ''))
