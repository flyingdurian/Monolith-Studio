/* Pure presentation-only navigation; no workflow mutations. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.MonolithMotion=api;})(typeof globalThis==='object'?globalThis:this,()=>{
 const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
 function graph(nav){const nodes=new Map((nav?.nodes||[]).map(n=>[n.id,n.position])),adj=new Map([...nodes.keys()].map(k=>[k,[]]));for(const [a,b] of nav?.edges||[]){if(!nodes.has(a)||!nodes.has(b))continue;adj.get(a).push(b);adj.get(b).push(a)}return {nodes,adj}}
 function route(g,start,end){if(!g.nodes.has(start)||!g.nodes.has(end))return null;let d=new Map([[start,0]]),prev=new Map(),q=new Set(g.nodes.keys());while(q.size){let u=[...q].sort((a,b)=>(d.get(a)??Infinity)-(d.get(b)??Infinity)||a.localeCompare(b))[0];if(!Number.isFinite(d.get(u)))break;q.delete(u);if(u===end){let p=[u];while(prev.has(u)){u=prev.get(u);p.unshift(u)}return p}for(let v of g.adj.get(u)){let cost=d.get(u)+dist(g.nodes.get(u),g.nodes.get(v));if(cost<(d.get(v)??Infinity)){d.set(v,cost);prev.set(v,u)}}}return null}
 function create(a,g){let home=a.home&&g.nodes.has(a.home)?a.home:null;return {position:[...(home?g.nodes.get(home):a.position)],node:home,next:null,goal:home,path:[],state:null,clipStart:0,walkDistance:0,arrived:true,unreachable:false}}
 function step(a,g,m,state,dt,now,motion=true){
   const goal=a.destinations?.[state]||a.home||null;
   if(m.state!==state){m.state=state;if(!m.next)m.clipStart=now}
   if(goal!==m.goal){m.goal=goal;m.path=[];m.unreachable=false}
   if(!motion||!m.node||!goal||!a.clips.walk){return m}
   let budget=Math.max(0,Math.min(dt,250))/1000*(a.speed||100);
   // Retarget at the next authored node, never cut across a wall.
   for(let i=0;i<=g.nodes.size&&budget>0;i++){
     if(!m.next){
       if(m.node===goal){if(!m.arrived)m.clipStart=now;m.arrived=true;break}
       let p=route(g,m.node,goal);if(!p||p.length<2){m.unreachable=true;m.arrived=true;break}
       m.path=p.slice(1);m.next=m.path.shift();if(m.arrived){m.clipStart=now;m.walkDistance=0}m.arrived=false;
     }
     let dest=g.nodes.get(m.next),d=dist(m.position,dest);
     if(d<=budget+1e-8){m.position=[...dest];m.walkDistance+=d;budget-=d;m.node=m.next;m.next=null;if(m.node===goal){m.arrived=true;m.clipStart=now;break}}
     else{let f=budget/d;m.position=[m.position[0]+(dest[0]-m.position[0])*f,m.position[1]+(dest[1]-m.position[1])*f];m.walkDistance+=budget;budget=0}
   }return m
 }
 // Optional artist-calibrated distance per complete walk cycle in native scene pixels.
 function clipTime(clip,m,t){return clip.stride&&m.clipName==='walk'?m.walkDistance/clip.stride*clip.frames.reduce((n,f)=>n+f.ms,0):t-m.clipStart}
 // Ignore sub-microsecond floating-point accumulation at exact frame boundaries.
 function frameFor(clip,t,animate=true){let duration=clip.frames.reduce((n,f)=>n+f.ms,0),elapsed=Math.max(0,t)+1e-7,left=animate?(clip.loop===false?Math.min(elapsed,duration-1):elapsed%duration):0;for(let f of clip.frames){if(left<f.ms)return f;left-=f.ms}return clip.frames.at(-1)}
 // Reverse paint-order selection: skip transparent pixels, stop at opaque foreground.
 function pick(items,x,y,alpha){
   for(let i=items.length-1;i>=0;i--){
     const h=items[i],r=h.rect;if(x<r[0]||y<r[1]||x>=r[0]+r[2]||y>=r[1]+r[3])continue;
     const a=alpha(h,x,y)*(h.opacity??1);
     if(h.kind==='actor'&&a>=32)return h.actor;
     if(h.kind==='layer'&&a>=240)return null;
   }return null
 }
 function cycle(ids,chosen,delta){if(!ids.length)return null;let i=ids.indexOf(chosen);return ids[i<0?(delta<0?ids.length-1:0):(i+delta+ids.length)%ids.length]}
 // Actor-owned contact follows actual foot transform. It is presentation-only, never hit/collision geometry.
 function contactShadow(a,m,size){
   const sh=a.contact_shadow;if(!sh||!size)return null;
   const scale=a.scale*(sh.scale??1),offset=sh.offset??[0,0];
   return {kind:'shadow',asset:sh.asset,rect:[m.position[0]+offset[0]*a.scale-sh.anchor[0]*scale,m.position[1]+offset[1]*a.scale-sh.anchor[1]*scale,size[0]*scale,size[1]*scale],order:depth(a,m)-1,opacity:sh.opacity??1};
 }
 function depth(a,m){return a.depth==='feet'?a.z+m.position[1]:a.z}
 return {graph,route,create,step,frameFor,clipTime,depth,contactShadow,pick,cycle};
});
