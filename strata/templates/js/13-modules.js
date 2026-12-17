/* ===== 13 modüller: drill-down treemap, renk modları, modül-arası coupling ===== */
let modNav=null;                       // {go(path)} — bölüm çizilince dolar
let pendingModule=null;
function goModule(path){pendingModule=path;goSection('modules');if(modNav&&pendingModule!=null){modNav.go(pendingModule);pendingModule=null;}}
defSection('modules',function(b){
  const R=D.modules;if(!R||typeof R!=='object'||!arr(R.children).length&&!num(R.lines))return empty(b);
  const MI=modIndex();let cur=R,mode='hotspot',selLeaf=null;
  const maxAge=Math.max.apply(null,Array.from(MI.map.values()).map(n=>num(n.age_median_days)).concat([1]));
  const crumbs=h('nav',{class:'crumbs','aria-label':t('breadcrumb')}),stage=h('div'),side=h('div',{class:'stack'});
  const modes=seg([{v:'hotspot',label:t('m_hotspot')},{v:'owner',label:t('m_owner')},{v:'age',label:t('m_age')},{v:'bus',label:t('m_bus')}],mode,v=>{mode=v;draw(false);},t('color_mode'));
  b.appendChild(h('div',{class:'bar-tools'},[modes.el,h('span',{class:'note',style:'margin:0',text:t('drill_hint')})]));
  b.appendChild(crumbs);b.appendChild(h('div',{class:'split'},[h('div',{class:'card'},[stage]),side]));
  function colorOf(n){
    if(mode==='owner')return hex2rgb(ownerColor(n.owner));
    if(mode==='age')return mix(ROCK.slice().reverse(),1-num(n.age_median_days)/maxAge);   // yeni=açık, eski=koyu
    if(mode==='bus'){const bf=num(n.bus_factor);return bf<=0?[154,144,130]:bf===1?[179,38,30]:bf===2?[201,151,28]:[47,125,75];}
    return mix(HEAT,Math.sqrt(clamp(num(n.hotspot_score)/100,0,1)));}
  function legend(){const lg=h('div',{class:'legend'});
    if(mode==='hotspot'){lg.appendChild(h('span',{text:t('low')}));lg.appendChild(h('span',{class:'grad',style:'background:'+gradBar(HEAT)+';display:inline-block;width:160px;margin:0'}));lg.appendChild(h('span',{text:t('high')}));}
    else if(mode==='age'){lg.appendChild(h('span',{text:t('new')}));lg.appendChild(h('span',{class:'grad',style:'background:'+gradBar(ROCK.slice().reverse())+';display:inline-block;width:160px;margin:0'}));lg.appendChild(h('span',{text:t('old')}));}
    else if(mode==='bus'){[['bus1','rgb(179,38,30)'],['bus2','rgb(201,151,28)'],['bus3','rgb(47,125,75)']].forEach(x=>lg.appendChild(h('span',null,[h('i',{style:'background:'+x[1]}),t(x[0])])));}
    else{ownerLegend().slice(0,10).forEach(o=>lg.appendChild(h('span',null,[h('i',{style:'background:'+o.c}),trunc(o.n,18)])));lg.appendChild(h('span',null,[h('i',{style:'background:'+OTHER_COL}),t('other')]));}
    return lg;}
  function chain(n){const c=[];while(n){c.unshift(n);n=MI.par.get(n);}return c;}
  function drawCrumbs(){clear(crumbs);const c=chain(cur);
    c.forEach((n,i)=>{if(i)crumbs.appendChild(h('i',{text:'›','aria-hidden':'true'}));
      const nm=i===0?(((D.meta||{}).repo_name)||'/'):base(n.path||n.name||'');
      if(i===c.length-1)crumbs.appendChild(h('span',{class:'cur','aria-current':'location',text:nm}));
      else crumbs.appendChild(h('button',{type:'button',text:nm,onclick:()=>go(n.path==null?'':n.path)}));});
    if(c.length>1)crumbs.appendChild(h('button',{type:'button',class:'btn',style:'margin-left:8px',text:'↑ '+t('up'),onclick:()=>go(c[c.length-2].path||'')}));}
  function go(path,animate){const n=MI.map.get(String(path==null?'':path));if(!n)return;cur=n;selLeaf=null;draw(animate!==false);}
  function cellsFor(n){const kids=arr(n.children).filter(c=>num(c.lines)>0);let used=kids.reduce((a,c)=>a+num(c.lines),0);const items=kids.map(c=>({v:num(c.lines),d:c}));
    const own=num(n.lines)-used;if(own>0&&kids.length)items.push({v:own,d:{own:true,name:t('own_files'),path:n.path,lines:own,files:Math.max(0,num(n.files)-kids.reduce((a,c)=>a+num(c.files),0))}});
    if(!items.length&&num(n.lines)>0)items.push({v:num(n.lines),d:n});
    return items.sort((a,c)=>c.v-a.v);}
  function draw(animate){clear(stage);hideTip();drawCrumbs();
    const items=cellsFor(cur),W=800,H=440;
    if(!items.length){empty(stage);drawSide();return;}
    const svg=s('svg',{class:'ch tm wide',viewBox:'0 0 '+W+' '+H,role:'group','aria-label':t('modules_aria')});
    const gg=s('g',{class:animate?'in':''});svg.appendChild(gg);stage.appendChild(svg);
    const K=(svg.getBoundingClientRect().width||W)/W,FS=K<1?Math.ceil(11/K*10)/10:0;   // K<1: küçük ekran; etiket ≥11px görünür
    squarify(items,0,0,W,H).forEach(r=>{const n=r.d,own=!!n.own,canDrill=!own&&arr(n.children).length>0,c=own?[154,144,130]:colorOf(n);
      const rect=s('rect',{class:'cell'+(canDrill?'':' nodrill')+(selLeaf===n?' sel':''),x:r.x,y:r.y,width:Math.max(0,r.w),height:Math.max(0,r.h),rx:5,fill:rgb(c),tabindex:0,role:'button',
        'aria-label':(n.name||n.path)+', '+fmt(n.lines)+' '+t('lines')+(canDrill?', '+t('drill_in'):'')});
      tipOn(rect,String(n.path||n.name||'/'),()=>own?[[t('lines_c'),fmt(n.lines)],[t('files_c'),fmt(n.files)]]:[[t('lines_c'),fmt(n.lines)],[t('files_c'),fmt(n.files)],[t('churn'),fmt(n.churn)],[t('owner'),String(n.owner==null?'—':n.owner)+' ('+p100(n.owner_share)+')'],[t('busfactor'),fmt(n.bus_factor)],[t('hotspot'),num(n.hotspot_score).toFixed(1)],[t('median'),fmt(n.age_median_days)]]);
      const act=()=>{if(canDrill)go(n.path);else if(!own){selLeaf=n;draw(false);}};
      rect.addEventListener('click',act);rect.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();act();}});
      gg.appendChild(rect);
      const fz=FS||12,two=r.h>(FS?fz*2.9:34);
      if(r.w>60&&r.h>34&&r.w*K>=48&&r.h*K>=22){const ink=inkOn(c),st=FS?'font-size:'+fz+'px;':'';
        gg.appendChild(s('text',{class:'nm',x:r.x+8,y:r.y+fz*1.5,style:st+'fill:'+ink,text:trunc((own?n.name:(n.name||base(n.path))),Math.floor((r.w-10)/(fz*.6)))+(canDrill?' ›':'')}));
        if(two)gg.appendChild(s('text',{x:r.x+8,y:r.y+fz*2.75,style:st+'fill:'+ink+';opacity:.85',text:shortNum(n.lines)+' '+t('lines')}));}});
    stage.appendChild(legend());
    stage.appendChild(srTable(t('modules_aria'),[t('module'),t('lines_c'),t('files_c'),t('owner'),t('busfactor')],items.map(i=>[i.d.path||i.d.name,i.d.lines,i.d.files,i.d.owner==null?'—':i.d.owner,i.d.bus_factor==null?'—':i.d.bus_factor])));
    drawSide();}
  function topFiles(path){idx();const pre=path?path+'/':'';const rows=[];
    const seen=new Set();IDX.hot.forEach((d,p)=>{if(!pre||p.indexOf(pre)===0){rows.push({p:p,v:scoreOf(d),l:t('score')});seen.add(p);}});
    if(rows.length<5)IDX.own.forEach((d,p)=>{if((!pre||p.indexOf(pre)===0)&&!seen.has(p)){rows.push({p:p,v:0,l:''});seen.add(p);}});
    return rows.sort((a,c)=>c.v-a.v).slice(0,8);}
  function drawSide(){clear(side);const n=selLeaf||cur,isRoot=!n.path;
    const dl=h('dl',{class:'kv'});[[t('files_c'),fmt(n.files)],[t('lines_c'),fmt(n.lines)],[t('churn'),fmt(n.churn)],[t('commits_c'),fmt(n.commits)],[t('authors_c'),fmt(n.authors)],
      [t('owner'),h('span',null,[dotEl(ownerColor(n.owner)),String(n.owner==null?'—':n.owner)+' ('+p100(n.owner_share)+')'])],[t('busfactor'),fmt(n.bus_factor)],[t('hotspot'),num(n.hotspot_score).toFixed(1)],[t('median'),fmt(n.age_median_days)]]
      .forEach(p=>{dl.appendChild(h('dt',{text:p[0]}));dl.appendChild(h('dd',null,[p[1]]));});
    side.appendChild(h('div',{class:'card detail'},[h('h3',{text:isRoot?(((D.meta||{}).repo_name)||'/'):String(n.path)}),dl]));
    const tf=topFiles(n.path||'');
    if(tf.length)side.appendChild(h('div',{class:'card'},[h('h3',{text:t('top_files')}),h('ul',{class:'flist'},tf.map(x=>h('li',null,[h('button',{type:'button',onclick:()=>openFile(x.p)},[h('span',{class:'fp',text:x.p}),h('span',{class:'fv',text:x.l?x.v.toFixed(1):''})])])))]));
    const cc=couplingCircle();if(cc)side.appendChild(cc);}
  /* modül-arası coupling küçük çemberi */
  function couplingCircle(){const MC=arr(D.module_coupling).filter(c=>c&&c.a!=null&&c.b!=null&&c.a!==c.b);if(!MC.length)return null;
    const wt={};MC.forEach(c=>{wt[c.a]=(wt[c.a]||0)+num(c.together);wt[c.b]=(wt[c.b]||0)+num(c.together);});
    const names=Object.keys(wt).sort((a,c)=>wt[c]-wt[a]).slice(0,10);names.sort();const ix={};names.forEach((n,i)=>{ix[n]=i;});
    const W=300,Hh=260,cx=W/2,cy=Hh/2,Rr=82,pos=names.map((n,i)=>{const a=-Math.PI/2+2*Math.PI*i/names.length;return {n:n,a:a,x:cx+Rr*Math.cos(a),y:cy+Rr*Math.sin(a)};});
    const links=MC.filter(c=>ix[c.a]!=null&&ix[c.b]!=null),mt=Math.max.apply(null,links.map(c=>num(c.together)).concat([1]));
    const svg=s('svg',{class:'ch',viewBox:'-60 0 '+(W+120)+' '+Hh,role:'group','aria-label':t('mcoup_aria')});
    const arcs=links.map(c=>{const p=pos[ix[c.a]],q=pos[ix[c.b]];
      const el=s('path',{class:'arc',d:'M'+p.x.toFixed(1)+' '+p.y.toFixed(1)+' Q'+cx+' '+cy+' '+q.x.toFixed(1)+' '+q.y.toFixed(1),'stroke-width':(1+7*num(c.together)/mt).toFixed(2),opacity:(0.25+0.6*clamp(num(c.confidence),0,1)).toFixed(2),tabindex:0,role:'img','aria-label':c.a+' ↔ '+c.b+', '+c.together});
      tipOn(el,c.a+' ↔ '+c.b,[[t('together'),fmt(c.together)],[t('confidence'),pct(c.confidence).toFixed(0)+'%']]);svg.appendChild(el);return {el:el,c:c};});
    const nodes=pos.map(p=>{const right=Math.cos(p.a)>=0.1,mid=Math.abs(Math.cos(p.a))<0.1,has=MI.map.has(p.n);
      const g=s('g',{class:'node',tabindex:0,role:'button','aria-label':p.n+(has?' — '+t('drill_in'):'')});
      g.appendChild(s('circle',{cx:p.x,cy:p.y,r:4+Math.min(5,3*Math.sqrt(wt[p.n]/Math.max(...Object.values(wt))))}));
      g.appendChild(s('text',{x:p.x+(mid?0:(right?9:-9)),y:p.y+(Math.sin(p.a)<-.9?-9:(Math.sin(p.a)>.9?18:4)),'text-anchor':mid?'middle':(right?'start':'end'),style:'font-size:11px',text:trunc(p.n||'/',16)}));
      g.appendChild(s('title',{text:p.n}));
      const foc=f=>{arcs.forEach(a=>a.el.classList.toggle('dim',f!=null&&a.c.a!==f&&a.c.b!==f));};
      g.addEventListener('pointerenter',()=>foc(p.n));g.addEventListener('pointerleave',()=>foc(null));g.addEventListener('focus',()=>foc(p.n));g.addEventListener('blur',()=>foc(null));
      const act=()=>{if(has)go(p.n);};g.addEventListener('click',act);g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();act();}});
      svg.appendChild(g);return g;});
    return h('div',{class:'card'},[h('h3',{text:t('mcoup_h')}),svg,h('p',{class:'note',text:t('mcoup_note')}),
      srTable(t('mcoup_aria'),['A','B',t('together'),t('confidence')],MC.slice().sort((a,c)=>num(c.together)-num(a.together)).map(c=>[c.a,c.b,c.together,pct(c.confidence).toFixed(0)+'%']),30)]);}
  modNav={go:p=>go(p,true)};
  draw(false);
  if(pendingModule!=null){go(pendingModule,false);pendingModule=null;}
});
