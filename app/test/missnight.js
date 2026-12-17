// "Can't tonight": the missed evening moves to tomorrow and the alternation slides; the next morning offers the same for an unlogged night.
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});let fail=0;const ok=(c,m)=>{if(!c){fail=1;console.log('FAIL',m);}};
const ctx=await b.newContext();
const open=async(when,setup)=>{const p=await ctx.newPage();p.on('pageerror',e=>{fail=1;console.log('ERR',e.message);});await p.clock.install({time:new Date(when)});await p.goto('file:///home/claude/achilles-app/test/out/index.html');await p.waitForTimeout(1200);if(setup)await p.evaluate(setup);await p.evaluate(()=>__t.renderNow());return p;};
const card=p=>p.evaluate(()=>{const n=document.querySelector('.now')||document.getElementById('now');return n.innerText.replace(/\s+/g,' ');});
const click=(p,t)=>p.evaluate((t)=>{const x=[...document.querySelectorAll('button')].find(x=>x.textContent===t);if(!x)throw new Error('no button '+t);x.click();},t);
const names=p=>p.evaluate(()=>__t.sess?[...new Set(__t.sess.steps.map(s=>__t.ex(s.ex).name))].join('|'):'');
const q=()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};d.homeN=1;d.ankle=1;d.eveAsked=1;};
// Dec 16 is a strength night
let p=await open('2026-12-16T21:00:00',q);let c=await card(p);console.log('16:',c.slice(0,150));
ok(/Strength night/.test(c)&&/Start strength night · Chris/.test(c)&&/Can't tonight/.test(c),'strength night card names the session and offers Can\'t tonight');
await click(p,"Can't tonight");await p.waitForTimeout(300);c=await card(p);console.log('16 off:',c.slice(0,150));
ok(/Tonight is off/.test(c)&&/Undo/.test(c)&&!/Start strength/.test(c),'tonight marked off');await p.close();
// Dec 17 would have been an off night; now it is the strength night
p=await open('2026-12-17T21:00:00',q);c=await card(p);console.log('17:',c.slice(0,120));ok(/Strength night/.test(c),'strength slid to the 17th');
await click(p,'Start strength night · Chris');await p.waitForTimeout(500);let n=await names(p);ok(/Band eversion/.test(n)&&/BFR seated/.test(n),'17th runs strength with BFR');
const head=await p.evaluate(()=>document.getElementById('isoh').textContent);const cue=await p.evaluate(()=>__t.sess.steps[0].cue);console.log('header:',head,'| first cue:',cue.slice(0,40));
ok(/Strength night · Chris/.test(head)&&/^Strength night\. /.test(cue),'session header and first spoken cue say which session');await p.close();
p=await open('2026-12-18T21:00:00',q);c=await card(p);ok(/Off night/.test(c)&&/Start off night · David/.test(c),'18th is the off night');await p.close();
// undo
p=await open('2026-12-16T21:30:00',q);await click(p,'Undo');await p.waitForTimeout(300);c=await card(p);ok(/Start strength night/.test(c),'undo restores tonight');await p.close();
p=await open('2026-12-17T21:00:00',q);c=await card(p);ok(/Off night/.test(c),'after undo the 17th is an off night again');await p.close();
// next morning prompt when last night was never logged
p=await open('2026-12-17T08:00:00',()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};});c=await card(p);console.log('17 am:',c.slice(0,140));
ok(/Last night's strength round didn't get logged/.test(c),'morning after asks about the missed night');
await click(p,'Move it to tonight');await p.waitForTimeout(300);c=await card(p);ok(!/Last night/.test(c)&&/Morning mobility/.test(c),'prompt clears, morning continues');await p.close();
p=await open('2026-12-17T21:00:00',q);c=await card(p);ok(/Strength night/.test(c),'moved: the 17th is strength');await p.close();
await b.close();process.exit(fail);})();
