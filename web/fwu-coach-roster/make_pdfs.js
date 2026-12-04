// Renders print/<team>.html to print/FWU-<TEAM>-QR-sheet.pdf (letter). Run after build.py.
const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
 const keys=require('fs').readdirSync(path.join(__dirname,'print')).filter(f=>f.endsWith('.html')).map(f=>f.slice(0,-5));
 for(const k of keys){await p.goto('file://'+path.join(__dirname,'print',k+'.html'));await p.waitForTimeout(800);
  await p.pdf({path:path.join(__dirname,'print',`FWU-${k.toUpperCase()}-QR-sheet.pdf`),format:'Letter',printBackground:true,margin:{top:0,bottom:0,left:0,right:0}});console.log('pdf',k)}
 await b.close()})();
