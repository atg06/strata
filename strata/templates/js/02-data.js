/* ===== 02 veri indeksleri: tür, sahip renkleri, dosya dizini ===== */
/* K-019 ile aynı kurallar (strata/filekind.py); veride `kind` varsa o kullanılır */
const KINDS=['code','test','docs','config','other'];
const K_TESTDIR={test:1,tests:1,__tests__:1,spec:1,specs:1},K_DOCDIR={docs:1,doc:1,documentation:1};
const K_DOCEXT={'.md':1,'.rst':1,'.txt':1,'.adoc':1,'.markdown':1};
const K_CONFEXT={'.toml':1,'.yaml':1,'.yml':1,'.json':1,'.ini':1,'.cfg':1,'.conf':1,'.env':1,'.lock':1};
const K_CONFNAME={dockerfile:1,makefile:1,'.gitignore':1,'.gitattributes':1,'.editorconfig':1,'tox.ini':1,'setup.cfg':1,'manifest.in':1};
const K_CODEEXT=('.py .pyi .js .jsx .mjs .cjs .ts .tsx .go .rs .java .kt .kts .scala .c .h .cc .cpp .cxx .hpp .hh .cs .rb .php .swift .m .mm .lua .pl .r .sh .bash .zsh .ps1 .bat .sql .dart .ex .exs .erl .hs .clj .vue .svelte .html .htm .css .scss .sass .less .gd .zig .nim .jl .groovy .gradle .cmake').split(' ').reduce((a,x)=>{a[x]=1;return a;},{});
const kindCache=new Map();
function kindOf(path,item){
  if(item&&item.kind&&KINDS.indexOf(item.kind)>=0)return item.kind;
  path=String(path==null?'':path);let k=kindCache.get(path);if(k)return k;
  const parts=path.replace(/\\/g,'/').split('/').filter(Boolean);
  if(!parts.length)k='other';else{
    const name=parts[parts.length-1],low=name.toLowerCase(),dirs=parts.slice(0,-1).map(x=>x.toLowerCase()),dot=low.lastIndexOf('.'),ext=dot>0?low.slice(dot):(dot===0?'':'');
    if(dirs.some(d=>K_TESTDIR[d])||/(^test_.*\.py$|_test\.(py|go)$|\.(spec|test)\.(ts|tsx|js|jsx|mjs)$)/i.test(name))k='test';
    else if(dirs.indexOf('.github')>=0||dirs.indexOf('.gitlab')>=0||dirs.indexOf('.circleci')>=0)k='config';
    else if(dirs.some(d=>K_DOCDIR[d])||K_DOCEXT[ext]||/^(readme|changelog|changes|history|license|contributing|authors|notice)(\.|$)/i.test(name))k='docs';
    else if(K_CONFEXT[ext]||K_CONFNAME[low]||low.indexOf('dockerfile')===0)k='config';
    else if(K_CODEEXT[ext])k='code';else k='other';}
  kindCache.set(path,k);return k;}
function kindLabel(k){return t('kind_'+k);}

/* ---------- sahip renkleri: ilk 10 yazar tutarlı palet, geri kalanı "diğer" ---------- */
const OWNER_PAL=['#d9480f','#1c7c7d','#3b5bdb','#c99a1b','#ae3ec9','#2f9e44','#1971c2','#d6336c','#7c6f57','#8d5524'];
const OTHER_COL='#9a9082';
let OWN=null;
function ownerInit(){
  if(OWN)return OWN;const sc=new Map();const add=(n,v)=>{if(n==null||n==='')return;sc.set(n,(sc.get(n)||0)+v);};
  arr(D.timeline).forEach(sn=>{const f=(sn&&sn.files)||{};for(const p in f)add(f[p]&&f[p].owner,num(f[p]&&f[p].lines)||1);});
  if(!sc.size){arr((D.ownership||{}).authors).forEach(a=>add(a.name,num(a.share)*1e5+num(a.commits)));}
  if(!sc.size){arr((D.knowledge||{}).authors).forEach(a=>add(a.name,num(a.lines_owned)+1));}
  const names=Array.from(sc.keys()).sort((a,b)=>sc.get(b)-sc.get(a)||String(a).localeCompare(String(b)));
  OWN={rank:new Map(names.map((n,i)=>[n,i])),top:names.slice(0,10)};return OWN;}
