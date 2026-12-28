// node reel.js spec.json out.mp4   spec: {tag, headline, sub, dateline, big (optional, e.g. "252"), big_label}
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');const {execFileSync}=require('child_process');
(async()=>{const spec=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const out=process.argv[3];const dir=out+'.frames';fs.mkdirSync(dir,{recursive:true});
fs.writeFileSync(path.join(__dirname,'_reel.html'),fs.readFileSync(path.join(__dirname,'reel.html'),'utf8').replace('SPEC',JSON.stringify(spec)));
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});await p.goto('file://'+path.join(__dirname,'_reel.html'));await p.evaluate(()=>document.fonts.ready);
const total=await p.evaluate(()=>window.TOTAL),cuts=await p.evaluate(()=>window.CUTS);
for(let f=0;f<Math.ceil(total*30);f++){await p.evaluate(t=>window.setT(t),f/30);await p.screenshot({path:`${dir}/${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:93});}
await b.close();
execFileSync('python3',[path.join(__dirname,'bed.py'),String(total),cuts.join(','),out+'.wav']);
execFileSync('ffmpeg',['-v','error','-y','-framerate','30','-i',`${dir}/%05d.jpg`,'-i',out+'.wav','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out]);
fs.rmSync(dir,{recursive:true});fs.rmSync(out+'.wav');console.log('saved',out,total+'s');})();
