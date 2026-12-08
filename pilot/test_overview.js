const assert=require('assert'),{build}=require('./studio_overview.js');
for(const n of [0,1,3,6,7,8,10,12,13,20]){const roles=Object.fromEntries(Array.from({length:n},(_,i)=>['r'+i,'Role '+i])),scene={actors:[{id:'person',role:'r0'},{id:'kapi',name:'Kapi'},{id:'unassigned',role:'former-role'}]},project={roles,tasks:[]};const result=build(project,scene,()=>null,()=> 'unknown');assert.equal(result.stations.length,n);assert.equal(result.illustrated,n?1:0);assert.equal(result.companions.length,1);assert.deepEqual(result.floors.flat(),Object.keys(roles));assert(result.floors.every(x=>x.length<=12));assert.equal(result.floors.length,Math.ceil(n/12));assert(!result.stations.some(x=>x.role==='former-role'))}const stale=build({roles:{r:'Role'}},null,()=>({stale:true,observed_delivery:true}),()=> 'unknown');assert.equal(stale.stations[0].state,'stale');console.log('Roster overview: exact roles for 0–20, no phantom workstations, groups capped at twelve; stale status precedence passed');

const {evidencePage}=require('./studio_overview.js');
const records=Array.from({length:61},(_,i)=>({key:'issue:'+i,kind:i%2?'comment':'issue',title:'Task '+i,body:i===5?'Special alpha beta receipt':'baseline',updated:String(i).padStart(3,'0')}));
const before=JSON.stringify(records);
assert.equal(evidencePage(records).rows.length,25);assert.equal(evidencePage(records).rows[0].key,'issue:60');assert.equal(evidencePage(records,'','all',2).rows.length,11);assert.equal(evidencePage(records,'','all',99).page,2);
assert.equal(evidencePage(records,'ALPHA beta').total,1);assert.equal(evidencePage(records,'alpha','issue').total,0);assert.equal(evidencePage(records,'','comment').total,30);
assert.equal(evidencePage(records,'missing').start,0);assert.equal(JSON.stringify(records),before);
console.log('Evidence search: matching body/type, bounded pagination, stable order and no record mutation passed');

