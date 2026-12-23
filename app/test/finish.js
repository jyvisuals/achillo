// Finishing, undo and Progress, on fake days only. Shots go to test/out/fin/.
const {chromium}=require('playwright');const assert=require('assert/strict');const path=require('path'),fs=require('fs');
const OUT=path.join(__dirname,'out/fin');fs.mkdirSync(OUT,{recursive:true});
const quiet={swell:'same',inc:'clean',pain:'none',quick:1},hold={swell:'same',inc:'clean',pain:'mild'};
const two=(m=quiet)=>({homeN:2,ankle:2,ankleDone:[],homeAt:1,morning:m}),one=(m=quiet)=>({homeN:1,ankle:1,ankleDone:[],homeAt:1,morning:m});
function history(){const S={};const W={'2026-11-02':'2102010','2026-11-09':'2201201','2026-11-16':'0001210','2026-11-23':'2210012','2026-11-30':'2221202','2026-12-07':'2122021','2026-12-14':'2202212','2026-12-21':'2'};
  for(const w in W)[...W[w]].forEach((c,i)=>{const d=new Date(w+'T12:00');d.setDate(d.getDate()+i);const k=d.toISOString().slice(0,10);const m=(i+w.charCodeAt(9))%3?quiet:hold;if(c==='2')S['ach:day:'+k]=two(m);if(c==='1')S['ach:day:'+k]=one(m);});
  S['ach:day:2026-12-20'].be={m:{0:['a morning line']},d:['a delight']};S['ach:day:2026-12-20'].notes='note';Object.assign(S['ach:day:2026-12-20'],{hingeSet:0,aspirin:{AM:true},iso:2,health:{steps:4000,asym:9}});S['ach:settings']={bodyWeight:170};S['ach:day:2026-10-16']={iso:2,bfr:1,hingeSet:25,aspirin:{AM:true,PM:true},notes:'old'};S['ach:beLib']={loved:{'0-1':true}};return S;}
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/opt/pw-browsers/chromium'});let n=0;const ok=(c,m)=>{assert.ok(c,m);n++;console.log('ok  '+m);};
const open=async(when,seed,o={})=>{const c=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:o.px||1,colorScheme:o.dark?'dark':'light',reducedMotion:o.rm?'reduce':'no-preference'});const p=await c.newPage();p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));
 await p.addInitScript(([when,seed,ts])=>{const R=Date,off=new R(when).getTime()-R.now();window.__skew=0;window.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+off+window.__skew);}static now(){return R.now()+off+window.__skew;}};if(ts)window.__textPx=ts;window.__hap=[];addEventListener('ach:done',e=>__hap.push(e.detail.key));if(!localStorage.getItem('seeded')){localStorage.setItem('seeded','1');for(const k in seed)localStorage.setItem(k,JSON.stringify(seed[k]));}},[when,seed,o.ts]);
 await p.goto('file://'+path.join(__dirname,'out/index.html'));await p.waitForTimeout(900);return p;};
const shot=(p,f)=>p.screenshot({path:path.join(OUT,f+'.png')});
const T=(p,s)=>p.evaluate(s=>{const e=document.querySelector(s);return e&&!e.closest('[hidden]')&&e.getClientRects().length?e.innerText.trim():null;},s);
const get=(p,k)=>p.evaluate(k=>JSON.parse(localStorage.getItem(k)||'null'),k);
// run the clock through a set as if it were done on the timer
const doSet=async(p,key)=>p.evaluate(async key=>{const s=__t.sess;const first=s.steps.findIndex(x=>x.ex===key);if(s.i<first)throw new Error('not there yet: '+key+' at '+s.steps[s.i].ex);while(__t.sess&&__t.sess.steps[__t.sess.i].ex===key){__t.sess.stepEnd=Date.now()-1;await new Promise(r=>setTimeout(r,260));}},key).catch(e=>{throw e;});
const toEnd=async(p,stop)=>p.evaluate(async stop=>{const s0=__t.sess;for(let g=0;g<3000&&__t.sess;g++){const s=__t.sess;if(stop&&s.steps[s.i].ex===stop&&s.steps[s.i].kind!=='setup')return;const R=s.steps.slice(s.i).findIndex(x=>x.kind==='mark');void R;s.stepEnd=Date.now()-1;document.dispatchEvent(new Event('visibilitychange'));await new Promise(r=>setTimeout(r,0));}},stop);

