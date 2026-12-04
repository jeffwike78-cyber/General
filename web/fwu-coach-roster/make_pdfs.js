// Renders print/<team>.html to print/FWU-<TEAM>-QR-sheet.pdf (letter) and copies it to site/<team>/FWU-<TEAM>-roster.pdf
// (the file the Email button attaches). Run after build.py.
const {chromium}=require('playwright');const path=require('path');
// node make_pdfs.js [--config config-girls.json]
const ci=process.argv.indexOf('--config');const CFG=JSON.parse(require('fs').readFileSync(path.join(__dirname,ci>-1?process.argv[ci+1]:'config.json')));
const PR=CFG.print_dir||'print',ST=CFG.site_dir||'site';
(async()=>{const b=await chromium.launch();const p=await b.newPage();
 const keys=require('fs').readdirSync(path.join(__dirname,PR)).filter(f=>f.endsWith('.html')).map(f=>f.slice(0,-5));
 for(const k of keys){await p.goto('file://'+path.join(__dirname,PR,k+'.html'));await p.waitForTimeout(800);
  await p.pdf({path:path.join(__dirname,PR,`FWU-${k.toUpperCase()}-QR-sheet.pdf`),format:'Letter',printBackground:true,margin:{top:0,bottom:0,left:0,right:0}});require('fs').mkdirSync(path.join(__dirname,ST,k),{recursive:true});require('fs').copyFileSync(path.join(__dirname,PR,`FWU-${k.toUpperCase()}-QR-sheet.pdf`),path.join(__dirname,ST,k,`FWU-${k.toUpperCase()}-roster.pdf`));console.log('pdf',k)}
 await b.close()})();
