/* ===== 01 çekirdek: yardımcılar, tooltip, tema, kontroller ===== */
function perfMark(n){try{performance.mark(n);}catch(e){}}
perfMark('strata-start');
const NS='http:'+'//www.w3.org/2000/svg';
const D=(function(){try{const v=JSON.parse(document.getElementById('data').textContent);return v&&typeof v==='object'?v:{};}catch(e){return {};}})();
const LANG=document.documentElement.getAttribute('lang')==='en'?'en':'tr';
const RM=!!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches);
const NF=(function(){try{return new Intl.NumberFormat(LANG==='tr'?'tr-TR':'en-US');}catch(e){return null;}})();
const T={tr:{},en:{}};
function L(k,tr,en){T.tr[k]=tr;T.en[k]=en;}
function t(k,r){let v=(T[LANG]||{})[k];if(v==null)v=T.tr[k];if(v==null)v=k;
  if(r)for(const n in r)v=v.split('{'+n+'}').join(r[n]);return v;}

function fill(e,a,kids){
  if(a)for(const k in a){const v=a[k];if(v==null||v===false)continue;
    if(k==='text')e.textContent=v;
    else if(k.slice(0,2)==='on')e.addEventListener(k.slice(2),v);
    else e.setAttribute(k,v===true?'':v);}
  (function add(list){if(!list)return;(Array.isArray(list)?list:[list]).forEach(c=>{if(c==null||c===false)return;
    if(Array.isArray(c))return add(c);e.appendChild(typeof c==='string'||typeof c==='number'?document.createTextNode(String(c)):c);});})(kids);
  return e;}
function h(tag,a,kids){return fill(document.createElement(tag),a,kids);}
function s(tag,a,kids){return fill(document.createElementNS(NS,tag),a,kids);}
function arr(x){return Array.isArray(x)?x:[];}
function num(x){x=Number(x);return isFinite(x)?x:0;}
function fmt(n){try{return NF?NF.format(num(n)):String(num(n));}catch(e){return String(n);}}
function fmt1(n,d){return num(n).toLocaleString(LANG==='tr'?'tr-TR':'en-US',{maximumFractionDigits:d==null?1:d,minimumFractionDigits:0});}
function day(d){return String(d==null?'':d).slice(0,10);}
function pct(x){x=num(x);return x<=1?x*100:x;}
function p100(x,d){return (num(x)*100).toFixed(d||0)+'%';}
function base(p){p=String(p);const i=p.lastIndexOf('/');return i<0?p:p.slice(i+1);}
function dirOf(p){p=String(p);const i=p.lastIndexOf('/');return i<0?'':p.slice(0,i);}
function trunc(x,n){x=String(x);return x.length>n?x.slice(0,Math.max(1,n-1))+'…':x;}
function clamp(x,a,b){return Math.max(a,Math.min(b,x));}
function lerp(a,b,f){return a+(b-a)*f;}
function smooth(f){return f*f*(3-2*f);}
function $(id){return document.getElementById(id);}
function clear(e){while(e.firstChild)e.removeChild(e.firstChild);}
function empty(box,msg){box.appendChild(h('div',{class:'empty',role:'status',text:msg||t('empty')}));}
function shortNum(n){n=num(n);const a=Math.abs(n);return a>=1e6?fmt1(n/1e6)+'M':a>=1e3?fmt1(n/1e3)+'k':fmt(Math.round(n));}
function mix(stops,x){x=clamp(x,0,1);const n=stops.length-1,i=Math.min(n-1,Math.floor(x*n)),f=x*n-i,a=stops[i],b=stops[i+1];
  return [0,1,2].map(k=>Math.round(a[k]+(b[k]-a[k])*f));}
