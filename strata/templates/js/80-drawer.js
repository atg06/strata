/* ===== 80 dosya detay çekmecesi ===== */
const drawer=$('drawer'),scrim=$('scrim');
let drawerPath=null,drawerHist=[],drawerOpener=null;
function humanAge(days){days=num(days);if(days<60)return fmt(Math.round(days))+' '+t('days_u');const m=days/30.44;if(m<24)return fmt1(m,0)+' '+t('months_u');return fmt1(days/365.25,1)+' '+t('years_u');}
function openFile(path,opts){
  path=String(path);opts=opts||{};
  if(drawer.hidden){drawerOpener=document.activeElement;drawerHist=[];}
  if(drawerPath&&drawerPath!==path&&!opts.back)drawerHist.push(drawerPath);
  drawerPath=path;state.file=path;
  renderDrawer(path);drawer.hidden=false;
  if(matchMedia('(max-width:760px)').matches)scrim.hidden=false;
  const cb=drawer.querySelector('.btn.close');if(cb&&!opts.noFocus)cb.focus();
  syncHash();hideTip();}
function closeDrawer(){if(drawer.hidden)return;drawer.hidden=true;scrim.hidden=true;drawerPath=null;drawerHist=[];state.file=null;syncHash();
  const o=drawerOpener;drawerOpener=null;if(o&&o.focus&&document.contains(o)){try{o.focus({preventScroll:true});}catch(e){}}}
