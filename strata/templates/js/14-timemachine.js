/* ===== 14 zaman makinesi: çeyreklik anlık görüntüler üzerinde animasyonlu treemap ===== */
let tmNav=null;
defSection('timemachine',function(b){
  const TL=tl(),n=TL.length;if(!n)return empty(b);
  const W=900,H=480,STEP=800;                      // STEP: bir çeyrekten diğerine ms (1x)
  const layouts=[];
  function layout(i){if(layouts[i])return layouts[i];const f=TL[i].files,items=[];
    for(const p in f){const l=num(f[p]&&f[p].lines);if(l>0)items.push({v:l,d:p});}
    const m=new Map();if(items.length)squarify(items.sort((a,c)=>c.v-a.v),0,0,W,H).forEach(r=>{m.set(r.d,r);});layouts[i]=m;return m;}
  /* ---- üst bilgi ---- */
  const elDate=h('span',{class:'big','aria-hidden':'true'}),elPart=h('span',{class:'badge partial',style:'display:none',text:t('partial_q')}),elLines=h('span',{class:'v'}),elAuth=h('span',{class:'v'}),elFiles=h('span',{class:'v'});
  const live=h('div',{class:'sr-only','aria-live':'polite'});
  const head=h('div',{class:'tmh'},[h('div',null,[h('span',{class:'k',text:t('date')}),elDate,elPart]),h('div',null,[h('span',{class:'k',text:t('total_lines')}),elLines]),h('div',null,[h('span',{class:'k',text:t('active_authors')}),elAuth]),h('div',null,[h('span',{class:'k',text:t('files')}),elFiles]),live]);
  /* ---- treemap ---- */
  const svg=s('svg',{class:'ch tm tmwrap',viewBox:'0 0 '+W+' '+H,role:'group','aria-label':t('tm_aria')});
  svg.appendChild(s('rect',{x:0,y:0,width:W,height:H,fill:'var(--surface2)',rx:6}));
  const gl=s('g');svg.appendChild(gl);
  const pool=new Map();let active=new Set(),focus=null,pos=n-1,lastDrawn=-1;
  function entry(p){let e=pool.get(p);if(e)return e;
    const rect=s('rect',{class:'cell',rx:3,tabindex:-1,role:'button',tabindex:-1,'aria-label':p}),text=s('text',{});
    rect.addEventListener('click',()=>openFile(p));
    tipOn(rect,p,()=>{const sn=TL[clamp(Math.round(pos),0,n-1)],r=(sn.files||{})[p]||{};return [[t('lines_c'),fmt(r.lines)],[t('churn'),fmt(r.churn)],[t('owner'),String(r.owner==null?'—':r.owner),r.owner!=null?ownerColor(r.owner):null],[t('date'),day(sn.date)]];});
    e={rect:rect,text:text,fill:'',lab:'',vis:false,dim:false};gl.appendChild(rect);gl.appendChild(text);pool.set(p,e);return e;}
  function ownerOf(i,p){const r=TL[i].files[p];return r?r.owner:null;}
  function dimFor(o){if(focus==null)return false;if(focus==='__other')return OWN.rank.get(o)<10;return o!==focus;}
  function frame(ps){
    ps=clamp(ps,0,n-1);let i=Math.floor(ps),f=ps-i;if(RM){i=Math.round(ps);f=0;}if(i>=n-1){i=n-1;f=0;}
    const e=smooth(f),A=layout(i),B=f>0?layout(i+1):A,now=new Set();
    function upd(p,a,bb){let x,y,w,hh;
      if(a&&bb){x=lerp(a.x,bb.x,e);y=lerp(a.y,bb.y,e);w=lerp(a.w,bb.w,e);hh=lerp(a.h,bb.h,e);}
      else if(a){const k=1-e;w=a.w*k;hh=a.h*k;x=a.x+(a.w-w)/2;y=a.y+(a.h-hh)/2;}
      else{const k=e;w=bb.w*k;hh=bb.h*k;x=bb.x+(bb.w-w)/2;y=bb.y+(bb.h-hh)/2;}
      if(w<.6||hh<.6)return;now.add(p);const en=entry(p);
      en.rect.setAttribute('x',x.toFixed(1));en.rect.setAttribute('y',y.toFixed(1));en.rect.setAttribute('width',Math.max(0,w-1).toFixed(1));en.rect.setAttribute('height',Math.max(0,hh-1).toFixed(1));
      const oa=ownerOf(i,p),ob=f>0?ownerOf(i+1,p):oa;let c;
      if(oa!=null&&ob!=null&&oa!==ob)c=[0,1,2].map(k=>Math.round(lerp(ownerRGB(oa)[k],ownerRGB(ob)[k],e)));else c=ownerRGB(oa!=null?oa:ob);
      const fs=rgb(c);if(fs!==en.fill){en.fill=fs;en.rect.setAttribute('fill',fs);en.text.style.fill=inkOn(c);}
      const dm=dimFor(e<.5?oa!=null?oa:ob:ob!=null?ob:oa);if(dm!==en.dim){en.dim=dm;en.rect.classList.toggle('dimmed',dm);en.text.classList.toggle('dimmed',dm);}
      if(!en.vis){en.vis=true;en.rect.style.display='';}
      if(w>62&&hh>18){const lb=trunc(base(p),Math.floor((w-8)/6.4));if(lb!==en.lab){en.lab=lb;en.text.textContent=lb;}
        en.text.setAttribute('x',(x+5).toFixed(1));en.text.setAttribute('y',(y+13).toFixed(1));en.text.style.display='';}
      else if(en.lab!==''){en.lab='';en.text.textContent='';en.text.style.display='none';}}
    A.forEach((a,p)=>upd(p,a,f>0?B.get(p):a));
    if(f>0)B.forEach((bb,p)=>{if(!A.has(p))upd(p,null,bb);});
    active.forEach(p=>{if(!now.has(p)){const en=pool.get(p);en.vis=false;en.rect.style.display='none';en.text.style.display='none';en.lab='';en.text.textContent='';}});
    active=now;
    /* sayaçlar */
    const a1=TL[i],a2=f>0?TL[i+1]:a1,near=f>=.5?a2:a1;
    const d=day(near.date);if(d!==elDate.textContent)elDate.textContent=d;
    elPart.style.display=near.partial?'':'none';
    elLines.textContent=fmt(Math.round(lerp(num(a1.lines_total),num(a2.lines_total),e)));
    elAuth.textContent=fmt(Math.round(lerp(num(a1.authors_active),num(a2.authors_active),e)));
    elFiles.textContent=fmt(now.size);
    marker.setAttribute('x1',mx(ps));marker.setAttribute('x2',mx(ps));
    pos=ps;lastDrawn=ps;}
  /* ---- mini çizgi: toplam satır ---- */
  const CW=1000,CH=60,mx=ps=>CW*(0.008+0.984*(n>1?ps/(n-1):.5));
  const lt=TL.map(x=>num(x.lines_total)),mxL=Math.max.apply(null,lt.concat([1]));
  const chart=s('svg',{viewBox:'0 0 '+CW+' '+CH,preserveAspectRatio:'none',class:'ch',style:'height:56px',role:'img','aria-label':t('tm_chart_aria')});
  const pts=lt.map((v,i)=>[mx(i),CH-4-(CH-10)*v/mxL]);
  if(n>1){chart.appendChild(s('path',{d:'M'+pts.map(p=>p[0].toFixed(1)+' '+p[1].toFixed(1)).join('L')+'L'+pts[n-1][0]+' '+(CH-2)+'L'+pts[0][0]+' '+(CH-2)+'Z',fill:'var(--accent)','fill-opacity':.2}));
    chart.appendChild(s('path',{d:'M'+pts.map(p=>p[0].toFixed(1)+' '+p[1].toFixed(1)).join('L'),fill:'none',stroke:'var(--accent)','stroke-width':2,'vector-effect':'non-scaling-stroke'}));}
  const marker=s('line',{x1:0,x2:0,y1:0,y2:CH,stroke:'var(--ink)','stroke-width':2,'vector-effect':'non-scaling-stroke'});chart.appendChild(marker);
  /* ---- kontroller ---- */
  const slider=h('input',{type:'range',min:0,max:Math.max(1,n-1),step:'any',value:n-1,'aria-label':t('tm_slider')});
  const playBtn=h('button',{type:'button',class:'play','aria-label':t('play'),text:'▶'});
  let playing=false,speed=1,last=0,raf=0,visible=true,acc=0;
  function setPlayUI(){playBtn.textContent=playing?'❚❚':'▶';playBtn.setAttribute('aria-label',playing?t('pause'):t('play'));}
  function stop(){playing=false;cancelAnimationFrame(raf);setPlayUI();}
  function tick(now){if(!playing)return;let dt=Math.min(100,now-last);last=now;
    if(!visible||document.hidden){raf=requestAnimationFrame(tick);return;}
    if(RM){acc+=dt;if(acc>=STEP*1.4/speed){acc=0;pos=Math.floor(pos)+1;}}else pos+=dt/(STEP/speed);
    if(pos>=n-1){pos=n-1;frame(pos);slider.value=pos;stop();announce();return;}
    frame(pos);slider.value=pos;raf=requestAnimationFrame(tick);}
  function play(){if(n<2)return;if(pos>=n-1-1e-6)pos=0;playing=true;last=performance.now();acc=0;setPlayUI();raf=requestAnimationFrame(tick);}
  function announce(){slider.setAttribute('aria-valuetext',day(TL[clamp(Math.round(pos),0,n-1)].date));live.textContent=day(TL[clamp(Math.round(pos),0,n-1)].date)+': '+fmt(TL[clamp(Math.round(pos),0,n-1)].lines_total)+' '+t('lines');}
  playBtn.addEventListener('click',()=>playing?stop():play());
  slider.addEventListener('input',()=>{if(playing)stop();pos=num(slider.value);frame(pos);});
  slider.addEventListener('change',()=>{pos=Math.round(num(slider.value));slider.value=pos;frame(pos);announce();});
  function step(d){if(playing)stop();pos=clamp(Math.round(pos)+d,0,n-1);slider.value=pos;frame(pos);announce();}
  const spd=seg([{v:.5,label:'0.5×'},{v:1,label:'1×'},{v:2,label:'2×'},{v:4,label:'4×'}],1,v=>{speed=v;},t('speed'));
  const ctr=h('div',{class:'tmc'},[playBtn,h('button',{type:'button',class:'btn','aria-label':t('prev_q'),text:'‹',onclick:()=>step(-1)}),h('div',{class:'track'},[chart,slider,
    h('div',{class:'legend',style:'justify-content:space-between;margin-top:2px'},[h('span',{text:day(TL[0].date)}),h('span',{text:t('arrows_hint')}),h('span',{text:day(TL[n-1].date)})])]),
    h('button',{type:'button',class:'btn','aria-label':t('next_q'),text:'›',onclick:()=>step(1)}),spd.el]);
  /* ---- sahip göstergesi ---- */
  ownerInit();
  const lg=h('div',{class:'legend',role:'group','aria-label':t('owner_legend')});
  function setFocus(v){focus=focus===v?null:v;Array.from(lg.children).forEach(bt=>bt.setAttribute('aria-pressed',String(focus==null||bt.dataset.o===focus)));pool.forEach(en=>{en.dim=null;});frame(pos);}
  ownerLegend().forEach(o=>{const nm=o.other?'__other':o.n;lg.appendChild(h('button',{type:'button','aria-pressed':'true','data-o':nm,onclick:()=>setFocus(nm)},[h('i',{style:'background:'+o.c}),trunc(o.n,20)]));});
  b.appendChild(h('div',{class:'card'},[head,svg,ctr,lg,h('p',{class:'note',text:t('tm_note')}),
    srTable(t('tm_aria'),[t('date'),t('total_lines'),t('active_authors')],TL.map(x=>[day(x.date)+(x.partial?' ('+t('partial_q')+')':''),x.lines_total,x.authors_active]),80)]));
  frame(pos);announce();
  tmNav={step:step,toggle:()=>playing?stop():play(),stop:stop,isVisible:()=>visible,el:b};
  if('IntersectionObserver' in window)new IntersectionObserver(es=>{visible=es[es.length-1].isIntersecting;if(!visible&&playing){/* döngü içinde bekler */}}).observe(b);
});
