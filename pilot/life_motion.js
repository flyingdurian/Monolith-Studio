/* Presentation-only multi-clip scheduler; not live execution telemetry. */
(function(root){
function createLifeMotion(){
 const AMBIENT=['idle','breathe','look-around','stretch','sip','rest'];
 const REQUIRED={working:['typing','drawing','reading','working'],review:['reading','thinking'],action:['thinking','waiting'],blocked:['concerned'],delivered:['celebrate']};
 const STATES=['neutral',...AMBIENT,...new Set(Object.values(REQUIRED).flat()),'walk','turn'];
 const ID=/^[a-z][a-z0-9-]{0,95}$/;
 const plain=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 function validate(clips,assetKeys){
  if(!plain(clips)||!Array.isArray(assetKeys)||assetKeys.length>512||new Set(assetKeys).size!==assetKeys.length||assetKeys.some(k=>typeof k!=='string'||!ID.test(k)))throw Error('Invalid asset registry');
  if(!Object.hasOwn(clips,'neutral')||Object.keys(clips).length>STATES.length)throw Error('Neutral clip required');
  const keys=new Set(assetKeys),out=Object.create(null);
  for(const [name,clip] of Object.entries(clips)){
   if(!STATES.includes(name)||!plain(clip)||Object.keys(clip).sort().join(',')!=='frames,loop'||typeof clip.loop!=='boolean'||!Array.isArray(clip.frames)||clip.frames.length<1||clip.frames.length>48)throw Error('Invalid clip');
   if(Array.from({length:clip.frames.length},(_,i)=>i).some(i=>!Object.hasOwn(clip.frames,i)))throw Error('Sparse frames');
   if(name==='celebrate'&&clip.loop)throw Error('Delivery reaction must be one-shot');
   let duration=0;const frames=clip.frames.map(f=>{
    if(!plain(f)||Object.keys(f).sort().join(',')!=='asset,ms'||!keys.has(f.asset)||!Number.isInteger(f.ms)||f.ms<40||f.ms>10000)throw Error('Invalid frame');
    duration+=f.ms;return Object.freeze({asset:f.asset,ms:f.ms});
   });
   if(duration>60000||name==='neutral'&&(frames.length!==1||!clip.loop)||name!=='neutral'&&new Set(frames.map(f=>f.asset)).size<2)throw Error('Static pose is not animation');
   out[name]=Object.freeze({loop:clip.loop,frames:Object.freeze(frames),duration});
  }
  return Object.freeze(out);
 }
 function evidenceState(record,now,maxAge=300000){
  if(!plain(record)||record.source!=='recorded-report'||record.identityVerified!==true||typeof record.at!=='number'||!Number.isFinite(record.at)||!Number.isFinite(now)||record.at>now||now-record.at>maxAge||typeof record.state!=='string'||!Object.hasOwn(REQUIRED,record.state))return null;
  return record.state;
 }
 function choose(clips,opts={}){
  if(opts.enabled!==true||opts.hidden===true||opts.reduced===true)return 'neutral';
  const state=evidenceState(opts.report,opts.now);
  // A reaction to a delivery is a one-shot, keyed to an explicit new event.
  const choices=state==='delivered'?(opts.newDelivery===true?REQUIRED.delivered:[]):state?REQUIRED[state]:[];
  for(const name of choices)if(Object.hasOwn(clips,name))return name;
  // Ambient motion never uses work/reaction/walk clips. No actual status is inferred.
  if(typeof opts.ambient==='string'&&AMBIENT.includes(opts.ambient)&&Object.hasOwn(clips,opts.ambient))return opts.ambient;
  return Object.hasOwn(clips,'idle')?'idle':Object.hasOwn(clips,'breathe')?'breathe':'neutral';
 }
 function frameAt(clip,elapsed){
  if(!Number.isFinite(elapsed))elapsed=0;
  let t=Math.max(0,elapsed);
  if(clip.loop)t%=clip.duration;else t=Math.min(t,clip.duration-1);
  for(const frame of clip.frames){if(t<frame.ms)return frame.asset;t-=frame.ms}
  return clip.frames.at(-1).asset;
 }
 function sample(clips,previous,opts={}){
  const name=choose(clips,opts),now=Number.isFinite(opts.now)?opts.now:0;
  const start=previous&&previous.name===name&&Number.isFinite(previous.start)&&previous.start<=now?previous.start:now;
  return Object.freeze({name,start,asset:frameAt(clips[name],now-start)});
 }
 return Object.freeze({validate,choose,frameAt,sample,evidenceState});
}
const api=createLifeMotion();if(typeof module==='object'&&module.exports)module.exports=api;else root.MonolithLifeMotion=api;
})(typeof globalThis==='object'?globalThis:this);
