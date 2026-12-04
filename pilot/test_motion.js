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
