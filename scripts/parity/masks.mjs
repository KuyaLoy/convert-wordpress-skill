/**
 * Parity masks from the project's site.json, so parity runs once instead of being re-run by hand around known
 * differences (a photo the client replaced, the agency badge):
 *
 *   "parity_masks": { "*": ["footer .agency-badge"], "/about/": [".team img", { "x": 0, "y": 900, "width": 400, "height": 300 }] }
 *
 * "*" applies to every route. A selector is hidden on both sides (visibility: hidden keeps the layout and drops its
 * text from the text diff); a rectangle (page pixels) is painted grey on both screenshots before the pixel diff.
 * site.json: SITE_JSON=..., else the first _plan/site.json above this folder (the theme's tests/parity/).
 */
import fs from 'node:fs';
import path from 'node:path';

export function findSiteJson(start) {
  if (process.env.SITE_JSON) return process.env.SITE_JSON;
  for (let dir = path.resolve(start), i = 0; i < 8; i++) {
    const p = path.join(dir, '_plan', 'site.json');
    if (fs.existsSync(p)) return p;
    if (path.dirname(dir) === dir) break;
    dir = path.dirname(dir);
  }
  return '';
}

export function loadMasks(start) {
  const p = findSiteJson(start);
  try {
    return (p && JSON.parse(fs.readFileSync(p, 'utf8')).parity_masks) || {};
  } catch {
    return {};
  }
}

export function routeMasks(masks, route) {
  const all = [...(masks['*'] || []), ...(masks[route] || [])];
  return { selectors: all.filter((m) => typeof m === 'string'), rects: all.filter((m) => m && typeof m === 'object') };
}

export function paintRects(png, rects) {
  for (const { x = 0, y = 0, width = 0, height = 0 } of rects) {
    for (let yy = Math.max(0, y); yy < Math.min(png.height, y + height); yy++) {
      for (let xx = Math.max(0, x); xx < Math.min(png.width, x + width); xx++) {
        const i = (yy * png.width + xx) * 4;
        png.data[i] = png.data[i + 1] = png.data[i + 2] = 128;
        png.data[i + 3] = 255;
      }
    }
  }
  return png;
}
