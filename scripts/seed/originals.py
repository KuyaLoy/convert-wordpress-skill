#!/usr/bin/env python3
"""The best original of every image for the Media Library, and the sharpness list (build.md > Media).

    python3 _plan/tools/seed/originals.py <seed dir> --public <static public dir> [--originals <dir>] [-v]

Run after export.mjs, before the seeder. For each raster image in <seed dir>/media.json it looks for the best
original: the file the source serves, a JPG or PNG with the same name beside it (never the source's WebP when one
exists), and any file with the same name under --originals (the designer's or client's full-size files). The best
is the widest file; a JPG or PNG as wide as the widest wins (a narrower original never replaces a wider file). It is copied into <seed dir>/files/ and recorded as "original" and
"original_width". When it is not the file the static build's widths were made from, "variants" is emptied, so
WordPress makes the sizes from the better original (WebP at quality 75, media.php); otherwise the static widths stay
(1:1, no re-encode). Nothing is ever upscaled.

Sharpness: an image is too small when its original is narrower than the width it is shown at: "shown" (the widest
CSS width the design shows it at, set in export.mjs for fill and full-width images), else "attrWidth", else
"width"; twice that for "priority" images (the hero, retina-critical images). No width known: "not measured".
The list goes to <seed dir>/sharpness.md, for the report and the client comment draft (stated, not asked for).

Line 1: "OK|WARN|FAIL originals: <n> images, <b> better originals, <s> too small"; then the too-small and missing
lines (at most 20). WARN: some are too small (state them in the report). FAIL: a source file is missing. Running it again
gives the same media.json.
"""
import argparse
import json
import os
import shutil
import struct
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

RASTER = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
ORIGINAL = ('.jpg', '.jpeg', '.png')


