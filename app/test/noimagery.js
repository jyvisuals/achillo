// Imagery and the Finisher are gone from the screens, rings, prompts and reminders.
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});let fail=0;const ok=(c,m)=>{if(!c){fail=1;console.log('FAIL',m);}};
for(const [when,setup] of [['2026-12-17T21:00:00',()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};d.homeN=2;d.ankle=2;d.eveAsked=1;}],['2026-12-17T08:00:00',()=>{const d=__t.day();d.eveAsked=1;}],['2026-12-17T20:00:00',()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};d.homeN=1;d.ankle=1;d.eveAsked=1;}]]){
 const p=await b.newPage();p.on('pageerror',e=>{fail=1;console.log('ERR',e.message);});await p.clock.install({time:new Date(when)});await p.goto('file:///home/claude/achilles-app/test/out/index.html');await p.waitForTimeout(1200);
 await p.evaluate(setup);await p.evaluate(()=>{__t.renderAll&&__t.renderAll();__t.renderNow();});
 const t=await p.evaluate(()=>[...document.querySelectorAll('body *')].filter(e=>e.offsetParent!==null&&e.children.length===0).map(e=>e.textContent).join(' | '));
 ok(!/Imagery|imagery|Finisher/.test(t),'no imagery/finisher visible at '+when+': '+(t.match(/.{40}(Imagery|imagery|Finisher).{20}/)||[''])[0]);await p.close();}
await b.close();process.exit(fail);})();