const mon={repo:'flyingdurian/Monolith-Studio',roles:{director:'Director',lead:'Lead','pixel-art':'Art'},tasks:[]};
const monScene={project:mon.repo,actors:[{id:'d',role:'director'},{id:'l',role:'lead'},{id:'kapi'}]};
const layout={project:mon.repo,workstation_evidence:{director:'hq-desk-inspection',lead:'hq-desk-inspection','pixel-art':'isolated-atelier-proof','former-role':'isolated-atelier-proof'}};
const evidenceRoster=build(mon,monScene,()=>null,()=> 'unknown',layout);
assert.equal(evidenceRoster.illustrated,2);assert.equal(evidenceRoster.hqDesks,2);assert.equal(evidenceRoster.atelierProofs,1);assert.equal(evidenceRoster.stations.length,3);assert.equal(evidenceRoster.stations[2].character,'Character art pending');assert.equal(evidenceRoster.stations[2].station,'Isolated atelier proof');assert.equal(evidenceRoster.companions.length,1);
assert.equal(build(mon,monScene,()=>null,()=> 'unknown',{...layout,project:'other/project'}).atelierProofs,0);assert.equal(build(mon,monScene,()=>null,()=> 'unknown').hqDesks,0);
console.log('Independent character, desk inspection, isolated proof counts; scoped evidence and no extra role passed');
const {exactEvidence}=require('./studio_overview.js');
const ref='https://github.com/a/b/issues/4#issuecomment-10',r={key:'comment:10',url:ref},proj={repo:'a/b',records:[r,{key:'comment:11',url:ref+'1'},{key:'outside',url:'https://github.com/a/c/issues/4'}]};
assert.deepEqual(exactEvidence(proj,ref),[r]);assert.deepEqual(exactEvidence(proj,ref+'0'),[]);assert.deepEqual(exactEvidence(proj,'https://github.com/a/c/issues/4'),[]);assert.deepEqual(exactEvidence(proj,'http://github.com/a/b/issues/4'),[]);assert.equal(exactEvidence({...proj,records:[r,r]},ref).length,2);assert.deepEqual(exactEvidence(null,ref),[]);
console.log('Exact evidence: no fuzzy match or cross-project lookup, missing and ambiguous handled');
const integrated=build(mon,monScene,()=>null,()=> 'unknown',{project:mon.repo,workstation_evidence:Object.fromEntries(Object.keys(mon.roles).map(r=>[r,'integrated-workstation-review']))});
assert.equal(integrated.integratedReviews,3);assert.equal(integrated.illustrated,2);assert.equal(integrated.hqDesks,0);assert.equal(integrated.atelierProofs,0);assert.equal(integrated.stations[2].station,'Integrated workstation review');assert.equal(integrated.stations[2].character,'Character art pending');assert.equal(integrated.companions.length,1);
console.log('Integrated workstation review: three distinct role desks, two character illustrations, independent companion, no isolated proof or phantom actor');
const pilot={repo:'a/b',roles:{lead:'Lead',qa:'QA',director:'Director'},tasks:[]};
const directory={project:'a/b',floors:[{id:'floor-1'},{id:'floor-2'}],rooms:[{id:'office-1',label:'Lead office',floor:'floor-1',roles:['lead'],actor_by_role:{lead:'authored-lead'},desk_roles:['lead'],companions:[]},{id:'office-6',label:'QA office',floor:'floor-2',roles:['qa'],actor_by_role:{},desk_roles:[],companions:[]},{id:'director-office',label:'Director office',floor:'floor-1',roles:['director'],actor_by_role:{},desk_roles:[],companions:[]},{id:'vacant',floor:'floor-2',roles:[],actor_by_role:{},desk_roles:[],companions:[]}]};
const roomOverview=build(pilot,null,()=>null,()=> 'unknown',null,directory);
assert.deepEqual(roomOverview.floors,[['lead','director'],['qa']]);assert.equal(roomOverview.stations.length,3);assert.equal(roomOverview.roomReviews,1);assert.equal(roomOverview.illustrated,1);assert.equal(roomOverview.stations[0].room,'office-1');assert.equal(roomOverview.stations[1].station,'Assigned office · artwork pending');assert.equal(build(pilot,null,()=>null,()=> 'unknown',null,{...directory,project:'elsewhere/project'}).roomReviews,0);
console.log('Room overview: real roles only, distinct floors, authored evidence even when off-screen, no vacancies or cross-scope records');
const {spatialFloors}=require('./studio_overview.js');
const program={project:'a/b',floors:[{id:'floor-1',hub:'floor-1-hub'},{id:'floor-2',hub:'floor-2-hub'}],rooms:[{id:'floor-1-hub',floor:'floor-1',kind:'common-hub',label:'Arrival',roles:[],artwork:'review-only'},...Array.from({length:10},(_,i)=>({id:'office-'+(i+1),floor:'floor-'+(i<5?1:2),kind:'agent-office',label:'Office '+(i+1),roles:i<7?['r'+i]:[],artwork:'pending',actor_by_role:{},desk_roles:[],companions:[]})),{id:'floor-2-hub',floor:'floor-2',kind:'common-hub',label:'Collaboration',roles:[],artwork:'review-only'},{id:'director-office',floor:'floor-1',kind:'director-office',label:'Director office',roles:['director'],artwork:'pending',actor_by_role:{},desk_roles:[]} ]};
for(const room of program.rooms){room.actor_by_role??={};room.desk_roles??=[];room.companions??=[];}
const large={repo:'a/b',roles:{...Object.fromEntries(Array.from({length:7},(_,i)=>['r'+i,'Role '+i])),director:'Director'},tasks:[]};const original=JSON.stringify(program);const largeRoster=build(large,null,(_,role)=>role==='r0'?{id:'ORDER-1',title:'Actual recorded assignment',observed_blocker:true}:null,()=> 'unknown',null,program);const floors=spatialFloors(large,program,largeRoster);assert.equal(floors.length,2);assert.equal(floors.flatMap(f=>f.rooms).length,13);assert.equal(floors.flatMap(f=>f.rooms).filter(r=>r.vacant).length,3);assert.equal(floors.flatMap(f=>f.rooms).flatMap(r=>r.roles).length,8);assert.equal(floors[0].rooms.find(r=>r.id==='office-1').roles[0].state,'blocked');assert(floors.flatMap(f=>f.rooms).every(r=>r.presence==='unobserved'&&Array.isArray(r.rect)));assert.equal(JSON.stringify(program),original);assert.deepEqual(spatialFloors(large,{...program,project:'other/project'},largeRoster),[]);const actual={...program,overviews:{'floor-1':{scene_id:'cutaway',asset:'base',size:[1000,500],regions:program.rooms.filter(r=>r.floor==='floor-1').map((r,i)=>({room:r.id,rect:[i*10,10,10,10]}))}}};assert.equal(spatialFloors(large,actual,largeRoster)[0].plate.scene_id,'cutaway');assert.equal(spatialFloors(large,actual,largeRoster)[1].plate,null);console.log('Master spatial view: all assigned roles across both floors, separate Director, vacancies, actual blocked state, no inferred presence, scoped cutaway mapping and unchanged source');

