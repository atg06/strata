/* ===== 16 hata yoğunluğu ===== */
const TY_ORDER=['other','chore','test','docs','refactor','feature','fix'];            // alttan üste
const TY_COL={fix:'#c8472c',feature:'#2f8f6b',refactor:'#5a67d8',docs:'#2b8cc4',test:'#c9971c',chore:'#8a6f58',other:'#b8ad9c'};
function tyLabel(k){const x='ty_'+k;return T.tr[x]?t(x):k;}
/* sütun grafiklerde ortak: işaretçi/klavye ile n sütundan birini seçer */
function colHover(svg,W,m,n,cb,label){
  const ov=s('rect',{x:m.l,y:m.t,width:W-m.l-m.r,height:svg.__ih,fill:'transparent',tabindex:0,role:'group','aria-label':label,style:'cursor:crosshair'});let cur=-1;
  const at=(i,ev)=>{cur=clamp(i,0,n-1);cb(cur,ev);};
  ov.addEventListener('pointermove',ev=>{const r=svg.getBoundingClientRect(),px=(ev.clientX-r.left)/r.width*W;at(Math.floor((px-m.l)/(W-m.l-m.r)*n),ev);});
  ov.addEventListener('pointerleave',()=>{cb(-1);hideTip();});ov.addEventListener('blur',()=>{cb(-1);hideTip();});
  ov.addEventListener('focus',()=>at(cur<0?n-1:cur,anchorEv(ov)));
  ov.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();at((cur<0?n-1:cur)+(e.key==='ArrowLeft'?-1:1),anchorEv(ov));}});
  return ov;}
