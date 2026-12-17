/* ===== 85 komut paleti (Ctrl/Cmd+K) ve kısayol yardımı ===== */
const pal=$('pal'),helpEl=$('help');
let palItems=null,palRes=[],palSel=0,palOpener=null,palInput,palList;
function fuzzy(q,text){
  const tx=text.toLowerCase(),sub=tx.indexOf(q);
  if(sub>=0){const bs=tx.lastIndexOf('/')+1;return {score:200-Math.min(80,sub)+(sub>=bs?25:0)+(sub===0||/[\/._\- ]/.test(tx[sub-1])?20:0)-tx.length*.05+((sub===bs&&(tx.length===sub+q.length||tx[sub+q.length]==='.'))?45:0),idx:Array.from({length:q.length},(_,i)=>sub+i)};}
  let ti=0,score=0,prev=-2;const idx=[];
  for(let qi=0;qi<q.length;qi++){const c=q[qi];let f=tx.indexOf(c,ti);if(f<0)return null;
    score+=1+(f===prev+1?6:0)+(f===0||/[\/._\- ]/.test(tx[f-1])?5:0)-Math.min(3,(f-ti)*.2);idx.push(f);prev=f;ti=f+1;}
  return {score:score-tx.length*.05,idx:idx};}
function palBuild(){if(palItems)return palItems;const items=[];
  SECS.forEach(sc=>{items.push({type:'section',tl:t('pt_section'),label:t('h_'+sc.id),extra:t('nav_'+sc.id),sub:'g '+(SECKEY[sc.id]||''),run:()=>goSection(sc.id)});});
  const an=new Set();[].concat(arr((D.knowledge||{}).authors).map(a=>a.name),arr((D.ownership||{}).authors).map(a=>a.name),Object.keys((D.knowledge||{}).knowledge_map||{})).forEach(n=>{if(n!=null&&n!==''&&!an.has(n)){an.add(n);items.push({type:'author',tl:t('pt_author'),label:String(n),sub:'',run:()=>selectAuthor(n,true)});}});
  modIndex().map.forEach((n,p)=>{if(p)items.push({type:'module',tl:t('pt_module'),label:p,sub:fmt(n.lines)+' '+t('lines'),run:()=>goModule(p)});});
  allFilePaths().forEach(p=>{items.push({type:'file',tl:t('pt_file'),label:p,sub:kindLabel(kindOf(p)),run:()=>openFile(p)});});
  palItems=items;return items;}
function palSearch(q){const items=palBuild();q=q.trim().toLowerCase();
  if(!q){const sec=items.filter(i=>i.type==='section'),hot=arr(D.hotspots).slice(0,6).map(d=>items.find(i=>i.type==='file'&&i.label===d.path)).filter(Boolean);return sec.concat(hot).map(i=>({it:i,idx:[]}));}
  const out=[];items.forEach(it=>{let m=fuzzy(q,it.label);if(it.extra){const m2=fuzzy(q,it.extra);if(m2&&(!m||m2.score>m.score))m={score:m2.score,idx:[]};}
    if(m){let sc=m.score+(it.type==='section'?12:0)+(it.type==='module'?4:0);out.push({it:it,idx:it.extra&&m.idx.length===0?[]:m.idx,score:sc});}});
  out.sort((a,c)=>c.score-a.score);return out.slice(0,50);}
function hiLabel(text,idx){if(!idx.length)return [document.createTextNode(text)];
  const set=new Set(idx),out=[];let run='',on=false;
  for(let i=0;i<text.length;i++){const m=set.has(i);if(m!==on&&run){out.push(on?h('mark',{text:run}):document.createTextNode(run));run='';}on=m;run+=text[i];}
  if(run)out.push(on?h('mark',{text:run}):document.createTextNode(run));return out;}
function palRender(){clear(palList);palRes.forEach((r,i)=>{
  const li=h('li',{role:'option',id:'pl-'+i,'aria-selected':String(i===palSel),onclick:()=>palRun(i),onpointermove:()=>{if(palSel!==i){palSel=i;palMark();}}},[h('span',{class:'ty',text:r.it.tl}),h('span',{class:'lb'},hiLabel(r.it.label,r.idx)),r.it.sub?h('span',{class:'sb',text:r.it.sub}):null]);palList.appendChild(li);});
  if(!palRes.length)palList.appendChild(h('li',{class:'empty',style:'cursor:default;justify-content:center',role:'presentation',text:t('nomatch')}));
  palMark();}
function palMark(){Array.from(palList.children).forEach((li,i)=>{if(li.classList.contains('empty'))return;const on=i===palSel;li.setAttribute('aria-selected',String(on));if(on&&li.scrollIntoView)li.scrollIntoView({block:'nearest'});});
  palInput.setAttribute('aria-activedescendant',palRes.length?'pl-'+palSel:'');}