const {managementComposition}=require('./studio_overview.js');
const composition=managementComposition(large,program,largeRoster);
assert.equal(composition.capacity,10);assert.equal(composition.assigned,7);assert.equal(composition.vacant,3);assert.equal(composition.director.id,'director-office');assert.equal(composition.counts.blocked,1);assert.equal(composition.counts.unknown,6);assert.equal(composition.floors[0].offices.length,5);assert.equal(composition.floors[1].offices.length,5);assert(composition.floors.every(f=>f.shared.every(r=>r.kind!=='director-office')));assert.equal(composition.unallocated.length,0);assert.equal(managementComposition(large,{...program,project:'other/project'},largeRoster),null);assert.equal(managementComposition(large,{...program,rooms:program.rooms.filter(r=>r.id!=='office-10')},largeRoster),null);assert.equal(JSON.stringify(program),original);
console.log('Management composition: ten real offices, separate Director, seven assigned, three vacant, recorded states only, scope and immutability passed');

const {master02Composition}=require('./studio_overview.js');
const masterProject={...large,roles:{lead:'Lead',r1:'One',r2:'Two',r3:'Three',r4:'Four',r5:'Five',r6:'Six',director:'Director'}};
const masterProgram=JSON.parse(JSON.stringify(program));masterProgram.rooms.find(r=>r.id==='office-1').roles=['lead'];
masterProgram.master02={project:'a/b',version:'master-02',capacity:10,bays:{'lead-top':'office-1','lower-1':null,...Object.fromEntries([2,3,4,5].map(i=>['lower-'+i,'office-'+i])),...Object.fromEntries([1,2,3,4,5].map(i=>['upper-'+i,'office-'+(i+5)]))},facilities:{'lower-hub':'floor-1-hub','reception':null,'upper-hub':'floor-2-hub'},elevator:{navigation:false}};
const masterRoster=build(masterProject,null,(_,r)=>r==='lead'?{id:'REAL',title:'Recorded blocker',observed_blocker:true}:null,()=> 'unknown',null,masterProgram);
const master=master02Composition(masterProject,masterProgram,masterRoster);
assert.equal(master.lead.roles[0].role,'lead');assert.equal(master.lead.monitor,'blocked');assert.equal(master.floors[0].offices[0].flex,true);assert.equal(master.vacant,3);assert.equal(master.assigned,7);assert.equal(master.floors.flatMap(f=>f.offices).flatMap(r=>r.roles).filter(s=>s.role==='lead').length,0);assert.equal(master.floors[0].shared.find(r=>r.id==='reception').unmapped,true);assert.equal(master.lead.presence,'unobserved');assert.equal(master02Composition(masterProject,{...masterProgram,master02:{...masterProgram.master02,project:'wrong/repo'}},masterRoster),null);
console.log('Master 02: unique Lead, ten capacity, flex, recorded monitor classification and scoped allocation passed');

