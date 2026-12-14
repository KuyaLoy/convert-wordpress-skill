#!/usr/bin/env python3
"""PageSpeed Insights through its API, no browser: LCP, CLS, INP and the performance score per URL and strategy.
Read-only (Google loads the pages). Standard library only.

    python3 speed.py https://example.com/ https://example.com/contact/ [--strategy mobile,desktop] [--json out.json]

One line per URL and strategy:
    mobile  https://example.com/  score 91  LCP 2.3 s (good)  CLS 0.02 (good)  INP 180 ms (good, field)
LCP and CLS are the lab run; INP is field data (real visitors, the page's own or else the whole site's) and only
exists for a site with enough traffic; without it the line gives the lab's Total Blocking Time. Ratings: LCP good up
to 2.5 s, poor over 4 s; CLS good up to 0.1, poor over 0.25; INP good up to 200 ms, poor over 500 ms. The aim is a
pass (score 90 or more, nothing poor), a target, not a must: the summary names what misses it, the exit stays 0.
Works without a key (Google's shared quota); an own key in the PSI_API_KEY environment variable is sent and never
printed. When the API does not answer (quota, network): exit 2 and the browser check line (pagespeed.web.dev).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ENDPOINT = 'https://www.googleapis.com/pagespeedonline/v5/runPagespeed'
BROWSER = ('Next: use the browser check: https://pagespeed.web.dev/ (mobile and desktop) for each URL, or local '
           'Lighthouse as a regression guard (references/qa-report.md).')
LIMITS = {'lcp': (2500, 4000), 'cls': (0.1, 0.25), 'inp': (200, 500)}


def rate(metric, value):
    good, poor = LIMITS[metric]
    return 'good' if value <= good else ('poor' if value > poor else 'needs work')


def measure(url, strategy, key, timeout):
    """(row dict, '') or (None, why). The key never appears in why."""
    q = {'url': url, 'strategy': strategy, 'category': 'performance'}
    if key:
        q['key'] = key
    endpoint = os.environ.get('PSI_ENDPOINT') or ENDPOINT  # a fake API in the kit's tests
    try:
        with urllib.request.urlopen(endpoint + '?' + urllib.parse.urlencode(q), timeout=timeout) as r:
            data = json.loads(r.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode('utf-8', 'replace')).get('error', {}).get('message', '')
        except (ValueError, AttributeError, OSError):
            msg = ''
        why = f'HTTP {e.code}' + (f': {msg[:160]}' if msg else '')
        return None, why.replace(key, '***') if key else why
    except (urllib.error.URLError, OSError, ValueError) as e:
        why = str(getattr(e, 'reason', e))
        return None, why.replace(key, '***') if key else why
    lab = data.get('lighthouseResult') or {}
    audits = lab.get('audits') or {}
    score = ((lab.get('categories') or {}).get('performance') or {}).get('score')
    if score is None:
        return None, 'no performance result in the answer'

    def num(name):
        return (audits.get(name) or {}).get('numericValue')

    inp, inp_from = None, ''
    for where, label in (('loadingExperience', 'field'), ('originLoadingExperience', 'field, whole site')):
        m = ((data.get(where) or {}).get('metrics') or {}).get('INTERACTION_TO_NEXT_PAINT') or {}
        if m.get('percentile') is not None:
            inp, inp_from = m['percentile'], label
            break
    return {'url': url, 'strategy': strategy, 'score': round(score * 100), 'lcp_ms': num('largest-contentful-paint'),
            'cls': num('cumulative-layout-shift'), 'inp_ms': inp, 'inp_from': inp_from,
            'tbt_ms': num('total-blocking-time')}, ''


def line(row):
    parts = [row['strategy'], row['url'], f'score {row["score"]}']
    if row['lcp_ms'] is not None:
        parts.append(f'LCP {row["lcp_ms"] / 1000:.1f} s ({rate("lcp", row["lcp_ms"])})')
    if row['cls'] is not None:
        parts.append(f'CLS {row["cls"]:.2f} ({rate("cls", row["cls"])})')
    if row['inp_ms'] is not None:
        parts.append(f'INP {row["inp_ms"]:.0f} ms ({rate("inp", row["inp_ms"])}, {row["inp_from"]})')
    else:
        tbt = f'TBT {row["tbt_ms"]:.0f} ms, lab' if row['tbt_ms'] is not None else 'no lab TBT'
        parts.append(f'INP no field data ({tbt})')
    return '  '.join(parts)


def misses(row):
    out = [f'score {row["score"]}'] if row['score'] < 90 else []
    for metric, value in (('lcp', row['lcp_ms']), ('cls', row['cls']), ('inp', row['inp_ms'])):
        if value is not None and rate(metric, value) == 'poor':
            out.append(f'{metric.upper()} poor')
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description='PageSpeed Insights (API) per URL and strategy: score, LCP, CLS, INP.')
    p.add_argument('urls', nargs='+', help='full page addresses, for example https://example.com/')
    p.add_argument('--strategy', default='mobile,desktop', help='mobile, desktop or both (default both)')
    p.add_argument('--timeout', type=float, default=120, help='seconds per API call (default 120)')
    p.add_argument('--json', default='', help='write every row to this JSON file')
    a = p.parse_args(argv)
    bad = [u for u in a.urls if not u.startswith(('http://', 'https://'))]
    strategies = [s.strip() for s in a.strategy.split(',') if s.strip()]
    if bad or not strategies or set(strategies) - {'mobile', 'desktop'}:
        print('speed.py: give full URLs (https://example.com/) and --strategy mobile, desktop or both' +
              (f'; not a URL: {", ".join(bad)}' if bad else ''))
        return 2
    key = os.environ.get('PSI_API_KEY', '').strip()
    print(f'speed: PageSpeed Insights API, {len(a.urls)} URLs x {", ".join(strategies)}'
          + (' (own key from PSI_API_KEY)' if key else ' (no key: the shared quota)'))
    rows, failed = [], []
    for url in a.urls:
        for strategy in strategies:
            row, why = measure(url, strategy, key, a.timeout)
            if row is None:
                failed.append(f'{strategy} {url}: {why}')
                print(f'FAIL speed: the PageSpeed API did not answer for {strategy} {url} ({why})')
                continue
            rows.append(row)
            print(line(row))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump({'tool': 'speed', 'rows': rows, 'failed': failed}, fh, indent=2)
    if failed:
        print(f'\nRESULT: {len(rows)} measured, {len(failed)} not measured: the API failed.')
        print(BROWSER)
        return 2
    missed = [f'{r["strategy"]} {r["url"]} ({", ".join(misses(r))})' for r in rows if misses(r)]
    print(f'\nRESULT: {len(rows)} measured' + (f'; below the aim (score 90, nothing poor): {"; ".join(missed)}'
                                                  if missed else '; all at the aim (score 90 or more, nothing poor)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
