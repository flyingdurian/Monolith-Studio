"""Additive scene 1.1 geometry checks. Authored routes remain inside the walkable union."""
import math,re
ID=re.compile(r'^[a-z][a-z0-9_.-]{0,79}$')
def point_on(p,a,b):
    cross=(p[0]-a[0])*(b[1]-a[1])-(p[1]-a[1])*(b[0]-a[0])
    return abs(cross)<1e-7 and all(min(a[i],b[i])-1e-7<=p[i]<=max(a[i],b[i])+1e-7 for i in range(2))
def contains(p,poly):
    inside=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if point_on(p,a,b):return True
        if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside
def covered(a,b,polys):
    # Partition the segment at boundary intersections; test each open interval.
    dx,dy=b[0]-a[0],b[1]-a[1];cuts=[0.,1.]
    for poly in polys:
        for c,d in zip(poly,poly[1:]+poly[:1]):
            ex,ey=d[0]-c[0],d[1]-c[1];den=dx*ey-dy*ex
            if abs(den)<1e-10:
                if point_on(c,a,b) or point_on(d,a,b):
                    axis=0 if abs(dx)>=abs(dy) else 1;delta=b[axis]-a[axis]
                    if delta:
                        cuts.extend(t for t in [(c[axis]-a[axis])/delta,(d[axis]-a[axis])/delta] if 0<t<1)
                continue
            cx,cy=c[0]-a[0],c[1]-a[1];t=(cx*ey-cy*ex)/den;u=(cx*dy-cy*dx)/den
            if 0<t<1 and 0<=u<=1:cuts.append(t)
    cuts=sorted(set(cuts));return all(any(contains([a[0]+dx*t,a[1]+dy*t],poly) for poly in polys) for t in cuts+[(x+y)/2 for x,y in zip(cuts,cuts[1:])])
def validate_nav(nav,walk,inside,need):
    need(isinstance(nav,dict),'navigation object')
    nodes=nav.get('nodes',[]);edges=nav.get('edges',[])
    need(isinstance(nodes,list) and len(nodes)<=160 and isinstance(edges,list) and len(edges)<=640,'navigation limits')
    lookup={}
    for n in nodes:
        ident=n.get('id');p=n.get('position')
        need(isinstance(ident,str) and ID.fullmatch(ident) and ident not in lookup and inside(p) and any(contains(p,poly) for poly in walk),'navigation node must be unique and walkable')
        lookup[ident]=p
    seen=set()
    for edge in edges:
        need(isinstance(edge,list) and len(edge)==2 and all(isinstance(k,str) and k in lookup for k in edge) and edge[0]!=edge[1],'navigation edge')
        k=tuple(sorted(edge));need(k not in seen,'duplicate edge');seen.add(k)
        a,b=map(lookup.get,edge);need(a!=b and covered(a,b,walk),'navigation edge crosses nonwalkable space')
    return lookup
