'use strict';
(()=>{
const PROJECT='flyingdurian/Monolith-Studio',Q='?project='+encodeURIComponent(PROJECT);
const PIN='d931826fab86ce931adf5dd5dc24f680ca897cbff97ae8fb0df08325f1f68636';
const expected={'base.png':[1672,941],'lead.png':[170,112],'director.png':[121,64],'art-open.png':[180,123],'art-half.png':[180,123],'art-closed.png':[180,123]};
const $=id=>document.getElementById(id),control=$('bundle'),status=$('bundleStatus');
let loaded=false;
function decode(value,max){
 if(typeof value!=='string'||value.length>Math.ceil(max/3)*4||!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(value))throw Error('Invalid base64');
 const a=Uint8Array.from(atob(value),c=>c.charCodeAt(0));if(!a.length||a.length>max)throw Error('Asset size');return a
}
async function digest(a){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',a))].map(v=>v.toString(16).padStart(2,'0')).join('')}
function exactKeys(o,keys){return o&&typeof o==='object'&&!Array.isArray(o)&&JSON.stringify(Object.keys(o).sort())===JSON.stringify(keys.slice().sort())}
function pngSize(a,size){return a.length>=33&&[137,80,78,71,13,10,26,10].every((v,i)=>a[i]===v)&&String.fromCharCode(...a.slice(12,16))==='IHDR'&&new DataView(a.buffer,a.byteOffset,a.byteLength).getUint32(16)===size[0]&&new DataView(a.buffer,a.byteOffset,a.byteLength).getUint32(20)===size[1]}
async function verify(file){
 if(!file||file.size<1||file.size>5000000)throw Error('Bundle size');
 const obj=JSON.parse(await file.text());if(!exactKeys(obj,['schema','assets'])||obj.schema!=='monolith-life-owner-bundle-1'||!exactKeys(obj.assets,[...Object.keys(expected),'manifest.json']))throw Error('Bundle contract');
 const raw=decode(obj.assets['manifest.json'],16384);if(await digest(raw)!==PIN)throw Error('Manifest pin');
 const m=JSON.parse(new TextDecoder().decode(raw));if(m.project!==PROJECT||m.review_only!==true||m.telemetry!==false||!exactKeys(m.assets,Object.keys(expected)))throw Error('Manifest scope');
 const data=new Map([['manifest.json',raw]]);
 for(const [k,size] of Object.entries(expected)){const a=decode(obj.assets[k],3000000),p=m.assets[k];if(a.length!==p.bytes||await digest(a)!==p.sha256||!pngSize(a,size))throw Error('Asset integrity');data.set(k,a)}
 return data
}
control.addEventListener('change',async()=>{
 if(loaded)return;const f=control.files?.[0];if(!f)return;control.disabled=true;status.textContent='Verifying private manifest and six PNGs locally…';
 try{
  const data=await verify(f);
  // Never call original fetch. Even the renderer's requests are satisfied in memory.
  window.fetch=async(path,opts)=>{
   if(typeof path!=='string'||!path.startsWith('/life-review/')||!path.endsWith(Q)||opts?.method&&opts.method!=='GET')return new Response(null,{status:403});
   const k=path.slice(13,-Q.length);if(!data.has(k))return new Response(null,{status:404});
   return new Response(data.get(k),{status:200,headers:{'Content-Type':k==='manifest.json'?'application/json':'image/png'}})
  };
  loaded=true;status.textContent='Exact private assets verified. Loading the review renderer locally.';
  const script=document.createElement('script');script.src='/life-review/app.js'+Q;
  script.onload=()=>{$('scene').hidden=false;for(const id of ['sound','clickCue','deliveryCue','blockCue','musicVol','rainVol','fxVol'])$(id).disabled=false;status.textContent='Verified private LIFE-02 bundle loaded. No artwork uploaded. Close or reload this tab to clear it.'};
  script.onerror=()=>{status.textContent='Renderer unavailable. Reload this review page to retry; no artwork uploaded.'};
  document.head.append(script);
 }catch{status.textContent='Bundle rejected: exact private LIFE-02 manifest and assets required. No artwork uploaded.';control.value='';control.disabled=false}
});
})();
