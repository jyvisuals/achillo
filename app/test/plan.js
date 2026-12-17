// The program comes from src/plan.json: change it and the sessions, names, doses and schedule follow.
const { chromium } = require('playwright');const fs=require('fs'),path=require('path');
(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});let fail=0;const ok=(c,m)=>{if(!c){fail=1;console.log('FAIL',m);}};
const html=fs.readFileSync(path.join(__dirname,'out/index.html'),'utf8');
const open=async(when,mut,setup)=>{const p=await b.newPage();p.on('pageerror',e=>{fail=1;console.log('ERR',e.message);});
  if(mut)await p.route('**/index.html',r=>r.fulfill({contentType:'text/html',body:html.replace(/window\.PLAN=([\s\S]*?);<\/script>/,(m,j)=>{const P=JSON.parse(j);mut(P);return 'window.PLAN='+JSON.stringify(P)+';</script>';})}));
  await p.clock.install({time:new Date(when)});await p.goto('file://'+path.join(__dirname,'out/index.html'));await p.waitForTimeout(1200);await p.evaluate(setup);await p.evaluate(()=>__t.renderNow());return p;};
const ev=()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};d.homeN=1;d.ankle=1;d.eveAsked=1;};
// stock plan: doses applied
let p=await open('2026-12-17T20:00:00',null,ev);
let r=await p.evaluate(()=>({kw:__t.ex('kneewall').phases.find(x=>x[0]==='hold')[2],iw:Object.keys(window).length&&__t.ex('invwall_5')?1:0}));
ok(r.kw===5&&r.iw===1,'doses from the plan: '+JSON.stringify(r));await p.close();
// edited plan: new clinician name, a dose change, swap the evening pattern, drop an exercise
p=await open('2026-12-16T20:00:00',P=>{P.clinicians.david.name='Dr. Milroy';P.dose.stepheel={reps:6,hold:20};P.schedule.eveningPattern=['off','strength'];P.sessions.off.exercises=P.sessions.off.exercises.filter(k=>k!=='balance');},ev);
let c=await p.evaluate(()=>document.querySelector('.now').innerText);ok(/Off night/.test(c)&&/Dr\. Milroy/.test(c),'pattern swapped and clinician renamed: '+c.slice(0,120));
await p.evaluate(()=>__t.start(false,false,'home'));await p.waitForTimeout(400);
r=await p.evaluate(()=>{const S=__t.sess.steps;const n=[...new Set(S.map(s=>__t.ex(s.ex).name))];const sh=__t.ex('stepheel');return {bal:n.some(x=>/clock reach/.test(x)),reps:sh.reps,hold:sh.phases.find(x=>x[0]==='hold')[2],bfr:n.some(x=>/BFR/.test(x))};});
ok(!r.bal&&r.reps===6&&r.hold===20&&!r.bfr,'edited session and dose: '+JSON.stringify(r));await p.close();
await b.close();process.exit(fail);})();
