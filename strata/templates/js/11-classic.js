/* ===== 11 v1 bölümleri (geliştirilmiş): hikâye, katmanlar, çağlar, fay hatları, ana kaya, fosiller, nabız ===== */
defSection('story',function(b){const st=arr(D.story);if(!st.length)return empty(b);
  const w=h('div',{class:'story card'});st.forEach((x,i)=>{w.appendChild(h('p',{text:String(x),style:'animation-delay:'+(i*80)+'ms'}));});b.appendChild(w);});

defSection('layers',function(b){const Ly=D.layers||{},ser=arr(Ly.series),yrs=arr(Ly.years).map(String);
  if(!ser.length||!yrs.length)return empty(b);
  yrs.sort();const W=900,H=360,m={l:56,r:16,t:12,b:34},iw=W-m.l-m.r,ih=H-m.t-m.b;
  let pts=ser.map(p=>({d:day(p.date),x:Date.parse(day(p.date)),c:p.counts||{}})).filter(p=>isFinite(p.x));
  if(!pts.length)return empty(b);
  pts.sort((a,c)=>a.x-c.x);const one=pts.length===1;if(one)pts=[pts[0],pts[0]];
  const x0=pts[0].x,x1=pts[pts.length-1].x;
  const X=i=>one?m.l+iw*(0.15+0.7*i):m.l+iw*(x1===x0?0:(pts[i].x-x0)/(x1-x0));
  const totals=pts.map(p=>yrs.reduce((a,y)=>a+num(p.c[y]),0)),max=Math.max.apply(null,totals.concat([1]));
  const Y=v=>m.t+ih*(1-v/max);
  const col=yrs.map((y,i)=>yrs.length===1?ROCK[2]:mix(ROCK,i/(yrs.length-1)));
  const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+H,role:'img','aria-label':t('layers_aria')});
  for(let g=0;g<=4;g++){const v=max*g/4,yy=Y(v);
    svg.appendChild(s('line',{class:'ax',x1:m.l,x2:W-m.r,y1:yy,y2:yy}));
    svg.appendChild(s('text',{x:m.l-8,y:yy+4,'text-anchor':'end',text:fmt(Math.round(v))}));}
  const cum=pts.map(()=>0);
  yrs.forEach((y,k)=>{const top=[],bot=[];
    pts.forEach((p,i)=>{bot.push([X(i),Y(cum[i])]);cum[i]+=num(p.c[y]);top.push([X(i),Y(cum[i])]);});
    const d='M'+top.map(q=>q[0].toFixed(1)+' '+q[1].toFixed(1)).join('L')+'L'+bot.reverse().map(q=>q[0].toFixed(1)+' '+q[1].toFixed(1)).join('L')+'Z';
    svg.appendChild(s('path',{d:d,fill:rgb(col[k]),stroke:'var(--surface)','stroke-width':.8,'stroke-linejoin':'round'}));});
  const ticks=one?[0]:[0,Math.floor((pts.length-1)/2),pts.length-1];
  ticks.forEach((i,k)=>{svg.appendChild(s('text',{x:X(i),y:H-10,'text-anchor':one?'middle':(k===0?'start':(k===ticks.length-1?'end':'middle')),text:pts[i].d}));});
  const vl=s('line',{x1:0,x2:0,y1:m.t,y2:m.t+ih,stroke:'var(--ink)','stroke-width':1.5,visibility:'hidden'});svg.appendChild(vl);
  const ov=s('rect',{x:m.l,y:m.t,width:iw,height:ih,fill:'transparent',tabindex:0,role:'group','aria-label':t('layers_aria')});svg.appendChild(ov);
  function at(ev){const r=svg.getBoundingClientRect(),px=(ev.clientX-r.left)/r.width*W;let best=0,bd=1e9;
    pts.forEach((p,i)=>{const dd=Math.abs(X(i)-px);if(dd<bd){bd=dd;best=i;}});
    vl.setAttribute('x1',X(best));vl.setAttribute('x2',X(best));vl.setAttribute('visibility','visible');
    const rows=yrs.map((y,k)=>[y,fmt(num(pts[best].c[y])),rgb(col[k])]).reverse();
    rows.push([t('total'),fmt(totals[best])]);showTip(ev,pts[best].d,rows);}
  ov.addEventListener('pointermove',at);ov.addEventListener('pointerleave',()=>{vl.setAttribute('visibility','hidden');hideTip();});
  ov.addEventListener('focus',()=>at(anchorEv(ov)));ov.addEventListener('blur',hideTip);
  const card=h('div',{class:'card'},[svg]);b.appendChild(card);
  const lg=h('div',{class:'legend'});yrs.slice().reverse().forEach(y=>{lg.appendChild(h('span',null,[h('i',{style:'background:'+rgb(col[yrs.indexOf(y)])}),y]));});
  card.appendChild(lg);
  card.appendChild(srTable(t('layers_aria'),[t('date')].concat(yrs.slice(-6)),pts.map(p=>[p.d].concat(yrs.slice(-6).map(y=>num(p.c[y])))),40));});