function palRun(i){const r=palRes[i];if(!r)return;closePalette(true);r.it.run();}
function openPalette(pre){if(!pal.hidden)return;closeHelp();palOpener=document.activeElement;
  if(!palInput){palInput=h('input',{type:'text',role:'combobox','aria-expanded':'true','aria-controls':'plList','aria-autocomplete':'list',placeholder:t('pal_ph'),'aria-label':t('cmd_aria'),autocomplete:'off',spellcheck:'false'});
    palList=h('ul',{class:'pl',id:'plList',role:'listbox','aria-label':t('pal_results')});
    pal.appendChild(h('div',{class:'mbox',onclick:e=>e.stopPropagation()},[h('div',{class:'pi'},[h('span',{'aria-hidden':'true',text:'⌕'}),palInput,h('kbd',{text:'Esc'})]),palList,
      h('div',{class:'pf'},[h('span',null,[h('kbd',{text:'↑↓'}),' '+t('pal_nav')]),h('span',null,[h('kbd',{text:'Enter'}),' '+t('pal_go')]),h('span',null,[h('kbd',{text:'Esc'}),' '+t('close')])])]));
    pal.addEventListener('click',()=>closePalette());
    palInput.addEventListener('input',()=>{palRes=palSearch(palInput.value);palSel=0;palRender();});
    palInput.addEventListener('keydown',e=>{
      if(e.key==='ArrowDown'){e.preventDefault();palSel=Math.min(palRes.length-1,palSel+1);palMark();}
      else if(e.key==='ArrowUp'){e.preventDefault();palSel=Math.max(0,palSel-1);palMark();}
      else if(e.key==='Enter'){e.preventDefault();palRun(palSel);}
      else if(e.key==='Escape'){e.preventDefault();closePalette();}
      else if(e.key==='Tab'){e.preventDefault();}
      else if(e.key==='Home'&&e.ctrlKey){palSel=0;palMark();}});}
  pal.setAttribute('aria-label',t('cmd_aria'));pal.hidden=false;palInput.value=pre||'';palRes=palSearch(palInput.value);palSel=0;palRender();palInput.focus();}
function closePalette(noRestore){if(pal.hidden)return;pal.hidden=true;const o=palOpener;palOpener=null;if(!noRestore&&o&&o.focus&&document.contains(o)){try{o.focus({preventScroll:true});}catch(e){}}}
$('cmdBtn').addEventListener('click',()=>openPalette());

/* kısayol yardımı */
const SECKEY={health:'h',story:'s',layers:'l',eras:'e',timemachine:'t',modules:'m',erosion:'r',complexity:'c',faults:'f',bedrock:'b',knowledge:'k',defects:'d',fossils:'o',pulse:'p'};
let helpOpener=null,helpBuilt=false;
function openHelp(){if(!helpEl.hidden)return;closePalette(true);helpOpener=document.activeElement;
  if(!helpBuilt){helpBuilt=true;
    const rows=[[['Ctrl/⌘','K'],t('sc_palette')],[['/'],t('sc_search')],[['?'],t('sc_help')],[['Esc'],t('sc_close')],[['←','→'],t('sc_time')],[['Enter'],t('sc_open')]];
    const gk=Object.keys(SECKEY).map(id=>[['g',SECKEY[id]],t('h_'+id)]);
    function list(rs){return h('div',{class:'sk'},rs.map(r=>h('div',null,[h('span',{text:r[1]}),h('span',null,r[0].map((k,i)=>[i?' ':null,h('kbd',{text:k})]).reduce((a,b)=>a.concat(b),[]))])));}
    helpEl.appendChild(h('div',{class:'mbox',onclick:e=>e.stopPropagation()},[h('div',{class:'pi'},[h('h3',{style:'margin:0;flex:1;font:700 1.15rem var(--serif)',id:'helpTitle',text:t('help_h')}),h('button',{type:'button',class:'btn close','aria-label':t('close'),text:'✕',onclick:()=>closeHelp()})]),
      h('div',{class:'hb'},[list(rows),h('h3',{style:'margin:18px 0 8px;font:700 1rem var(--serif)',text:t('sc_goto')}),list(gk),h('p',{class:'note',text:t('help_note')})])]));
    helpEl.addEventListener('click',()=>closeHelp());helpEl.setAttribute('aria-labelledby','helpTitle');}
  helpEl.hidden=false;const c=helpEl.querySelector('.close');if(c)c.focus();}
function closeHelp(){if(helpEl.hidden)return;helpEl.hidden=true;const o=helpOpener;helpOpener=null;if(o&&o.focus&&document.contains(o)){try{o.focus({preventScroll:true});}catch(e){}}}
helpEl.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();closeHelp();}else if(e.key==='Tab'){e.preventDefault();const c=helpEl.querySelector('.close');if(c)c.focus();}});
$('helpBtn').addEventListener('click',()=>openHelp());