def image_width(p):
    """Pixel width of a PNG, JPEG, GIF or WebP file, or 0 when it cannot be read."""
    try:
        with open(p, 'rb') as fh:
            head = fh.read(64)
            if head.startswith(b'\x89PNG\r\n\x1a\n'):
                return struct.unpack('>I', head[16:20])[0]
            if head[:6] in (b'GIF87a', b'GIF89a'):
                return struct.unpack('<H', head[6:8])[0]
            if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
                kind = head[12:16]
                if kind == b'VP8X':
                    return int.from_bytes(head[24:27], 'little') + 1
                if kind == b'VP8L':
                    return (struct.unpack('<I', head[21:25])[0] & 0x3FFF) + 1
                if kind == b'VP8 ':
                    return struct.unpack('<H', head[26:28])[0] & 0x3FFF
                return 0
            if head[:2] == b'\xff\xd8':
                fh.seek(2)
                while True:
                    if fh.read(1) != b'\xff':
                        return 0
                    kind = fh.read(1)
                    while kind == b'\xff':  # fill bytes before a marker
                        kind = fh.read(1)
                    if not kind:
                        return 0
                    marker = b'\xff' + kind
                    if marker[1] in (0xD8, 0xD9) or 0xD0 <= marker[1] <= 0xD7:
                        continue
                    size = struct.unpack('>H', fh.read(2))[0]
                    if marker[1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        return struct.unpack('>HH', fh.read(5)[1:5])[1]
                    fh.seek(size - 2, 1)
    except (OSError, struct.error):
        pass
    return 0


def stem(name):
    return os.path.splitext(os.path.basename(name))[0].lower()


def index_dir(root):
    """{stem: [absolute paths]} of every raster file under root."""
    out = {}
    for base, _, files in os.walk(root):
        for f in files:
            if f.lower().endswith(RASTER):
                out.setdefault(stem(f), []).append(os.path.join(base, f))
    return out


def candidates(src, public, extra):
    """[(url path in files/, absolute path)] for one image: the served file, its same-name siblings, --originals."""
    rel = src.lstrip('/')
    served = os.path.join(public, *rel.split('/'))
    out = [(src, served)] if os.path.isfile(served) else []
    folder = os.path.dirname(served)
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            full = os.path.join(folder, f)
            if stem(f) == stem(src) and f.lower().endswith(ORIGINAL) and full != served:
                out.append(('/' + os.path.dirname(rel).replace(os.sep, '/') + '/' + f if os.path.dirname(rel)
                            else '/' + f, full))
    for full in extra.get(stem(src), []):
        out.append(('/_originals/' + os.path.basename(full), full))
    return out


def best(cands):
    """The widest file; a JPG or PNG as wide as the widest wins over a WebP or GIF (an original, never re-encoded),
    so a narrower original never replaces a wider served file; ties keep the served file (first)."""
    if not cands:
        return None, 0
    scored = [(c, image_width(c[1])) for c in cands]
    top = max(w for _, w in scored)
    widest = [s for s in scored if s[1] == top]
    return next((s for s in widest if s[0][1].lower().endswith(ORIGINAL)), widest[0])


def needed(m):
    shown = m.get('shown') or m.get('attrWidth') or m.get('width') or 0
    try:
        shown = int(shown)
    except (TypeError, ValueError):
        shown = 0
    priority = m.get('priority') or (m.get('meta') or {}).get('priority')
    return shown, shown * (2 if priority and shown else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description='The best original of every image, and the sharpness list.')
    ap.add_argument('seed')
    ap.add_argument('--public', required=True, help="the static site's public folder (where its images are served from)")
    ap.add_argument('--originals', default='', help="a folder of the designer's or client's full-size files")
    ap.add_argument('-v', '--verbose', action='store_true')
    a = ap.parse_args(argv)
    media_json = os.path.join(a.seed, 'media.json')
    with open(media_json, encoding='utf-8') as fh:
        media = json.load(fh)
    extra = index_dir(a.originals) if a.originals and os.path.isdir(a.originals) else {}
    raster = better = 0
    small, missing, unmeasured = [], [], []
    for m in media:
        src = m.get('src', '')
        if not src.lower().endswith(RASTER):
            continue
        raster += 1
        choice, width = best(candidates(src, a.public, extra))
        if not choice:
            missing.append(src)
            continue
        path_in_files, full = choice
        target = os.path.join(a.seed, 'files', *path_in_files.lstrip('/').split('/'))
        if os.path.abspath(full) != os.path.abspath(target):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(full, target)
        if path_in_files != src:
            better += 1
            m['variants'] = {}
        m['original'], m['original_width'] = path_in_files, width
        shown, need = needed(m)
        if not shown:
            unmeasured.append(src)
        elif width < need:
            small.append((src, width, need))
    with open(media_json, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(media, fh, indent=2, ensure_ascii=False)
        fh.write('\n')
    rows = ['# Sharpness list', '',
            'Images whose best original is narrower than the width the design shows them at (twice for priority',
            'images). Nothing is upscaled: state them in the report and the client comment draft; a higher-resolution',
            'file can replace each one.', '',
            '| Image | Original width (px) | Needed (px) |', '|---|---|---|']
    rows += [f'| {s} | {w} | {n} |' for s, w, n in small] or ['| (none) | | |']
    if unmeasured:
        rows += ['', 'Not measured (no shown, attrWidth or width in media.json): ' + ', '.join(unmeasured)]
    with open(os.path.join(a.seed, 'sharpness.md'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(rows) + '\n')
    status = 'FAIL' if missing else 'WARN' if small else 'OK'
    print(f'{status} originals: {raster} images, {better} better originals, {len(small)} too small'
          + (f', {len(missing)} missing' if missing else '') + f' (list: {os.path.join(a.seed, "sharpness.md")})')
    lines = [f'missing: {s} (not in --public)' for s in missing]
    lines += [f'{s}: {w} px, shown at {n} px' for s, w, n in small]
    for line in lines[:20]:
        print(line)
    if a.verbose and unmeasured:
        print('not measured: ' + ', '.join(unmeasured))
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