defSection('eras',function(b){const E=arr(D.strata),Wk=arr(D.weekly);
  if(!E.length&&!Wk.length)return empty(b);
  const W=900,m={l:12,r:12},iw=W-m.l-m.r,sh=90,bh=54,H=sh+bh+46;
  let all=[];E.forEach(e=>{all.push(Date.parse(day(e.start)),Date.parse(day(e.end)));});Wk.forEach(w=>{all.push(Date.parse(day(w.week)));});
  all=all.filter(isFinite);if(!all.length)return empty(b);
  const a0=Math.min.apply(null,all);let a1=Math.max.apply(null,all);if(a1===a0)a1=a0+864e5*7;
  const X=ms=>m.l+iw*(ms-a0)/(a1-a0);
  const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+H,role:'img','aria-label':t('eras_aria')});
  if(Wk.length){const mx=Math.max.apply(null,Wk.map(w=>num(w.commits)).concat([1]));
    const pp=Wk.map(w=>[X(Date.parse(day(w.week))),sh-4-(sh-12)*num(w.commits)/mx]).filter(q=>isFinite(q[0]));
    if(pp.length){const d='M'+pp[0][0].toFixed(1)+' '+(sh-4)+'L'+pp.map(q=>q[0].toFixed(1)+' '+q[1].toFixed(1)).join('L')+'L'+pp[pp.length-1][0].toFixed(1)+' '+(sh-4)+'Z';
      svg.appendChild(s('path',{d:d,fill:'var(--accent)','fill-opacity':.28}));
      svg.appendChild(s('path',{d:'M'+pp.map(q=>q[0].toFixed(1)+' '+q[1].toFixed(1)).join('L'),fill:'none',stroke:'var(--accent)','stroke-width':1.6,'stroke-linejoin':'round'}));}
    svg.appendChild(s('text',{x:m.l,y:12,text:'max '+fmt(mx)+' / '+t('week')}));}
  svg.appendChild(s('line',{class:'ax',x1:m.l,x2:W-m.r,y1:sh,y2:sh}));
  E.forEach((e,i)=>{const xs=X(Date.parse(day(e.start))),xe=X(Date.parse(day(e.end)));if(!isFinite(xs)||!isFinite(xe))return;
    const w=Math.max(4,xe-xs),c=mix(ROCK,E.length===1?.5:1-i/(E.length-1));
    const g=s('g',{tabindex:0,role:'img','aria-label':String(e.name)+', '+day(e.start)+' → '+day(e.end)});
    g.appendChild(s('line',{x1:xs,x2:xs,y1:0,y2:sh+bh,stroke:'var(--line)','stroke-dasharray':'3 4'}));
    const r=s('rect',{x:xs,y:sh+8,width:w,height:bh-8,rx:8,fill:rgb(c),stroke:'var(--surface)','stroke-width':2});g.appendChild(r);
    if(w>60)g.appendChild(s('text',{x:xs+8,y:sh+8+(bh-8)/2+4,style:'fill:'+inkOn(c)+';font-weight:600',text:trunc(e.name,Math.floor(w/7))}));
    const rows=[[t('range_'),day(e.start)+' → '+day(e.end)],[t('commits_c'),fmt(e.commits)],[t('intensity'),num(e.intensity).toFixed(2)]];
    if(e.dominant_type)rows.push([t('dominant'),String(e.dominant_type)]);
    tipOn(g,String(e.name),rows);
    svg.appendChild(g);});
  svg.appendChild(s('text',{x:m.l,y:H-10,text:new Date(a0).toISOString().slice(0,10)}));
  svg.appendChild(s('text',{x:W-m.r,y:H-10,'text-anchor':'end',text:new Date(a1).toISOString().slice(0,10)}));
  b.appendChild(h('div',{class:'card'},[svg]));
  if(E.length){const gr=h('div',{class:'eras'});E.forEach((e,i)=>{const c=mix(ROCK,E.length===1?.5:1-i/(E.length-1));
    gr.appendChild(h('div',{class:'era',style:'border-left-color:'+rgb(c)},[h('h3',{text:String(e.name)}),
      h('div',{class:'m',text:day(e.start)+' → '+day(e.end)+' · '+fmt(e.commits)+' '+t('commits')}),
      h('div',{class:'m',text:arr(e.authors).join(', ')}),
      arr(e.top_dirs).length?h('div',{class:'m',text:t('top_dirs')+': '+arr(e.top_dirs).map(d=>d==='.'?'(root)':d).join(', ')}):null,
      e.dominant_type?h('div',{class:'m'},[chipEl(t('dominant')+': '+e.dominant_type)]):null]));});
    b.appendChild(gr);}
  b.appendChild(srTable(t('eras_aria'),[t('era'),t('range_'),t('commits_c')],E.map(e=>[e.name,day(e.start)+' → '+day(e.end),e.commits])));});

