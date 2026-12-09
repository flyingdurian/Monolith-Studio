"""Only for assertions about eligibility of the fixed Dec 4 historical fixture."""
import datetime,functools
from unittest.mock import patch

RealDateTime=datetime.datetime
class FixtureDateTime(RealDateTime):
    @classmethod
    def now(cls,tz=None):
        stamp=cls(2026,12,4,19,0,0,tzinfo=datetime.timezone.utc)
        return stamp.astimezone(tz) if tz else stamp.replace(tzinfo=None)

def fixture_time(fn):
    @functools.wraps(fn)
    def run(*args,**kw):
        with patch('engine.datetime.datetime',FixtureDateTime):return fn(*args,**kw)
    return run
