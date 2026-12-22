/* Achilló program rules, used by the coach page, the PT app and the tests.
   Nothing here chooses a dose: every number comes from the coach. */
(function(root){
const DAY=864e5;
const ms=d=>{const [y,m,x]=d.split('-').map(Number);return Date.UTC(y,m-1,x);};
const addDays=(d,n)=>new Date(ms(d)+n*DAY).toISOString().slice(0,10);
const diff=(a,b)=>Math.round((ms(b)-ms(a))/DAY);
const localDay=(t)=>{const d=t?new Date(t):new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');};
const same=(a,b)=>JSON.stringify(a??null)===JSON.stringify(b??null);
const copy=x=>x==null?x:JSON.parse(JSON.stringify(x));
const uid=()=>root.crypto&&root.crypto.randomUUID?root.crypto.randomUUID():'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g,()=>(Math.random()*16|0).toString(16));

const DOSE=['sets','measure','count','count_max','up','hold','lower','rest','load','rir'];   // the coach's dose, kept or replaced as one
const TEXT=['name','cue','video','side'];
const pick=(x,ks)=>Object.fromEntries(ks.map(k=>[k,x[k]??null]));

const n=v=>v===''||v==null?null:Number(v);
function describe(x){const u=x.measure==='seconds'?' s':'';
  const t=[x.up?x.up+' s up':'',x.hold?x.hold+' s hold':'',x.lower?x.lower+' s down':''].filter(Boolean).join(', ');
  return [x.sets+' × '+x.count+(x.count_max?'–'+x.count_max:'')+u+(x.side==='each'?' each side':x.side==='left'||x.side==='right'?' '+x.side:''),x.load,x.measure==='seconds'?'':t,x.rest?x.rest+' s rest':'',x.rir?x.rir+' reps left':''].filter(Boolean).join(' · ');}

function itemProblems(x){const p=[],w=x.name||'An exercise';
  if(!String(x.name||'').trim())p.push('An exercise needs a name.');
  if(!(n(x.sets)>=1&&n(x.sets)<=20&&Number.isInteger(n(x.sets))))p.push(w+': enter the sets.');
  if(!(n(x.count)>=1&&n(x.count)<=(x.measure==='seconds'?3600:200)))p.push(w+': enter the '+(x.measure==='seconds'?'seconds':'reps')+'.');
  if(n(x.count_max)!=null&&!(n(x.count_max)>n(x.count)&&n(x.count_max)<=200))p.push(w+': the top of the range should be higher than the bottom.');
  if(x.measure!=='seconds'&&!((n(x.up)||0)+(n(x.hold)||0)+(n(x.lower)||0)>0))p.push(w+': enter the pace (seconds up, hold or down).');
  if(n(x.rest)==null||n(x.rest)<0)p.push(w+': enter the rest (0 is fine).');
  return p;}
function groupsOf(items){const out=[];items.forEach(x=>{const g=x.group,l=out[out.length-1];if(g&&l&&l.group===g)l.items.push(x);else out.push({group:g||null,items:[x]});});return out;}
function problems(body){const p=[];const rot=body.sessions.filter(s=>s.schedule.type==='rotate');
  if(!body.sessions.length)p.push('Add a session first.');
  if(rot.length&&!(body.rotation&&body.rotation.start&&body.rotation.length>=1))p.push('Set the day the rotation starts.');
  body.sessions.forEach(s=>{if(!s.name.trim())p.push('A session needs a name.');if(!s.items.length)p.push((s.name||'A session')+' has no exercises.');
    if(s.schedule.type==='weekdays'&&!s.schedule.days.length)p.push(s.name+': pick at least one day.');
    s.items.forEach(x=>p.push(...itemProblems(x)));
    groupsOf(s.items).forEach(g=>{if(g.group&&g.items.some(x=>n(x.sets)!==n(g.items[0].sets)))p.push(s.name+': exercises in a superset need the same number of sets.');});});
  return p;}

/* ---------- schedule ---------- */
const versionOn=(versions,day)=>versions.filter(v=>v.effective_on<=day).sort((a,b)=>b.version-a.version)[0]||null;
function missedNights(body,logs){const rot=new Set(body.sessions.filter(s=>s.schedule.type==='rotate').map(s=>s.id));const done=new Set(),miss=new Set();
  logs.forEach(l=>{if(rot.has(l.session_id))(l.status==='missed'?miss:done).add(l.day);});return [...miss].filter(d=>!done.has(d));}
/* What's due on a day: [{session,times}]. "Can't tonight" on an earlier day slides the rotation one day. */
function due(body,day,logs){if(!body)return[];const wd=new Date(ms(day)).getUTCDay();let pos=null;const r=body.rotation;
  if(r&&r.start&&day>=r.start){const slid=missedNights(body,logs||[]).filter(d=>d>=r.start&&d<day).length;pos=(diff(r.start,day)-slid)%r.length;}
  return body.sessions.map(s=>{const c=s.schedule;const t=c.type==='daily'?(c.times||1):c.type==='weekdays'?(c.days.includes(wd)?1:0):pos===c.pos?1:0;return {session:s,times:t};}).filter(x=>x.times);}
/* Finished and due counts between two days (inclusive). Today only counts once it's done. */
function adherence(versions,logs,from,to,today){let done=0,all=0,missed=0;
  for(let d=from;d<=to;d=addDays(d,1)){const v=versionOn(versions,d);if(!v)continue;due(v.body,d,logs).forEach(({session,times})=>{
    const L=logs.filter(l=>l.day===d&&l.session_id===session.id);const k=Math.min(times,L.filter(l=>l.status==='complete'||l.status==='partial').length);
    if(L.some(l=>l.status==='missed')&&!k)missed++;done+=k;all+=d===today?k:times;});}
  return {done,all,missed};}
const DAYS=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
const scheduleText=(c,rot)=>c.type==='daily'?(c.times===2?'Twice a day':'Every day'):c.type==='weekdays'?c.days.slice().sort().map(d=>DAYS[d]).join(', '):'Rotating, night '+(c.pos+1)+' of '+((rot&&rot.length)||'?');

/* ---------- templates ---------- */
const fromTemplate=t=>({id:uid(),name:t.name,template_id:t.id,schedule:{type:'daily',times:1},items:t.items.map(x=>Object.assign(copy(x),{id:uid(),tpl_item:x.id,tpl:pick(x,[...DOSE,...TEXT])}))});
const ownDose=x=>!!x.tpl&&!same(pick(x,DOSE),pick(x.tpl,DOSE));
/* Bring one patient's session up to date with a template. An exercise with its own dose keeps that whole dose unless it's in `replace`. */
function applyTemplate(session,tpl,replace){const kept=[],used=new Set();const R=replace||new Set();
  const items=tpl.items.map(t=>{const x=session.items.find(i=>i.tpl_item===t.id);const src=pick(t,[...DOSE,...TEXT]);
    if(!x)return Object.assign(copy(t),{id:uid(),tpl_item:t.id,tpl:src});
    used.add(x.id);const y=copy(x);const own=ownDose(x)&&!R.has(t.id);
    if(own){if(!same(pick(x.tpl,DOSE),pick(t,DOSE)))kept.push(x.name);}else DOSE.forEach(k=>y[k]=t[k]??null);
    TEXT.forEach(k=>{if(R.has(t.id)||same(x[k],x.tpl&&x.tpl[k]))y[k]=t[k]??null;});
    y.group=t.group||null;y.tpl=src;return y;});
  const extra=session.items.filter(x=>!used.has(x.id)&&(!x.tpl_item||ownDose(x)));   // the coach's additions, and removed exercises with their own dose
  extra.forEach(x=>{if(x.tpl_item){kept.push(x.name);}});
  return {session:Object.assign(copy(session),{items:items.concat(copy(extra))}),kept};}
/* Plain list of what differs between two programs. */
function changes(a,b){const out=[];const A=(a&&a.sessions)||[],B=b.sessions;
  B.forEach(s=>{const o=A.find(x=>x.id===s.id);if(!o){out.push('Added '+s.name);return;}
    if(o.name!==s.name)out.push('Renamed '+o.name+' to '+s.name);
    if(!same(o.schedule,s.schedule))out.push(s.name+': now '+scheduleText(s.schedule,b.rotation).toLowerCase());
    s.items.forEach(x=>{const y=o.items.find(i=>i.id===x.id);if(!y)out.push(s.name+': added '+x.name);
      else{if(describe(y)!==describe(x))out.push(x.name+': '+describe(y)+' → '+describe(x));if(TEXT.concat('group').some(k=>!same(x[k]||null,y[k]||null)&&k!=='side'))out.push(x.name+': instructions or grouping changed');}});
    o.items.forEach(x=>{if(!s.items.some(i=>i.id===x.id))out.push(s.name+': removed '+x.name);});
    const ids=l=>l.map(i=>i.id);const both=ids(o.items).filter(i=>ids(s.items).includes(i));if(!same(both,ids(s.items).filter(i=>both.includes(i))))out.push(s.name+': new order');});
  A.forEach(s=>{if(!B.some(x=>x.id===s.id))out.push('Removed '+s.name);});
  if(((a&&a.instructions)||'')!==(b.instructions||''))out.push('Program instructions changed');
  if(!same(a&&a.rotation,b.rotation)&&A.length&&b.rotation)out.push('Rotation changed');
  return out;}

/* ---------- player ----------
   Turns a session into the key list and exercise entries the app's player already understands. */
function toPlayer(session){const list=[],ex={},sets=[];const rest=s=>{s=n(s);if(!s)return;const k='cxrest_'+s;ex[k]={name:'Rest between sets',reps:1,setup:0,phases:[['rest','Rest',s,s+' seconds.']],rest:0};list.push(k);};
  const add=(x,i,side,first)=>{const S=n(x.sets),key='cx_'+x.id+'_'+i+(side?side[0]:'');const top=n(x.count_max)||n(x.count);const word=side?(side==='L'?'left':'right'):x.side==='left'||x.side==='right'?x.side:'';
    const dose=[x.measure==='seconds'?x.count+' seconds':x.count+(x.count_max?' to '+x.count_max:'')+' reps',x.load||'',x.rir?'stop with '+x.rir+' reps left':''].filter(Boolean).join(', ');
    const phases=x.measure==='seconds'?[['hold','Hold',n(x.count),'Hold.']]:[['up','Up',n(x.up),'Up.'],['hold','Hold',n(x.hold),'Hold.'],['down','Down',n(x.lower),'Lower.']].filter(p=>p[2]>0);
    ex[key]={name:x.name+(word?', '+word:'')+(S>1?' · set '+i+' of '+S:''),reps:x.measure==='seconds'?1:top,setup:first?(x.cue&&x.cue.length>60?15:10):side==='R'?5:0,setupCue:[x.cue,dose+'.'].filter(Boolean).join(' '),phases,rest:0,base:'cx_'+x.id};
    sets.push({key,item:x.id,set:i,side:side?word:null});list.push(key);};
  groupsOf(session.items).forEach(g=>{const S=Math.max(...g.items.map(x=>n(x.sets)));
    for(let i=1;i<=S;i++){if(i>1)rest(g.items[g.items.length-1].rest);
      g.items.forEach(x=>{if(i>n(x.sets))return;if(x.side==='each'){add(x,i,'L',i===1);add(x,i,'R',false);}else add(x,i,'',i===1||g.items.length>1&&false);if(g.items.length>1&&i>1)ex[list[list.length-1]].setup=5;});}});
  return {list,ex,sets};}

/* All sets skipped is a skipped session; it doesn't count as finished. */
const logStatus=sets=>sets.every(s=>s.status==='skipped'||s.status==='not_reached')?'skipped':sets.some(s=>s.status==='not_reached')?'partial':'complete';

const api={logStatus,DOSE,TEXT,addDays,diff,localDay,same,copy,uid,describe,itemProblems,problems,groupsOf,versionOn,missedNights,due,adherence,scheduleText,fromTemplate,ownDose,applyTemplate,changes,toPlayer,DAYS};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.CX=api;
})(typeof window!=='undefined'?window:globalThis);
