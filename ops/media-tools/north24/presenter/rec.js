const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const out=process.argv[2],total=parseFloat(process.argv[3]);fs.mkdirSync(out,{recursive:true});const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});await p.goto('file://'+path.join(__dirname,'_run.html'));await p.evaluate(()=>document.fonts.ready);
for(let f=0;f<Math.ceil(total*25);f++){await p.evaluate(t=>window.setT(t),f/25);await p.screenshot({path:`${out}/${String(f).padStart(5,'0')}.png`,omitBackground:true});}
await b.close();})();
