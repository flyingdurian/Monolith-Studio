"""Isolated Vercel preview; never imports the live factory or database."""
import os,re
from flask import Flask
from life_owner_review import OwnerReview,SECURITY
app=Flask(__name__,static_folder=None)
def wsgi(env,start):
    try:
        if os.environ.get('VERCEL_ENV')!='preview':raise ValueError('Preview only')
        host=os.environ.get('VERCEL_URL','')
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}\.vercel\.app',host):raise ValueError('Canonical host unavailable')
        # Use platform canonical hostname, not an arbitrary request Host.
        if env.get('HTTP_HOST')==host and env.get('HTTP_X_FORWARDED_PROTO')=='https':
            env=dict(env,**{'wsgi.url_scheme':'https'})
        review=OwnerReview('https://'+host,os.environ.get('MONOLITH_OWNER_SECRET'))
    except Exception:
        data=b'Isolated preview configuration unavailable';start('503 Service Unavailable',[('Content-Type','text/plain'),('Content-Length',str(len(data))),*SECURITY]);return [data]
    return review(env,start)
app.wsgi_app=wsgi
