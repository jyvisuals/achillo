/* Coached mode: the PT app running a program that a coach set on the web.
   Only built in when COACH_URL is set. Everything it keeps is under "cx:", so the app's own history ("ach:") is never touched. */
(function(){
const CFG=window.COACH;if(!CFG||!window.CX||!window.makeApi)return;
const C=window.CX;const LS=localStorage;
const mem=(k,d)=>{try{const v=LS.getItem('cx:'+k);return v==null?d:JSON.parse(v);}catch(e){return d;}};
const put=(k,v)=>{try{v===undefined?LS.removeItem('cx:'+k):LS.setItem('cx:'+k,JSON.stringify(v));}catch(e){}
  if(k==='outbox'&&window.__cxFile)window.__cxFile.save('achillo-outbox.json',JSON.stringify(v||[])).catch(()=>{});};
const api=makeApi({url:CFG.url,key:CFG.key,store:LS,storeKey:'cx:auth'});
let P=mem('program',null),act=mem('active',null),box=mem('outbox',[]),app=null,net='',busy=false,root=null,open='',view=null;
const on=()=>!!P;
const today=()=>C.localDay();
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* what we know happened: the server's list plus what's still waiting to send */
const logs=()=>{const seen=new Set((P&&P.logs||[]).map(l=>l.id));return (P&&P.logs||[]).concat(box.filter(l=>!seen.has(l.id)));};
const ver=()=>P?C.versionOn(P.versions,today()):null;
const due=d=>{const v=P&&C.versionOn(P.versions,d);return v?C.due(v.body,d,logs()):[];};

/* ---------- running a session ---------- */
function register(){if(!act||!app)return;const pl=C.toPlayer(act.session);Object.keys(app.EX).forEach(k=>{if(/^cx(rest)?_/.test(k))delete app.EX[k];});Object.assign(app.EX,pl.ex);act.keys=pl.sets;act.list=act.list||pl.list;}
function start(id){if(!app||app.sess())return;finalizeStale();const v=ver();const s=v&&v.body.sessions.find(x=>x.id===id);if(!s)return;
  act={log:C.uid(),client:P.client_id,version:v.id,session:C.copy(s),day:today(),t0:new Date().toISOString(),marks:{}};   // the session keeps its own copy, so a coach's edit can't change it halfway
  register();put('active',act);open='';app.start(false,false,'coach');}
function done(key,how){if(!act)return;const k=act.keys&&act.keys.find(x=>x.key===key);if(!k||act.marks[key])return;act.marks[key]=how==='skipped'?'skipped':'done';put('active',act);}
function buildLog(status){const sets=act.keys.map(k=>Object.assign({item:k.item,set:k.set,status:act.marks[k.key]||'not_reached'},k.side?{side:k.side}:{}));
  return {id:act.log,client_id:act.client,version_id:act.version,session_id:act.session.id,day:act.day,status:status||C.logStatus(sets),started_at:act.t0,finished_at:new Date().toISOString(),sets};}
function queue(log,session,hold){box=box.filter(l=>l.id!==log.id).concat(Object.assign({},log,{_session:session,_hold:hold?Date.now():0}));put('outbox',box);}
function finished(){if(!act)return;register();const any=Object.keys(act.marks).length;if(any){const l=buildLog();queue(l,act.session,true);view=l.id;}act=null;put('active',undefined);setTimeout(render,app.wait());}
/* A session left open from another day is kept as far as it got. */
function finalizeStale(){if(!act||app.sess())return;register();if(Object.keys(act.marks).length)queue(buildLog(),act.session,false);act=null;put('active',undefined);}
/* The Skip button asks which it was. Watch and lock-screen skips don't ask; they count as skipped and can be fixed at the end. */
function ask(){const s=app.sess();if(!s)return;const st=s.steps[s.i];const k=act.keys.find(x=>x.key===st.ex);if(!k)return false;
  if(!app.paused())app.pause();const x=act.session.items.find(i=>i.id===k.item);const left=act.keys.filter(y=>y.item===k.item&&!act.marks[y.key]).length;
  const d=document.createElement('div');d.id='cxAsk';d.innerHTML='<div class="cxsheet" role="dialog" aria-label="Skip or already done"><b>'+esc(x.name)+'</b>'+(left>1?'<div class="cxseg"><button data-all="1" aria-pressed="true">All '+left+' sets left</button><button data-all="" aria-pressed="false">Just this set</button></div>':'')+
    '<button class="primary" data-m="already_done">Already done</button><button data-m="skipped">Skip it</button><button data-m="">Keep going</button></div>';
  let all=true;d.onclick=e=>{const b=e.target.closest('button');if(!b)return;if('all' in b.dataset){all=!!b.dataset.all;d.querySelectorAll('[data-all]').forEach(z=>z.setAttribute('aria-pressed',String(z===b)));return;}
    d.remove();if(!b.dataset.m){app.pause();return;}mark(k,b.dataset.m,all);};document.body.appendChild(d);return true;}
function mark(k,how,all){const s=app.sess();const later=act.keys.filter(y=>y.item===k.item&&(all||y.key===k.key)&&(!act.marks[y.key]||y.key===k.key));later.forEach(y=>act.marks[y.key]=how);put('active',act);
  const cur=s.steps[s.i].ei,drop=new Set(later.map(y=>y.key));   // take the marked sets out of what's still to come
  let list=s.list.slice(0,cur+1).concat(s.list.slice(cur+1).filter(x=>!drop.has(x)));
  list=list.filter((x,i)=>{if(i<=cur||!/^cxrest/.test(x))return true;return i<list.length-1&&!/^cxrest/.test(list[i-1]);});
  if(/^cxrest/.test(list[cur+1]||'')&&all)list.splice(cur+1,1);
  app.relist(list);const n=app.sess().steps.findIndex(z=>z.ei>cur);app.jump(n<0?app.sess().steps.length:n);}

/* ---------- server ---------- */
async function sync(){if(!P||busy)return;busy=true;try{
    const ready=box.filter(l=>!l._hold||Date.now()-l._hold>30*60000||view!==l.id);
    for(const l of ready){const {_session,_hold,...log}=l;try{await api.rpc('submit_log',{log});}catch(e){if(e.offline||e.signedOut||e.status>=500||e.status===401)throw e;l._bad=e.message;put('outbox',box);continue;}
      P.logs=(P.logs||[]).concat({id:l.id,session_id:l.session_id,day:l.day,status:l.status});box=box.filter(x=>x.id!==l.id);put('program',P);put('outbox',box);}
    const p=await api.rpc('my_program');if(p){P=Object.assign(p,{at:Date.now()});put('program',P);net='';}else net='Your coach has ended this program.';
  }catch(e){net=e.signedOut?'Signed out. Ask your coach for a new code.':e.offline?'Offline. Everything is saved on this phone.':e.message;}
  busy=false;if(!app||!app.sess())render();}
async function join(code){if(!api.user)await api.signInAnon();await api.rpc('claim_invite',{code});P=await api.rpc('my_program');P.at=Date.now();put('program',P);
  if(app.state)app.state();render();sync();}
function leave(){if(box.length&&!confirmLeave){confirmLeave=true;render();return;}api.signOut();['program','active','outbox'].forEach(k=>put(k,undefined));location.reload();}
let confirmLeave=false,confirmMiss='';

/* ---------- screens ---------- */
const NAMES={done:'Done',already_done:'Already done',skipped:'Skipped',not_reached:'Not reached'};
function card({session:s,times},i){const L=logs().filter(l=>l.day===today()&&l.session_id===s.id);const fin=L.filter(l=>l.status!=='missed').length;const miss=L.some(l=>l.status==='missed');const all=fin>=times;
  const mins=(()=>{const p=C.toPlayer(s);let t=0;p.list.forEach(k=>{const e=p.ex[k];t+=e.setup+e.reps*e.phases.reduce((a,x)=>a+x[2],0);});return Math.max(1,Math.round(t/60));})();
  return '<section class="cxcard'+(all?' ok':'')+'"><h2>'+esc(s.name)+'</h2><div class="muted">'+(all?'Done today':miss&&!fin?'Marked “can’t today”. You can still do it.':(times>1?fin+' of '+times+' done · ':'')+s.items.length+' exercise'+(s.items.length===1?'':'s')+' · about '+mins+' min')+'</div>'+
    (all?'':'<div class="cxrow"><button class="primary" data-go="'+s.id+'">Start</button><button data-did="'+s.id+'">Already done</button>'+(miss?'':'<button class="cxlink" data-miss="'+s.id+'">'+(confirmMiss===s.id?'Tap again to confirm':s.schedule.type==='rotate'?'Can’t tonight':'Can’t today')+'</button>')+'</div>')+
    '<details'+(open===s.id?' open':'')+' data-s="'+s.id+'"><summary>See exercises</summary>'+s.items.map(x=>'<div class="cxex"><b>'+esc(x.name)+'</b><span>'+esc(C.describe(x))+'</span>'+(x.cue?'<p>'+esc(x.cue)+'</p>':'')+(x.video&&/^https:\/\//.test(x.video)?'<a href="'+esc(x.video)+'" target="_blank" rel="noopener">Watch the video</a>':'')+'</div>').join('')+'</details></section>';}
function review(l){const s=l._session;const by=id=>l.sets.filter(x=>x.item===id);
  return '<div class="cxhead"><h1>'+(l.status==='complete'?'Session done':l.status==='skipped'?'Skipped':'Ended early')+'</h1><p class="muted">'+esc(s.name)+'</p></div><section class="cxcard">'+s.items.map(x=>{const S=by(x.id);const c={};S.forEach(z=>c[z.status]=(c[z.status]||0)+1);const ks=Object.keys(c);
    return '<div class="cxex"><b>'+esc(x.name)+'</b><button class="cxst '+(ks.length===1?ks[0]:c.skipped||c.not_reached?'mix':'done')+'" data-st="'+x.id+'" aria-label="Change '+esc(x.name)+'">'+(ks.length===1?NAMES[ks[0]]:ks.map(k=>c[k]+' '+NAMES[k].toLowerCase()).join(', '))+'</button></div>';}).join('')+'<p class="muted cxsmall">Tap one to change it.</p></section>'+
    '<button class="primary cxwide" data-save="1">Save</button><details class="cxmore"'+(open==='more'?' open':'')+' data-s="more"><summary>Add reps, load or effort (optional)</summary>'+s.items.map(x=>{const S=by(x.id).filter(z=>z.status==='done'||z.status==='already_done');if(!S.length)return'';
      return '<div class="cxitem"><b>'+esc(x.name)+'</b>'+S.map(z=>{const i=l.sets.indexOf(z);const lab='Set '+z.set+(z.side?' '+z.side:'');const step=(f,u)=>'<span class="cxstep"><button data-i="'+i+'" data-f="'+f+'" data-d="-1" aria-label="'+lab+', less '+u+'">−</button><i>'+(z[f]==null?'–':z[f])+' '+u+'</i><button data-i="'+i+'" data-f="'+f+'" data-d="1" aria-label="'+lab+', more '+u+'">+</button></span>';
        return '<div class="cxset"><span>'+lab+'</span>'+step('reps',x.measure==='seconds'?'s':'reps')+step('load','lb')+'<span class="cxrir">'+['0','1','2','3+'].map(r=>'<button data-i="'+i+'" data-r="'+r+'" aria-pressed="'+(z.rir===r)+'" aria-label="'+lab+', '+r+' reps left">'+r+'</button>').join('')+'<i>left</i></span></div>';}).join('')+(S.length>1?'<button class="cxlink" data-same="'+x.id+'">Same for every set</button>':'')+'</div>';}).join('')+'</details>';}
function home(){const v=ver(),D=due(today()),T=due(C.addDays(today(),1));const bad=box.filter(l=>l._bad);
  return '<div class="cxhead"><h1>Hi '+esc(P.name.split(' ')[0])+'</h1><p class="muted">Program from '+esc(P.coach)+'</p></div>'+
    (v&&v.body.instructions?'<section class="cxcard cxsay"><p>'+esc(v.body.instructions)+'</p></section>':'')+
    (!v?'<section class="cxcard"><h2>No program yet</h2><p class="muted">It will show up here when '+esc(P.coach)+' sends it.</p></section>':D.length?D.map(card).join(''):'<section class="cxcard"><h2>Rest day</h2><p class="muted">Nothing scheduled today.</p></section>')+
    (v?'<p class="muted cxnext">Tomorrow: '+(T.length?T.map(x=>esc(x.session.name)).join(', '):'rest')+'</p>':'')+
    '<footer class="cxfoot"><p>'+(net?esc(net)+' ':'')+(box.length-bad.length?(box.length-bad.length)+' session'+(box.length-bad.length>1?'s':'')+' waiting to send. ':'')+(bad.length?bad.length+' couldn’t be sent: '+esc(bad[0]._bad)+' ':'')+(!net&&!box.length?'Up to date.':'')+'</p><button class="cxlink" data-sync="1">Check for updates</button><button class="cxlink" data-leave="1">'+(confirmLeave?'Unsent sessions will be lost. Tap again to leave.':'Leave this program')+'</button></footer>';}
function render(){if(!root)return;const w=document.querySelector('.wrap');w.classList.toggle('coached',on());document.body.classList.toggle('coached',on());if(!on()){root.hidden=true;return;}root.hidden=false;
  const l=view&&box.find(x=>x.id===view);if(!l)view=null;root.innerHTML=l?review(l):home();
  root.querySelectorAll('details[data-s]').forEach(d=>d.addEventListener('toggle',()=>{open=d.open?d.dataset.s:open===d.dataset.s?'':open;}));}
function click(e){const b=e.target.closest('button');if(!b||app.sess())return;const d=b.dataset;const l=view&&box.find(x=>x.id===view);const keepBox=()=>{put('outbox',box);const y=scrollY;render();scrollTo(0,y);};
  if(!d.miss)confirmMiss='';
  if(d.go)return start(d.go);
  if(d.did||d.miss){const v=ver(),s=v.body.sessions.find(x=>x.id===(d.did||d.miss));if(d.miss&&confirmMiss!==d.miss){confirmMiss=d.miss;return render();}confirmMiss='';finalizeStale();
    act={log:C.uid(),client:P.client_id,version:v.id,session:C.copy(s),day:today(),t0:new Date().toISOString(),marks:{}};register();if(d.did)act.keys.forEach(k=>act.marks[k.key]='already_done');
    const g=buildLog(d.miss?'missed':'complete');if(d.miss)g.sets=[];queue(g,act.session,!!d.did);if(d.did)view=g.id;act=null;put('active',undefined);render();if(d.miss)sync();return;}
  if(d.sync){net='Checking…';render();net='';return sync();}
  if(d.leave)return leave();
  if(!l)return;
  if(d.save){l._hold=0;put('outbox',box);view=null;render();scrollTo(0,0);return sync();}
  if(d.st){const S=l.sets.filter(z=>z.item===d.st),O=['done','already_done','skipped'];const nx=O[(O.indexOf(S.every(z=>z.status===S[0].status)?S[0].status:'skipped')+1)%3];S.forEach(z=>{z.status=nx;if(nx==='skipped'){delete z.reps;delete z.load;delete z.rir;}});l.status=C.logStatus(l.sets);return keepBox();}
  if(d.r){const z=l.sets[d.i];if(z.rir===d.r)delete z.rir;else z.rir=d.r;return keepBox();}
  if(d.f){const z=l.sets[d.i],x=l._session.items.find(i=>i.id===z.item);const sz=d.f==='load'?5:1;
    if(z[d.f]==null){const m=d.f==='load'?parseFloat(x.load):Number(x.count);z[d.f]=m>=0?m:0;}else z[d.f]=Math.max(0,z[d.f]+sz*d.d);return keepBox();}
  if(d.same){const S=l.sets.filter(z=>z.item===d.same&&(z.status==='done'||z.status==='already_done')),a=S.find(z=>z.reps!=null||z.load!=null||z.rir!=null);if(a)S.forEach(z=>['reps','load','rir'].forEach(k=>{if(a[k]!=null)z[k]=a[k];}));return keepBox();}}

const css=`.wrap.coached:not(.focus)>#cxHome{display:block!important}.wrap.coached>:not(#cxHome):not(#sessionCard){display:none!important}.wrap.coached:not(.focus)>#sessionCard{display:none!important}.wrap.coached.focus>#cxHome{display:none!important}.wrap.coached.focus>#sessionCard{display:flex!important}
body.coached #tabbar,body.coached .be-fab,body.coached #beFab{display:none!important}
#cxHome{padding-bottom:40px}.cxhead{padding:18px 4px 12px}.cxhead h1{font:700 30px/1.1 var(--display);margin:0}.cxhead p{margin:4px 0 0}
.cxcard{display:block;margin:0 0 12px}.cxcard h2{margin:0 0 4px}.cxcard.ok h2::after{content:" ✓";color:var(--ok)}.cxsay p{margin:0;white-space:pre-wrap}
.cxrow{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:14px 0 4px}#cxHome button,#cxAsk button,#cxJoin button{min-height:44px}#cxHome .primary{background:var(--accent);color:var(--accent-ink);border-color:var(--accent)}
.cxlink{background:none!important;border:0!important;color:var(--accent)!important;padding:8px 6px;font-weight:600}
#cxHome summary{cursor:pointer;padding:12px 0;font-weight:600;color:var(--accent)}.cxex{border-top:1px solid var(--line);padding:11px 0;display:flex;flex-wrap:wrap;gap:3px 12px;justify-content:space-between;align-items:center}.cxex>span{color:var(--muted)}.cxex p{flex-basis:100%;margin:2px 0 0;font-size:15px}
.cxst{font-weight:600}.cxst.done,.cxst.already_done{color:var(--ok)}.cxst.skipped,.cxst.not_reached,.cxst.mix{color:var(--warn)}.cxwide{display:block;width:100%;font-size:18px;min-height:54px!important}.cxsmall{font-size:14px;margin:6px 0 0}
.cxmore{margin-top:14px}.cxitem{border-top:1px solid var(--line);padding:12px 0}.cxset{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;padding:8px 0}.cxset>span:first-child{width:100%;color:var(--muted);font-size:14px}.cxset i{font-style:normal;color:var(--ink);min-width:58px;text-align:center;display:inline-block}
.cxstep,.cxrir{display:inline-flex;align-items:center;gap:4px}.cxstep button,.cxrir button{min-width:44px;padding:0}.cxrir button[aria-pressed=true]{background:var(--accent);color:var(--accent-ink)}.cxnext{padding:2px 4px}.cxfoot{padding:18px 4px;color:var(--muted);font-size:14px}.cxfoot p{margin:0 0 4px}
#cxAsk{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:90;display:flex;align-items:flex-end}.cxsheet{background:var(--surface);width:100%;padding:20px 18px calc(20px + env(safe-area-inset-bottom));border-radius:20px 20px 0 0;display:grid;gap:10px;max-width:560px;margin:0 auto}.cxsheet b{font-size:19px}.cxsheet .primary{background:var(--accent);color:var(--accent-ink)}
.cxseg{display:grid;grid-template-columns:1fr 1fr;gap:8px}.cxseg button[aria-pressed=true]{background:var(--tint);border-color:var(--accent);color:var(--accent)}#cxJoin input{width:100%;padding:12px;margin:8px 0;font-size:18px;letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--line);border-radius:12px;background:var(--bg);color:var(--ink)}`;

/* The page calls this once its player exists, before it resumes anything. */
window.__cxBoot=a=>{app=a;const st=document.createElement('style');st.textContent=css;document.head.appendChild(st);
  root=document.createElement('div');root.id='cxHome';root.hidden=true;root.addEventListener('click',click);document.querySelector('.wrap').prepend(root);
  const set=document.getElementById('setCard'),j=document.createElement('div');j.className='sgrp';j.id='cxJoin';j.innerHTML='<h3>Program from a coach</h3><label for="cxCode">Invite code</label><input id="cxCode" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="ABCD-EFGH-JKMN"><button id="cxGo">Join</button><div class="shint" id="cxMsg">Your own log stays on this phone and isn’t shared.</div>';
  set.appendChild(j);document.getElementById('cxGo').onclick=async()=>{const m=document.getElementById('cxMsg');m.textContent='Joining…';try{await join(document.getElementById('cxCode').value);m.textContent='';}catch(e){m.textContent=e.message;}};
  if(act&&act.day!==today()){finalizeStale();}else register();
  if(!act){try{if(JSON.parse(LS.getItem('ach:sess')||'null')?.mode==='coach')LS.removeItem('ach:sess');}catch(e){}}
  render();setTimeout(sync,300);setInterval(()=>{if(document.visibilityState==='visible')sync();},5*60000);window.addEventListener('online',sync);document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')sync();});
  if(window.__cxFile&&on()&&!LS.getItem('cx:outbox'))window.__cxFile.load('achillo-outbox.json').then(t=>{const v=JSON.parse(t||'[]');if(v.length&&!box.length){box=v;put('outbox',box);sync();}}).catch(()=>{});};
window.__cx={active:on,is:k=>/^cx(rest)?_/.test(k||''),list:()=>act?act.list:[],title:()=>act?act.session.name:'Session',done,finished,ask,sync,start,join,
  next(){const d=due(today()).find(x=>logs().filter(l=>l.day===today()&&l.session_id===x.session.id&&l.status!=='missed').length<x.times);return d?d.session:null;},
  startNext(){const s=this.next();if(s)start(s.id);},get box(){return box;},get program(){return P;},get act(){return act;}};
})();