/* fay hatları (chord) */
defSection('faults',function(b){const C=arr(D.coupling).filter(c=>c&&c.a!=null&&c.b!=null&&c.a!==c.b);
  if(!C.length)return empty(b);
  const W=900,H=640,cx=W/2,cy=H/2,R=215,wt={};C.forEach(c=>{wt[c.a]=(wt[c.a]||0)+num(c.together);wt[c.b]=(wt[c.b]||0)+num(c.together);});
  const files=Object.keys(wt).sort((a,c)=>wt[c]-wt[a]).slice(0,28);files.sort();const ix={};files.forEach((f,i)=>{ix[f]=i;});
  const pos=files.map((f,i)=>{const ang=-Math.PI/2+2*Math.PI*i/files.length;return {f:f,ang:ang,x:cx+R*Math.cos(ang),y:cy+R*Math.sin(ang),right:Math.cos(ang)>=0,ly:cy+(R+20)*Math.sin(ang)+4};});
  [true,false].forEach(side=>{const g=pos.filter(p=>p.right===side).sort((a,c)=>a.ly-c.ly);for(let i=1;i<g.length;i++){if(g[i].ly-g[i-1].ly<15)g[i].ly=g[i-1].ly+15;}});
  const links=C.filter(c=>ix[c.a]!=null&&ix[c.b]!=null),mt=Math.max.apply(null,links.map(c=>num(c.together)).concat([1]));
  const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+H,role:'group','aria-label':t('faults_aria')});
  svg.appendChild(s('circle',{cx:cx,cy:cy,r:R,fill:'none',stroke:'var(--line)','stroke-dasharray':'2 5'}));
  const arcs=links.map(c=>{const p=pos[ix[c.a]],q=pos[ix[c.b]];
    const el=s('path',{class:'arc',d:'M'+p.x.toFixed(1)+' '+p.y.toFixed(1)+' Q'+cx+' '+cy+' '+q.x.toFixed(1)+' '+q.y.toFixed(1),'stroke-width':(1.5+10*num(c.together)/mt).toFixed(2),opacity:(0.25+0.6*clamp(num(c.confidence),0,1)).toFixed(2),tabindex:0,role:'img','aria-label':c.a+' ↔ '+c.b+', '+t('together')+' '+c.together});
    tipOn(el,base(c.a)+' ↔ '+base(c.b),[[t('together'),fmt(c.together)],[t('confidence'),pct(c.confidence).toFixed(0)+'%']]);
    svg.appendChild(el);return {el:el,c:c};});
  let nodes=[];
  function focusNode(f){arcs.forEach(a=>{a.el.classList.toggle('dim',!(f==null||a.c.a===f||a.c.b===f));});
    nodes.forEach(n=>{n.g.classList.toggle('dim',f!=null&&n.f!==f&&!links.some(c=>(c.a===f&&c.b===n.f)||(c.b===f&&c.a===n.f)));});}
  nodes=pos.map(p=>{const g=s('g',{class:'node',tabindex:0,role:'button','aria-label':p.f+' — '+t('open_file')});
    g.appendChild(s('circle',{cx:p.x,cy:p.y,r:5+Math.min(7,3*Math.sqrt(wt[p.f]/mt))}));
    const lx=cx+(R+20)*Math.cos(p.ang);
    g.appendChild(s('text',{x:lx,y:p.ly,'text-anchor':p.right?'start':'end',text:trunc(base(p.f),24)}));
    g.appendChild(s('title',{text:p.f}));
    g.addEventListener('pointerenter',()=>focusNode(p.f));g.addEventListener('pointerleave',()=>focusNode(null));
    g.addEventListener('focus',()=>focusNode(p.f));g.addEventListener('blur',()=>focusNode(null));
    g.addEventListener('click',()=>openFile(p.f));g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openFile(p.f);}});
    svg.appendChild(g);return {g:g,f:p.f};});
  const card=h('div',{class:'card'},[svg,h('p',{class:'note',text:t('confidence')+': '+t('low')+' → '+t('high')+' (opacity) · '+t('click_open')})]);
  b.appendChild(card);
  card.appendChild(srTable(t('faults_aria'),[t('path')+' A',t('path')+' B',t('together'),t('confidence')],C.slice().sort((a,c)=>num(c.together)-num(a.together)).map(c=>[c.a,c.b,c.together,pct(c.confidence).toFixed(0)+'%'])));});