function rgb(c){return 'rgb('+c.join(',')+')';}
function lum(c){return (0.299*c[0]+0.587*c[1]+0.114*c[2])/255;}
function hex2rgb(x){x=x.replace('#','');return [0,2,4].map(i=>parseInt(x.substr(i,2),16));}
const ROCK=[[61,45,40],[110,74,56],[169,116,74],[212,170,108],[236,217,168]];   // koyu kaya -> açık kum
const HEAT=[[236,217,168],[212,150,80],[181,68,27],[110,29,18]];
function inkOn(c){return lum(c)>.58?'#2a2018':'#ffffff';}

/* ---------- tooltip ---------- */
const tip=$('tip');
function showTip(ev,title,rows){clear(tip);
  if(title)tip.appendChild(h('strong',{text:title}));
  arr(rows).forEach(r=>{tip.appendChild(h('div',{class:'tr'},[r[2]?h('i',{style:'background:'+r[2]}):null,h('span',{text:r[0]}),h('b',{text:r[1]})]));});
  tip.hidden=false;moveTip(ev);}
function moveTip(ev){const w=tip.offsetWidth,hh=tip.offsetHeight;let x=ev.clientX+14,y=ev.clientY+14;
  if(x+w>innerWidth-8)x=ev.clientX-w-14;if(y+hh>innerHeight-8)y=ev.clientY-hh-14;
  tip.style.left=Math.max(4,x)+'px';tip.style.top=Math.max(4,y)+'px';}
function hideTip(){tip.hidden=true;}
function anchorEv(el){const r=el.getBoundingClientRect();return {clientX:r.left+r.width/2,clientY:r.top+r.height/2};}
/* bir SVG öğesine tooltip + klavye odağı bağlar */
function tipOn(el,title,rowsFn){const show=ev=>showTip(ev,title,typeof rowsFn==='function'?rowsFn():rowsFn);
  el.addEventListener('pointermove',show);el.addEventListener('pointerleave',hideTip);
  el.addEventListener('focus',()=>show(anchorEv(el)));el.addEventListener('blur',hideTip);}
window.addEventListener('scroll',hideTip,{passive:true});

/* ---------- statik metinler ---------- */
function applyStatic(root){
  (root||document).querySelectorAll('[data-i]').forEach(e=>{e.textContent=t(e.getAttribute('data-i'));});
  (root||document).querySelectorAll('[data-ia]').forEach(e=>{e.setAttribute('aria-label',t(e.getAttribute('data-ia')));});}

/* ---------- tema ---------- */
const root=document.documentElement,themeBtn=$('themeBtn');
function curTheme(){const a=root.getAttribute('data-theme');if(a)return a;return (window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches)?'dark':'light';}
function themeLabel(){themeBtn.textContent=curTheme()==='dark'?'☾ '+t('theme_dark'):'☀ '+t('theme_light');}
function toggleTheme(){const n=curTheme()==='dark'?'light':'dark';root.setAttribute('data-theme',n);try{localStorage.setItem('strata-theme',n);}catch(e){}themeLabel();}
try{const st=localStorage.getItem('strata-theme');if(st==='dark'||st==='light')root.setAttribute('data-theme',st);}catch(e){}
themeBtn.addEventListener('click',toggleTheme);

/* ---------- küçük UI parçaları ---------- */
function seg(opts,val,onChange,label){
  const el=h('div',{class:'seg',role:'group','aria-label':label||null});
  const btns=opts.map(o=>{const b=h('button',{type:'button','aria-pressed':String(o.v===val),text:o.label,disabled:o.disabled?'':null,onclick:()=>set(o.v,true)});el.appendChild(b);return b;});
  function set(v,fire){val=v;opts.forEach((o,i)=>btns[i].setAttribute('aria-pressed',String(o.v===v)));if(fire&&onChange)onChange(v);}
  return {el,set,get:()=>val};}
function selectBox(opts,val,onChange,label){
  const el=h('select',{'aria-label':label||null,onchange:()=>onChange&&onChange(el.value)},opts.map(o=>h('option',{value:o.v,text:o.label})));
  el.value=val;return el;}

