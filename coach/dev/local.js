/* A local Supabase core for testing: real Postgres, real Supabase Auth, real PostgREST, no account and no Docker.
   Needs Postgres 16 tools plus the free `auth` and `postgrest` release binaries (SUPA_BIN folder).
   With Docker you can use `npx supabase start` instead; the migration is the same. */
const {execFileSync,spawn}=require('child_process'),fs=require('fs'),path=require('path'),http=require('http'),crypto=require('crypto');
const BIN=process.env.SUPA_BIN||'/home/claude/supa',PG=process.env.PG_BIN||'/usr/lib/postgresql/16/bin';
const ROOT=path.join(__dirname,'../..');
const b64=x=>Buffer.from(x).toString('base64url');
const SECRET='local-only-secret-local-only-secret-1234';
const jwt=c=>{const h=b64('{"alg":"HS256","typ":"JWT"}')+'.'+b64(JSON.stringify(Object.assign({iss:'supabase',iat:1700000000,exp:2000000000},c)));return h+'.'+crypto.createHmac('sha256',SECRET).update(h).digest('base64url');};
const ANON=jwt({role:'anon'}),SERVICE=jwt({role:'service_role'});
const MIME={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.wasm':'application/wasm'};
async function up({port=54321,dir=fs.mkdtempSync('/tmp/achillo-pg-'),www={}}={}){
  const pgPort=port+1,authPort=port+2,restPort=port+3,kids=[];const root=process.getuid&&process.getuid()===0;
  const asPg=(cmd,args)=>root?execFileSync('runuser',['-u','postgres','--',cmd,...args],{stdio:'pipe'}):execFileSync(cmd,args,{stdio:'pipe'});
  if(root)execFileSync('chown',['postgres',dir]);
  asPg(PG+'/initdb',['-D',dir+'/d','-U','postgres','-A','trust']);
  asPg(PG+'/pg_ctl',['-D',dir+'/d','-o',`-p ${pgPort} -k ${dir} -c listen_addresses=127.0.0.1`,'-w','-l',dir+'/log','start']);
  const sql=(q,file)=>execFileSync('psql',['-h','127.0.0.1','-p',String(pgPort),'-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1','-qAt',...(file?['-f',file]:['-c',q])],{encoding:'utf8'}).trim();
  sql(`create role anon nologin noinherit; create role authenticated nologin noinherit; create role service_role nologin noinherit bypassrls;
    create role authenticator login noinherit password 'x'; grant anon,authenticated,service_role to authenticator;
    create role supabase_auth_admin login noinherit createrole password 'x'; create schema auth authorization supabase_auth_admin; create schema extensions;
    grant usage on schema extensions to anon,authenticated,service_role; alter role supabase_auth_admin set search_path='auth'; grant create on database postgres to supabase_auth_admin;
    grant usage on schema public to anon,authenticated,service_role;`);
  const run=(cmd,args,env,name)=>{const k=spawn(cmd,args,{env:Object.assign({},process.env,env),cwd:path.dirname(cmd)});const out=fs.createWriteStream(dir+'/'+name+'.log');k.stdout.pipe(out);k.stderr.pipe(out);kids.push(k);return k;};
  const authEnv={GOTRUE_DB_DRIVER:'postgres',DATABASE_URL:`postgres://supabase_auth_admin:x@127.0.0.1:${pgPort}/postgres`,GOTRUE_DB_DATABASE_URL:`postgres://supabase_auth_admin:x@127.0.0.1:${pgPort}/postgres`,GOTRUE_API_HOST:'127.0.0.1',PORT:String(authPort),GOTRUE_API_PORT:String(authPort),API_EXTERNAL_URL:`http://localhost:${port}/auth/v1`,GOTRUE_SITE_URL:`http://localhost:${port}`,
    GOTRUE_JWT_SECRET:SECRET,GOTRUE_JWT_EXP:'3600',GOTRUE_JWT_AUD:'authenticated',GOTRUE_JWT_DEFAULT_GROUP_NAME:'authenticated',GOTRUE_JWT_ADMIN_ROLES:'service_role',GOTRUE_EXTERNAL_EMAIL_ENABLED:'true',GOTRUE_MAILER_AUTOCONFIRM:'true',GOTRUE_EXTERNAL_ANONYMOUS_USERS_ENABLED:'true',GOTRUE_DISABLE_SIGNUP:'false',GOTRUE_RATE_LIMIT_ANONYMOUS_USERS:'1000',GOTRUE_LOG_LEVEL:'warn'};
  execFileSync(BIN+'/auth/auth',['migrate'],{env:Object.assign({},process.env,authEnv),cwd:BIN+'/auth',stdio:'pipe'});
  sql(`grant usage on schema auth to anon,authenticated,service_role;`);
  for(const f of fs.readdirSync(ROOT+'/supabase/migrations').sort())sql('',ROOT+'/supabase/migrations/'+f);
  run(BIN+'/auth/auth',['serve'],authEnv,'auth');
  fs.writeFileSync(dir+'/rest.conf',`db-uri="postgres://authenticator:x@127.0.0.1:${pgPort}/postgres"\ndb-schemas="public"\ndb-anon-role="anon"\njwt-secret="${SECRET}"\nserver-port=${restPort}\nserver-host="127.0.0.1"\n`);
  run(BIN+'/postgrest',[dir+'/rest.conf'],{},'rest');
  let offline=false;
  const srv=http.createServer((q,r)=>{const u=new URL(q.url,'http://x');const H={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'};
    if(q.method==='OPTIONS'){r.writeHead(204,H);return r.end();}
    const m=u.pathname.match(/^\/(auth|rest)\/v1(\/.*)$/);
    if(m){if(offline){return q.socket.destroy();}const hd=Object.assign({},q.headers);delete hd.host;delete hd.origin;
      const x=http.request({host:'127.0.0.1',port:m[1]==='auth'?authPort:restPort,path:m[2]+u.search,method:q.method,headers:hd},y=>{const h=Object.assign({},y.headers);Object.keys(h).forEach(k=>/^access-control/.test(k)&&delete h[k]);r.writeHead(y.statusCode,Object.assign(h,H));y.pipe(r);});
      x.on('error',()=>{r.writeHead(502,H);r.end();});q.pipe(x);return;}
    const [,base,...rest]=u.pathname.split('/');const d=www[base];if(!d){r.writeHead(404);return r.end('Try /'+Object.keys(www).join('/ or /')+'/');}
    let f=path.join(d,path.normalize('/'+rest.map(decodeURIComponent).join('/')));if(f.endsWith('/')||f===d)f=path.join(f,'index.html');
    fs.readFile(f,(e,t)=>{if(e){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':MIME[path.extname(f)]||'application/octet-stream','cache-control':'no-store'});r.end(t);});});
  await new Promise(k=>srv.listen(port,k));const url='http://localhost:'+port;
  for(let i=0;;i++){try{const a=await fetch(url+'/auth/v1/health'),b=await fetch(url+'/rest/v1/',{headers:{apikey:ANON}});if(a.ok&&b.status<500)break;}catch(e){}if(i>80)throw new Error('did not start, see '+dir);await new Promise(k=>setTimeout(k,250));}
  const coach=async(email,password,name)=>{const j=await(await fetch(url+'/auth/v1/signup',{method:'POST',headers:{'content-type':'application/json',apikey:ANON},body:JSON.stringify({email,password})})).json();sql(`insert into public.coaches values ('${j.user.id}','${name}')`);return j.user.id;};
  const down=()=>{kids.forEach(k=>k.kill());srv.close();srv.closeAllConnections&&srv.closeAllConnections();try{asPg(PG+'/pg_ctl',['-D',dir+'/d','-m','immediate','stop']);}catch(e){}};
  return {url,ANON,SERVICE,sql,coach,down,dir,offline:v=>{offline=v;}};}
module.exports={up};
