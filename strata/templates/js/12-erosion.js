/* ===== 12 erozyon: hotspot treemap + churn×karmaşıklık dağılımı ===== */
function niceTicks(mx,n){n=n||5;if(!(mx>0))return [0,1];const raw=mx/n,p=Math.pow(10,Math.floor(Math.log10(raw))),f=raw/p,st=(f<=1?1:f<=2?2:f<=5?5:10)*p,out=[];
  for(let v=0;v<=mx+st*.999;v+=st)out.push(+v.toFixed(10));return out;}
function kindFilterOptions(items,getPath){const cnt={all:items.length};items.forEach(x=>{const k=kindOf(getPath(x),x);cnt[k]=(cnt[k]||0)+1;});
  return [{v:'all',label:t('kind_all')+' ('+fmt(cnt.all)+')'}].concat(KINDS.filter(k=>cnt[k]).map(k=>({v:k,label:kindLabel(k)+' ('+fmt(cnt[k])+')'})));}
function scoreOf(d){return num(d.score);}

defSection('erosion',function(b){
  const all=arr(D.hotspots).filter(x=>x&&x.path!=null);if(!all.length)return empty(b);
  const hasCx=all.some(x=>num(x.complexity)>0);
  let kind=all.some(x=>kindOf(x.path,x)==='code')?'code':'all',view='tree',logAxis=false;
  const stage=h('div'),logLbl=h('label',{hidden:''},[h('input',{type:'checkbox',onchange:ev=>{logAxis=ev.target.checked;draw();}}),t('log_axis')]);
  const vSeg=seg([{v:'tree',label:t('v_treemap')},{v:'scatter',label:t('v_scatter'),disabled:!hasCx}],view,v=>{view=v;logLbl.hidden=v!=='scatter';draw();},t('view'));
  const kSel=selectBox(kindFilterOptions(all,x=>x.path),kind,v=>{kind=v;draw();},t('kind_filter'));
  b.appendChild(h('div',{class:'bar-tools'},[vSeg.el,h('label',null,[t('kind_filter')+':',kSel]),logLbl]));
  b.appendChild(stage);
  function filtered(){return all.filter(x=>kind==='all'||kindOf(x.path,x)===kind);}
  function drawTree(items){
    const Hs=items.slice().sort((a,c)=>num(c.lines)-num(a.lines)).slice(0,60),W=800,H=460;
    const cells=squarify(Hs.map(d=>({v:Math.max(1,num(d.lines)),d:d})),0,0,W,H);
    const svg=s('svg',{class:'ch tm wide',viewBox:'0 0 '+W+' '+H,role:'group','aria-label':t('treemap_aria')});
    cells.forEach(r=>{const d=r.d,c=mix(HEAT,scoreOf(d)/100),g=s('g');
      const rect=s('rect',{class:'cell',x:r.x,y:r.y,width:Math.max(0,r.w),height:Math.max(0,r.h),rx:4,fill:rgb(c),tabindex:0,role:'button','aria-label':String(d.path)+', '+t('score')+' '+scoreOf(d).toFixed(0)+', '+fmt(d.lines)+' '+t('lines')});
      tipOn(rect,String(d.path),()=>[[t('score'),scoreOf(d).toFixed(1)],[t('lines_c'),fmt(d.lines)],[t('churn'),fmt(d.churn)],[t('kind'),kindLabel(kindOf(d.path,d))]]);
      rect.addEventListener('click',()=>openFile(d.path));
      rect.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openFile(d.path);}});
      g.appendChild(rect);
      if(r.w>70&&r.h>22)g.appendChild(s('text',{x:r.x+7,y:r.y+16,style:'fill:'+inkOn(c),text:trunc(base(d.path),Math.floor(r.w/6.5))}));
      svg.appendChild(g);});
    const top=items.slice().sort((a,c)=>scoreOf(c)-scoreOf(a)).slice(0,10);
    const right=h('div',{class:'card'},[h('h3',{text:t('top_scores')}),
      h('ul',{class:'flist'},top.map(d=>h('li',null,[h('button',{type:'button',onclick:()=>openFile(d.path)},[h('span',{class:'fp',text:d.path}),h('span',{class:'fv',text:scoreOf(d).toFixed(1)})])]))),
      h('p',{class:'note',text:hasCx?t('score_note_v2'):t('score_note_v1')})]);
    stage.appendChild(h('div',{class:'split'},[h('div',{class:'card'},[svg,h('div',{class:'grad',style:'background:'+gradBar(HEAT)}),
      h('div',{class:'legend'},[h('span',{text:t('low')+' 0'}),h('span',{text:'→ 100 '+t('high')}),h('span',{text:t('click_open')})]),
      srTable(t('treemap_aria'),[t('path'),t('score'),t('lines_c'),t('churn')],Hs.map(d=>[d.path,scoreOf(d).toFixed(1),d.lines,d.churn]))]),right]));}
  function drawScatter(items){
    const pts=items.filter(d=>num(d.complexity)>0||num(d.churn)>0);if(!pts.length)return empty(stage);
    const W=900,H=520,m={l:70,r:24,t:20,b:50},iw=W-m.l-m.r,ih=H-m.t-m.b;
    const mxX=Math.max.apply(null,pts.map(d=>num(d.churn)).concat([1])),mxY=Math.max.apply(null,pts.map(d=>num(d.complexity)).concat([1]));
    const lg=v=>Math.log10(Math.max(1,v));
    const sx=logAxis?(v=>m.l+iw*lg(v)/Math.max(1,Math.ceil(lg(mxX)))):(v=>m.l+iw*v/niceTicks(mxX).slice(-1)[0]);
    const sy=logAxis?(v=>m.t+ih*(1-lg(v)/Math.max(1,Math.ceil(lg(mxY))))):(v=>m.t+ih*(1-v/niceTicks(mxY).slice(-1)[0]));
    const tk=(mx)=>{if(!logAxis)return niceTicks(mx);const n=Math.max(1,Math.ceil(lg(mx))),o=[];for(let i=0;i<=n;i++)o.push(Math.pow(10,i));return o;};
    const svg=s('svg',{class:'ch wide',viewBox:'0 0 '+W+' '+H,role:'group','aria-label':t('scatter_aria')});
    const tx=tk(mxX),ty=tk(mxY);
    ty.forEach(v=>{const y=sy(v);svg.appendChild(s('line',{class:'ax',x1:m.l,x2:W-m.r,y1:y,y2:y}));svg.appendChild(s('text',{x:m.l-8,y:y+4,'text-anchor':'end',text:shortNum(v)}));});
    tx.forEach(v=>{const x=sx(v);svg.appendChild(s('line',{class:'ax',x1:x,x2:x,y1:m.t,y2:m.t+ih,'stroke-opacity':.5}));svg.appendChild(s('text',{x:x,y:H-m.b+18,'text-anchor':'middle',text:shortNum(v)}));});
    svg.appendChild(s('text',{x:m.l+iw/2,y:H-8,'text-anchor':'middle',text:t('churn')+(logAxis?' (log)':'')}));
    svg.appendChild(s('text',{x:14,y:m.t+ih/2,'text-anchor':'middle',transform:'rotate(-90 14 '+(m.t+ih/2)+')',text:t('complexity_total')+(logAxis?' (log)':'')}));
    const med=a=>{const x=a.slice().sort((p,q)=>p-q);return x.length?x[Math.floor(x.length/2)]:0;};
    const mdx=sx(med(pts.map(d=>num(d.churn)))),mdy=sy(med(pts.map(d=>num(d.complexity))));
    svg.appendChild(s('rect',{x:mdx,y:m.t,width:Math.max(0,m.l+iw-mdx),height:Math.max(0,mdy-m.t),fill:'var(--bad)','fill-opacity':.07}));
    svg.appendChild(s('line',{x1:mdx,x2:mdx,y1:m.t,y2:m.t+ih,stroke:'var(--muted)','stroke-dasharray':'4 4'}));
    svg.appendChild(s('line',{x1:m.l,x2:W-m.r,y1:mdy,y2:mdy,stroke:'var(--muted)','stroke-dasharray':'4 4'}));
    svg.appendChild(s('text',{x:W-m.r-6,y:Math.max(m.t+14,mdy-8),'text-anchor':'end',style:'fill:var(--bad);font-weight:700',text:t('risk_quadrant')}));
    const maxL=Math.max.apply(null,pts.map(d=>num(d.lines)).concat([1])),R=d=>4+12*Math.sqrt(num(d.lines)/maxL);
    const g=s('g');svg.appendChild(g);
    pts.slice().sort((a,c)=>R(c)-R(a)).forEach(d=>{const c=mix(HEAT,scoreOf(d)/100);
      const el=s('circle',{class:'dot-pt',cx:sx(Math.max(1,num(d.churn))),cy:sy(Math.max(1,num(d.complexity))),r:R(d).toFixed(1),fill:rgb(c),'fill-opacity':.85,stroke:'var(--surface)','stroke-width':1.5,tabindex:0,role:'button','aria-label':d.path+', '+t('churn')+' '+d.churn+', '+t('complexity_total')+' '+d.complexity});
      tipOn(el,String(d.path),()=>[[t('churn'),fmt(d.churn)],[t('complexity_total'),fmt(d.complexity)],[t('lines_c'),fmt(d.lines)],[t('score'),scoreOf(d).toFixed(1)]]);
      el.addEventListener('click',()=>openFile(d.path));el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openFile(d.path);}});g.appendChild(el);});
    const placed=[];pts.slice().sort((a,c)=>scoreOf(c)-scoreOf(a)).slice(0,9).forEach(d=>{const x=sx(Math.max(1,num(d.churn)))+R(d)+4,y=sy(Math.max(1,num(d.complexity)))+4,right=x<W-m.r-120;
      const xx=right?x:x-2*R(d)-8;if(placed.some(p=>Math.abs(p[1]-y)<13&&Math.abs(p[0]-xx)<110))return;placed.push([xx,y]);
      svg.appendChild(s('text',{x:xx,y:y,'text-anchor':right?'start':'end',style:'fill:var(--ink);font-size:11px;pointer-events:none',text:trunc(base(d.path),22)}));});
    stage.appendChild(h('div',{class:'card'},[svg,h('div',{class:'legend'},[h('span',{text:t('scatter_note')}),h('span',{text:t('click_open')})]),
      srTable(t('scatter_aria'),[t('path'),t('churn'),t('complexity_total'),t('score')],pts.map(d=>[d.path,d.churn,d.complexity,scoreOf(d).toFixed(1)]))]));}
  function draw(){clear(stage);hideTip();const items=filtered();if(!items.length)return empty(stage);if(view==='scatter'&&hasCx)drawScatter(items);else drawTree(items);}
  draw();
});
