"""Local process only: bounded background polling; no model/session access."""
import threading,time,urllib.error,datetime
from email.utils import parsedate_to_datetime
class Poller:
    def __init__(self,engine,fetch,clock=time.time):
        self.engine=engine;self.fetch=fetch;self.clock=clock;self.lock=threading.Lock();self.next={};self.failures={};self.global_until=0;self.stop=threading.Event();self.thread=None
    def status(self,repo):
        with self.lock:return {'next_poll':max(self.next.get(repo,0),self.global_until),'rate_limit_until':self.global_until}
    def run_once(self,repo,force=False):
        # Serialize across all projects: no overlapping manual/background request batches.
        with self.lock:
            now=self.clock();p=self.engine.view(repo);interval=p.get('poll_seconds',300)
            if now<self.global_until:return False
            if not force and (not interval or now<self.next.get(repo,0)):return False
            try:self.engine.sync(repo,self.fetch)
            except Exception as e:
                n=self.failures.get(repo,0)+1;self.failures[repo]=n;delay=max(interval or 300,min(3600,60*2**min(n,6)))
                if isinstance(e,urllib.error.HTTPError) and e.code in (403,429):
                    h=e.headers or {};retry=h.get('Retry-After');reset=h.get('X-RateLimit-Reset')
                    try:
                        if retry:delay=max(delay,int(retry))
                    except ValueError:
                        try:delay=max(delay,parsedate_to_datetime(retry).timestamp()-now)
                        except Exception:pass
                    try:
                        if reset:delay=max(delay,int(reset)-now+5)
                    except ValueError:pass
                    self.global_until=self.clock()+delay
                self.next[repo]=self.clock()+delay
                if force:raise
                return False
            self.failures[repo]=0;self.next[repo]=self.clock()+(interval or 300);return True
    def start(self):
        def loop():
            while not self.stop.is_set():
                for p in self.engine.list():
                    if self.stop.is_set():break
                    self.run_once(p['repo'])
                self.stop.wait(10)
        self.thread=threading.Thread(target=loop,daemon=True,name='github-poll');self.thread.start()