/* sıralanabilir / sayfalı / aranabilir tablo (DOM'da en fazla PAGE satır) */
const PAGE=100;
function makeTable(cols,rows,o){
  o=o||{};const st={k:null,dir:1,q:'',page:0,rows:rows||[]};
  const box=h('div'),tw=h('div',{class:'tw'}),note=h('div',{class:'note','aria-live':'polite'}),pager=h('div',{class:'pager'});
  const inp=h('input',{type:'search',placeholder:t('search'),'aria-label':t('search_aria')+(o.label?': '+o.label:'')});
  if(o.search)box.appendChild(h('div',{class:'tools'},[inp,o.toolsExtra||null]));
  box.appendChild(tw);box.appendChild(pager);box.appendChild(note);
  function view(){const q=st.q.toLowerCase();let rs=st.rows;
    if(q&&o.search)rs=rs.filter(r=>o.search.some(k=>String(r[k]==null?'':r[k]).toLowerCase().indexOf(q)>=0));
    if(st.k){const col=cols.filter(c=>c.key===st.k)[0];
      rs=rs.slice().sort((a,c)=>{const x=col.sort?col.sort(a):a[col.key],y=col.sort?col.sort(c):c[col.key];
        if(typeof x==='number'&&typeof y==='number')return (x-y)*st.dir;return String(x).localeCompare(String(y))*st.dir;});}
    return rs;}
  function draw(){clear(tw);clear(pager);const rs=view(),pages=Math.max(1,Math.ceil(rs.length/PAGE));st.page=clamp(st.page,0,pages-1);
    const tr=h('tr');cols.forEach(c=>{const on=st.k===c.key;
      tr.appendChild(h('th',{scope:'col',class:c.num?'num':'','aria-sort':on?(st.dir>0?'ascending':'descending'):'none'},[h('button',{type:'button',onclick:()=>{if(st.k===c.key)st.dir=-st.dir;else{st.k=c.key;st.dir=c.num?-1:1;}st.page=0;draw();}},[c.label,on?(st.dir>0?' ▲':' ▼'):' ↕'])]));});
    const tb=h('tbody');
    rs.slice(st.page*PAGE,(st.page+1)*PAGE).forEach(r=>{const row=h('tr',o.onRow?{class:'clk',onclick:ev=>{if(ev.target.closest('button,a,select,input'))return;o.onRow(r);}}:null);
      cols.forEach(c=>{let cell;
        if(c.file&&o.onRow){cell=h('button',{type:'button',class:'lnk',text:String(r[c.key]==null?'':r[c.key]),onclick:()=>o.onRow(r)});}
        else cell=c.render?c.render(r):String(r[c.key]==null?'':r[c.key]);
        row.appendChild(h('td',{class:(c.num?'num ':'')+(c.cls||'')},[cell]));});tb.appendChild(row);});
    tw.appendChild(h('table',null,[o.caption?h('caption',{class:'sr-only',text:o.caption}):null,h('thead',null,[tr]),tb]));
    if(!rs.length)tw.appendChild(h('div',{class:'empty',role:'status',text:t('nomatch')}));
    if(rs.length>PAGE){
      pager.appendChild(h('span',{text:fmt(st.page*PAGE+1)+'–'+fmt(Math.min(rs.length,(st.page+1)*PAGE))+' / '+fmt(rs.length)}));
      pager.appendChild(h('button',{type:'button',class:'btn',text:'‹ '+t('prev'),disabled:st.page===0?'':null,onclick:()=>{st.page--;draw();}}));
      pager.appendChild(h('button',{type:'button',class:'btn',text:t('next')+' ›',disabled:st.page>=pages-1?'':null,onclick:()=>{st.page++;draw();}}));}
    note.textContent='';}
  inp.addEventListener('input',()=>{st.q=inp.value;st.page=0;draw();});draw();
  return {el:box,setRows(r){st.rows=r||[];st.page=0;draw();},input:inp};}