const {seatedSuggestion,seatedBinding}=require('./studio_overview.js');
assert.equal(seatedSuggestion({state:'working'}),'focused');
assert.equal(seatedSuggestion({state:'review'}),'reviewing');
assert.equal(seatedSuggestion({state:'blocked'}),'blocked');
assert.equal(seatedSuggestion({state:'delivered'}),'delivery-ready');
assert.equal(seatedSuggestion({state:'ready'}),'neutral');
assert.equal(seatedSuggestion({state:'unknown'}),null);
assert.equal(seatedSuggestion({state:'working',stale:true}),null);
assert.notEqual(seatedSuggestion({state:'waiting'}),'break');
const bound={master02:true,sourceSha:'source',lead:null,floors:[{offices:[{id:'office-2',physicalBay:'lower-2',roles:[{role:'art',state:'blocked'}]}]}]};
const pack={project:'a/b',source_sha256:'source',bay:'lower-2',room:'office-2',role:'art'};
assert.equal(seatedBinding({repo:'a/b'},bound,pack).suggestion,'blocked');
assert.equal(seatedBinding({repo:'other/repo'},bound,pack),null);
assert.equal(seatedBinding({repo:'a/b'},bound,{...pack,role:'lead'}),null);
console.log('Combined seated-state suggestions: recorded status only; exact role/bay/source binding.');

const {directorConsole,chatDestination,directorPrompt}=require('./studio_overview.js');
const consoleProject={repo:'a/b',name:'Studio',roles:{lead:'Lead',art:'Art',director:'Director'},tasks:[{id:'a',role:'art',eligible:false},{id:'b',role:'art',eligible:true}],briefing:[{id:'x',kind:'activate',task:'a',role:'art'},{id:'y',kind:'blocked',task:'a',role:'art',detail:'Reported blocker',url:'https://github.com/a/b/issues/1'},{id:'z',kind:'activate',task:'b',role:'art',detail:'Ready'}],records:[],director_dispatch_receipts:[]};
const dashboard=directorConsole(consoleProject,{stations:[{role:'art',state:'blocked'},{role:'lead',state:'unknown'},{role:'director',state:'unknown'}]},{project:'a/b',agent_capacity:10,vacant_capacity:8});
assert.equal(dashboard.agents.length,2);assert.equal(dashboard.counts.blocked,1);assert.equal(dashboard.actions.length,2);assert.equal(dashboard.actions[0].target,'lead');assert.equal(dashboard.vacant,8);
assert.equal(chatDestination('https://chatgpt.com/c/abc-123'),'https://chatgpt.com/c/abc-123');assert.equal(chatDestination('https://example.com/c/abc'),null);assert.equal(chatDestination('https://chatgpt.com.evil.test/c/abc'),null);
assert.equal(directorPrompt(consoleProject,'director','Test'),null);assert.equal(directorPrompt(consoleProject,'art',''),null);assert(directorPrompt(consoleProject,'lead','Resolve blocker',dashboard.actions[0]).includes('https://github.com/a/b/issues/1'));assert(!directorPrompt(consoleProject,'lead','Resolve blocker',{...dashboard.actions[0],url:'https://github.com/other/repo/issues/1'}).includes('other/repo'));
console.log('Director console: truthful recorded counts, eligible routing, project evidence and safe conversation destinations passed');

const {stageChoice}=require('./studio_overview.js');
const stageEntry={role:'art',states:{neutral:{},focused:{}}};
assert.deepEqual(stageChoice(stageEntry,{role:'art',state:'working'}),{character:'focused',screen:'working'});
assert.deepEqual(stageChoice(stageEntry,{role:'art',state:'working',stale:true}),{character:'neutral',screen:'neutral'});
assert.deepEqual(stageChoice(stageEntry,{role:'art',state:'blocked'}),{character:'neutral',screen:'blocked'});
assert.deepEqual(stageChoice(stageEntry,{role:'lead',state:'working'}),{character:null,screen:'neutral'});
assert.deepEqual(stageChoice(stageEntry,{role:'art',state:'waiting'}),{character:'neutral',screen:'neutral'});