/* ana kaya */
defSection('bedrock',function(b){const O=D.ownership||{},au=arr(O.authors),fl=arr(O.files);
  if(O.bus_factor==null&&!au.length&&!fl.length)return empty(b);
  if(O.bus_factor!=null&&num(O.bus_factor)>0){const bf=num(O.bus_factor),lvl=bf<=1?'bad':(bf===2?'warn':'good');
    b.appendChild(h('div',{class:'card bf',role:'group','aria-label':t('busfactor')+': '+bf},[
      h('div',{class:'num '+lvl,text:String(bf),'aria-hidden':'true'}),
      h('div',null,[h('span',{class:'tag '+lvl,style:'color:var(--'+(lvl==='bad'?'bad':lvl==='warn'?'warn':'good')+')',text:t('busfactor')+' · '+t('bf_'+lvl)}),h('p',{text:t('bf_'+lvl+'_t')})])]));}
  if(au.length){const card=h('div',{class:'card',role:'group','aria-label':t('bars_aria')},[h('h3',{text:t('authors_h')})]);
    au.slice().sort((a,c)=>num(c.share)-num(a.share)).slice(0,15).forEach(a=>{const p=pct(a.share);
      card.appendChild(h('div',{class:'bar',title:t('commits_c')+': '+fmt(a.commits)+' · +'+fmt(a.added)+' / −'+fmt(a.deleted)+' · '+t('files_owned')+': '+fmt(a.files_owned)},[
        h('button',{type:'button',class:'n',text:String(a.name),onclick:()=>selectAuthor(a.name,true)}),h('span',{class:'t'},[h('i',{style:'width:'+Math.min(100,p).toFixed(1)+'%;background:'+ownerColor(a.name)})]),h('span',{class:'v',text:p.toFixed(0)+'%'})]));});
    b.appendChild(card);}
  if(fl.length){const rows=fl.map(f=>({path:f.path,owner:f.owner,share:pct(f.share),kind:kindOf(f.path,f)}));
    b.appendChild(h('div',{class:'card'},[h('h3',{text:t('files_h')}),
      makeTable([{key:'path',label:t('path'),cls:'path',file:true},{key:'owner',label:t('owner'),render:r=>h('span',null,[dotEl(ownerColor(r.owner)),String(r.owner==null?'':r.owner)])},{key:'share',label:t('share'),num:true,render:r=>r.share.toFixed(0)+'%'}],rows,{search:['path','owner'],label:t('files_h'),onRow:r=>openFile(r.path),caption:t('files_h')}).el]));}});

