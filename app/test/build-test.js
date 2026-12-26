const esbuild=require('esbuild'),path=require('path'),fs=require('fs');
esbuild.buildSync({entryPoints:[path.join(__dirname,'../src/native.js')],bundle:true,format:'iife',outfile:path.join(__dirname,'out/native.js'),
 alias:{'@capacitor/core':path.join(__dirname,'stubs/core.js'),'@capacitor/local-notifications':path.join(__dirname,'stubs/ln.js'),'@capacitor/app':path.join(__dirname,'stubs/app.js'),'@capacitor/haptics':path.join(__dirname,'stubs/haptics.js'),'@capacitor/share':path.join(__dirname,'stubs/share.js'),'@capacitor/filesystem':path.join(__dirname,'stubs/fs.js'),'@capacitor-community/keep-awake':path.join(__dirname,'stubs/keep.js')}});
fs.copyFileSync(path.join(__dirname,'../www/index.html'),path.join(__dirname,'out/index.html'));
{const H=path.join(__dirname,'../www/help');if(fs.existsSync(H)){fs.mkdirSync(path.join(__dirname,'out/help'),{recursive:true});for(const f of fs.readdirSync(H))fs.copyFileSync(path.join(H,f),path.join(__dirname,'out/help',f));}}
{const P=path.join(__dirname,'../www/pics'),O=path.join(__dirname,'out/pics');fs.rmSync(O,{recursive:true,force:true});if(fs.existsSync(P))fs.cpSync(P,O,{recursive:true});}
console.log('test bundle ok');
