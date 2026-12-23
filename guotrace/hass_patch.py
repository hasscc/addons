"""Build-time patches so the upstream GuoTrace UI also works under HA ingress."""
from pathlib import Path

ROOT = Path('/app')
STATIC = ROOT / 'static'


def replace_once(path, old, new):
    text = path.read_text(encoding='utf-8')
    assert old in text, f'pattern not found in {path}: {old[:60]!r}'
    path.write_text(text.replace(old, new, 1), encoding='utf-8')


# Static assets: use paths relative to the page/module so both `/` and HA
# ingress prefixes (`/api/hassio_ingress/<token>/`) resolve correctly.
p = STATIC / 'index.html'
s = p.read_text(encoding='utf-8')
assert '"/guotrace/' in s
p.write_text(s.replace('"/guotrace/', '"guotrace/'), encoding='utf-8')

p = STATIC / 'app.js'
replace_once(p, "import {mountMap} from '/guotrace/guotrace-map.js';",
             "import {mountMap} from './guotrace-map.js';")
replace_once(p, "const $ = s=>document.querySelector(s);",
             "const $ = s=>document.querySelector(s);\n"
             "const GT_BASE = location.pathname.endsWith('/') ? location.pathname : location.pathname + '/';")
replace_once(p, "fetch('/api/'+path,", "fetch(GT_BASE+'api/'+path,")
replace_once(p, 'href="/ha-bridge.zip"', 'href="ha-bridge.zip"')
replace_once(p, "$('#haAddress').value=location.origin;",
             "$('#haAddress').value=document.querySelector('meta[name=\"gt-public-origin\"]')?.content||location.origin;")

p = STATIC / 'guotrace-map.js'
replace_once(p,
             'fetch("/guotrace/guotrace-atlas.json?v=" + encodeURIComponent(version),',
             'fetch(new URL("guotrace-atlas.json?v=" + encodeURIComponent(version), import.meta.url),')

# server.py: inject public origin meta; allow loopback ingress requests with
# HA origin; use a non-Secure cookie name when served through plain HTTP HA.
p = ROOT / 'server.py'
old_static = """    async def static(request):
        name = request.match_info.get('file','index.html')
        if name not in ALLOWED:
            raise web.HTTPNotFound()
        return web.FileResponse(ROOT/name)"""
new_static = """    async def static(request):
        name = request.match_info.get('file','index.html')
        if name not in ALLOWED:
            raise web.HTTPNotFound()
        if name == 'index.html':
            html = (ROOT / name).read_text(encoding='utf-8')
            tag = '<meta name="gt-public-origin" content="https://' + host + ':' + str(port) + '">'
            return web.Response(text=html.replace('</head>', tag + '</head>', 1), content_type='text/html')
        return web.FileResponse(ROOT/name)"""
replace_once(p, old_static, new_static)

old_api = """        origin = request.headers.get('Origin','')
        if (origin not in origins or origin != 'https://' + request.host or
                request.content_type!='application/json' or request.headers.get('X-GuoTrace')!='1'):
            raise web.HTTPForbidden()"""
new_api = """        origin = request.headers.get('Origin','')
        ingress = request.headers.get('X-GT-Ingress') == '1' and request.remote in ('127.0.0.1', '::1')
        allowed_origin = (origin == 'https://' + host + ':' + str(port)) if ingress else (origin in origins and origin == 'https://' + request.host)
        cookie = 'gt_ingress_session' if ingress else COOKIE
        if (not allowed_origin or
                request.content_type!='application/json' or request.headers.get('X-GuoTrace')!='1'):
            raise web.HTTPForbidden()"""
replace_once(p, old_api, new_api)

replace_once(p,
             """    def attach(self, response, token, *, renew=False):
        remaining = max(0, math.ceil(self.expires-time.monotonic()))
        response.headers['X-GuoTrace-Remaining'] = str(remaining)
        if renew:
            response.set_cookie(COOKIE, token, httponly=True, secure=True, samesite='Strict',
                                path='/', max_age=remaining if self.idle > 3600 else None)""",
             """    def attach(self, response, token, *, renew=False, cookie=COOKIE, secure=True):
        remaining = max(0, math.ceil(self.expires-time.monotonic()))
        response.headers['X-GuoTrace-Remaining'] = str(remaining)
        if renew:
            response.set_cookie(cookie, token, httponly=True, secure=secure, samesite='Strict',
                                path='/', max_age=remaining if self.idle > 3600 else None)""")
replace_once(p, "session.attach(result, token, renew=True)",
             "session.attach(result, token, renew=True, cookie=cookie, secure=not ingress)")
replace_once(p, "session.attach(result, user, renew=active)",
             "session.attach(result, user, renew=active, cookie=cookie, secure=not ingress)")
replace_once(p, "        user = request.cookies.get(COOKIE,'')",
             "        user = request.cookies.get(cookie,'')")
replace_once(p,
             "            result.set_cookie(COOKIE, '', max_age=0, httponly=True, secure=True, samesite='Strict',path='/')",
             "            result.set_cookie(cookie, '', max_age=0, httponly=True, secure=not ingress, samesite='Strict',path='/')")
replace_once(p,
             """    async def ha_download(request):
        manager.session(request.cookies.get(COOKIE,''))""",
             """    async def ha_download(request):
        ingress = request.headers.get('X-GT-Ingress') == '1' and request.remote in ('127.0.0.1', '::1')
        manager.session(request.cookies.get('gt_ingress_session' if ingress else COOKIE,''))""")

print('GuoTrace ingress patches applied')