const H=history();const eve=Object.assign({},H,{'ach:day:2026-12-22':Object.assign(one(),{snacks:[{k:'dance',t:1}]})});
// ---- exercise done
let p=await open('2026-12-22T20:10',eve,{px:2});const start=await p.evaluate(()=>JSON.stringify(__t.day()));
ok(!(await p.$('#beFab'))&&!(await p.$('#beSheet')),'reflections and delights are gone');
await p.evaluate(()=>__t.start(false,false,'home'));await p.waitForTimeout(300);await shot(p,'1-mid');
const L=await p.evaluate(()=>__t.sess.list);const lastWall='wallcalf_3';
await toEnd(p,lastWall);ok(await p.evaluate(()=>__t.sess.steps[__t.sess.i].ex==='wallcalf_3'),'reached the last wall raise set');
await p.waitForTimeout(8300);ok(await T(p,'#undoChip')===null,'undo line has gone by the time the next exercise is under way');
await p.evaluate(()=>{const s=__t.sess;let j=s.i;while(s.steps[j+1].kind!=='mark')j++;s.i=j;s.stepEnd=Date.now()+300;__hap.length=0;});await p.waitForTimeout(950);
ok(await p.evaluate(()=>document.querySelector('.ring').classList.contains('xdone')),'ring fills with a check');ok((await p.evaluate(()=>__hap.length))===1,'one haptic for the finished exercise');await shot(p,'2-exercise-done');
await p.waitForTimeout(1300);ok(!(await p.evaluate(()=>document.querySelector('.ring').classList.contains('xdone')))&&/^get set$/i.test(await T(p,'#tPhase')),'then the same countdown, no added time');
ok(/Wall calf raise/.test(await T(p,'#undoT')),'undo line names the exercise');await shot(p,'3-next');
ok((await p.evaluate(()=>__t.day().ankleDone)).includes('wallcalf'),'credited');
await p.click('#undoB');await p.waitForTimeout(300);ok(!(await p.evaluate(()=>__t.day().ankleDone||[])).includes('wallcalf'),'undo takes the credit back');ok(await p.evaluate(()=>__t.sess.steps[__t.sess.i].ex)==='wallcalf_3','and returns to that set');
// skip undo: exactly where you were
const before=await p.evaluate(()=>[__t.sess.i,Math.round((__t.sess.stepEnd-Date.now())/100),JSON.stringify(__t.day())]);await p.evaluate(()=>document.getElementById('tSkip').click());await p.waitForTimeout(100);
ok(/^Skipped set 3/.test(await T(p,'#undoT')),'skip says what was skipped');await p.evaluate(()=>document.getElementById('undoB').click());
const aft=await p.evaluate(()=>[__t.sess.i,Math.round((__t.sess.stepEnd-Date.now())/100),JSON.stringify(__t.day())]);ok(aft[0]===before[0]&&Math.abs(aft[1]-before[1])<=4&&aft[2]===before[2],'undoing a skip lands on the same second');
// ---- partial
await p.evaluate(()=>{const s=__t.sess;s.t0=Date.now()-9*60000;s.pausedMs=0;});await p.evaluate(()=>document.getElementById('tPause').click());await p.evaluate(()=>document.getElementById('tStop').click());await p.waitForTimeout(500);
ok(await T(p,'#doneH')==='That counts','partial: That counts');ok(/^3 exercises, 9 minutes of Strength night$/.test(await T(p,'#doneSub')),'partial: '+await T(p,'#doneSub'));
const pl=await T(p,'#doneList');ok(/Wall calf raise\s+2 sets/.test(pl)&&!/skip|left|remaining|0 sets/i.test(await T(p,'#doneCard')),'partial lists only what got done');await shot(p,'5-partial');
await p.click('#doneBack');await p.waitForTimeout(400);ok(await p.evaluate(()=>!!__t.sess&&__t.sess.steps[__t.sess.i].ex==='wallcalf_3'),'Keep going picks up at the same set');ok(Object.keys(await p.evaluate(()=>__t.recs())).length===0,'and the partial record is withdrawn');
// ---- full
await p.evaluate(()=>{__t.sess.t0=Date.now()-21*60000;__t.sess.pausedMs=0;});await toEnd(p);await p.waitForTimeout(1100);
ok(await T(p,'#doneH')==='Strength night, done','full: title');ok(await T(p,'#doneSub')==='8 exercises, 21 minutes','full: '+await T(p,'#doneSub'));ok(/^Your \w+ strength night since Dec 2\.$/.test(await T(p,'#doneNote')),'full: '+await T(p,'#doneNote'));
ok(await p.evaluate(()=>document.activeElement.id)==='doneH','VoiceOver lands on the title');ok(await p.evaluate(()=>document.documentElement.scrollHeight<=innerHeight+1),'fits one screen');await shot(p,'4-full');
const sets=await p.evaluate(()=>{const r=Object.values(__t.recs())[0][0];return r.ex.every(x=>x.s===x.of);});ok(sets,'never more than prescribed');
const dd=await p.evaluate(()=>__t.day());ok(dd.ankle===2&&dd.homeN===2&&dd.bfr===1,'the day counts exactly as before');
await p.click('#doneBack');await p.waitForTimeout(400);ok(await p.evaluate(()=>!!__t.sess&&__t.day().bfr===undefined),'Go back reopens the last set and takes the credit back');await toEnd(p);await p.waitForTimeout(1100);
const d2=await p.evaluate(()=>__t.day());ok(d2.ankle===2&&d2.homeN===2&&d2.bfr===1,'finishing again counts once');
await p.click('#doneOk');await p.waitForTimeout(500);ok(await T(p,'#nowh')==='That’s it for today'&&!/wasn.t logged/.test(await T(p,'.now')),'Today is settled');await shot(p,'6-today');
await p.click('text=Undo Strength night');await p.waitForTimeout(300);ok(await p.evaluate(()=>JSON.stringify(__t.day()))===start,'undo session puts the day back exactly');
await p.click('text=Put it back');await p.waitForTimeout(300);ok((await p.evaluate(()=>__t.day())).ankle===2&&await T(p,'#nowh')==='That’s it for today','and it can be put back');
// ---- progress
await p.click('#tabbar [data-tab=trends]');await p.waitForTimeout(400);ok(/^PT on \d+ days in the last four weeks$/.test(await T(p,'#progH')),await T(p,'#progH'));await shot(p,'7-progress');
const lab=await p.evaluate(()=>[...document.querySelectorAll('.pw button')].map(b=>b.getAttribute('aria-label')));ok(lab.length===51&&lab.every(x=>/, (nothing logged|one session or part|two sessions|today)$/.test(x)),'every day has a spoken label');
ok(!/streak|missed|broke/i.test(await T(p,'#progCard')),'no streak or missed-day wording');
await p.click('[data-day="2026-12-22"]');await p.waitForTimeout(350);ok(/Strength night/.test(await T(p,'#daySheet')),'a new day opens with its exercises');await shot(p,'8-day');await p.keyboard.press('Escape');
await p.click('[data-day="2026-12-19"]');await p.waitForTimeout(300);await shot(p,'8b-oldday');await p.click('#dayOk');
await p.click('[data-day="2026-12-17"]').catch(()=>{});await p.waitForTimeout(300);await p.keyboard.press('Escape');
// ---- history untouched
for(const k in H){const v=await get(p,k);assert.deepEqual(v,H[k],k);}ok(true,Object.keys(H).length+' older records unchanged, delights included');
const ex=await p.evaluate(()=>{let o;addEventListener('ach:state',e=>o=e.detail,{once:true});dispatchEvent(new Event('ach:state?'));return [!!o.sessions,Object.keys(o.log).length,o.log['2026-12-20'].be.d[0]];});ok(ex[0]&&ex[2]==='a delight','export carries sessions and the old entries');ok(!p.errs.length,'no page errors '+p.errs);
// ---- a later part of the same session joins up
p=await open('2026-12-22T20:10',eve);await p.evaluate(()=>__t.start(false,false,'home'));await toEnd(p,'kbhand_1');await p.evaluate(()=>__t.finish(false));await p.waitForTimeout(300);await p.click('#doneOk');await p.evaluate(()=>__t.start(false,false,'home'));await toEnd(p);await p.waitForTimeout(1100);ok(/^8 exercises/.test(await T(p,'#doneSub'))&&await T(p,'#doneH')==='Strength night, done','two parts read as one finished session');
// ---- stopped at once, quick one, morning nag
p=await open('2026-12-22T20:10',eve);await p.evaluate(()=>__t.start(false,false,'home'));await p.evaluate(()=>__t.finish(false));await p.waitForTimeout(200);ok(/Stopped before the first set/.test(await T(p,'#nowDone')),'stopping at once stays on Today with Keep going');await p.click('#nowDone button');await p.waitForTimeout(200);ok(await p.evaluate(()=>!!__t.sess),'Keep going works there too');
p=await open('2026-12-22T14:10',eve);await p.evaluate(()=>__t.start(false,false,'snack:dance'));await toEnd(p);await p.waitForTimeout(1000);ok(/done\./.test(await T(p,'#nowDone'))&&(await p.evaluate(()=>__t.day().snacks.length))===2,'quick one: a line, no extra screen');await p.click('#nowDone button');await p.waitForTimeout(200);ok((await p.evaluate(()=>__t.day().snacks.length))===1,'quick one undo');
const nag=Object.assign({},H,{'ach:day:2026-12-21':one()});p=await open('2026-12-22T08:00',nag);ok(/wasn.t logged/.test(await T(p,'#nowText')),'next morning it still asks about last night');await p.click('text=Let it go');await p.evaluate(()=>{delete __t.day().eveAsked;__t.start(false,false,'home');});await toEnd(p);await p.waitForTimeout(1000);await p.click('#doneOk');await p.waitForTimeout(300);ok(!/wasn.t logged/.test(await T(p,'#nowText')),'but not right after finishing');
// ---- reload mid-session keeps undo and the note of what is done
p=await open('2026-12-22T20:10',eve);await p.evaluate(()=>__t.start(false,false,'home'));await toEnd(p,'wallcalf_2');await p.reload();await p.waitForTimeout(900);await p.evaluate(()=>__t.finish(false));await p.waitForTimeout(300);ok(/Wall calf raise\s+1 set\b/.test(await T(p,'#doneList')),'a reload keeps the done sets');
// ---- brand new
p=await open('2026-12-22T08:10',{},{px:2});await p.click('#tabbar [data-tab=trends]');await p.waitForTimeout(300);ok(await T(p,'#progH')==='Your weeks will fill in here','new user: progress before any session');await p.click('#tabbar [data-tab=today]');
await p.evaluate(()=>{__t.day().morning={swell:'same',inc:'clean',pain:'none',quick:1};__t.start(false,false,'home');});await toEnd(p);await p.waitForTimeout(1100);ok(await T(p,'#doneH')==='First one, done'&&await T(p,'#doneNote')===null,'new user: first finish, no invented note');await shot(p,'9-first');await p.click('#doneOk');await p.waitForTimeout(300);await p.click('#tabbar [data-tab=trends]');await p.waitForTimeout(300);await shot(p,'10-new-progress');ok(!p.errs.length,'no page errors '+p.errs);
// ---- large text, dark, reduced motion
p=await open('2026-12-22T20:10',eve,{ts:28,rm:true,px:2});await p.evaluate(()=>__t.start(false,false,'home'));await toEnd(p,'wallcalf_1');await p.waitForTimeout(200);await shot(p,'11-large-next');await toEnd(p);await p.waitForTimeout(1100);await shot(p,'11-large-done');
const r=await p.evaluate(()=>{const b=document.getElementById('doneOk').getBoundingClientRect();return [b.bottom<=innerHeight,document.documentElement.scrollWidth<=innerWidth,getComputedStyle(document.querySelector('.dcheck')).animationName];});ok(r[0]&&r[1]&&r[2]==='none','largest text: Done stays on screen, nothing spills, no motion');await p.click('#doneOk');await p.click('#tabbar [data-tab=trends]');await p.waitForTimeout(300);await shot(p,'11-large-progress');ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'progress fits at large text');
p=await open('2026-12-22T20:10',eve,{dark:true});await p.evaluate(()=>__t.start(false,false,'home'));await toEnd(p);await p.waitForTimeout(1100);await shot(p,'12-dark-done');await p.click('#doneOk');await p.click('#tabbar [data-tab=trends]');await p.waitForTimeout(300);await shot(p,'12-dark-progress');
console.log(n+' checks passed');await b.close();})().catch(e=>{console.error('FAIL',e.message.slice(0,900));process.exit(1);});
