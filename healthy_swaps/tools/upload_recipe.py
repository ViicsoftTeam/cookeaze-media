#!/usr/bin/env python3
"""Upload one Healthy Swap recipe to CookEaze (POST /api/recipes/).

Usage:
  python3 upload_recipe.py <recipe_app.json> --env stage|prod --creds <file.env> [--dry-run]

<file.env> holds two lines for the account that should own the recipe (never commit it):
  COOKEAZE_EMAIL=...
  COOKEAZE_PASSWORD=...
Production uploads only after the person says "go" (tap on the upload card in the thread).
Skips the upload if a recipe with the same name already exists (no duplicates).
"""
import json, sys, argparse, urllib.request, urllib.parse

BASES = {'stage': 'https://stage.cookeaze.app/api', 'prod': 'https://api.cookeaze.app/api'}
WEB = {'stage': 'https://stage.cookeaze.app', 'prod': 'https://cookeaze.app'}

def call(method, url, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': 'cookeaze-recipe-upload'})
    if token: req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors='replace')
        try: return e.code, json.loads(txt)
        except Exception: return e.code, {'raw': txt[:800]}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('recipe', nargs='?', default=''); ap.add_argument('--env', choices=BASES, required=True)
    ap.add_argument('--creds', default='', help='env file; COOKEAZE_EMAIL/COOKEAZE_PASSWORD environment variables win if set'); ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--check-login', action='store_true', help='only log in and report ok/failed (no recipe needed)'); ap.add_argument('--update', action='store_true', help='if a recipe with this name exists, overwrite it (PATCH) instead of skipping'); a = ap.parse_args()
    base = BASES[a.env]
    if a.check_login:
        import os
        env = {k: os.environ[k] for k in ('COOKEAZE_EMAIL', 'COOKEAZE_PASSWORD') if os.environ.get(k)}
        if len(env) < 2: env = dict(l.strip().split('=', 1) for l in open(a.creds) if '=' in l and not l.startswith('#'))
        st, js = call('POST', base + '/token/', {'email': env['COOKEAZE_EMAIL'], 'password': env['COOKEAZE_PASSWORD']})
        ok = bool(js.get('access') or (js.get('data') or {}).get('access'))
        print(json.dumps({'status': 'login-ok' if ok else 'login-failed', 'code': st})); sys.exit(0 if ok else 1)
    R = json.load(open(a.recipe))
    # The live MySQL columns are not utf8mb4 (2026-12-03: '₦' in total_estimated_cost gave a 500).
    # Write Naira as 'NGN' and drop any character outside plain Latin-1 so inserts never fail.
    def clean(v):
        if isinstance(v, str): return ''.join(c for c in v.replace('₦', 'NGN ').replace('  ', ' ').replace('’', "'").replace('–', '-').replace('—', '-') if ord(c) < 256)
        if isinstance(v, list): return [clean(x) for x in v]
        if isinstance(v, dict): return {k: clean(x) for k, x in v.items()}
        return v
    R = clean(R)
    assert R.get('image_url', '').startswith('https://'), 'image_url must be a public https URL'
    for k in ('name', 'description', 'total_time', 'servings', 'ingredients_data', 'steps_data'): assert R.get(k), 'missing ' + k
    # duplicate check (public list)
    st, js = call('GET', base + '/recipes/?search=' + urllib.parse.quote(R['name']))
    existing = None
    for r in (js.get('data') or {}).get('results', []) if isinstance(js.get('data'), dict) else []:
        if r.get('name', '').strip().lower() == R['name'].strip().lower(): existing = r['id']
    if existing and not a.update:
        print(json.dumps({'status': 'exists', 'id': existing, 'link': f"{WEB[a.env]}/recipes/{existing}"})); return
    if a.dry_run: print(json.dumps({'status': 'dry-run-ok', 'name': R['name'], 'would': 'update' if existing else 'create'})); return
    import os
    env = {k: os.environ[k] for k in ('COOKEAZE_EMAIL', 'COOKEAZE_PASSWORD') if os.environ.get(k)}
    if len(env) < 2: env = dict(l.strip().split('=', 1) for l in open(a.creds) if '=' in l and not l.startswith('#'))
    st, js = call('POST', base + '/token/', {'email': env['COOKEAZE_EMAIL'], 'password': env['COOKEAZE_PASSWORD']})
    tok = js.get('access') or (js.get('data') or {}).get('access')
    if not tok: print(json.dumps({'status': 'login-failed', 'code': st})); sys.exit(1)
    st, js = call('PATCH', f'{base}/recipes/{existing}/', R, tok) if existing else call('POST', base + '/recipes/', R, tok)
    d = js.get('data', js) if isinstance(js, dict) else js
    rid = (d.get('id') if isinstance(d, dict) else None) or existing
    if st >= 300 or not rid: print(json.dumps({'status': 'failed', 'code': st, 'body': js})[:2000]); sys.exit(1)
    # read it back and check ingredients and steps landed
    st2, back = call('GET', f'{base}/recipes/{rid}/')
    b = back.get('data', back)
    print(json.dumps({'status': 'updated' if existing else 'created', 'id': rid, 'link': f"{WEB[a.env]}/recipes/{rid}",
                      'ingredients': len(b.get('ingredients', [])), 'steps': len(b.get('steps', []))}))

if __name__ == '__main__': main()
