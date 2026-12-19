"""Photoreal still of one room with Blender Cycles, from the glTF made by tools/export_gltf.py.

Usage (official Blender build, which has the OpenImageDenoise denoiser):
  blender-official -b -P tools/blender_render.py -- --cam living-wide [--glb build/house.glb]
      [--res 1920x1080] [--samples 256] [--exposure 1.4] [--sun 18,-70] [--device auto|cpu]
      [--no-assets] [--out build/render/living-wide.png] [--save-blend]

Cameras are in tour coordinates (metres; x from the outside wall, z from the rear wall,
y up) so they read like the rest of the repo. --sun is elevation,azimuth in degrees
(azimuth 0 = from the rear wall side, negative = from the outside wall). Materials are
matched by the M.* name the export keeps.

Real furniture and the window view come from tools/assets.json (run tools/fetch_assets.py
once first); --no-assets renders the tour's own pieces under the plain sky instead.
--device auto uses the GPU when Blender finds one (Metal on Apple Silicon, OptiX/CUDA,
HIP, oneAPI) and the CPU otherwise.
"""
import json, math, os, pathlib, sys, time
import bpy
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[1]

# name: (camera xyz, target xyz, lens mm), tour coordinates
CAMS = {
    'living':      ((5.25, 1.30, 3.85), (1.6, 0.85, 1.25), 18),
    'living-sofa': ((2.0, 1.15, 3.65), (2.0, 0.75, 0.6), 20),
    'living-wide': ((0.9, 1.3, 3.25), (5.2, 0.9, 1.5), 20),
    'dining':      ((3.4, 1.35, 3.8), (6.6, 0.8, 1.2), 20),
}


def arg(name, default=None):
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if name in a:
        i = a.index(name)
        return True if i + 1 >= len(a) or a[i + 1].startswith('--') else a[i + 1]
    return default


def tour_to_blender(p):
    """three.js y-up (x, y, z) -> Blender z-up (x, -z, y), the same as the glTF importer."""
    x, y, z = p
    return Vector((x, -z, y))


def world_box(objs):
    """Min and max corner (Blender coordinates) over the meshes in objs."""
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    if not pts: return None, None
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


# ------------------------------------------------------------------ real furniture (tools/assets.json)
def asset_root():
    return pathlib.Path(arg('--assets-dir') or os.environ.get('HOME_DESIGN_ASSETS') or '~/.cache/home-design-assets').expanduser()


def remove_region(rule):
    """Delete tour meshes lying fully inside the box (tour coordinates), optionally only with given materials."""
    (x0, x1), (z0, z1), (y0, y1) = rule['x'], rule['z'], rule['y']
    mats, t, gone = set(rule.get('materials', [])), 0.02, 0
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.get('asset'): continue
        lo, hi = world_box([o])
        # Blender (x, y, z) -> tour x = x, z = -y, y = z
        if not (x0 - t <= lo.x and hi.x <= x1 + t and z0 - t <= -hi.y and -lo.y <= z1 + t and y0 - t <= lo.z and hi.z <= y1 + t):
            continue
        if mats and not any(s.material and s.material.name.split('.')[0] in mats for s in o.material_slots):
            continue
        bpy.data.objects.remove(o); gone += 1
    return gone


def place_asset(aid, res, p):
    path = asset_root() / 'models' / aid / res / f'{aid}.gltf'
    if not path.exists():
        found = sorted((asset_root() / 'models' / aid).glob(f'*/{aid}.gltf'))
        if not found: raise SystemExit(f'missing asset {aid}: run python3 tools/fetch_assets.py')
        path = found[0]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    pivot = bpy.data.objects.new(f'asset_{aid}', None); bpy.context.scene.collection.objects.link(pivot)
    for o in new:
        o['asset'] = aid
        if o.parent is None: o.parent = pivot
    pivot.rotation_euler = (0, 0, math.radians(p.get('yaw', 0)))
    bpy.context.view_layer.update()
    lo, hi = world_box(new)
    target = tour_to_blender((p['x'], p.get('y', 0.0), p['z']))
    pivot.location = Vector((target.x - (lo.x + hi.x) / 2, target.y - (lo.y + hi.y) / 2, target.z - lo.z))
    return new


def remove_exterior(rule):
    """Drop the tour's own garden so the HDRI photo shows through the windows."""
    mats = set(rule.get('materials', [])); (fx0, fx1), (fz0, fz1) = rule['footprint']['x'], rule['footprint']['z']
    gone = 0
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.get('asset'): continue
        lo, hi = world_box([o])
        outside = hi.x < fx0 or lo.x > fx1 or -lo.y < fz0 or -hi.y > fz1     # tour z = -y
        if outside or any(s.material and s.material.name.split('.')[0] in mats for s in o.material_slots):
            bpy.data.objects.remove(o); gone += 1
    return gone


