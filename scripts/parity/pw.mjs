// Load Playwright: the project's own install first (npm i -D playwright), then NODE_PATH, then the global one
// (`npm root -g`). Not found: one ERROR line and the FIX line on stderr, exit 2 (could not run).
// The same file sits in scripts/parity/ (the theme's tests/parity) and scripts/report/ (_plan/tools/report).
import { execSync } from 'node:child_process';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export const FIX = 'FIX: npm i -g playwright && npx playwright install chromium (or npm i -D playwright in the project)';

export async function chromium() {
  try { return (await import('playwright')).chromium; } catch {}
  const roots = [...(process.env.NODE_PATH || '').split(path.delimiter),
    safe(() => execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim()), '/opt/node22/lib/node_modules'];
  for (const root of roots.filter(Boolean)) {
    try { return (await import(pathToFileURL(path.join(root, 'playwright', 'index.mjs')).href)).chromium; } catch {}
  }
  console.error('ERROR: Playwright not found (the project, NODE_PATH, then npm root -g).');
  console.error(FIX);
  process.exit(2);
}

function safe(fn) { try { return fn(); } catch { return ''; } }
