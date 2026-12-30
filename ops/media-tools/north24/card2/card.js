// Photo news card in the big-channel style: node card.js spec.json out_prefix -> out_prefix.jpg (1080x1350) and out_prefix_story.jpg (1080x1920)
// spec: {"photo": file path of the article's own licensed photo, "tag", "kicker" (yellow line), "headline" (white lines), "credit": "Photo: name, licence"}
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const esc=s=>String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
(async()=>{const spec=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const out=process.argv[3];
const tpl=fs.readFileSync(path.join(__dirname,'card.html'),'utf8');const b=await chromium.launch();
const n=(spec.kicker+spec.headline).length, ks=n>90?70:n>60?80:92, hs=Math.round(ks*0.86);
for(const [h,suf,top,bot,fb] of [[1350,'',44,96,40],[1920,'_story',150,420,360]]){
 const html=tpl.replace(/HEIGHT/g,h).replace(/TOP/g,top).replace('BOT',bot).replace('FB',fb).replace('KS',ks).replace('HS',hs).replace('PHOTO','file://'+path.resolve(spec.photo)).replace('TAG',esc(spec.tag)).replace('KICKER',esc(spec.kicker)).replace('HEADLINE',esc(spec.headline)).replace('CREDIT',esc(spec.credit));
 const f=path.join(__dirname,'_run.html');fs.writeFileSync(f,html);const p=await b.newPage({viewport:{width:1080,height:h},deviceScaleFactor:1});
 await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:out+suf+'.jpg',type:'jpeg',quality:93});await p.close();}
await b.close();console.log('saved',out+'.jpg',out+'_story.jpg');})();
