/* ===== 15 bilgi kaybı ===== */
let knNav=null,pendingAuthor=null;
function selectAuthor(name,scroll){pendingAuthor=name;if(scroll!==false)goSection('knowledge');else renderSectionById('knowledge');
  if(knNav&&pendingAuthor!=null){knNav.select(pendingAuthor);pendingAuthor=null;}}
defSection('knowledge',function(b){
  const K=D.knowledge;if(!K||typeof K!=='object'||(!arr(K.authors).length&&!arr(K.abandoned).length&&K.abandoned_ratio==null))return empty(b);
  const AU=arr(K.authors).filter(a=>a&&a.name!=null),AB=arr(K.abandoned),IS=arr(K.knowledge_islands),KM=K.knowledge_map&&typeof K.knowledge_map==='object'?K.knowledge_map:{};
  const active=AU.filter(a=>a.active!==false).length,departed=AU.length-active,ratio=num(K.abandoned_ratio);
  /* --- üst şerit: halka + sayaçlar --- */
  const Rr=62,C=2*Math.PI*Rr,dn=s('svg',{viewBox:'0 0 160 160',role:'img','aria-label':t('aband_aria',{p:Math.round(ratio*100)})});
  dn.appendChild(s('circle',{cx:80,cy:80,r:Rr,fill:'none',stroke:'var(--good)','stroke-width':18,opacity:.55}));
  const arc=s('circle',{cx:80,cy:80,r:Rr,fill:'none',stroke:'var(--bad)','stroke-width':18,transform:'rotate(-90 80 80)','stroke-dasharray':(RM?clamp(ratio,0,1)*C:0).toFixed(1)+' '+C.toFixed(1),style:'transition:stroke-dasharray 1.1s var(--ease)'});dn.appendChild(arc);
  if(!RM)setTimeout(()=>{arc.style.strokeDasharray=(clamp(ratio,0,1)*C).toFixed(1)+' '+C.toFixed(1);},60);
  const donut=h('div',{class:'donut'},[dn,h('div',{class:'c'},[h('b',{text:p100(ratio)}),h('span',{text:t('abandoned')})])]);
  b.appendChild(h('div',{class:'card kn-top'},[donut,h('div',{class:'stat-row'},[
    h('div',{class:'mini'},[h('b',{text:fmt(active)}),h('span',{text:t('authors_active')})]),
    h('div',{class:'mini'},[h('b',{text:fmt(departed)}),h('span',{text:t('authors_gone')})]),
    h('div',{class:'mini'},[h('b',{text:fmt(AB.length)}),h('span',{text:t('aband_files')})]),
    h('div',{class:'mini'},[h('b',{text:fmt(IS.length)}),h('span',{text:t('islands')})])]),
    h('p',{class:'note',style:'flex-basis:100%;margin:0',text:t('aband_def')})]));
  /* --- yazar zaman çizelgesi --- */
  const tlCard=h('div',{class:'card'}),tlBox=h('div');let topN=25,selName=null;
  const rows=AU.filter(a=>a.first||a.last).slice().sort((a,c)=>num(c.lines_owned)-num(a.lines_owned)||String(a.name).localeCompare(String(c.name)));
  function drawTL(){clear(tlBox);const list=rows.slice(0,topN);if(!list.length)return empty(tlBox);
    const ts=[];list.forEach(a=>{ts.push(Date.parse(day(a.first)),Date.parse(day(a.last)));});const vt=ts.filter(isFinite);if(!vt.length)return empty(tlBox);
    const t0=Math.min.apply(null,vt);let t1=Math.max.apply(null,vt);if(t1===t0)t1=t0+864e5*30;
    const W=900,lw=170,rh=19,top=22,Hh=top+list.length*rh+8,X=ms=>lw+(W-lw-16)*(ms-t0)/(t1-t0);
    const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+Hh,role:'group','aria-label':t('atl_aria')});
    const y0=new Date(t0).getUTCFullYear(),y1=new Date(t1).getUTCFullYear(),stp=Math.max(1,Math.ceil((y1-y0)/8));
    for(let y=y0;y<=y1;y+=stp){const x=X(Date.UTC(y,0,1));if(x<lw-2)continue;svg.appendChild(s('line',{class:'ax',x1:x,x2:x,y1:top-4,y2:Hh-4,'stroke-opacity':.5}));svg.appendChild(s('text',{x:x,y:12,'text-anchor':'middle',text:String(y)}));}
    list.forEach((a,i)=>{const y=top+i*rh,xs=X(Date.parse(day(a.first))),xe=X(Date.parse(day(a.last))),act=a.active!==false,col=act?'var(--good)':'var(--accent2)';
      const g=s('g',{class:'arow'+(selName===a.name?' sel':''),tabindex:0,role:'button','aria-label':a.name+', '+day(a.first)+' → '+day(a.last)+', '+(act?t('st_active'):t('st_gone'))});
      g.appendChild(s('rect',{x:0,y:y,width:W,height:rh,fill:selName===a.name?'var(--surface2)':'transparent'}));
      g.appendChild(s('text',{class:'nm',x:lw-8,y:y+13,'text-anchor':'end',text:trunc(a.name,24)}));
      g.appendChild(s('rect',{class:'bar',x:(isFinite(xs)?xs:lw),y:y+4,width:Math.max(5,(isFinite(xe)?xe:lw)-(isFinite(xs)?xs:lw)),height:rh-8,rx:4,fill:col,'fill-opacity':act?.95:.75}));
      const bwid=xe-xs;
      if(bwid<16){}
      else if(act)g.appendChild(s('circle',{cx:xe-1,cy:y+rh/2,r:3,fill:'var(--bg)'}));
      else g.appendChild(s('path',{d:'M'+(xe-2)+' '+(y+5)+'l5 '+(rh-10)+'M'+(xe+3)+' '+(y+5)+'l-5 '+(rh-10),stroke:'var(--bg)','stroke-width':1.5,fill:'none'}));
      tipOn(g,String(a.name),[[t('first'),day(a.first)],[t('last'),day(a.last)],[t('status'),act?t('st_active'):t('st_gone')],[t('files_owned'),fmt(a.files_owned)],[t('lines_owned'),fmt(a.lines_owned)]]);
      g.addEventListener('click',()=>pick(a.name));g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick(a.name);}});
      svg.appendChild(g);});
    tlBox.appendChild(svg);
    tlBox.appendChild(h('div',{class:'legend'},[h('span',null,[h('i',{style:'background:var(--good)'}),t('st_active')]),h('span',null,[h('i',{style:'background:var(--accent2)'}),t('st_gone')+' (×)']),h('span',{text:t('atl_note')})]));
    tlBox.appendChild(srTable(t('atl_aria'),[t('author'),t('first'),t('last'),t('status'),t('lines_owned')],list.map(a=>[a.name,day(a.first),day(a.last),a.active!==false?t('st_active'):t('st_gone'),a.lines_owned])));}
  tlCard.appendChild(h('div',{class:'bar-tools'},[h('h3',{class:'h3',style:'margin:0;flex:1',text:t('atl_h')}),h('label',null,[t('show')+':',selectBox([{v:'25',label:'25'},{v:'50',label:'50'},{v:'100',label:'100'},{v:'250',label:'250'}],'25',v=>{topN=+v;drawTL();},t('show'))])]));
  tlCard.appendChild(tlBox);b.appendChild(tlCard);
  /* --- terk edilmiş dosyalar + adacıklar --- */
  if(AB.length){const rowsA=AB.map(a=>({path:a.path,owner:a.owner,lines:num(a.lines),last_touch:day(a.last_touch),kind:kindOf(a.path,a)}));
    let kd=rowsA.some(r=>r.kind==='code')?'code':'all';
    const ksel=selectBox(kindFilterOptions(AB,a=>a.path),kd,v=>{kd=v;tbl.setRows(rowsA.filter(r=>kd==='all'||r.kind===kd));},t('kind_filter'));
    const tbl=makeTable([{key:'path',label:t('path'),cls:'path',file:true},{key:'owner',label:t('owner'),render:r=>h('span',null,[dotEl(ownerColor(r.owner)),String(r.owner==null?'':r.owner)])},
      {key:'kind',label:t('kind'),render:r=>chipEl(kindLabel(r.kind))},{key:'lines',label:t('lines_c'),num:true,render:r=>fmt(r.lines),sort:r=>r.lines},{key:'last_touch',label:t('last_touch')}],rowsA.filter(r=>kd==='all'||r.kind===kd),
      {search:['path','owner'],label:t('aband_h'),onRow:r=>openFile(r.path),caption:t('aband_h'),toolsExtra:h('label',{style:'font-size:13px;color:var(--muted)'},[t('kind_filter')+': ',ksel])});
    b.appendChild(h('div',{class:'card'},[h('h3',{text:t('aband_h')}),h('p',{class:'note',style:'margin:0 0 8px',text:t('aband_help')}),tbl.el]));}
  if(IS.length)b.appendChild(h('div',{class:'card'},[h('h3',{text:t('islands_h')}),h('p',{class:'note',style:'margin:0 0 10px',text:t('islands_help')}),
    h('div',{class:'isl'},IS.map(i=>h('div',{class:'ic',style:'border-left-color:'+ownerColor(i.owner)},[
      h('b',{text:String(i.module||'/')}),h('span',null,[dotEl(ownerColor(i.owner)),String(i.owner==null?'—':i.owner)+' · '+p100(i.share)]),
      h('span',{class:'note',style:'margin:0',text:fmt(i.files)+' '+t('files')+' — '+t('onboard',{owner:i.owner==null?'—':i.owner})}),
      h('button',{type:'button',class:'lnk',text:t('show_module')+' →',onclick:()=>goModule(i.module==='/'?'':i.module)})])))]));
  /* --- yazar bilgi haritası --- */
  const names=Array.from(new Set(Object.keys(KM).concat(AU.slice(0,50).map(a=>a.name)))).sort((a,c)=>{const ia=AU.findIndex(x=>x.name===a),ic=AU.findIndex(x=>x.name===c);return (ia<0?1e9:ia)-(ic<0?1e9:ic);});
  if(names.length){const mapBox=h('div'),sel=selectBox(names.map(n=>({v:n,label:n})),names[0],v=>pick(v),t('pick_author'));
    function drawMap(name){clear(mapBox);const a=AU.filter(x=>x.name===name)[0],ms=arr(KM[name]).slice().sort((x,y)=>num(y.share)-num(x.share));
      mapBox.appendChild(h('div',{class:'stat-row',style:'margin-bottom:12px'},[
        h('div',{class:'mini'},[h('b',{text:a?day(a.first):'—'}),h('span',{text:t('first')})]),h('div',{class:'mini'},[h('b',{text:a?day(a.last):'—'}),h('span',{text:t('last')})]),
        h('div',{class:'mini'},[h('b',{text:a?fmt(a.files_owned):'—'}),h('span',{text:t('files_owned')})]),h('div',{class:'mini'},[h('b',{text:a?fmt(a.lines_owned):'—'}),h('span',{text:t('lines_owned')})]),
        h('div',{class:'mini'},[h('b',{text:a?(a.active!==false?t('st_active'):t('st_gone')):'—'}),h('span',{text:t('status')})])]));
      if(!ms.length)return mapBox.appendChild(h('div',{class:'empty',text:t('no_map')}));
      const mxs=Math.max.apply(null,ms.map(x=>num(x.share)).concat([.0001]));
      ms.forEach(x=>{mapBox.appendChild(h('div',{class:'bar'},[h('button',{type:'button',class:'n',text:String(x.module||'/'),title:t('show_module'),onclick:()=>goModule(x.module==='/'?'':x.module)}),
        h('span',{class:'t'},[h('i',{style:'width:'+(100*num(x.share)/mxs).toFixed(1)+'%;background:'+ownerColor(name)})]),h('span',{class:'v',text:p100(x.share,x.share<.1?1:0)})]));});
      mapBox.appendChild(srTable(t('map_h'),[t('module'),t('share')],ms.map(x=>[x.module,p100(x.share,1)])));}
    function pick(name){selName=name;sel.value=name;drawMap(name);drawTL();state.author=name;syncHash();}
    b.appendChild(h('div',{class:'card'},[h('div',{class:'bar-tools'},[h('h3',{class:'h3',style:'margin:0;flex:1',text:t('map_h')}),h('label',null,[t('author')+':',sel])]),h('p',{class:'note',style:'margin:0 0 10px',text:t('map_help')}),mapBox]));
    knNav={select:function(n){if(names.indexOf(n)<0){names.push(n);sel.appendChild(h('option',{value:n,text:n}));}pick(n);}};
    selName=names[0];sel.value=names[0];drawMap(names[0]);}
  drawTL();
  if(pendingAuthor!=null&&knNav){knNav.select(pendingAuthor);pendingAuthor=null;}
});
