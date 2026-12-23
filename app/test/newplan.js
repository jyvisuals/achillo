// Chris, Dec 2: mobility every morning; strength + BFR every other evening (Dec 2, 4, ...); stretching on off nights.
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});const errs=[];let fail=0;
const run=async(when,setup)=>{const p=await b.newPage();p.on('pageerror',e=>errs.push(e.message));
  await p.clock.install({time:new Date(when)});await p.goto('file:///home/claude/achilles-app/test/out/index.html');await p.waitForTimeout(1200);
  if(setup)await p.evaluate(setup);
  const card=await p.evaluate(()=>{try{__t.renderNow&&__t.renderNow();}catch(e){}const n=document.querySelector('.now');return n?n.innerText.replace(/\s+/g,' ').slice(0,260):'';});
  await p.evaluate(()=>__t.start(false,false,'home'));await p.waitForTimeout(400);
  const r=await p.evaluate(()=>{const S=__t.sess?__t.sess.steps:[];const secs=S.reduce((a,s)=>a+(s.secs||s.dur||0),0);
    return {list:[...new Set(S.map(s=>__t.ex(s.ex).name.split(' · set')[0].split(' · round')[0].replace(/ \(\d of \d\)/,'')))],mins:Math.round(secs/6)/10,keys:Object.keys(S[0]||{})};});
  await p.close();return Object.assign(r,{card});};
const has=(r,x)=>r.list.some(n=>n.includes(x));const ok=(c,m)=>{if(!c){fail=1;console.log('FAIL',m);}};
const q=`()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};`;
let r=await run('2026-12-02T08:30:00',eval(q+'}'));console.log('AM',r.mins,r.list.join(' | '));console.log('  card:',r.card);
ok(has(r,'clock reach')&&!has(r,'march')&&has(r,'Scar')&&has(r,'Midfoot')&&has(r,'Cuboid')&&has(r,'lateral glide')&&has(r,'P>A')&&!has(r,'BFR')&&!has(r,'Seated calf'),'morning is mobility only');
r=await run('2026-12-02T20:00:00',eval(q+'d.homeN=1;d.ankle=1;}'));console.log('STRENGTH PM',r.mins,r.list.join(' | '));console.log('  card:',r.card);
ok(has(r,'RDL')&&has(r,'feet on the wall')&&has(r,'hand-offs')&&has(r,'Tibialis')&&has(r,'slow lowering')&&has(r,'Tip-toe')&&has(r,'BFR seated')&&has(r,'BFR standing')&&!has(r,'Calf raise · standing, weighted')&&!has(r,'Tindeq ·')&&!has(r,'Scar'),'strength night with BFR');
ok(r.list.findIndex(n=>n.includes('BFR seated'))>r.list.findIndex(n=>n.includes('Tip-toe')),'BFR last');
r=await run('2026-12-03T20:00:00',eval(q+'d.homeN=1;d.ankle=1;}'));console.log('OFF PM',r.mins,r.list.join(' | '));console.log('  card:',r.card);
ok(!has(r,'BFR')&&!has(r,'Band')&&has(r,'Plantarflexion isometric')&&has(r,'Inversion isometric')&&has(r,'clock reach')&&has(r,'step-down')&&has(r,'Heel raise on a step')&&!has(r,'march')&&!has(r,'90/90')&&/off night/i.test(r.card),'off night: David\'s isometrics and step work');
r=await run('2026-12-04T20:00:00',eval(q+'d.homeN=1;d.ankle=1;}'));ok(has(r,'BFR seated'),'Dec 4 is a strength night');
r=await run('2026-12-04T20:00:00',eval(`()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'mild'};d.homeN=1;d.ankle=1;}`));ok(has(r,'BFR seated'),'hold morning keeps BFR');
r=await run('2026-12-04T20:00:00',eval(q+'d.homeN=1;d.ankle=1;d.bfrSkip=1;}'));console.log('SKIP BFR',r.list.join(' | '));ok(!has(r,'BFR')&&has(r,'standing, weighted')&&has(r,'Seated calf raise · Tindeq'),'BFR skipped: plain seated and standing calf raises back in');
r=await run('2026-12-04T21:00:00',eval(q+'d.homeN=2;d.ankle=2;d.bfrA=1;}'));console.log('BFR LEFT',r.list.join(' | '));console.log('  card:',r.card);ok(has(r,'BFR standing')&&!has(r,'BFR seated')&&!has(r,'Band'),'round credited, cuff work cut short: only the standing sets');
{const p=await b.newPage({viewport:{width:390,height:844}});p.on('pageerror',e=>errs.push(e.message));await p.clock.install({time:new Date('2026-12-03T08:30:00')});await p.goto('file:///home/claude/achilles-app/test/out/index.html');await p.waitForTimeout(1200);
  await p.evaluate(()=>{const d=__t.day();d.morning={swell:'same',inc:'clean',pain:'none'};__t.start(false,false,'home');});await p.waitForTimeout(600);
  const seen=[];for(const k of (process.env.SHOTS||'').split(',').filter(Boolean)){await p.evaluate((k)=>{const i=__t.sess.steps.findIndex(s=>(__t.ex(s.ex).base||s.ex)===k);__t.sess.i=i;},k);await p.clock.runFor(400);await p.evaluate(()=>document.getElementById('tHelp').click());await p.waitForTimeout(500);await p.screenshot({path:'/tmp/help_'+k+'.png'});seen.push(k);await p.evaluate(()=>document.getElementById('helpClose').click());}
  await p.clock.runFor(400);ok(await p.evaluate(()=>!document.getElementById('tHelp').hidden),'? button shows during mobility');
  await p.evaluate(()=>document.getElementById('tHelp').click());ok(await p.evaluate(()=>!document.getElementById('helpSheet').hidden&&document.querySelectorAll('#helpHow li').length>=3&&!document.querySelector('#helpFig svg,#helpFig img')&&getComputedStyle(document.getElementById('helpFig')).display==='none'),'help sheet opens with steps and no drawing');await p.close();}
console.log(errs.length?errs:'no page errors');await b.close();process.exit(fail||errs.length?1:0);})();
