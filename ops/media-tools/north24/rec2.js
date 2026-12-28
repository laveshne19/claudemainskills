const {chromium}=require('playwright');const fs=require('fs');const {execSync}=require('child_process');
(async()=>{const durs=[1,2,3,4,5,6].map(i=>+execSync(`ffprobe -v error -show_entries format=duration -of csv=p=0 h${i}.wav`).toString()+0.6);
fs.writeFileSync('v2_run.html',fs.readFileSync('v2.html','utf8').replace('DURS',JSON.stringify(durs)));fs.writeFileSync('durs2.json',JSON.stringify(durs));
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
await p.goto('file://'+process.cwd()+'/v2_run.html');await p.evaluate(()=>document.fonts.ready);
const total=await p.evaluate(()=>window.TOTAL);fs.mkdirSync('fr2',{recursive:true});const fps=25;
for(let f=0;f<Math.ceil(total*fps);f++){await p.evaluate(async t=>{window.setT(t);await window.setA(t)},f/fps);await p.screenshot({path:`fr2/${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:92});}
console.log('frames',Math.ceil(total*fps),'total',total);await b.close();})();
