const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const [,,name,tfile,out,...ts]=process.argv;const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('console',m=>console.log(m.text().slice(0,600)));p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://127.0.0.1:8123/page.html');await p.waitForFunction('window.ready',null,{timeout:60000});
await p.evaluate(([n,t])=>load(n,t),[name,JSON.parse(fs.readFileSync(tfile))]);
for(const t of ts){const s=Date.now();const d=await p.evaluate(t=>frame(t),+t);fs.writeFileSync(`${out}_${t}.jpg`,Buffer.from(d.split(',')[1],'base64'));console.log(t,Date.now()-s,'ms')}
await b.close()})()
