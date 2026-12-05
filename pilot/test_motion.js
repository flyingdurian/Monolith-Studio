const assert=require('node:assert/strict'),M=require('./scene-motion.js');
const g=M.graph({nodes:[{id:'home',position:[0,0]},{id:'turn',position:[0,100]},{id:'desk',position:[100,100]},{id:'other',position:[500,500]}],edges:[['home','turn'],['turn','desk']]});
const a={position:[0,0],home:'home',destinations:{working:'desk'},speed:100,z:10,depth:'feet',clips:{idle:{},walk:{}}};
assert.deepEqual(M.route(g,'home','desk'),['home','turn','desk']);assert.equal(M.route(g,'home','other'),null);
const m=M.create(a,g);let now=0;for(let i=0;i<4;i++){now+=250;M.step(a,g,m,'working',250,now)}assert.deepEqual(m.position,[0,100]);assert.equal(m.node,'turn');
for(let i=0;i<4;i++){now+=250;M.step(a,g,m,'working',250,now)}assert.deepEqual(m.position,[100,100]);assert.equal(m.arrived,true);assert.equal(M.depth(a,m),110);
M.step(a,g,m,'idle',250,now+=250);assert.deepEqual(m.position,[75,100]);M.step(a,g,m,'working',250,now+=250);assert.deepEqual(m.position,[50,100]); // finishes current edge before retarget
for(let i=0;i<6;i++)M.step(a,g,m,'working',250,now+=250);assert.deepEqual(m.position,[100,100]);
let reduced=M.create(a,g);M.step(a,g,reduced,'working',250,0,false);assert.deepEqual(reduced.position,[0,0]);
const f=[{ms:100},{ms:200}];assert.equal(M.frameFor({frames:f,loop:false},1000),f[1]);assert.equal(M.frameFor({frames:f},300),f[0]);assert.equal(M.frameFor({frames:f},200,false),f[0]);console.log('Navigation, retarget, arrival, depth, reduced motion and clip timing passed');

const actor={kind:'actor',actor:{id:'npc'},rect:[0,0,20,20]},front={kind:'layer',rect:[0,0,20,20]},behind={kind:'actor',actor:{id:'lead'},rect:[0,0,20,20]};
assert.equal(M.pick([behind,actor],5,5,h=>h===actor?0:255).id,'lead');
assert.equal(M.pick([behind,actor],5,5,()=>255).id,'npc');
assert.equal(M.pick([behind,front],5,5,()=>255),null);
assert.equal(M.pick([behind,front],5,5,h=>h===front?0:255).id,'lead');
assert.equal(M.pick([behind,{...front,opacity:.4}],5,5,()=>255).id,'lead');
assert.equal(M.pick([actor],20,10,()=>255),null);
assert.equal(M.cycle(['director','lead','kapi'],'kapi',1),'director');
assert.equal(M.cycle(['director','lead','kapi'],'director',-1),'kapi');
assert.equal(M.cycle(['director','lead','kapi'],null,1),'director');
console.log('Alpha-aware selection, foreground occlusion and independent actor cycling passed');

const continuous=M.create(a,g);let clock=0;
for(let i=0;i<4;i++){clock+=250;M.step(a,g,continuous,'working',250,clock)}
const initialWalkClock=continuous.clipStart;
M.step(a,g,continuous,'working',250,clock+=250);
assert.equal(continuous.clipStart,initialWalkClock);assert.equal(continuous.walkDistance,125);
continuous.clipName='walk';
assert.equal(M.clipTime({stride:100,frames:[{ms:200},{ms:200}]},continuous,clock),500);
M.step(a,g,continuous,'idle',250,clock+=250);assert.equal(continuous.clipStart,initialWalkClock);assert.equal(continuous.walkDistance,150);
console.log('Continuous waypoint gait clock, mid-route retarget and distance-calibrated cycle passed');

// Moving shadow uses live feet, actor scale, independent anchor/offset and depth.
const shActor={...a,scale:1.5,contact_shadow:{asset:'shadow',anchor:[64,20],offset:[2,-1],scale:.5,opacity:.7}};
const shRun=M.create(shActor,g);let shClock=0;
const shadowAt=()=>M.contactShadow(shActor,shRun,[128,40]);
assert.deepEqual(shadowAt(),{kind:'shadow',asset:'shadow',rect:[-45,-16.5,96,30],order:9,opacity:.7});
for(let i=0;i<5;i++)M.step(shActor,g,shRun,'working',250,shClock+=250);
assert.deepEqual(shRun.position,[25,100]);assert.deepEqual(shadowAt().rect,[-20,83.5,96,30]);assert.equal(shadowAt().order,109);
assert.equal(M.contactShadow(a,shRun,[128,40]),null);
assert.equal(M.pick([actor,shadowAt()],5,5,()=>255).id,'npc');
console.log('Actor-owned contact transform and hit-test isolation passed');
