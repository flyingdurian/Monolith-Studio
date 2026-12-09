"""Separate owner-only review: source code only; private art imported in browser memory.

No database adapter, repository token, network sync, production factory or writable routes.
"""
import base64,binascii,hashlib,hmac,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from life_review import PROJECT
ROOT=Path(__file__).resolve().parent
Q='?project=flyingdurian%2FMonolith-Studio'
SECURITY=[('Cache-Control','no-store, private'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('X-Frame-Options','DENY'),('Strict-Transport-Security','max-age=31536000'),('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src blob: data:; connect-src 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")]

def markup():
    raw=(ROOT/'life_review.html').read_text(encoding='utf-8')
    replacements={
        '<a href="/">Return to headquarters</a>':'<span>Isolated review · close this tab to exit</span>',
        '<div class="alert">The approved headquarters plate is unchanged. Motion and sound start only after explicit opt-in.</div>':'<div class="alert"><strong>Private owner review, not the live studio.</strong> Choose the exact LIFE-02 asset bundle supplied privately by the Lead Developer. The file is validated and used only in browser memory; nothing is uploaded. The approved artwork and reviewed motion remain unchanged. No assignment or activity controls are connected.</div><div class="panel"><label for="bundle">Private LIFE-02 asset bundle (.json)</label><p><input id="bundle" type="file" accept=".json,application/json"></p><p id="bundleStatus" role="status">No local assets loaded.</p></div>',
        '<div class="scene" id="scene"':'<div hidden class="scene" id="scene"',
        '<button id="sound"':'<button disabled id="sound"',
        '<button id="clickCue"':'<button disabled id="clickCue"',
        '<button id="deliveryCue"':'<button disabled id="deliveryCue"',
        '<button id="blockCue"':'<button disabled id="blockCue"',
        '<input id="musicVol"':'<input disabled id="musicVol"',
        '<input id="rainVol"':'<input disabled id="rainVol"',
        '<input id="fxVol"':'<input disabled id="fxVol"',
        '<script src="/life-review/app.js?project=flyingdurian%2FMonolith-Studio"></script>':'<script src="/life-review/import.js?project=flyingdurian%2FMonolith-Studio"></script>',
    }
    for a,b in replacements.items():
        if raw.count(a)!=1:raise ValueError('Owner review source mismatch')
        raw=raw.replace(a,b)
    return raw.encode()

class OwnerReview:
    def __init__(self,origin,secret):
        u=urlsplit(origin)
        if u.scheme!='https' or not u.hostname or origin!='https://'+u.netloc or u.username or u.password:raise ValueError('Exact owner review origin required')
        if not isinstance(secret,str) or not 32<=len(secret)<=256 or any(ord(c)<33 or ord(c)>126 for c in secret):raise ValueError('Owner secret missing or invalid')
        self.host=u.netloc;self.auth_hash=hashlib.sha256(('director:'+secret).encode()).digest()
    def authorized(self,env):
        h=env.get('HTTP_AUTHORIZATION','')
        if not h.startswith('Basic ') or len(h)>600:return False
        try:raw=base64.b64decode(h[6:],validate=True)
        except (ValueError,binascii.Error):return False
        return hmac.compare_digest(hashlib.sha256(raw).digest(),self.auth_hash)
    def __call__(self,env,start):
        def response(status,mime,data,extra=()):
            start(status,[('Content-Type',mime),('Content-Length',str(len(data))),*SECURITY,*extra]);return [data]
        def error(status,txt,extra=()):return response(status,'text/plain; charset=utf-8',txt.encode(),extra)
        if env.get('HTTP_HOST')!=self.host or env.get('wsgi.url_scheme')!='https':return error('403 Forbidden','Invalid HTTPS origin')
        if not self.authorized(env):return error('401 Unauthorized','Owner authentication required',[('WWW-Authenticate','Basic realm="Monolith Studio private test", charset="UTF-8"')])
        if env.get('REQUEST_METHOD')!='GET':return error('405 Method Not Allowed','Read-only review')
        path=env.get('PATH_INFO','')
        try:q=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True,max_num_fields=16).get('project',[])
        except ValueError:return error('403 Forbidden','Invalid review scope')
        if path=='/' and not q:return response('200 OK','text/html; charset=utf-8',markup())
        if q!=[PROJECT]:return error('403 Forbidden','Exact Monolith review scope required')
        if path in ('/','/life-review'):return response('200 OK','text/html; charset=utf-8',markup())
        if path=='/life-review/import.js':return response('200 OK','text/javascript; charset=utf-8',(ROOT/'life_owner_import.js').read_bytes())
        if path=='/life-review/app.js':return response('200 OK','text/javascript; charset=utf-8',(ROOT/'life_review.js').read_bytes())
        return error('404 Not Found','No server-side review assets or API')
