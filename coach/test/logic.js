// Program rules: schedule, sliding nights, templates, player steps.
const C=require('../../shared/program.js'),assert=require('assert');
const x=(id,o)=>Object.assign({id,name:id,cue:null,video:null,side:'both',measure:'reps',sets:3,count:8,count_max:null,up:1,hold:0,lower:2,rest:30,load:null,rir:null},o);
const A={id:'A',name:'Strength',schedule:{type:'rotate',pos:0},items:[x('a')]},B={id:'B',name:'Easy',schedule:{type:'rotate',pos:1},items:[x('b')]},M={id:'M',name:'Morning',schedule:{type:'daily',times:2},items:[x('m')]};
const body={sessions:[A,B,M],rotation:{start:'2026-12-20',length:2}};const on=(d,l=[])=>C.due(body,d,l).map(q=>q.session.id+q.times).join();
assert.equal(on('2026-12-19'),'M2');assert.equal(on('2026-12-20'),'A1,M2');assert.equal(on('2026-12-21'),'B1,M2');
const miss=[{session_id:'A',day:'2026-12-20',status:'missed'}];
assert.equal(on('2026-12-21',miss),'A1,M2');assert.equal(on('2026-12-22',miss),'B1,M2');assert.equal(on('2026-12-20',miss),'A1,M2');
assert.equal(on('2026-12-21',miss.concat({session_id:'A',day:'2026-12-20',status:'complete'})),'B1,M2');                 // did it after all
assert.equal(on('2026-12-21',[{session_id:'M',day:'2026-12-20',status:'missed'}]),'B1,M2');                                // a missed daily session doesn't slide nights
const V=[{version:1,effective_on:'2026-12-20',body},{version:2,effective_on:'2026-12-22',body:{sessions:[M]}}];
assert.equal(C.versionOn(V,'2026-12-21').version,1);assert.equal(C.versionOn(V,'2026-12-19'),null);
assert.deepEqual(C.adherence(V,[{session_id:'M',day:'2026-12-20',status:'complete'},...miss],'2026-12-18','2026-12-21','2026-12-22'),{done:1,all:6,missed:1});
// templates
const T={id:'t',name:'T',items:[x('t1'),x('t2')]};const s=C.fromTemplate(T),own=C.fromTemplate(T);own.items[0].count=10;own.items[0].load='15 lb';own.items.push(x('extra'));
const T2=C.copy(T);T2.items[0].sets=4;T2.items[0].cue='New cue';T2.items.push(x('t3'));
let r=C.applyTemplate(s,T2);assert.equal(r.session.items[0].sets,4);assert.equal(r.kept.length,0);assert.equal(r.session.items.length,3);assert.equal(r.session.items[0].id,s.items[0].id);
r=C.applyTemplate(own,T2);assert.equal(r.session.items[0].sets,3);assert.equal(r.session.items[0].count,10);assert.deepEqual(r.kept,['t1']);assert.equal(r.session.items[0].cue,'New cue');assert.ok(r.session.items.some(i=>i.id==='extra'));
r=C.applyTemplate(own,T2,new Set(['t1']));assert.equal(r.session.items[0].sets,4);assert.equal(r.session.items[0].count,8);assert.equal(r.kept.length,0);
const T3=C.copy(T);T3.items=[T.items[1]];assert.equal(C.applyTemplate(s,T3).session.items.length,1);assert.equal(C.applyTemplate(own,T3).session.items.length,3);   // removed, unless they have their own dose
// player
let p=C.toPlayer({items:[x('a'),x('b',{side:'each',sets:2,measure:'seconds',count:20})]});
assert.deepEqual(p.list,['cx_a_1','cxrest_30','cx_a_2','cxrest_30','cx_a_3','cx_b_1L','cx_b_1R','cxrest_30','cx_b_2L','cx_b_2R']);assert.equal(p.sets.length,7);
assert.deepEqual(p.ex['cx_a_1'].phases.map(q=>q[2]),[1,2]);assert.equal(p.ex['cx_b_1L'].phases[0][2],20);
p=C.toPlayer({items:[x('a',{group:'g',rest:0,sets:2}),x('b',{group:'g',rest:10,sets:2})]});assert.deepEqual(p.list,['cx_a_1','cx_b_1','cxrest_10','cx_a_2','cx_b_2']);
// nothing is filled in for the coach
assert.ok(C.itemProblems({name:'New'}).length>=3);assert.ok(C.problems({sessions:[{name:'S',schedule:{type:'daily'},items:[x('a',{group:'g'}),x('b',{group:'g',sets:2})]}]})[0].includes('superset'));
assert.equal(C.logStatus([{status:'skipped'},{status:'skipped'}]),'skipped');assert.equal(C.logStatus([{status:'already_done'},{status:'skipped'}]),'complete');assert.equal(C.logStatus([{status:'done'},{status:'not_reached'}]),'partial');
assert.equal(C.adherence(V,[{session_id:'M',day:'2026-12-20',status:'skipped'}],'2026-12-20','2026-12-20','2026-12-22').done,0);
console.log('logic ok');
