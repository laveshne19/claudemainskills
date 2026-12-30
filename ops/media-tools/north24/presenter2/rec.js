// node rec.js page.html outdir seconds width height  -> transparent PNG frames at 25 fps
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const [html,out,total,w,h]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});const b=await chromium.launch();
const p=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:1});await p.goto('file://'+path.resolve(html));await p.evaluate(()=>document.fonts.ready);
for(let f=0;f<Math.ceil(parseFloat(total)*25);f++){await p.evaluate(t=>window.setT(t),f/25);await p.screenshot({path:`${out}/${String(f).padStart(5,'0')}.png`,omitBackground:true});}
await b.close();})();
