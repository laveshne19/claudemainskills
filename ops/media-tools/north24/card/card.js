// node card.js spec.json out_prefix  -> out_prefix.jpg (1080x1350) and out_prefix_story.jpg (1080x1920)
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const esc=s=>String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
(async()=>{const spec=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const out=process.argv[3];
const tpl=fs.readFileSync(path.join(__dirname,'card.html'),'utf8');const b=await chromium.launch();
for(const [h,suf] of [[1350,''],[1920,'_story']]){
 const html=tpl.replace(/HEIGHT/g,h).replace('TAG',esc(spec.tag)).replace('HEADLINE',esc(spec.headline)).replace('SUBLINE',esc(spec.sub)).replace('DATELINE',esc(spec.dateline));
 const f=path.join(__dirname,`_run${suf}.html`);fs.writeFileSync(f,html);
 const p=await b.newPage({viewport:{width:1080,height:h},deviceScaleFactor:1});await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(150);
 await p.screenshot({path:`${out}${suf}.jpg`,type:'jpeg',quality:94});await p.close();}
await b.close();console.log('saved',out+'.jpg',out+'_story.jpg');})();
