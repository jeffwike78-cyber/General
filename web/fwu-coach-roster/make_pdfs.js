// Renders print/<team>.html to print/FWU-<TEAM>-QR-sheet.pdf (letter). Run after build.py.
const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
 for(const k of ['u15','u16','u17','u19']){await p.goto('file://'+path.join(__dirname,'print',k+'.html'));await p.waitForTimeout(800);
  await p.pdf({path:path.join(__dirname,'print',`FWU-${k.toUpperCase()}-QR-sheet.pdf`),format:'Letter',printBackground:true,margin:{top:0,bottom:0,left:0,right:0}});console.log('pdf',k)}
 await b.close()})();
