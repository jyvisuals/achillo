// Evening of a strength night with the morning round never credited: strength + BFR is still offered, and isn't offered twice.
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});let fail=0;const ok=(c,m)=>{if(!c){fail=1;console.log('FAIL',m);}};
const open=async(when,setup)=>{const p=await b.newPage();p.on('pageerror',e=>{fail=1;console.log('ERR',e.message);});await p.clock.install({time:new Date(when)});await p.goto('file:///home/claude/achilles-app/test/out/index.html');await p.waitForTimeout(1200);await p.evaluate(setup);await p.evaluate(()=>__t.renderNow());return p;};
const card=p=>p.evaluate(()=>{const n=document.querySelector('.now')||document.getElementById('now');return n.innerText.replace(/\s+/g,' ');});
const names=p=>p.evaluate(()=>__t.sess?[...new Set(__t.sess.steps.map(s=>__t.ex(s.ex).name))].join('|'):'');
let p=await open('2026-12-02T21:00:00',()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'mild'};d.ankleDone=['pump','dance'];});
let c=await card(p);console.log(c.slice(0,200));ok(/Strength night/.test(c)&&/Start strength night/.test(c),'strength offered without the morning');
await p.evaluate(()=>[...document.querySelectorAll('button')].find(x=>x.textContent==='Start strength night · Chris').click());await p.waitForTimeout(500);
let n=await names(p);ok(/Band eversion/.test(n)&&/BFR seated/.test(n)&&!/Scar/.test(n),'strength round with BFR starts: '+n.slice(0,80));
await p.close();
p=await open('2026-12-02T22:00:00',()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'mild'};d.homeN=2;d.ankle=1;d.bfr=1;});
c=await card(p);console.log(c.slice(0,160));ok(!/Start strength night|Strength night/.test(c),'not offered again once done');await p.close();
p=await open('2026-12-03T21:00:00',()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};});
c=await card(p);console.log(c.slice(0,160));ok(/Off night/.test(c)&&/Start off night/.test(c),'off night offers the evening round without the morning');await p.close();
p=await open('2026-12-02T09:00:00',()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};});
c=await card(p);ok(/Morning mobility/.test(c)&&!/Start strength night/.test(c),'morning still offers mobility');await p.close();
await b.close();process.exit(fail);})();
