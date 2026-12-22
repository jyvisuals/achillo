/* Small Supabase client: sign in, stay signed in, call a function. No library needed.
   makeApi({url,key,store,storeKey}) ; CX_TRANSPORT replaces the network in the in-browser demo. */
(function(root){
function makeApi(o){const T=root.CX_TRANSPORT;let ses=null;try{ses=JSON.parse(o.store.getItem(o.storeKey)||'null');}catch(e){}
  const keep=s=>{ses=s;try{s?o.store.setItem(o.storeKey,JSON.stringify(s)):o.store.removeItem(o.storeKey);}catch(e){}};
  const err=(m,x)=>Object.assign(new Error(m),x);
  async function call(path,body,token){let r;const c=new AbortController(),t=setTimeout(()=>c.abort(),15000);
    try{r=await fetch(o.url+path,{method:'POST',signal:c.signal,headers:{'content-type':'application/json',apikey:o.key,authorization:'Bearer '+(token||o.key)},body:JSON.stringify(body||{})});}
    catch(e){throw err('No connection. Try again when you’re online.',{offline:true});}finally{clearTimeout(t);}
    const text=await r.text();let j=null;try{j=text?JSON.parse(text):null;}catch(e){}
    if(!r.ok)throw err((j&&(j.msg||j.message||j.error_description))||'Something went wrong ('+r.status+').',{status:r.status,code:j&&j.code,offline:r.status>=502});
    return j;}
  const take=j=>keep({access:j.access_token,refresh:j.refresh_token,exp:Date.now()+(j.expires_in||3600)*1000,user:j.user&&j.user.id});
  let turning=null;const refresh=()=>turning||(turning=call('/auth/v1/token?grant_type=refresh_token',{refresh_token:ses.refresh}).then(take,e=>{if(e.status===400||e.status===401||e.status===403)e.signedOut=true;throw e;}).finally(()=>{turning=null;}));
  return {get user(){return ses&&ses.user;},
    async signIn(email,password){if(T)return keep(await T.signIn(email,password));take(await call('/auth/v1/token?grant_type=password',{email,password}));},
    async signInAnon(){if(T)return keep(await T.signInAnon());take(await call('/auth/v1/signup',{}));},
    signOut(){const s=ses;keep(null);if(!T&&s)call('/auth/v1/logout?scope=local',{},s.access).catch(()=>{});},
    async rpc(name,args){if(!ses)throw err('Sign in first.',{signedOut:true});if(T)return T.rpc(ses.user,name,args||{});
      if(ses.exp-Date.now()<60000)await refresh();
      try{return await call('/rest/v1/rpc/'+name,args,ses.access);}catch(e){if(e.status!==401)throw e;await refresh();return call('/rest/v1/rpc/'+name,args,ses.access);}}};}
if(typeof module!=='undefined'&&module.exports)module.exports={makeApi};else root.makeApi=makeApi;
})(typeof window!=='undefined'?window:globalThis);
