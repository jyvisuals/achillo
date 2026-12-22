// Builds coach/dist. COACH_URL and COACH_KEY (the public anon key) name the server.
const fs=require('fs'),path=require('path');const D=path.join(__dirname,'dist');fs.mkdirSync(D,{recursive:true});
const url=(process.env.COACH_URL||'http://localhost:54321').replace(/\/$/,''),key=process.env.COACH_KEY||'';
if(/service_role/.test(Buffer.from((key.split('.')[1]||''),'base64').toString()))throw new Error('That is the secret service key. Use the public anon key.');
for(const f of ['index.html','app.js'])fs.copyFileSync(path.join(__dirname,f),path.join(D,f));
for(const f of ['program.js','api.js'])fs.copyFileSync(path.join(__dirname,'../shared',f),path.join(D,f));
fs.writeFileSync(path.join(D,'config.js'),'window.COACH='+JSON.stringify({url,key})+';\n');console.log('coach/dist built for '+url);