/* grafiklerin ekran okuyucu için gizli veri tablosu karşılığı */
function srTable(caption,headers,rows,max){
  const tb=h('tbody');rows.slice(0,max||60).forEach(r=>tb.appendChild(h('tr',null,r.map(c=>h('td',{text:String(c)})))));
  return h('table',{class:'sr-only'},[h('caption',{text:caption}),h('thead',null,[h('tr',null,headers.map(x=>h('th',{scope:'col',text:x})))]),tb]);}

/* küçük çizgi grafik (sparkline) */
function spark(vals,o){o=o||{};vals=vals.map(num);const W=o.w||200,H=o.h||48,pad=o.pad==null?4:o.pad;
  const svg=s('svg',{viewBox:'0 0 '+W+' '+H,class:'spark',role:'img','aria-label':o.label||t('trend'),preserveAspectRatio:'none'});
  if(!vals.length){return svg;}
  let mn=o.min!=null?o.min:Math.min.apply(null,vals),mx=o.max!=null?o.max:Math.max.apply(null,vals);if(mx===mn){mx=mn+1;mn=Math.max(0,mn-1);}
  const n=vals.length,X=i=>n===1?W/2:pad+(W-2*pad)*i/(n-1),Y=v=>H-pad-(H-2*pad)*(v-mn)/(mx-mn);
  const pts=vals.map((v,i)=>[X(i),Y(v)]);
  const line='M'+pts.map(p=>p[0].toFixed(1)+' '+p[1].toFixed(1)).join('L');
  const col=o.color||'var(--accent)';
  if(o.area!==false&&n>1)svg.appendChild(s('path',{d:line+'L'+pts[n-1][0].toFixed(1)+' '+(H-pad)+'L'+pts[0][0].toFixed(1)+' '+(H-pad)+'Z',fill:col,'fill-opacity':.16}));
  svg.appendChild(s('path',{d:line,fill:'none',stroke:col,'stroke-width':o.sw||2,'stroke-linejoin':'round','stroke-linecap':'round','vector-effect':'non-scaling-stroke'}));
  svg.appendChild(s('circle',{cx:pts[n-1][0],cy:pts[n-1][1],r:3,fill:col}));
  return svg;}

/* squarified treemap */
function squarify(items,x,y,w,hh){
  const total=items.reduce((a,i)=>a+i.v,0)||1,k=w*hh/total;items.forEach(i=>{i.a=i.v*k;});
  const out=[];let rest=items.slice(),rx=x,ry=y,rw=w,rh=hh;
  function worst(row,side){let sum=0,mx=0,mn=Infinity;row.forEach(i=>{sum+=i.a;if(i.a>mx)mx=i.a;if(i.a<mn)mn=i.a;});const s2=side*side;return Math.max(s2*mx/(sum*sum),sum*sum/(s2*mn));}
  while(rest.length){const side=Math.min(rw,rh),row=[rest.shift()];
    while(rest.length&&worst(row.concat([rest[0]]),side)<=worst(row,side))row.push(rest.shift());
    const sum=row.reduce((a,i)=>a+i.a,0);
    if(rw>=rh){const cw=sum/rh;let cy=ry;row.forEach(i=>{const ih=i.a/cw;out.push({d:i.d,x:rx,y:cy,w:cw,h:ih});cy+=ih;});rx+=cw;rw-=cw;}
    else{const rhh=sum/rw;let cx=rx;row.forEach(i=>{const iw2=i.a/rhh;out.push({d:i.d,x:cx,y:ry,w:iw2,h:rhh});cx+=iw2;});ry+=rhh;rh-=rhh;}}
  return out;}

function gradBar(stops){return 'linear-gradient(90deg,'+[0,.33,.66,1].map(x=>rgb(mix(stops,x))).join(',')+')';}
function chipEl(txt,cls){return h('span',{class:'chip'+(cls?' '+cls:''),text:txt});}
function dotEl(c){return h('i',{class:'dot',style:'background:'+c});}
