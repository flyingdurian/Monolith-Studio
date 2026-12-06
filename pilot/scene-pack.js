/* Original layered scene player; animations are visual projections of recorded state. */
window.MonolithScene=(()=>{
let canvas,ctx,select,inspect,pack,images={},model,chosen,chosenActor,frame=0,loaded=false,loadGeneration=0,g,runtimes=new Map(),lastTime=0,hit=[],approvalState='normal',leadState='normal',ambientEnabled=true,lastAmbientDraw=-Infinity,ambientStart=null,nativeDetail=false,poseReview=false,identitySigns=[];
function fit(){if(!pack||!canvas)return;if(nativeDetail){canvas.style.width=pack.size[0]+'px';return}const ratio=pack.size[0]/pack.size[1],top=Math.max(0,canvas.getBoundingClientRect().top),height=Math.max(120,window.innerHeight-top-18);canvas.style.width='min(100%, '+Math.floor(height*ratio)+'px)'}
// Native detail is a camera/inspection setting only; no changes to scene coordinates, artwork or animation.
function setDetail(enabled){if(!canvas)return false;const stage=canvas.closest('.stage'),next=!!enabled&&!!pack;if(nativeDetail===next)return nativeDetail;nativeDetail=next;stage.classList.toggle('native-detail',next);stage.tabIndex=next?0:-1;stage.setAttribute('aria-label',next?'Native artwork detail. Focus this region and use arrow keys or scroll to pan. Focus the canvas to select characters.':'Studio scene');stage.scrollLeft=stage.scrollTop=0;fit();return nativeDetail}
const motionQuery=matchMedia('(prefers-reduced-motion: reduce)');let motion=!motionQuery.matches;
const id=a=>a.id||a.role;
const present=a=>!a.role||Boolean(model.roles[a.role]);
const assetURL=a=>'/scene-assets/'+encodeURIComponent(pack.id)+'/'+encodeURIComponent(a)+'?project='+encodeURIComponent(pack.project);
function selectStation(role){if(!Object.prototype.hasOwnProperty.call(model.roles,role))return;let a=pack.actors.find(a=>a.role===role);chosenActor=a?id(a):null;canvas.setAttribute('aria-label','Studio scene; selected workstation '+model.roles[role]);select(role)}
function selectActor(a){if(!a)return;chosenActor=id(a);canvas.setAttribute('aria-label','Studio scene; selected '+(a.name||id(a)));if(a?.role&&model.roles[a.role])select(a.role);else if(a)inspect?.({id:id(a),name:a.name||id(a),portrait:actorPortrait(id(a),'neutral')})}
// Sample only the clicked source pixel; do not retain a decoded alpha copy of every atlas.
const sampleCanvas=document.createElement('canvas');sampleCanvas.width=sampleCanvas.height=1;
const sampleCtx=sampleCanvas.getContext('2d',{willReadFrequently:true});
function sourceAlpha(h,x,y){
 const r=h.rect,s=h.source,im=images[h.asset];
 const sx=s[0]+Math.min(s[2]-1,Math.floor((x-r[0])*s[2]/r[2])),sy=s[1]+Math.min(s[3]-1,Math.floor((y-r[1])*s[3]/r[3]));
 sampleCtx.clearRect(0,0,1,1);sampleCtx.drawImage(im,sx,sy,1,1,0,0,1,1);
 return sampleCtx.getImageData(0,0,1,1).data[3]
}
function mount(c,onSelect,onInspect){canvas=c;ctx=c.getContext('2d');select=onSelect;inspect=onInspect;window.addEventListener('resize',fit);new ResizeObserver(fit).observe(c.closest('.stage'));
 c.addEventListener('click',e=>{if(!pack||!loaded)return;let r=c.getBoundingClientRect(),x=(e.clientX-r.left)*pack.size[0]/r.width,y=(e.clientY-r.top)*pack.size[1]/r.height;let actor=MonolithMotion.pick(hit,x,y,sourceAlpha);if(actor){selectActor(actor);return}let station=pack.review_workstations?.find(h=>x>=h.rect[0]&&y>=h.rect[1]&&x<h.rect[0]+h.rect[2]&&y<h.rect[1]+h.rect[3]);if(station){selectStation(station.role);return}let hs=[...pack.hotspots,...(pack.approval_prop?[pack.approval_prop.hotspot]:[]),...(pack.lead_prop?[pack.lead_prop.hotspot]:[])].reverse().find(h=>x>=h.rect[0]&&y>=h.rect[1]&&x<h.rect[0]+h.rect[2]&&y<h.rect[1]+h.rect[3]);if(hs)selectActor(pack.actors.find(a=>present(a)&&(hs.role?a.role===hs.role:id(a)===hs.actor)))});
 c.addEventListener('keydown',e=>{if(!pack||!loaded||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;let d=['ArrowLeft','ArrowUp'].includes(e.key)?-1:1;if(pack.review_workstations){let keys=[...pack.review_workstations.map(s=>'role:'+s.role),...pack.actors.filter(a=>!a.role).map(a=>'actor:'+id(a))];let current=pack.actors.find(a=>id(a)===chosenActor),key=current&&!current.role?'actor:'+id(current):'role:'+chosen;e.preventDefault();let next=MonolithMotion.cycle(keys,key,d);if(next.startsWith('role:'))selectStation(next.slice(5));else selectActor(pack.actors.find(a=>id(a)===next.slice(6)));return}let a=pack.actors.filter(present);if(!a.length)return;e.preventDefault();let next=MonolithMotion.cycle(a.map(id),chosenActor,d);selectActor(a.find(x=>id(x)===next))});
}
function setPoseReview(enabled){if(!pack?.review_pose||!loaded)return false;const next=!!enabled;if(next===poseReview)return poseReview;poseReview=next;runtimes.delete(pack.review_pose.actor);cancelAnimationFrame(frame);lastAmbientDraw=-Infinity;draw(performance.now());return poseReview}
function activeActors(){return pack.actors.filter(a=>poseReview||!pack.review_pose?.empty_default||id(a)!==pack.review_pose.actor).map(a=>{const pose=poseReview&&pack.review_pose;if(!pose||id(a)!==pose.actor)return a;const {contact_shadow,...base}=a,asset=pack.assets.find(v=>v.id===pose.asset);return {...base,position:pose.position,anchor:pose.anchor,scale:1,z:pose.z,depth:'fixed',clips:{idle:{asset:pose.asset,loop:false,frames:[{rect:[0,0,...asset.size],ms:1000}]}}}})}
function suspend(){identitySigns=[];poseReview=false;if(canvas){setDetail(false);canvas.style.imageRendering='';canvas.style.width='';canvas.style.aspectRatio=''}cancelAnimationFrame(frame);loadGeneration++;pack=null;loaded=false;images={};model=null;chosenActor=null;hit=[];runtimes.clear();lastTime=0;lastAmbientDraw=-Infinity;ambientStart=null}
function stateFor(role){if(!role)return 'idle';let t=MonolithOffice.taskFor(model,role);if(t?.observed_blocker)return 'blocked';if(t?.observed_delivery)return 'review';return MonolithOffice.stateFor(t)}
function drawIdentity(){for(const sign of identitySigns){const [x,y,w,h]=sign.rect;ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();if(sign.asset&&images[sign.asset]){ctx.imageSmoothingEnabled=false;ctx.drawImage(images[sign.asset],x,y,w,h)}else if(sign.text){let size=Math.max(1,h*.72),font=sign.style==='paper'||sign.style==='screen'?'system-ui, sans-serif':'Georgia, serif';const text=sign.text.toUpperCase();ctx.font='600 '+size+'px '+font;const width=ctx.measureText(text).width;if(width>w*.94){size*=w*.94/width;ctx.font='600 '+size+'px '+font}ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle=sign.style==='paper'?'#403024':sign.style==='screen'?'#d6e8f7':sign.style==='glass'?'#f2dca9':'#f9db99';if(sign.style==='gold'){ctx.shadowColor='#5c2c13';ctx.shadowBlur=2;ctx.shadowOffsetY=1}ctx.fillText(text,x+w/2,y+h/2)}ctx.restore()}}
function draw(t){
 if(!pack||!model)return;const ambient=motion&&ambientEnabled&&!!pack.ambient_layers?.length;const actorAnimation=motion&&pack.review_mode!=='static-internal';if(ambient&&!actorAnimation&&t-lastAmbientDraw<45){frame=requestAnimationFrame(draw);return}lastAmbientDraw=t;if(ambientStart===null)ambientStart=t;ctx.clearRect(0,0,canvas.width,canvas.height);
 if(!loaded){ctx.fillStyle='#26362e';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#eee3ca';ctx.font='20px system-ui';ctx.fillText('Loading validated original artwork…',20,40);return}
 const animate=actorAnimation;const dt=lastTime?t-lastTime:0;lastTime=t;hit=[];
 let layers=pack.layers;const pose=poseReview&&pack.review_pose;if(pose)layers=[...layers.filter(l=>!pose.remove_layers.includes(l.asset)),...pose.layers];let items=layers.map(l=>({...l,kind:'layer',order:l.z}));if(pack.approval_prop){let p=pack.approval_prop;items.push({kind:'layer',asset:p[approvalState],rect:p.rect,order:p.z})}if(pack.lead_prop){let p=pack.lead_prop;items.push({kind:'layer',asset:p[leadState],rect:p.rect,order:p.z})}
 for(let l of pack.ambient_layers||[])items.push({...l,kind:'ambient',order:l.z});
 for(let a of activeActors().filter(present)){
   let m=runtimes.get(id(a));if(!m){m=MonolithMotion.create(a,g);runtimes.set(id(a),m)}
   let s=stateFor(a.role);MonolithMotion.step(a,g,m,s,dt,t,animate);
   let name=m.next?'walk':({working:'working',delivered:'delivery',review:'review',blocked:'blocked',accepted:'accepted',decision:'approval',submitted:'submitted',ready:'ready'})[s]||'idle';
   if(!a.clips[name])name='idle';let clip=a.clips[name];if(m.clipName!==name){m.clipName=name;m.clipStart=t}
   let shadow=MonolithMotion.contactShadow(a,m,pack.assets.find(x=>x.id===a.contact_shadow?.asset)?.size);if(shadow)items.push(shadow);
   items.push({...a,kind:'actor',m,clip,order:MonolithMotion.depth(a,m)});
 }
 items.sort((a,b)=>a.order-b.order);
 for(let a of items){
   let asset=a.kind==='actor'?a.clip.asset:a.asset,im=images[asset];if(!im)continue;
   ctx.imageSmoothingEnabled=pack.assets.find(x=>x.id===asset).filter==='linear';ctx.globalAlpha=a.opacity??1;
   if(a.kind==='ambient'){let f=MonolithMotion.frameFor(a,t-ambientStart,ambient);ctx.drawImage(im,...f.rect,...a.rect)}
   else if(a.kind==='shadow'){ctx.drawImage(im,...a.rect)}
   else if(a.kind==='layer'){let src=a.frames?MonolithMotion.frameFor(a,t,animate).rect:[0,0,im.naturalWidth,im.naturalHeight];ctx.drawImage(im,...src,...a.rect);hit.push({kind:'layer',asset,source:src,rect:a.rect,opacity:a.opacity??1})}
   else{let f=MonolithMotion.frameFor(a.clip,MonolithMotion.clipTime(a.clip,a.m,t),animate),[x,y,w,h]=f.rect,scale=a.scale,anchor=f.anchor||a.anchor,rect=[a.m.position[0]-anchor[0]*scale,a.m.position[1]-anchor[1]*scale,w*scale,h*scale];ctx.drawImage(im,x,y,w,h,...rect);hit.push({kind:'actor',actor:a,asset,source:f.rect,rect,opacity:a.opacity??1})}
   ctx.globalAlpha=1;
 }
 drawIdentity();
 if(animate||ambient)frame=requestAnimationFrame(draw)
}
function update(m,p,role,deskState='normal',workstationState='normal',signage=[]){
 approvalState=deskState==='pending-review'?'pending-review':'normal';leadState=workstationState==='delivery-awaiting-lead-review'?'delivery-awaiting-lead-review':'normal';
 identitySigns=signage;model=p;if(role!==chosen)chosenActor=m.actors.find(a=>a.role===role)?id(m.actors.find(a=>a.role===role)):null;chosen=role;if(!pack||pack.id!==m.id||pack.project!==m.project){suspend();pack=m;identitySigns=signage;model=p;chosen=role;chosenActor=m.actors.find(a=>a.role===role)?id(m.actors.find(a=>a.role===role)):null;g=MonolithMotion.graph(m.navigation);if(m.review_workstations)canvas.setAttribute('aria-label','Studio scene; use arrow keys to inspect workstations and companions');let gen=++loadGeneration;canvas.width=m.size[0];canvas.height=m.size[1];canvas.style.aspectRatio=m.size[0]+'/'+m.size[1];canvas.style.imageRendering=m.assets.some(a=>a.filter==='linear')?'auto':'pixelated';fit();draw(performance.now());
 Promise.all(m.assets.map(a=>new Promise((ok,fail)=>{let img=new Image();img.onload=()=>{if(img.naturalWidth!==a.size[0]||img.naturalHeight!==a.size[1])return fail(Error('asset dimensions'));if(gen===loadGeneration)images[a.id]=img;ok()};img.onerror=fail;img.src=assetURL(a.id)}))).then(()=>{if(gen===loadGeneration){loaded=true;draw(performance.now());window.dispatchEvent(new Event('monolith-scene-ready'))}}).catch(()=>{if(gen===loadGeneration){ctx.fillStyle='#26362e';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#eee3ca';ctx.font='20px system-ui';ctx.fillText('Original scene load failed; use task desk.',20,40)}})
 }else if((!motion||pack.review_mode==='static-internal')&&loaded){cancelAnimationFrame(frame);lastAmbientDraw=-Infinity;draw(performance.now())};return {page:1,pages:1,task:MonolithOffice.taskFor(p,role),state:stateFor(role)}
}
function actorPortrait(ident,expression){let a=pack?.actors.find(x=>id(x)===ident),asset=a?.portraits?.[expression]||a?.portraits?.neutral;return asset?assetURL(asset):null}
function portrait(role){let a=pack?.actors.find(x=>x.role===role),s=stateFor(role);return a?actorPortrait(id(a),s==='blocked'?'concerned':s==='accepted'?'pleased':'neutral'):null}
function setAmbient(enabled){ambientEnabled=!!enabled;if(pack&&loaded){cancelAnimationFrame(frame);lastAmbientDraw=-Infinity;ambientStart=null;draw(performance.now())}}
motionQuery.addEventListener('change',()=>{motion=!motionQuery.matches;lastTime=0;setAmbient(ambientEnabled)});
return {mount,suspend,update,setAmbient,setDetail,detail:()=>nativeDetail,setPoseReview,poseReview:()=>poseReview,portrait,actorPortrait,ready:()=>loaded,active:()=>!!pack,selectedActor:()=>chosenActor,positions:()=>Object.fromEntries([...runtimes].map(([id,m])=>[id,{position:[...m.position],state:m.state,clip:m.clipName,arrived:m.arrived}]))};})();