scrim.addEventListener('click',closeDrawer);
function dsec(title,kids){return h('section',{class:'dsec',style:'margin:0'},[h('h4',{text:title})].concat(kids));}
function renderDrawer(path){
  const r=fileRecord(path),hot=r.hot,cx=r.cx,df=r.def,ab=r.ab,fos=r.fos,own=r.own,last=r.series[r.series.length-1];
  clear(drawer);
  const lines=hot?hot.lines:last?last.lines:fos?fos.lines:ab?ab.lines:null;
  const head=h('div',{class:'dr-head'},[
    drawerHist.length?h('button',{type:'button',class:'btn','aria-label':t('back'),text:'←',onclick:()=>{const p=drawerHist.pop();openFile(p,{back:true});}}):null,
    h('h3',{id:'drawerTitle',text:path}),
    h('button',{type:'button',class:'btn','aria-label':t('copy_link'),title:t('copy_link'),text:'⧉',onclick:ev=>{copyLink(path,ev.currentTarget);}}),
    h('button',{type:'button',class:'btn close','aria-label':t('close')+' (Esc)',text:'✕',onclick:closeDrawer})]);
  const body=h('div',{class:'dr-body'});drawer.appendChild(head);drawer.appendChild(body);
  /* rozetler */
  const chips=h('div',{class:'chips'},[chipEl(kindLabel(r.kind),'k-'+r.kind)]);
  if(ab)chips.appendChild(chipEl(t('abandoned_file'),'bad'));
  if(fos)chips.appendChild(chipEl(t('fossil_file'),'warn'));
  if(own&&ownerDeparted(own.owner)===true&&!ab)chips.appendChild(chipEl(t('owner_gone'),'warn'));
  if(df&&num(df.risk)>=70)chips.appendChild(chipEl(t('risky'),'bad'));
  body.appendChild(chips);
  if(!r.known)body.appendChild(h('div',{class:'empty',text:t('no_file_data')}));
  /* ölçümler */
  const m=[];
  if(lines!=null)m.push([fmt(lines),t('lines_c')]);
  if(hot){m.push([fmt(hot.churn),t('churn')]);m.push([fmt(hot.commits),t('commits_c')]);m.push([fmt(hot.authors),t('authors_c')]);m.push([num(hot.score).toFixed(1),t('score_v2')]);if(hot.score_v1!=null)m.push([num(hot.score_v1).toFixed(1),t('score_v1')]);}
  if(cx||(hot&&hot.complexity!=null)){const tot=cx?cx.total:hot.complexity,mean=cx?cx.mean:hot.complexity_mean;m.push([fmt(Math.round(num(tot))),t('cx_total')]);if(mean!=null)m.push([num(mean).toFixed(2),t('cx_mean')]);if(cx&&cx.max!=null)m.push([fmt1(cx.max,1),t('cx_max')]);}
  if(m.length)body.appendChild(dsec(t('metrics'),[h('div',{class:'dr-grid'},m.map(x=>h('div',{class:'mini'},[h('b',{text:x[0]}),h('span',{text:x[1]})])))]));
  /* trendler */
  const trends=[];
  if(r.series.length>1)trends.push([t('tr_lines'),spark(r.series.map(x=>x.lines),{w:360,h:54,label:t('tr_lines')}),day(r.series[0].date)+' → '+day(last.date)+' · '+fmt(r.series[0].lines)+' → '+fmt(last.lines)]);
  if(r.cxTrend.length>1){const v=r.cxTrend.map(p=>num(p.total)),up=v[v.length-1]>v[0];trends.push([t('tr_cx'),spark(v,{w:360,h:54,color:up?'var(--bad)':'var(--good)',label:t('tr_cx')}),day(r.cxTrend[0].date)+' → '+day(r.cxTrend[r.cxTrend.length-1].date)+' · '+fmt(Math.round(v[0]))+' → '+fmt(Math.round(v[v.length-1]))]);}
  if(trends.length)body.appendChild(dsec(t('trends'),trends.map(x=>h('div',{style:'margin-bottom:8px'},[h('div',{class:'note',style:'margin:0 0 2px',text:x[0]}),x[1],h('div',{class:'note',style:'margin:2px 0 0',text:x[2]})]))));
  /* sahip */
  if(own||r.series.length){const kids=[];
    if(own){const sh=clamp(pct(own.share),0,100);
      kids.push(h('div',{style:'display:flex;align-items:center;gap:8px;margin-bottom:6px'},[dotEl(ownerColor(own.owner)),h('b',{text:String(own.owner==null?'—':own.owner)}),
        ownerDeparted(own.owner)===true?chipEl(t('st_gone'),'warn'):(ownerDeparted(own.owner)===false?chipEl(t('st_active'),'good'):null),
        h('button',{type:'button',class:'lnk',style:'margin-left:auto;font-size:13px',text:t('author_map')+' →',onclick:()=>selectAuthor(own.owner,true)})]));
      kids.push(h('div',{class:'sharebar',role:'img','aria-label':t('owner')+' '+sh.toFixed(0)+'%'},[h('i',{style:'width:'+sh+'%;background:'+ownerColor(own.owner)}),h('i',{style:'width:'+(100-sh)+'%;background:var(--line)'})]));
      kids.push(h('div',{class:'note',text:t('owner_share_note',{p:sh.toFixed(0),a:hot?fmt(hot.authors):'?'})}));}
    if(r.series.length>1){const cols=r.series;
      kids.push(h('div',{class:'note',style:'margin:10px 0 4px',text:t('owner_hist')}));
      kids.push(h('div',{class:'own-strip',role:'img','aria-label':t('owner_hist')},cols.map(x=>h('i',{style:'flex:1;background:'+ownerColor(x.owner),title:day(x.date)+' · '+x.owner}))));
      kids.push(h('div',{class:'note',style:'display:flex;justify-content:space-between;margin:2px 0 0'},[h('span',{text:day(cols[0].date)}),h('span',{text:day(cols[cols.length-1].date)})]));}
    body.appendChild(dsec(t('owner'),kids));}
  /* coupling */
  if(r.coup.length){const mx=Math.max.apply(null,r.coup.map(c=>c.together).concat([1]));
    body.appendChild(dsec(t('coupling'),r.coup.slice(0,8).map(c=>h('div',{class:'peer'},[h('button',{type:'button',class:'lnk',style:'font:13px var(--mono)',text:c.peer,onclick:()=>openFile(c.peer)}),h('span',{class:'note',style:'margin:0',text:fmt(c.together)+'× · '+pct(c.confidence).toFixed(0)+'%'}),
      h('span',{class:'mbar'},[h('i',{style:'width:'+(100*c.together/mx).toFixed(0)+'%'})])]))));}
  /* hata */
  if(df){const fr=num(df.fix_ratio);body.appendChild(dsec(t('fixes'),[h('dl',{class:'kv'},[h('dt',{text:t('fix_commits')}),h('dd',{text:fmt(df.fix_commits)+' / '+fmt(df.commits)}),h('dt',{text:t('fix_ratio')}),h('dd',{text:p100(fr)}),h('dt',{text:t('risk')}),h('dd',{text:num(df.risk).toFixed(1)})]),
    h('div',{class:'mbar',style:'margin-top:8px',role:'img','aria-label':p100(fr)},[h('i',{style:'width:'+clamp(fr*100,0,100)+'%'})])]));}
  /* yaş */
  if(fos)body.appendChild(dsec(t('age'),[h('dl',{class:'kv'},[h('dt',{text:t('oldest')}),h('dd',{text:day(fos.oldest_line_date)}),h('dt',{text:t('median')}),h('dd',{text:humanAge(fos.median_age_days)})])]));
  /* terk */
  if(ab)body.appendChild(dsec(t('abandoned_h'),[h('dl',{class:'kv'},[h('dt',{text:t('owner')}),h('dd',{text:String(ab.owner)}),h('dt',{text:t('last_touch')}),h('dd',{text:day(ab.last_touch)}),h('dt',{text:t('lines_c')}),h('dd',{text:fmt(ab.lines)})]),h('p',{class:'note',text:t('aband_adv')})]));
  /* modül */
  const mod=dirOf(path);if(modIndex().map.has(mod)||mod==='')body.appendChild(h('button',{type:'button',class:'btn',style:'align-self:flex-start',text:t('show_module')+': '+(mod||'/')+' →',onclick:()=>{closeDrawer();goModule(mod);}}));}
function copyLink(path,btn){const u=location.href.split('#')[0]+'#file='+encodeURIComponent(path).replace(/%2F/g,'/');
  const done=()=>{const o=btn.textContent;btn.textContent='✓';setTimeout(()=>{btn.textContent=o;},1200);};
  try{if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(done,()=>{});return;}}catch(e){}
  try{const ta=h('textarea',{style:'position:fixed;opacity:0'});ta.value=u;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();done();}catch(e){}}
