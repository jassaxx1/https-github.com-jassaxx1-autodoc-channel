const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const [,,name,k,n]=process.argv,T=JSON.parse(fs.readFileSync(`t_${name}.json`)),F=Math.round(T.dur*30);fs.mkdirSync(`f_${name}`,{recursive:true});
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://127.0.0.1:8123/page.html');await p.waitForFunction('window.ready',null,{timeout:90000});await p.evaluate(([a,t])=>load(a,t),[name,T]);
for(let i=+k;i<F;i+=+n){const f=`f_${name}/${String(i).padStart(5,'0')}.jpg`;if(fs.existsSync(f))continue;const d=await p.evaluate(t=>frame(t,.95),i/30);fs.writeFileSync(f+'.p',Buffer.from(d.split(',')[1],'base64'));fs.renameSync(f+'.p',f)}
await b.close();console.log('done',name,k)})()
