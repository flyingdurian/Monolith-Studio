/* Recorded roster only: no phantom desks, no inferred agent activity. */
(function(root){
 function build(project,scene,taskFor,stateFor,layout,directory){
  const roles=Object.entries(project.roles||{}),actors=(scene?.actors||[]),byRole=new Map(actors.filter(a=>a.role).map(a=>[a.role,a]));
  const evidence=layout&&layout.project===project.repo?layout.workstation_evidence||{}:{};
  const d=directory?.project===project.repo?directory:null;const rooms=new Map((d?.rooms||[]).flatMap(r=>r.roles.map(role=>[role,r])));
  const stations=roles.map(([role,name])=>{const task=taskFor(project,role),actor=byRole.get(role),room=rooms.get(role),actorId=room?.actor_by_role?.[role]||actor?.id||null;return {role,name,actor:actorId,room:room?.id||null,roomLabel:room?.label||null,character:actorId?'Illustrated character':'Character art pending',station:room?(room.desk_roles.includes(role)?'Authored room workstation · review only':'Assigned office · artwork pending'):({'hq-desk-inspection':'HQ desk inspection','isolated-atelier-proof':'Isolated atelier proof','integrated-workstation-review':'Integrated workstation review'})[evidence[role]]||'Workstation evidence pending',workstationEvidence:room?(room.desk_roles.includes(role)?'room-workstation-review':null):['hq-desk-inspection','isolated-atelier-proof','integrated-workstation-review'].includes(evidence[role])?evidence[role]:null,task:task?.id||null,title:task?.title||null,state:task?.stale?'stale':task?.observed_blocker?'blocked':task?.observed_delivery?'review':stateFor(task),stale:!!task?.stale}});
  return {stations,companions:d?d.rooms.flatMap(r=>r.companions||[]):actors.filter(a=>!a.role).map(a=>({id:a.id,name:a.name||a.id})),floorCapacity:12,floors:d?d.floors.map(f=>stations.filter(s=>rooms.get(s.role)?.floor===f.id).map(s=>s.role)):Array.from({length:Math.ceil(stations.length/12)},(_,i)=>stations.slice(i*12,i*12+12).map(a=>a.role)),illustrated:stations.filter(a=>a.actor).length,hqDesks:stations.filter(a=>a.workstationEvidence==='hq-desk-inspection').length,atelierProofs:stations.filter(a=>a.workstationEvidence==='isolated-atelier-proof').length,integratedReviews:stations.filter(a=>a.workstationEvidence==='integrated-workstation-review').length,roomReviews:stations.filter(a=>a.workstationEvidence==='room-workstation-review').length};
 }
 // Local, read-only evidence search. No mutation of records or inference of task state.
 function evidencePage(records,query='',kind='all',page=0,limit=25){
  const terms=String(query).trim().toLowerCase().split(/\s+/).filter(Boolean).slice(0,20);
  const rows=(records||[]).filter(r=>{
   if(kind!=='all'&&r.kind!==kind)return false;
   const hay=[r.key,r.title,r.state,r.body,r.url,r.report?.department,r.report?.assignment].map(x=>String(x??'')).join('\n').toLowerCase();
   return terms.every(t=>hay.includes(t));
  }).slice().sort((a,b)=>String(b.updated??'').localeCompare(String(a.updated??''))||String(a.key).localeCompare(String(b.key)));
  const size=Math.max(1,Math.min(100,Math.floor(Number(limit)||25))),pages=Math.max(1,Math.ceil(rows.length/size)),index=Math.max(0,Math.min(pages-1,Math.floor(Number(page)||0)));
  return {rows:rows.slice(index*size,(index+1)*size),total:rows.length,page:index,pages,start:rows.length?index*size+1:0,end:Math.min(rows.length,(index+1)*size)};
 }
 // Exact cached evidence only. No fuzzy match, cross-project lookup or network request.
 function exactEvidence(project,url){
  if(!project||typeof project.repo!=='string'||typeof url!=='string')return [];
  try{const u=new URL(url);if(u.protocol!=='https:'||u.hostname!=='github.com'||u.username||u.password||u.port||!u.pathname.startsWith('/'+project.repo+'/'))return [];}catch{return []}
  return (project.records||[]).filter(r=>r.url===url);
 }
 // Spatial allocation is deliberately a schematic until a verified, authored
 // cutaway plate is supplied. All room states come from the same scoped snapshot.
 function spatialFloors(project,directory,overview){
  if(!directory||directory.project!==project.repo)return [];
  const byRole=new Map(overview.stations.map(s=>[s.role,s]));
  return directory.floors.map(f=>{
   const rooms=directory.rooms.filter(r=>r.floor===f.id),offices=rooms.filter(r=>r.kind==='agent-office'),shared=rooms.filter(r=>r.kind!=='agent-office'&&r.kind!=='common-hub'),hub=rooms.find(r=>r.id===f.hub);
   const plate=directory.overviews?.[f.id]||null,regions=new Map((plate?.regions||[]).map(r=>[r.room,r.rect]));
   if(!plate){
    const top=Math.ceil(offices.length/2),bottom=offices.length-top,span=960;
    offices.forEach((r,i)=>{let first=i<top,n=first?top:bottom,j=first?i:i-top;let w=span/n;regions.set(r.id,[Math.round(20+j*w),first?20:235,Math.floor(w-9),130])});
    if(hub)regions.set(hub.id,[20,158,951,68]);
    shared.forEach((r,i)=>{let w=span/Math.max(1,shared.length);regions.set(r.id,[Math.round(20+i*w),387,Math.floor(w-9),95])});
   }
   return {id:f.id,size:plate?.size||[1000,500],plate,rooms:rooms.map(r=>({id:r.id,kind:r.kind,label:r.label,artwork:r.artwork,rect:regions.get(r.id)||null,roles:r.roles.map(role=>byRole.get(role)).filter(Boolean),presence:'unobserved',vacant:r.kind==='agent-office'&&!r.roles.length})),notice:plate?'Authored inspection cutaway · presence not observed':'Schematic allocation · cutaway artwork pending'};
  });
 }

 // Large-studio management view: allocation and recorded work, never occupancy.
 function managementComposition(project,directory,overview){
  if(!directory||directory.project!==project.repo||directory.floors.length!==2)return null;
  const floors=spatialFloors(project,directory,overview),director=floors.flatMap(f=>f.rooms).filter(r=>r.kind==='director-office');
  const ordered=floors.map(f=>({...f,offices:f.rooms.filter(r=>r.kind==='agent-office'),shared:f.rooms.filter(r=>r.kind!=='agent-office'&&r.kind!=='director-office')}));
  if(director.length!==1||ordered.some(f=>f.offices.length!==5))return null;
  const slots=ordered.flatMap(f=>f.offices),assigned=slots.filter(r=>r.roles.length>0),counts={};
  for(const room of assigned)for(const s of room.roles)counts[s.state]=(counts[s.state]||0)+1;
  return {project:project.repo,director:director[0],floors:ordered,capacity:slots.length,assigned:assigned.length,vacant:slots.filter(r=>r.vacant).length,counts,unallocated:overview.stations.filter(s=>!slots.some(r=>r.roles.some(a=>a.role===s.role))&&!director[0].roles.some(a=>a.role===s.role))};
 }
 // Master-02 uses the scoped backend allocation; no new role or movement.
 function master02Composition(project,directory,overview){
  const old=managementComposition(project,directory,overview),m=directory?.master02;
  if(!old||!m||m.project!==project.repo||!['master-02','master-03'].includes(m.version)||m.capacity!==10)return null;
  const rooms=new Map(old.floors.flatMap(f=>f.rooms).map(r=>[r.id,r]));
  const mapped=Object.values(m.bays).filter(Boolean);
  if(mapped.length!==10||new Set(mapped).size!==10||mapped.some(id=>rooms.get(id)?.kind!=='agent-office')||rooms.get(m.bays['lead-top'])?.roles[0]?.role!=='lead')return null;
  const roomFor=(id,key)=>id?{...rooms.get(id),physicalBay:key}:{id:key,label:'Flex workstation',roles:[],vacant:false,flex:true,physicalBay:key};
  const monitor=state=>state==='blocked'?'blocked':state==='review'||state==='decision'?'review':state==='working'?'reported-work':state==='stale'?'stale':'neutral';
  const bay=(key)=>{const r=roomFor(m.bays[key],key);return {...r,monitor:monitor(r.roles[0]?.state),presence:'unobserved'}};
  const lead=bay('lead-top');
  const floors=['lower','upper'].map((name,i)=>({id:'floor-'+(i+1),offices:Array.from({length:5},(_,j)=>bay(name+'-'+(j+1))),shared:Object.entries(m.facilities).filter(([key])=> (i===0?['lower-hub','reception','kitchen','vending']:['upper-hub','lounge','gaming']).includes(key)).map(([key,id])=>({id:id||key,label:key.replaceAll('-',' '),unmapped:!id}))}));
  return {...old,lead,floors,master02:true,physicalWorkstations:11,elevator:m.elevator,sourceSha:m.source_sha256};
 }
 // A recorded state is only an illustration suggestion, never occupancy.
 function seatedSuggestion(station){
  if(!station||station.stale||station.state==='stale'||station.state==='unknown')return null;
  return ({working:'focused',review:'reviewing',blocked:'blocked',delivered:'delivery-ready'})[station.state]||'neutral';
 }
 function seatedBinding(project,composition,pack){
  if(!pack||!composition?.master02||pack.project!==project.repo||pack.source_sha256!==composition.sourceSha)return null;
  const room=[composition.lead,...composition.floors.flatMap(f=>f.offices)].find(r=>r?.physicalBay===pack.bay);
  if(!room||room.flex||room.vacant||room.id!==pack.room||room.roles.length!==1||room.roles[0].role!==pack.role)return null;
  return {station:room.roles[0],suggestion:seatedSuggestion(room.roles[0])};
 }

 // Director console: recorded work and suggested manual routing, never chat presence.
 function directorConsole(project,overview,directory){
  const roles=project.roles||{},tasks=project.tasks||[],agents=(overview?.stations||[]).filter(s=>s.role!=='director'&&Object.prototype.hasOwnProperty.call(roles,s.role));
  const counts={};for(const a of agents)counts[a.state]=(counts[a.state]||0)+1;
  const actions=[],seen=new Set();
  for(const x of project.briefing||[]){
   const t=tasks.find(t=>t.id===x.task),kind=x.kind;
   if(!['activate','blocked','reported_blocker','lead_review','approval_request'].includes(kind)||x.acknowledged)continue;
   if(kind==='activate'&&(!t?.eligible||t.stale))continue;
   const target=['blocked','reported_blocker','lead_review'].includes(kind)&&roles.lead?'lead':kind==='approval_request'?'director':x.role;
   if(!Object.prototype.hasOwnProperty.call(roles,target))continue;
   const k=target+'|'+String(x.task||x.id)+'|'+(['blocked','reported_blocker'].includes(kind)?'blocker':kind);
   if(seen.has(k))continue;seen.add(k);
   actions.push({id:String(x.id),kind,target,task:x.task||null,detail:String(x.detail||''),url:x.url||null,stale:!!t?.stale});
  }
  const priority={approval_request:0,reported_blocker:1,blocked:1,lead_review:2,activate:3};
  actions.sort((a,b)=>priority[a.kind]-priority[b.kind]);
  const d=directory?.project===project.repo?directory:null;
  return {project:project.repo,agents,counts,capacity:d?.agent_capacity??null,vacant:d?.vacant_capacity??null,actions,recent:evidencePage(project.records,'','all',0,6).rows,receipts:(project.director_dispatch_receipts||[]).slice(-10).reverse(),freshness:project.sync||project.captured||null,syncError:project.sync_error||null};
 }
 function chatDestination(value){
  try{const u=new URL(value);return u.protocol==='https:'&&['chatgpt.com','chat.openai.com'].includes(u.hostname)&&!u.username&&!u.password&&!u.port&&/\/c\/[A-Za-z0-9-]+\/?$/.test(u.pathname)?u.href:null}catch{return null}
 }
 function directorPrompt(project,role,instruction,action=null){
  if(role==='director'||!Object.prototype.hasOwnProperty.call(project.roles||{},role))return null;
  const text=String(instruction||'').trim();if(!text||text.length>4000)return null;
  const evidence=action?.url;let source='';
  try{const u=new URL(evidence);if(u.protocol==='https:'&&u.hostname==='github.com'&&u.pathname.startsWith('/'+project.repo+'/'))source=u.href}catch{}
  const lines=['Project: '+project.name,'Repository: https://github.com/'+project.repo,'Recipient: '+project.roles[role],
   'Director instruction: '+text];
  if(action&&action.target===role){if(action.task)lines.push('Recorded work order: '+action.task);if(source)lines.push('Exact source: '+source);lines.push('Recorded observation (verify before acting): '+action.detail.slice(0,800))}
  lines.push('Verify your latest canonical role checkpoint and relevant evidence. Do not duplicate completed or active work, fabricate activity, spend, merge, or claim creative acceptance. Report actual result, blocker, next action and any required human handoff in the canonical project record.');
  return lines.join('\n');
 }
 // State images are illustrations of recorded workflow only, not observed presence.
 function stageChoice(entry,station){
  if(!entry||!entry.role||entry.role!==station?.role)return {character:null,screen:'neutral'};
  const stale=station.stale||['stale','unknown'].includes(station.state),state=stale?'unknown':station.state;
  const suggestion=({working:'focused',review:'reviewing',blocked:'blocked',delivered:'delivery-ready'})[state]||'neutral';
  return {character:entry.states[suggestion]?suggestion:entry.states.neutral?'neutral':null,screen:['working','review','blocked','delivered','decision'].includes(state)?state:'neutral'};
 }
 root.MonolithOverview={build,evidencePage,exactEvidence,spatialFloors,managementComposition,master02Composition,seatedSuggestion,seatedBinding,directorConsole,chatDestination,directorPrompt,stageChoice};if(typeof module!=='undefined')module.exports={build,evidencePage,exactEvidence,spatialFloors,managementComposition,master02Composition,seatedSuggestion,seatedBinding,directorConsole,chatDestination,directorPrompt,stageChoice};
})(typeof window==='undefined'?globalThis:window);
