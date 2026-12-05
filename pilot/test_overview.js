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
