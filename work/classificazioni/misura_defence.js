// Perimetro «defence tech» di Numeri chiave (Investimenti globali) con regole diverse. Esegue il codice vero della pagina,
// estratto da docs/key-figures.html: se la pagina cambia, i segnaposto qui sotto vanno rivisti. Sola lettura.
// Uso: node work/classificazioni/misura_defence.js [--da-db [FILE.json]] [--lotto USCITA.csv]
//   --da-db   legge i giudizi dal campo defence_tech del database (dopo l'import) e non dal CSV
//   --lotto   scrive le partecipate ancora da valutare
const fs=require('fs'),vm=require('vm'),arg=process.argv;
const fogli=JSON.parse(require('child_process').execFileSync('python3',[__dirname+'/dati.py'],{maxBuffer:1e8}));
const R=fogli.radice+'/docs/',daDb=arg.includes('--da-db');
const fileDb=daDb&&(arg[arg.indexOf('--da-db')+1]||'').endsWith('.json')?arg[arg.indexOf('--da-db')+1]:R+'data/database.json';
const html=fs.readFileSync(R+'key-figures.html','utf8');
const a=html.indexOf('const getCountry = e =>'), b=html.indexOf('function barChart(');
const DB=JSON.parse(fs.readFileSync(fileDb)), CR=JSON.parse(fs.readFileSync(R+'data/defence_criteria.json'));
const ctx={window:{},console}; ctx.MITL=undefined; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(R+'web/countries.js','utf8').replace(/^\s*const MITL/m,'var MITL'),ctx);
vm.runInContext('if(!this.MITL||typeof MITL==="undefined"){MITL=window.MITL}; var KF_SCOPE="defence";\n'+html.slice(a,b)+'\nthis.auto=isDefenceTech;this.compute=computeInvestmentRankings;this.setC=c=>{DEFENCE_CRITERIA=c};this.setF=f=>{isDefenceTech=f};this.setS=s=>{KF_SCOPE=s}',ctx);
ctx.setC(CR); const auto=ctx.auto;
const E=Object.fromEntries(DB.entities.map(e=>[e.id,e]));
const ret=e=>e.history.filter(h=>h.action==='entity_retired').pop();
// valore normalizzato, voce delle ritirate riportata sulla scheda attiva se questa non ha voce
const J={}; const norm=v=>{v=v.trim();return v==='NO'?'no':(v==='YES'||v==='.YES')?'yes':'unclear'};
if(daDb){for(const e of DB.entities){const v=e.sources.infonodes?.defence_tech; if(v&&!ret(e))J[e.id]=v}}
else{const righe=fogli.aziende.filter(x=>x.defence_tech.trim());   // cella vuota: non importata
 for(const x of righe) if(!ret(E[x.id])) J[x.id]=norm(x.defence_tech);
 for(const x of righe){const r=ret(E[x.id]); if(r&&!(r.canonical in J)) J[r.canonical]=norm(x.defence_tech);}}