function ownerColor(n){ownerInit();const i=OWN.rank.get(n);return i!=null&&i<10?OWNER_PAL[i]:OTHER_COL;}
function ownerRGB(n){return hex2rgb(ownerColor(n));}
function ownerLegend(names){ownerInit();const out=OWN.top.map(n=>({n:n,c:ownerColor(n)}));out.push({n:t('other'),c:OTHER_COL,other:true});return out;}

/* ---------- dizinler (tembel) ---------- */
const IDX={};let idxReady=false;
function mapBy(list,key){const m=new Map();arr(list).forEach(x=>{if(x&&x[key]!=null&&!m.has(x[key]))m.set(x[key],x);});return m;}
function idx(){
  if(idxReady)return IDX;idxReady=true;
  IDX.hot=mapBy(D.hotspots,'path');IDX.own=mapBy((D.ownership||{}).files,'path');IDX.fos=mapBy(D.fossils,'path');
  IDX.cx=mapBy((D.complexity||{}).files,'path');IDX.def=mapBy((D.defects||{}).files,'path');
  IDX.ab=mapBy((D.knowledge||{}).abandoned,'path');
  IDX.cxTr=new Map();arr((D.complexity||{}).trends).forEach(x=>{if(x&&x.path!=null)IDX.cxTr.set(x.path,arr(x.points));});
  IDX.auth=mapBy((D.knowledge||{}).authors,'name');
  IDX.coup=new Map();
  arr(D.coupling).forEach(c=>{if(!c||c.a==null||c.b==null)return;
    [[c.a,c.b],[c.b,c.a]].forEach(p=>{if(!IDX.coup.has(p[0]))IDX.coup.set(p[0],[]);IDX.coup.get(p[0]).push({peer:p[1],together:num(c.together),confidence:num(c.confidence)});});});
  IDX.tl=new Map();
  tl().forEach((sn,i)=>{const f=sn.files||{};for(const p in f){if(!IDX.tl.has(p))IDX.tl.set(p,[]);IDX.tl.get(p).push({i:i,date:day(sn.date),lines:num(f[p].lines),churn:num(f[p].churn),owner:f[p].owner});}});
  return IDX;}
let TLc=null;
function tl(){if(!TLc)TLc=arr(D.timeline).filter(x=>x&&x.date!=null&&x.files&&typeof x.files==='object').slice().sort((a,b)=>String(a.date)<String(b.date)?-1:1);return TLc;}
function allFilePaths(){idx();const set=new Set();
  ['hot','own','fos','cx','def','ab','tl'].forEach(k=>{IDX[k].forEach((v,p)=>set.add(p));});return Array.from(set);}
function ownerDeparted(name){idx();const a=IDX.auth.get(name);return a?a.active===false:null;}
function fileRecord(path){
  idx();const r={path:path,hot:IDX.hot.get(path),own:IDX.own.get(path),fos:IDX.fos.get(path),cx:IDX.cx.get(path),def:IDX.def.get(path),ab:IDX.ab.get(path),
    series:IDX.tl.get(path)||[],cxTrend:IDX.cxTr.get(path)||[],coup:(IDX.coup.get(path)||[]).slice().sort((a,b)=>b.together-a.together)};
  r.kind=kindOf(path,r.hot||r.cx||r.def||r.ab||r.own);
  r.known=!!(r.hot||r.own||r.fos||r.cx||r.def||r.ab||r.series.length||r.coup.length);
  return r;}

/* ---------- modül ağacı ---------- */
let MODc=null;
function modIndex(){
  if(MODc)return MODc;const map=new Map(),par=new Map();let n=0;
  (function walk(nd,p){if(!nd||typeof nd!=='object')return;n++;map.set(String(nd.path==null?'':nd.path),nd);if(p)par.set(nd,p);arr(nd.children).forEach(c=>walk(c,nd));})(D.modules,null);
  MODc={map:map,par:par,count:n};return MODc;}

/* ---------- bölüm kayıt defteri ---------- */
const SECS=[];
function defSection(id,render){SECS.push({id:id,render:render,done:false,el:null,box:null});}