defSection('defects',function(b){
  const Df=D.defects;if(!Df||typeof Df!=='object')return empty(b);
  const TO=arr(Df.types_over_time).filter(q=>q&&q.period!=null),FI=arr(Df.files).filter(f=>f&&f.path!=null);
  if(!TO.length&&!FI.length)return empty(b);
  if(TO.length){
    const types=TY_ORDER.slice();TO.forEach(q=>{for(const k in (q.counts||{}))if(types.indexOf(k)<0)types.unshift(k);});
    const hidden=new Set();let card;
    const chartBox=h('div'),lg=h('div',{class:'legend',role:'group','aria-label':t('legend')});
    types.slice().reverse().forEach(k=>lg.appendChild(h('button',{type:'button','aria-pressed':'true',onclick:ev=>{if(hidden.has(k))hidden.delete(k);else hidden.add(k);ev.currentTarget.setAttribute('aria-pressed',String(!hidden.has(k)));drawCols();}},[h('i',{style:'background:'+(TY_COL[k]||TY_COL.other)}),tyLabel(k)])));
    function drawCols(){clear(chartBox);const W=900,H=330,m={l:52,r:10,t:12,b:34},iw=W-m.l-m.r,ih=H-m.t-m.b,n=TO.length,bw=iw/n;
      const vis=types.filter(k=>!hidden.has(k)),tot=TO.map(q=>vis.reduce((a,k)=>a+num((q.counts||{})[k]),0)),mx=Math.max.apply(null,tot.concat([1])),tk=niceTicks(mx,4),top=tk[tk.length-1]||1;
      const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+H,role:'img','aria-label':t('types_aria')});svg.__ih=ih;
      tk.forEach(v=>{const y=m.t+ih*(1-v/top);svg.appendChild(s('line',{class:'ax',x1:m.l,x2:W-m.r,y1:y,y2:y}));svg.appendChild(s('text',{x:m.l-8,y:y+4,'text-anchor':'end',text:fmt(v)}));});
      const cols=[];
      TO.forEach((q,i)=>{const g=s('g');let acc=0;
        vis.forEach(k=>{const v=num((q.counts||{})[k]);if(v<=0)return;const hh=ih*v/top,y=m.t+ih*(1-(acc+v)/top);acc+=v;
          g.appendChild(s('rect',{x:(m.l+i*bw+bw*.11).toFixed(2),y:y.toFixed(2),width:Math.max(1,bw*.78).toFixed(2),height:Math.max(.5,hh).toFixed(2),fill:TY_COL[k]||TY_COL.other}));});
        svg.appendChild(g);cols.push(g);
        const p=String(q.period);if(/-Q1$/.test(p)&&(parseInt(p,10)%(n>40?2:1)===0))svg.appendChild(s('text',{x:m.l+i*bw+bw/2,y:H-12,'text-anchor':'middle',text:p.slice(0,4)}));});
      const ov=colHover(svg,W,m,n,(i,ev)=>{cols.forEach((g,j)=>{g.style.opacity=(i<0||i===j)?1:.55;});if(i<0)return;const q=TO[i],c=q.counts||{},all=types.reduce((a,k)=>a+num(c[k]),0);
        showTip(ev||anchorEv(svg),String(q.period),types.slice().reverse().filter(k=>num(c[k])>0).map(k=>[tyLabel(k),fmt(c[k]),TY_COL[k]||TY_COL.other]).concat([[t('fix_ratio'),all?p100(num(c.fix)/all):'—']]));},t('types_aria'));
      svg.appendChild(ov);chartBox.appendChild(svg);
      chartBox.appendChild(srTable(t('types_aria'),[t('period')].concat(types.map(tyLabel)),TO.map(q=>[q.period].concat(types.map(k=>num((q.counts||{})[k])))),60));}
    card=h('div',{class:'card'},[h('h3',{text:t('types_h')}),chartBox,lg]);b.appendChild(card);drawCols();
    /* fix oranı trendi */
    const FT=arr(Df.fix_ratio_trend).length?arr(Df.fix_ratio_trend).filter(x=>x&&x.period!=null).map(x=>({period:x.period,r:num(x.ratio)})):TO.map(q=>{const c=q.counts||{},a=Object.keys(c).reduce((s2,k)=>s2+num(c[k]),0);return {period:q.period,r:a?num(c.fix)/a:0};});
    if(FT.length>1){const W=900,H=240,m={l:52,r:12,t:14,b:34},iw=W-m.l-m.r,ih=H-m.t-m.b,n=FT.length;
      const mxr=Math.max.apply(null,FT.map(x=>x.r).concat([.1])),top=niceTicks(mxr*1.05,4).slice(-1)[0]||1,X=i=>m.l+iw*(i+.5)/n,Y=v=>m.t+ih*(1-v/top);
      const ma=FT.map((x,i)=>{let sm=0,c=0;for(let j=Math.max(0,i-3);j<=i;j++){sm+=FT[j].r;c++;}return sm/c;});
      const sm=Df.summary||{},tot=Object.keys(sm).reduce((a,k)=>a+num(sm[k]),0),avg=tot?num(sm.fix)/tot:null;
      const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+H,role:'img','aria-label':t('fixtrend_aria')});svg.__ih=ih;
      niceTicks(top,4).forEach(v=>{const y=Y(v);svg.appendChild(s('line',{class:'ax',x1:m.l,x2:W-m.r,y1:y,y2:y}));svg.appendChild(s('text',{x:m.l-8,y:y+4,'text-anchor':'end',text:Math.round(v*100)+'%'}));});
      if(avg!=null){svg.appendChild(s('line',{x1:m.l,x2:W-m.r,y1:Y(avg),y2:Y(avg),stroke:'var(--muted)','stroke-dasharray':'5 4'}));svg.appendChild(s('text',{x:W-m.r,y:Y(avg)-5,'text-anchor':'end',text:t('overall')+' '+p100(avg)}));}
      svg.appendChild(s('path',{d:'M'+FT.map((x,i)=>X(i).toFixed(1)+' '+Y(x.r).toFixed(1)).join('L'),fill:'none',stroke:'var(--accent)','stroke-width':1.2,'stroke-opacity':.5}));
      svg.appendChild(s('path',{d:'M'+ma.map((v,i)=>X(i).toFixed(1)+' '+Y(v).toFixed(1)).join('L'),fill:'none',stroke:'#c8472c','stroke-width':3,'stroke-linejoin':'round','stroke-linecap':'round'}));
      FT.forEach((x,i)=>{const p=String(x.period);if(/-Q1$/.test(p)&&(parseInt(p,10)%(n>40?2:1)===0))svg.appendChild(s('text',{x:X(i),y:H-12,'text-anchor':'middle',text:p.slice(0,4)}));});
      const dot=s('circle',{r:5,fill:'#c8472c',stroke:'var(--surface)','stroke-width':2,visibility:'hidden'});svg.appendChild(dot);
      svg.appendChild(colHover(svg,W,m,n,(i,ev)=>{if(i<0){dot.setAttribute('visibility','hidden');return;}dot.setAttribute('cx',X(i));dot.setAttribute('cy',Y(ma[i]));dot.setAttribute('visibility','visible');
        showTip(ev||anchorEv(svg),String(FT[i].period),[[t('fix_ratio'),p100(FT[i].r,1)],[t('moving_avg'),p100(ma[i],1)]]);},t('fixtrend_aria')));
      b.appendChild(h('div',{class:'card'},[h('h3',{text:t('fixtrend_h')}),svg,h('div',{class:'legend'},[h('span',null,[h('i',{style:'background:#c8472c'}),t('moving_avg')]),h('span',null,[h('i',{style:'background:var(--accent);opacity:.5'}),t('fix_ratio')]),h('span',{text:t('fix_note')})]),
        srTable(t('fixtrend_aria'),[t('period'),t('fix_ratio')],FT.map(x=>[x.period,p100(x.r,1)]),60)]));}
  }
  if(FI.length){const rows=FI.map(f=>({path:f.path,kind:kindOf(f.path,f),fix_commits:num(f.fix_commits),commits:num(f.commits),fix_ratio:num(f.fix_ratio),risk:num(f.risk)}));
    let kd=rows.some(r=>r.kind==='code')?'code':'all';
    const ksel=selectBox(kindFilterOptions(FI,f=>f.path),kd,v=>{kd=v;tbl.setRows(rows.filter(r=>kd==='all'||r.kind===kd));},t('kind_filter'));
    const mxr=Math.max.apply(null,rows.map(r=>r.fix_ratio).concat([.01]));
    const tbl=makeTable([{key:'path',label:t('path'),cls:'path',file:true},{key:'kind',label:t('kind'),render:r=>chipEl(kindLabel(r.kind))},
      {key:'fix_commits',label:t('fix_commits'),num:true,render:r=>fmt(r.fix_commits)},{key:'commits',label:t('commits_c'),num:true,render:r=>fmt(r.commits)},
      {key:'fix_ratio',label:t('fix_ratio'),num:true,render:r=>h('span',{style:'display:inline-flex;align-items:center;gap:8px;justify-content:flex-end;width:100%'},[h('span',{class:'mbar',style:'width:60px;min-width:60px'},[h('i',{style:'width:'+(100*r.fix_ratio/mxr).toFixed(0)+'%'})]),p100(r.fix_ratio)])},
      {key:'risk',label:t('risk'),num:true,render:r=>r.risk.toFixed(1)}],rows.filter(r=>kd==='all'||r.kind===kd),
      {search:['path'],label:t('risk_h'),onRow:r=>openFile(r.path),caption:t('risk_h'),toolsExtra:h('label',{style:'font-size:13px;color:var(--muted)'},[t('kind_filter')+': ',ksel])});
    b.appendChild(h('div',{class:'card'},[h('h3',{text:t('risk_h')}),h('p',{class:'note',style:'margin:0 0 8px',text:t('risk_help')}),tbl.el]));}
});