/* fosiller */
defSection('fossils',function(b){const F=arr(D.fossils);if(!F.length)return empty(b);
  const mx=Math.max.apply(null,F.map(f=>num(f.median_age_days)).concat([1]));
  b.appendChild(h('div',{class:'card'},[makeTable([
    {key:'path',label:t('path'),cls:'path',file:true},
    {key:'oldest_line_date',label:t('oldest'),render:r=>day(r.oldest_line_date)},
    {key:'median_age_days',label:t('median'),num:true,render:r=>fmt(r.median_age_days),sort:r=>num(r.median_age_days)},
    {key:'age',label:t('age'),sort:r=>num(r.median_age_days),render:r=>h('div',{class:'age',role:'img','aria-label':fmt(r.median_age_days)},[h('i',{style:'width:'+Math.max(2,100*num(r.median_age_days)/mx).toFixed(1)+'%'})])},
    {key:'lines',label:t('lines_c'),num:true,render:r=>fmt(r.lines),sort:r=>num(r.lines)}],F,{search:['path'],label:t('h_fossils'),onRow:r=>openFile(r.path),caption:t('h_fossils')}).el]));});

/* nabız */
defSection('pulse',function(b){const P=arr(D.pulse);
  if(!P.some(r=>arr(r).some(v=>num(v)>0)))return empty(b);
  const cw=32,ch=30,ml=44,mt=22,W=ml+24*cw+8,H=mt+7*ch+8;let mx=1;
  P.forEach(r=>{arr(r).forEach(v=>{if(num(v)>mx)mx=num(v);});});
  const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+H,role:'img','aria-label':t('pulse_aria')});
  for(let hr=0;hr<24;hr+=3)svg.appendChild(s('text',{x:ml+hr*cw+cw/2,y:14,'text-anchor':'middle',text:(hr<10?'0':'')+hr}));
  for(let d=0;d<7;d++){svg.appendChild(s('text',{x:ml-8,y:mt+d*ch+ch/2+4,'text-anchor':'end',text:t('days')[d]}));
    for(let k=0;k<24;k++){const v=num(arr(P[d])[k]);
      const r=s('rect',{x:ml+k*cw+1.5,y:mt+d*ch+1.5,width:cw-3,height:ch-3,rx:5,fill:v>0?'var(--accent)':'var(--surface2)','fill-opacity':v>0?(0.14+0.86*Math.sqrt(v/mx)).toFixed(2):1});
      r.addEventListener('pointermove',ev=>showTip(ev,t('days')[d]+' '+(k<10?'0':'')+k+':00',[[t('pulse_c'),fmt(v)]]));r.addEventListener('pointerleave',hideTip);
      svg.appendChild(r);}}
  const card=h('div',{class:'card'},[svg]);b.appendChild(card);
  card.appendChild(srTable(t('pulse_aria'),[t('day'),t('total')],t('days').map((nm,d)=>[nm,arr(P[d]).reduce((a,v)=>a+num(v),0)])));});
