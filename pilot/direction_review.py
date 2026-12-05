"""Offline heading diagnostic; does not activate routes or authorize animation."""
import argparse,json,math
from pathlib import Path

def review(geometry,directions):
    """Degrees clockwise from right in native screen coordinates (left=180).
    Explicit tolerance and stride at reference scale only; no inferred clips or mirroring.
    A heading match is NOT clearance, transition approval or creative acceptance.
    """
    nav=geometry.get('navigation',geometry)
    nodes={}
    for n in nav['nodes']:
        ident=n['id'];p=n['position']
        if ident in nodes or len(p)!=2 or not all(type(v) in (int,float) and math.isfinite(v) for v in p):raise ValueError('Invalid node')
        nodes[ident]=p
    specs={}
    for d in directions:
        ident=d['id'];h=d['heading_deg'];tol=d['tolerance_deg'];stride=d['stride_px'];duration=d['duration_ms'];scale=d['scale']
        if ident in specs or not all(type(v) in (int,float) and math.isfinite(v) for v in (h,tol,stride,duration,scale)) or not (0<=h<360 and 0<=tol<180 and stride>0 and duration>0 and scale>0):raise ValueError('Invalid direction')
        specs[ident]=d
    def delta(a,b):return abs((a-b+180)%360-180)
    arcs=[];seen=set()
    for a,b in nav['edges']:
        if a not in nodes or b not in nodes or a==b or frozenset((a,b)) in seen:raise ValueError('Invalid edge')
        seen.add(frozenset((a,b)))
        for src,dst in ((a,b),(b,a)):
            dx=nodes[dst][0]-nodes[src][0];dy=nodes[dst][1]-nodes[src][1]
            if dx==0 and dy==0:raise ValueError('Zero-length edge')
            h=math.degrees(math.atan2(dy,dx))%360
            matched=sorted((delta(h,d['heading_deg']),k) for k,d in specs.items() if delta(h,d['heading_deg'])<=d['tolerance_deg']+1e-10)
            chosen=matched[0][1] if matched and (len(matched)==1 or matched[1][0]-matched[0][0]>1e-10) else None
            spec=specs.get(chosen)
            arcs.append(dict(src=src,dst=dst,heading_deg=h,length_px=math.hypot(dx,dy),direction=chosen,reason='heading-only match' if chosen else 'ambiguous heading' if matched else 'unsupported heading',nearest_error_deg=min((delta(h,d['heading_deg']) for d in specs.values()),default=None),nominal_speed_px_s=spec['stride_px']*1000/spec['duration_ms'] if spec else None))
    turns=[]
    for a in arcs:
        for b in arcs:
            if a['dst']==b['src'] and a['direction'] and b['direction'] and a['direction']!=b['direction']:
                turns.append(dict(via=a['dst'],incoming=a['src'],outgoing=b['dst'],from_direction=a['direction'],to_direction=b['direction'],requires_authored_transition=True))
    return dict(directed_edges=len(arcs),heading_matches=sum(a['direction'] is not None for a in arcs),arcs=arcs,unverified_turns=turns,production_navigation=False,notice='Offline heading match only. No route clearance, gait or creative approval.')
def main():
    p=argparse.ArgumentParser();p.add_argument('geometry',type=Path);p.add_argument('directions',type=Path);a=p.parse_args()
    print(json.dumps(review(json.loads(a.geometry.read_text()),json.loads(a.directions.read_text())),indent=2))
if __name__=='__main__':main()