def apply_texture(t):
    """Lay a real texture on tour materials: box projection in metres, tinted by the material's own colour."""
    d = asset_root() / 'textures' / t['id']
    pick = lambda k: (sorted(d.glob(f'{k}_*.jpg')) or [None])[-1]
    diff, nor, rough = pick('diffuse'), pick('nor_gl'), pick('rough')
    if not diff: raise SystemExit(f"missing texture {t['id']}: run python3 tools/fetch_assets.py")
    n = 0
    for mat in bpy.data.materials:
        if mat.name.split('.')[0] not in t['materials'] or not mat.use_nodes: continue
        b = principled(mat); nt = mat.node_tree
        if not b: continue
        tint = tuple(b.inputs['Base Color'].default_value)
        for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / t.get('tile', 0.5),) * 3
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

        def img(path, colour):
            im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(path), check_existing=True)
            im.projection = 'BOX'; im.projection_blend = 0.25
            if not colour: im.image.colorspace_settings.name = 'Non-Color'
            nt.links.new(mp.outputs[0], im.inputs['Vector']); return im
        tex = img(diff, True)
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
        mul.inputs[6].default_value = (min(1, tint[0] * 2), min(1, tint[1] * 2), min(1, tint[2] * 2), 1)
        nt.links.new(tex.outputs['Color'], mul.inputs[7]); nt.links.new(mul.outputs[2], b.inputs['Base Color'])
        if rough: nt.links.new(img(rough, False).outputs['Color'], b.inputs['Roughness'])
        if nor:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
            nt.links.new(img(nor, False).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
        n += 1
    return n


def furnish(manifest):
    res, removed, placed = manifest.get('res', '2k'), 0, 0
    if 'exterior_remove' in manifest: removed += remove_exterior(manifest['exterior_remove'])
    for t in manifest.get('textures', []): apply_texture(t)
    for room in manifest['rooms'].values():
        for e in room:
            if 'remove' in e: removed += remove_region(e['remove'])
        for e in room:
            if 'id' in e: place_asset(e['id'], res, e['place']); placed += 1
    return removed, placed


def pick_device():
    """GPU if Blender finds one (Metal, OptiX, CUDA, HIP, oneAPI), else CPU. Returns a label."""
    if str(arg('--device', 'auto')).lower() == 'cpu': return 'CPU'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except KeyError:
        return 'CPU'
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: prefs.compute_device_type = kind
        except TypeError: continue
        prefs.refresh_devices() if hasattr(prefs, 'refresh_devices') else prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices: d.use = d.type == kind
            bpy.context.scene.cycles.device = 'GPU'
            return f'{kind} ({", ".join(d.name for d in gpus)})'
    return 'CPU'


def principled(mat):
    return next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if mat.use_nodes else None


def glass(mat, rough=0.0, tint=None):
    """Thin window glass: clear for light and shadows, with a Fresnel reflection on top."""
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough
    fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.5
    mx = nt.nodes.new('ShaderNodeMixShader')
    if tint: tr.inputs['Color'].default_value = (*tint, 1)
    nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])


def solid_glass(mat, rough=0.0):
    """Glass objects (vases, cabinet doors): real refraction."""
    b = principled(mat)
    if not b: return
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = 1.45
    b.inputs['Alpha'].default_value = 1.0


def emit(mat, strength, color=None):
    b = principled(mat)
    if not b: return
    c = color or tuple(b.inputs['Base Color'].default_value)[:3]
    b.inputs['Emission Color'].default_value = (*c, 1)
    b.inputs['Emission Strength'].default_value = strength


def fix_materials():
    for mat in bpy.data.materials:
        key = mat.name.split('.')[0]
        if not mat.use_nodes: continue
        if key == 'glass': glass(mat)
        elif key == 'glassFrost': glass(mat, rough=0.35, tint=(0.85, 0.88, 0.88))
        elif key == 'glassDark': solid_glass(mat, 0.05)
        elif key == 'glassObj': solid_glass(mat, 0.02)
        elif key == 'led': emit(mat, 6.0, (1.0, 0.957, 0.863))
        elif key == 'glow': emit(mat, 3.0)
        elif key == 'screen':
            b = principled(mat)
            if b: b.inputs['Roughness'].default_value = 0.08; b.inputs['Coat Weight'].default_value = 1.0
        elif key in ('mirror', 'metal', 'steel'):
            b = principled(mat)
            if b: b.inputs['Roughness'].default_value = min(b.inputs['Roughness'].default_value, 0.15 if key == 'mirror' else 0.3)


