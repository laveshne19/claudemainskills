const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const out=process.argv[2],total=+process.argv[3],one=process.argv[4];fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
await p.goto('file://'+__dirname+'/v3_run.html');await p.evaluate(()=>document.fonts.ready);
if(one){for(const t of one.split(',')){await p.evaluate(t=>window.setT(t),+t);await p.screenshot({path:`${out}/still_${t}.png`,omitBackground:true});}}
else{const fps=25;for(let f=0;f<Math.ceil(total*fps);f++){await p.evaluate(t=>window.setT(t),f/fps);await p.screenshot({path:`${out}/${String(f).padStart(5,'0')}.png`,omitBackground:true});}}
await b.close();})();
