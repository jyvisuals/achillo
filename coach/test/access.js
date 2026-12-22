// Who can see and change what, tried directly against the API as a stranger, two coaches and two patients.
const {up}=require('../dev/local.js'),assert=require('assert');const {randomUUID}=require('crypto');
(async()=>{const s=await up({port:54331});let n=0;try{
  const raw=async(path,{tok,method='POST',body}={})=>{const r=await fetch(s.url+path,{method,headers:{'content-type':'application/json',apikey:s.ANON,authorization:'Bearer '+(tok||s.ANON),prefer:'return=representation'},body:body===undefined?undefined:JSON.stringify(body)});const t=await r.text();return {ok:r.ok,status:r.status,j:t?JSON.parse(t):null};};
  const rpc=(tok,f,a={})=>raw('/rest/v1/rpc/'+f,{tok,body:a});const ok=(c,m)=>{n++;assert.ok(c,m);};
  await s.coach('one@x.test','password1','Coach One');await s.coach('two@x.test','password2','Coach Two');
  const login=async(e,p)=>(await raw('/auth/v1/token?grant_type=password',{body:{email:e,password:p}})).j.access_token;const c1=await login('one@x.test','password1'),c2=await login('two@x.test','password2');
  const anon=async()=>(await raw('/auth/v1/signup',{body:{}})).j;const pa=await anon(),pb=await anon(),px=await anon();const A=pa.access_token,B=pb.access_token,X=px.access_token;
  const ca=(await rpc(c1,'save_client',{item:{name:'Fake A'}})).j,cb=(await rpc(c1,'save_client',{item:{name:'Fake B'}})).j,cc=(await rpc(c2,'save_client',{item:{name:'Other coach’s'}})).j;
  const sid=randomUUID(),item={id:'i1',name:'Raise',sets:2,count:8,up:1,lower:1,rest:0};const body=t=>({sessions:[{id:sid,name:t,schedule:{type:'daily'},items:[item]}]});
  const pub=(tok,id,base,t,on='2026-12-01')=>rpc(tok,'publish',{programs:[{client_id:id,base,effective_on:on,body:body(t)}]});
  ok((await pub(c1,ca,0,'For A')).ok);ok((await pub(c1,cb,0,'For B')).ok);await rpc(c1,'add_note',{client:ca,note:'private'});await rpc(c1,'save_phases',{client:ca,items:[{name:'P1',state:'now'}]});await rpc(c1,'save_exercise',{item:{data:{name:'Raise'}}});
  const ia=(await rpc(c1,'create_invite',{client:ca})).j,ib=(await rpc(c1,'create_invite',{client:cb})).j;
  ok(!(await rpc(c2,'create_invite',{client:ca})).ok,'other coach can’t invite');ok(!(await rpc(X,'claim_invite',{code:'AAAA-BBBB-CCCC'})).ok);ok(!(await rpc(c2,'claim_invite',{code:ia})).ok,'a coach can’t claim');
  ok((await rpc(A,'claim_invite',{code:ia.toLowerCase()})).ok);ok((await rpc(B,'claim_invite',{code:ib})).ok);ok(!(await rpc(X,'claim_invite',{code:ia})).ok,'a code works once');
  // reading
  const T=['coaches','clients','invites','exercises','templates','program_versions','phases','coach_notes','session_logs'];
  for(const t of T){const r=await raw('/rest/v1/'+t+'?select=*',{method:'GET'});ok(!r.ok||!r.j.length,'signed out sees '+t);const x=await raw('/rest/v1/'+t+'?select=*',{method:'GET',tok:X});ok(!x.ok||!x.j.length,'stranger sees '+t);}
  for(const t of ['coaches','clients','invites','exercises','templates','phases','coach_notes']){const r=await raw('/rest/v1/'+t+'?select=*',{method:'GET',tok:A});ok(!r.ok||!r.j.length,'patient sees '+t);}
  const va=(await raw('/rest/v1/program_versions?select=*',{method:'GET',tok:A})).j;ok(va.length===1&&va[0].client_id===ca,'patient sees only their program');
  ok((await raw('/rest/v1/program_versions?select=*',{method:'GET',tok:c2})).j.length===0,'other coach sees programs');const l2=(await rpc(c2,'client_load',{client:ca})).j;ok(!l2.logs.length&&!l2.notes.length&&!l2.phases.length);ok((await rpc(c2,'coach_load')).j.clients.every(c=>c.id===cc));
  ok((await rpc(X,'my_program')).j===null);const pA=(await rpc(A,'my_program')).j;ok(pA.name==='Fake A'&&!JSON.stringify(pA).includes('private'),'no notes in the patient’s copy');
  // writing
  const log=(o)=>Object.assign({id:randomUUID(),client_id:ca,version_id:va[0].id,session_id:sid,day:'2026-12-02',status:'complete',sets:[{item:'i1',set:1,status:'done'},{item:'i1',set:2,status:'already_done'}]},o);const L=log();
  ok((await rpc(A,'submit_log',{log:L})).ok);ok((await rpc(A,'submit_log',{log:L})).ok);ok(s.sql('select count(*) from session_logs')==='1','sent twice, kept once');
  ok(!(await rpc(B,'submit_log',{log:log()})).ok,'B logs as A');ok(!(await rpc(X,'submit_log',{log:log()})).ok);ok(!(await rpc(c1,'submit_log',{log:log()})).ok,'coach writes results');
  const vb=s.sql(`select id from program_versions where client_id='${cb}'`);ok(!(await rpc(A,'submit_log',{log:log({version_id:vb})})).ok,'A uses B’s program');ok(!(await rpc(A,'submit_log',{log:log({sets:[{status:'faked'}]})})).ok);ok(!(await rpc(A,'submit_log',{log:log({session_id:'nope'})})).ok);
  await raw('/rest/v1/session_logs',{tok:A,body:Object.assign(log(),{prescribed:{}})}).then(r=>ok(!r.ok,'patient sets what was prescribed'));
  ok((await raw('/rest/v1/session_logs?select=*',{method:'GET',tok:B})).j.length===0,'B sees A’s results');ok((await raw('/rest/v1/session_logs?select=*',{method:'GET',tok:c2})).j.length===0);ok((await rpc(c1,'client_load',{client:ca})).j.logs.length===1);
  for(const [w,tok] of [['patient',A],['coach',c1],['other coach',c2]])for(const [t,b] of [['session_logs',{status:'partial'}],['program_versions',{body:{}}]]){ok(!(await raw('/rest/v1/'+t+'?client_id=eq.'+ca,{method:'PATCH',tok,body:b})).ok,w+' edits '+t);ok(!(await raw('/rest/v1/'+t+'?client_id=eq.'+ca,{method:'DELETE',tok})).ok,w+' deletes '+t);}
  ok(!(await pub(A,ca,1,'Mine now')).ok,'patient publishes');ok(!(await pub(c2,ca,1,'Hijack')).ok,'other coach publishes');ok(!(await rpc(c2,'save_client',{item:{id:ca,name:'Mine'}})).ok);ok(!(await rpc(c2,'add_note',{client:ca,note:'x'})).ok);ok(!(await rpc(c2,'save_phases',{client:ca,items:[]})).ok);ok(!(await rpc(A,'save_client',{item:{name:'x'}})).ok);ok(!(await rpc(A,'save_exercise',{item:{data:{name:'x'}}})).ok);
  for(const b of [{user_id:px.user.id},{coach_id:'00000000-0000-0000-0000-000000000000'}])ok(!(await raw('/rest/v1/clients?id=eq.'+ca,{method:'PATCH',tok:c1,body:b})).ok,'re-pointing a patient');
  ok(!(await raw('/rest/v1/coaches',{tok:X,body:{user_id:px.user.id,name:'me'}})).ok,'self-made coach');
  // publishing: all or nothing, and no overwriting someone's newer version
  ok(!(await pub(c1,ca,0,'Stale')).ok,'stale publish');const two=await rpc(c1,'publish',{programs:[{client_id:ca,base:1,effective_on:'2026-12-03',body:body('New')},{client_id:cc,base:0,effective_on:'2026-12-03',body:body('New')}]});ok(!two.ok);ok(s.sql(`select max(version) from program_versions where client_id='${ca}'`)==='1','half a publish landed');
  ok((await pub(c1,ca,1,'New','2026-12-03')).ok);ok((await rpc(c1,'client_load',{client:ca})).j.logs[0].prescribed.name==='For A','an edit changed an old result');
  // ending access, moving phones, expired codes
  const i2=(await rpc(c1,'create_invite',{client:ca})).j;ok((await rpc(X,'claim_invite',{code:i2})).ok);ok((await rpc(A,'my_program')).j===null,'old phone still in');ok(!(await rpc(A,'submit_log',{log:log()})).ok);
  await rpc(c1,'save_client',{item:{id:ca,name:'Fake A',status:'ended'}});ok((await rpc(X,'my_program')).j===null,'ended patient still in');ok((await raw('/rest/v1/program_versions?select=*',{method:'GET',tok:X})).j.length===0);
  const i3=(await rpc(c1,'create_invite',{client:cb})).j;s.sql(`update invites set expires_at=now()-interval '1 minute'`);ok(!(await rpc(A,'claim_invite',{code:i3})).ok,'expired code');ok(!s.sql('select code_hash from invites').includes(i3.replace(/-/g,'')));
  console.log('access ok:',n,'checks');}finally{s.down();}})().catch(e=>{console.error(e.message,e.stack.split('\n')[1]);process.exit(1);});
