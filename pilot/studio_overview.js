/* Recorded roster only: no phantom desks, no inferred agent activity. */
(function(root){
 function build(project,scene,taskFor,stateFor){
  const roles=Object.entries(project.roles||{}),actors=(scene?.actors||[]),byRole=new Map(actors.filter(a=>a.role).map(a=>[a.role,a]));
  const stations=roles.map(([role,name])=>{const task=taskFor(project,role),actor=byRole.get(role);return {role,name,actor:actor?.id||null,station:actor?'illustrated character':'workstation art pending',task:task?.id||null,title:task?.title||null,state:task?.stale?'stale':task?.observed_blocker?'blocked':task?.observed_delivery?'review':stateFor(task),stale:!!task?.stale}});
  return {stations,companions:actors.filter(a=>!a.role).map(a=>({id:a.id,name:a.name||a.id})),floorCapacity:12,floors:Array.from({length:Math.ceil(stations.length/12)},(_,i)=>stations.slice(i*12,i*12+12).map(a=>a.role)),illustrated:stations.filter(a=>a.actor).length};
 }
 root.MonolithOverview={build};if(typeof module!=='undefined')module.exports={build};
})(typeof window==='undefined'?globalThis:window);