const c={};Object.values(J).forEach(v=>c[v]=(c[v]||0)+1); console.log('giudizi su schede attive',Object.keys(J).length,c);
const live=r=>!ret(E[r.source])&&!ret(E[r.target]);
const edf=new Set(DB.relationships.filter(r=>r.type==='edf_participation'&&live(r)).map(r=>r.source));
const tgt=new Set(DB.relationships.filter(r=>r.type==='investment'&&live(r)).map(r=>r.target));
const comp=DB.entities.filter(e=>e.type==='company'&&!ret(e));
const tab={};for(const id in J){const k=J[id]+' | auto '+(auto(E[id],edf)?'sì':'no')+' | edf '+(edf.has(id)?'sì':'no')+' | partecipata '+(tgt.has(id)?'sì':'no');tab[k]=(tab[k]||0)+1} console.log(tab);
console.log('regola di oggi: company defence',comp.filter(e=>auto(e,edf)).length,'su',comp.length,'| partecipate',tgt.size, '| partecipate con giudizio',[...tgt].filter(i=>i in J).length);
const senza=[...tgt].filter(i=>E[i]&&auto(E[i],edf)&&!(i in J)); console.log('partecipate defence oggi senza giudizio',senza.length,senza.map(i=>i+' '+E[i].name).join('; '));
const why=id=>edf.has(id)?'EDF':E[id].sector==='Defence'?'sector':((E[id].sources.ishares||[]).some(x=>x.gics_code==='201010')?'GICS':(auto(E[id],edf)?'CB':'-'));
console.log('NO nel foglio, auto sì, partecipate:',Object.keys(J).filter(i=>J[i]==='no'&&auto(E[i],edf)&&tgt.has(i)).map(i=>i+' '+E[i].name+' ['+why(i)+']').join('; '));
console.log('NO nel foglio per motivo auto:',Object.keys(J).filter(i=>J[i]==='no').reduce((o,i)=>(o[why(i)]=(o[why(i)]||0)+1,o),{}));
console.log('YES nel foglio, auto no:',Object.keys(J).filter(i=>J[i]==='yes'&&!auto(E[i],edf)).map(i=>i+' '+E[i].name).join('; '));
console.log('non chiaro, partecipate:',Object.keys(J).filter(i=>J[i]==='unclear'&&tgt.has(i)).map(i=>i+' '+E[i].name).join('; '));
const top=Object.keys(J).filter(i=>J[i]==='no'&&edf.has(i)).sort((x,y)=>(E[y].sources.edf?.total_eu_contribution||0)-(E[x].sources.edf?.total_eu_contribution||0)); console.log('NO con fondi EDF maggiori:',top.slice(0,12).map(i=>i+' '+E[i].name+' '+((E[i].sources.edf?.total_eu_contribution||0)/1e6).toFixed(1)+'M').join('; '));
const S={
 'R0 oggi (regola automatica)':(e,s)=>auto(e,s),
 'R1 vince il giudizio, altrimenti regola di oggi (unclear -> regola)':(e,s)=>J[e.id]==='yes'?true:J[e.id]==='no'?false:auto(e,s),
 'R1b come R1, unclear fuori':(e,s)=>e.id in J?J[e.id]==='yes':auto(e,s),
 'R2 solo yes':(e,s)=>J[e.id]==='yes',
 'R3 regola di oggi più i yes':(e,s)=>J[e.id]==='yes'||auto(e,s)};
const f=l=>l.map(x=>x.name+' '+x.value).join(', ');
for(const [n,fn] of Object.entries(S)){ctx.setF(fn);const r=ctx.compute(DB);
 console.log('\n## '+n+'\n perimetro',r.scopeDefenceCount,'/',r.scopeTotalCount,'| tutte le company',comp.filter(e=>fn(e,edf)).length,'| doppio finanziamento',r.dualFundedTotal);
 for(const k of ['topInvestors','publicInvestors','mostBacked','investorCountries','dualFunded'])console.log('  '+k+': '+f(r[k]));}

const L=arg.indexOf('--lotto');
if(L>0){const q=s=>'"'+String(s).replace(/"/g,'""')+'"';
 // scelte leggendo nomi e descrizioni fra le partecipate che la regola di oggi non segnala (Tassotti, 2026-12-20)
 const scelte=['IN-1237','IN-1227','IN-1229','IN-1231','IN-1452','IN-1455','IN-1458','IN-1460','IN-1461','IN-1465'];
 const righe=[...senza.map(i=>[i,'1 segnalata dalla regola di oggi, mai valutata']),
  ...Object.keys(J).filter(i=>J[i]==='unclear'&&tgt.has(i)).map(i=>[i,'2 guardata, senza sì né no']),
  ...fogli.aziende.filter(x=>!x.defence_tech.trim()&&!(x.id in J)).map(x=>[x.id,'3 cella vuota, «yes» nella colonna accanto: confermare']),
  ...scelte.filter(i=>!(i in J)).map(i=>[i,'4 non segnalata dalla regola, scelta a mano'])];
 fs.writeFileSync(arg[L+1],'id,name,motivo,scheda,defence_tech,source\n'+righe.map(([i,m])=>[i,q(E[i].name),q(m),'https://mitl.infonodes.org/search.html?lang=en&organization='+i,'',''].join(',')).join('\n')+'\n');
 console.log('\nlotto:',righe.length,'righe | partecipate né segnalate né scelte:',[...tgt].filter(i=>!(i in J)&&!righe.some(r=>r[0]===i)).length);}
