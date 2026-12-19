"""Download the Poly Haven models and HDRI listed in tools/assets.json (CC0, no account needed).

Usage: python3 tools/fetch_assets.py [--res 1k|2k|4k] [--dir ~/.cache/home-design-assets]

Files go to the asset cache (default ~/.cache/home-design-assets, or $HOME_DESIGN_ASSETS),
not into the repo. Every file is checked against the md5 Poly Haven publishes; files
already present and correct are skipped, so re-running is cheap.
"""
import argparse, hashlib, json, os, pathlib, sys, urllib.request

TOOLS = pathlib.Path(__file__).resolve().parent
API = 'https://api.polyhaven.com/files/'
UA = {'User-Agent': 'home-design-tools'}


def cache_dir(arg=None):
    return pathlib.Path(arg or os.environ.get('HOME_DESIGN_ASSETS') or '~/.cache/home-design-assets').expanduser()


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def safe_rel(p):
    q = pathlib.PurePosixPath(p)
    if q.is_absolute() or '..' in q.parts or not q.parts:
        raise ValueError(f'unsafe path in Poly Haven listing: {p!r}')
    return pathlib.Path(*q.parts)


def fetch(url, md5, dest):
    if dest.exists() and hashlib.md5(dest.read_bytes()).hexdigest() == md5:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        data = r.read()
    if hashlib.md5(data).hexdigest() != md5:
        raise ValueError(f'md5 mismatch for {url}')
    tmp = dest.with_suffix(dest.suffix + '.part'); tmp.write_bytes(data); tmp.replace(dest)
    return True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--res'); ap.add_argument('--dir')
    a = ap.parse_args()
    man = json.loads((TOOLS / 'assets.json').read_text())
    root = cache_dir(a.dir); res = a.res or man.get('res', '2k')
    ids = sorted({e['id'] for room in man['rooms'].values() for e in room if 'id' in e})
    got = 0
    for i in ids:
        f = get_json(API + i)['gltf']
        r = res if res in f else sorted(f, key=lambda k: int(k[:-1]))[0]
        g = f[r]['gltf']; base = root / 'models' / i / r
        got += fetch(g['url'], g['md5'], base / f'{i}.gltf')
        for rel, inc in g.get('include', {}).items():
            got += fetch(inc['url'], inc['md5'], base / safe_rel(rel))
        print(f'model {i} ({r})')
    for t in man.get('textures', []):
        f = get_json(API + t['id'])
        for kind in ('Diffuse', 'nor_gl', 'Rough'):
            if kind not in f: continue
            r = res if res in f[kind] else '2k'
            e = f[kind][r]['jpg']
            got += fetch(e['url'], e['md5'], root / 'textures' / t['id'] / f'{kind.lower()}_{r}.jpg')
        print(f"texture {t['id']}")
    h = man['hdri']; hr = a.res if a.res and a.res != '1k' else h.get('res', '2k')
    hf = get_json(API + h['id'])['hdri']; hr = hr if hr in hf else '2k'
    e = hf[hr]['hdr']
    got += fetch(e['url'], e['md5'], root / 'hdri' / f"{h['id']}_{hr}.hdr")
    print(f"hdri {h['id']} ({hr})")
    print(f'{got} file(s) downloaded into {root}')


if __name__ == '__main__':
    sys.exit(main())
