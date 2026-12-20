// Voci di «Investor / Fund» nella rete, divise per categoria. Esegue il codice vero di docs/networks.html: se la pagina
// cambia, i segnaposto qui sotto vanno rivisti. Sola lettura.
// Uso: node work/classificazioni/misura_rete.js [--da-db [FILE.json]]   (--da-db: categorie dal campo investor_category)
const fs=require('fs'),vm=require('vm'),arg=process.argv,daDb=arg.includes('--da-db');
const F=JSON.parse(require('child_process').execFileSync('python3',[__dirname+'/dati.py'],{maxBuffer:1e8})),R=F.radice+'/docs/';
const fileDb=daDb&&(arg[arg.indexOf('--da-db')+1]||'').endsWith('.json')?arg[arg.indexOf('--da-db')+1]:R+'data/database.json';
const html=fs.readFileSync(R+'networks.html','utf8'),a=html.indexOf('const CIRCLE_SIZE'),b=html.indexOf('// ── Cytoscape ──');
const g0=html.indexOf('function truncate('),g1=html.indexOf('function fmtEur(');
const c0=html.indexOf('// ── Data ──'),c1=html.indexOf('// ── Build elements');
const DB=JSON.parse(fs.readFileSync(fileDb));
const ctx={window:{},console,fetch:async()=>({json:async()=>DB})};vm.createContext(ctx);
const can={};for(const e of DB.entities){const h=e.history.filter(h=>h.action==='entity_retired').pop();if(h)can[e.id]=h.canonical}
vm.runInContext(fs.readFileSync(R+'web/countries.js','utf8'),ctx);
vm.runInContext('if(typeof MITL==="undefined")var MITL=window.MITL;function getCountry(e){return MITL.entityCountry(e)||""}\n'+html.slice(g0,g1)+html.slice(c0,c1)+html.slice(a,b)+'\nthis.load=loadData;this.build=buildElements;this.em=()=>entityMap;this.cc=()=>countryCounts',ctx);
const J={},nome=v=>v.toLowerCase().replace(/ /g,'_');
if(daDb){for(const e of DB.entities){const v=e.sources.infonodes?.investor_category;if(v&&!(e.id in can))J[e.id]=v}}
else{for(const x of F.investitori)if(x.type&&!(x.id in can))J[x.id]=nome(x.type);
 for(const x of F.investitori)if(x.type&&can[x.id]&&!J[can[x.id]])J[can[x.id]]=nome(x.type)}
ctx.load().then(()=>{const em=ctx.em();const go=c=>{const r=ctx.build(c,false,true),o={},db={};let ivn=0,esc=0;
 for(const el of r.elements){const d=el.data;if(!d.kind||!['investor','fund','public_fund','bank'].includes(d.type))continue;ivn++;const v=J[d.id]||'senza categoria';o[v]=(o[v]||0)+1;db[d.type]=(db[d.type]||0)+1}
 return [c,JSON.stringify(r.typeCounts),'voci',ivn,JSON.stringify(o),'tipo db',JSON.stringify(db)].join(' ')};
 for(const c of ['Italy','France','Germany','United Kingdom','United States','__all__'])console.log(go(c));
 const inv=Object.values(em).filter(e=>e.id.startsWith('IV-'));console.log('IV attive',inv.length,'con categoria',inv.filter(e=>J[e.id]).length);
 const rel=DB.relationships.filter(r=>r.type==='investment'&&em[r.source]&&em[r.target]);console.log('relazioni investment attive',rel.length,'con investitore classificato',rel.filter(r=>J[r.source]).length);
 console.log('classificati su scheda IN attiva',Object.keys(J).filter(i=>i.startsWith('IN-')).map(i=>i+' '+em[i].name+' '+J[i]).join('; '));
 console.log('tipo company fra le fonti investment',new Set(rel.map(r=>r.source).filter(i=>em[i].type==='company')).size);});
