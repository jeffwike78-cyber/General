// Reads public SportsRecruits team pages + athlete profiles (rendered text only) into players.json
const {chromium}=require('playwright');const fs=require('fs');
// Default: the club's SportsRecruits team pages. With --config <file>: only the profiles named in that
// config's TeamSnap roster ("sr" slug), written to its players_file.
const ci=process.argv.indexOf('--config');const CFG=ci>-1?JSON.parse(fs.readFileSync(process.argv[ci+1])):null;
const TEAMS=CFG?[]:['fw_united_mls_next_academy_1','fw_united_mls_next_academy_2','fw_united_mls_next_academy_3'];
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function parseProfile(t){
  const L=t.split('\n').map(s=>s.trim()).filter(Boolean);
  const get=lab=>{const i=L.indexOf(lab);return i>0?L[i-1]:''};
  const o={pos:'',grad:get('GRAD YR'),home:get('HOMETOWN'),ht:get('HEIGHT')||get('HT'),foot:get('DOMINANT FOOT'),clubNum:'',hs:'',hsNum:'',video:false};
  const ni=L.findIndex(s=>s==='Share');if(ni>1)o.pos=L[ni-1];
  const a=L.indexOf('TEAMS'),b=L.indexOf('STATS');
  if(a>-1&&b>a){const seg=L.slice(a+1,b);
    for(let i=0;i<seg.length;i++){if(seg[i]==='LOCATION'){const name=seg[i-2]||'';const num=/^\d{1,2}$/.test(seg[i+1]||'')?seg[i+1]:'';
      if(/United|FW /i.test(name)){o.clubNum=num}else if(/HS|High|School|Academy|Prep|Christian|Homeschool/i.test(name)&&!o.hs){o.hs=name;o.hsNum=num}}}}
  const v=L.indexOf('Videos');if(v>-1&&L[v+1]&&L[v+1]!=='About')o.video=true;
  return o}
(async()=>{
 const b=await chromium.launch({proxy:{server:process.env.HTTPS_PROXY}});
 const ctx=await b.newContext({userAgent:'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'});
 const roster=[];
 for(const t of TEAMS){const p=await ctx.newPage();await p.goto('https://my.sportsrecruits.com/organization/fort_wayne_united_fc/'+t,{waitUntil:'networkidle',timeout:60000});
  const rows=await p.$$eval('a[href*="/athlete/"]',as=>as.map(a=>({href:a.href.split('?')[0],text:a.innerText.trim()})).filter(x=>x.text));
  const seen=new Set();for(const r of rows){if(seen.has(r.href))continue;seen.add(r.href);const m=r.text.match(/^(.*?)(?:,\s*(\d{4}))?$/);roster.push({team:t,sr:r.href,name:m[1],grad:m[2]||''})}
  console.log(t,seen.size);await p.close();await sleep(1500)}
 if(CFG)for(const t of CFG.teams)for(const r of t.roster||[])if(r.sr)roster.push({team:t.key,sr:'https://my.sportsrecruits.com/athlete/'+r.sr,name:r.name,grad:''});
 const out=[];const q=[...roster];
 async function worker(){while(q.length){const r=q.shift();const p=await ctx.newPage();
   try{await p.goto(r.sr,{waitUntil:'networkidle',timeout:60000});
     const txt=await p.evaluate(()=>document.body.innerText);const img=await p.$eval('meta[property="og:image"]',m=>m.content).catch(()=>'');
     out.push({...r,...parseProfile(txt),grad:r.grad||parseProfile(txt).grad,photo:/soccerrecruits\/\d/.test(img)?img:''});
   }catch(e){out.push({...r,err:e.message.slice(0,80)})}
   await p.close();await sleep(1200)}}
 await Promise.all([worker(),worker(),worker()]);
 fs.writeFileSync(__dirname+'/data/'+(CFG&&CFG.players_file||'players.json'),JSON.stringify(out,null,1));
 console.log('profiles',out.length,'errors',out.filter(x=>x.err).length,'with club#',out.filter(x=>x.clubNum).length,'with ht',out.filter(x=>x.ht).length,'with HS',out.filter(x=>x.hs).length);
 await b.close()})();
