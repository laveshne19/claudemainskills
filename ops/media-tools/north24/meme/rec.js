const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const out=process.argv[2];fs.mkdirSync(out+'/fr',{recursive:true});const b=await chromium.launch();
let p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:1});await p.goto('file://'+__dirname+'/poster.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:out+'/poster.png'});
p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});await p.goto('file://'+__dirname+'/meme.html');await p.evaluate(()=>document.fonts.ready);
const total=await p.evaluate(()=>window.TOTAL);for(let f=0;f<Math.ceil(total*30);f++){await p.evaluate(t=>window.setT(t),f/30);await p.screenshot({path:`${out}/fr/${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:93});}
await b.close();})();
