const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const [,,name,k,n]=process.argv,T=JSON.parse(fs.readFileSync(`t_${name}.json`)),WD=T.long,FPS=WD?24:30,F=Math.round(T.dur*FPS);fs.mkdirSync(`f_${name}`,{recursive:true});
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:WD?{width:1920,height:1080}:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://127.0.0.1:8123/page.html'+(WD?'?w=1920&h=1080':''));await p.waitForFunction('window.ready',null,{timeout:90000});await p.evaluate(([a,t])=>load(a,t),[name,T]);
for(let i=+k;i<F;i+=+n){const f=`f_${name}/${String(i).padStart(5,'0')}.jpg`;if(fs.existsSync(f))continue;const d=await p.evaluate(t=>frame(t,.95),i/FPS);fs.writeFileSync(f+'.p',Buffer.from(d.split(',')[1],'base64'));fs.renameSync(f+'.p',f)}
await b.close();console.log('done',name,k)})()