def window_portals():
    """An area-light portal on every window pane: guides Cycles' sky sampling indoors (much less noise)."""
    centre = Vector((4.3, -5.95, 1.4))
    n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not any(s.material and s.material.name.split('.')[0] in ('glass', 'glassFrost') for s in o.material_slots):
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
        size = hi - lo; mid = (lo + hi) / 2
        if size.z < 0.2: continue
        thin = 0 if size.x < size.y else 1
        if size[thin] > 0.15: continue          # not a flat pane
        normal = Vector((0, 0, 0)); normal[thin] = 1 if centre[thin] > mid[thin] else -1
        d = bpy.data.lights.new(f'portal{n}', 'AREA'); d.shape = 'RECTANGLE'
        d.size = size[1 - thin] + 0.05; d.size_y = size.z + 0.05
        d.cycles.is_portal = True
        ob = bpy.data.objects.new(f'portal{n}', d); bpy.context.scene.collection.objects.link(ob)
        ob.location = mid + normal * 0.03
        ob.rotation_euler = (-normal).to_track_quat('Z', 'Y').to_euler()   # area light emits along -Z, into the room
        n += 1
    return n


def lighting(elev, azim, hdri=None):
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs[0], out.inputs[0])
    if hdri:   # a 360-degree photo: the view out of the windows and the sky light in one
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(str(hdri['path']))
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Rotation'].default_value[2] = math.radians(hdri.get('rotation', 0))
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs['Vector'])
        nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs['Strength'].default_value = hdri.get('strength', 1.0)
    else:
        sky_world(nt, bg, elev, azim)
    sun_lamp(sc, elev, azim)


def sky_world(nt, bg, elev, azim):
    sky = nt.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA', 'HOSEK_WILKIE'):
        try: sky.sky_type = t; break
        except TypeError: pass
    if hasattr(sky, 'sun_disc'): sky.sun_disc = False      # the sun is a lamp, so its shadows stay crisp and noise-free
    if hasattr(sky, 'sun_elevation'): sky.sun_elevation = math.radians(elev)
    if hasattr(sky, 'sun_rotation'): sky.sun_rotation = math.radians(azim)
    bg.inputs['Strength'].default_value = 0.35
    nt.links.new(sky.outputs[0], bg.inputs[0])


def sun_lamp(sc, elev, azim):
    # sun lamp: azimuth 0 shines from beyond the rear wall (Blender +y), positive azimuth from the right (+x)
    e, a = math.radians(elev), math.radians(azim)
    to_sun = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    d = bpy.data.lights.new('sun', 'SUN'); d.energy = 4.5; d.angle = math.radians(0.8); d.color = (1.0, 0.94, 0.86)
    ob = bpy.data.objects.new('sun', d); sc.collection.objects.link(ob)
    ob.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()


def camera(name):
    pos, tgt, lens = CAMS[name]
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36; c.clip_start = 0.05
    ob = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(ob)
    p, t = tour_to_blender(pos), tour_to_blender(tgt)
    ob.location = p
    # keep verticals straight (architectural camera): aim level, then shift the lens for the tilt
    flat = Vector((t.x - p.x, t.y - p.y, 0))
    ob.rotation_euler = flat.to_track_quat('-Z', 'Y').to_euler()
    dist = flat.length; c.shift_y = max(-0.3, min(0.3, (t.z - p.z) / dist * lens / 36))
    bpy.context.scene.camera = ob


def main():
    cam = arg('--cam', 'living')
    if cam not in CAMS: sys.exit(f'unknown camera {cam!r}; known: {", ".join(CAMS)}')
    glb = pathlib.Path(arg('--glb', ROOT / 'build/house.glb'))
    out = pathlib.Path(arg('--out', ROOT / f'build/render/{cam}.png')); out.parent.mkdir(parents=True, exist_ok=True)
    rx, ry = map(int, str(arg('--res', '1920x1080')).lower().split('x'))
    elev, azim = map(float, str(arg('--sun', '18,-70')).split(','))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    fix_materials()
    hdri, note = None, 'tour furniture, plain sky'
    if not arg('--no-assets'):
        man = json.loads((ROOT / 'tools/assets.json').read_text())
        removed, placed = furnish(man)
        h = man['hdri']; hp = sorted((asset_root() / 'hdri').glob(f"{h['id']}_*.hdr"))
        if not hp: raise SystemExit('missing HDRI: run python3 tools/fetch_assets.py')
        hdri = dict(h, path=hp[-1]); note = f"{placed} models in, {removed} tour meshes out, window view {h['id']}"
    portals = window_portals(); lighting(elev, azim, hdri); camera(cam)

    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; device = pick_device()
    cy.samples = int(arg('--samples', 256)); cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.transparent_max_bounces = 16
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 8
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    sc.view_settings.exposure = float(arg('--exposure', 1.4))
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = str(out)
    if arg('--save-blend'): bpy.ops.wm.save_as_mainfile(filepath=str(out.with_suffix('.blend')))
    t = time.time(); bpy.ops.render.render(write_still=True)
    print(f'RENDERED {out} {rx}x{ry} {cy.samples} spp on {device}, {portals} window portals, {note}, {time.time() - t:.0f} s')


main()
