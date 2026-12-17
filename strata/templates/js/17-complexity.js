/* ===== 17 karmaşıklık: küçük-çoklu trend çizgileri + tablo ===== */
defSection('complexity',function(b){
  const C=D.complexity;if(!C||typeof C!=='object')return empty(b);
  const TR=arr(C.trends).filter(x=>x&&x.path!=null&&arr(x.points).length).slice(0,15),FL=arr(C.files).filter(f=>f&&f.path!=null);
  if(!TR.length&&!FL.length)return empty(b);
  if(TR.length){let metric='total',shared=false;const grid=h('div',{class:'sm'});
    const mseg=seg([{v:'total',label:t('cx_total')},{v:'mean',label:t('cx_mean')}],metric,v=>{metric=v;draw();},t('metric')),sseg=seg([{v:false,label:t('scale_own')},{v:true,label:t('scale_shared')}],shared,v=>{shared=v;draw();},t('scale'));
    b.appendChild(h('div',{class:'bar-tools'},[mseg.el,sseg.el,h('span',{class:'note',style:'margin:0',text:t('cx_hint')})]));b.appendChild(grid);
    function pctTxt(d){const p=Math.round(Math.abs(d)*100);return p>999?'>999%':p+'%';}
    const cnt={};TR.forEach(x=>{const k=base(x.path);cnt[k]=(cnt[k]||0)+1;});
    function nm(p){const b=base(p);if(cnt[b]>1){const a=String(p).split('/');return a.length>1?a[a.length-2]+'/'+b:b;}return b;}
    function draw(){clear(grid);const all=[];TR.forEach(x=>x.points.forEach(p=>all.push(num(p[metric]))));const gmax=Math.max.apply(null,all.concat([1]));
      TR.forEach(x=>{const v=x.points.map(p=>num(p[metric])),a=v[0],z=v[v.length-1],dl=a?(z-a)/a:0,up=z>a;
        const sp=spark(v,{w:200,h:48,min:shared?0:undefined,max:shared?gmax:undefined,color:up?'var(--bad)':'var(--good)',label:base(x.path)+' '+t('trend')});
        grid.appendChild(h('button',{type:'button',title:x.path,'aria-label':x.path+', '+fmt1(a,2)+' → '+fmt1(z,2)+' ('+(dl>=0?'+':'-')+pctTxt(dl)+')',onclick:()=>openFile(x.path)},[
          h('span',{class:'fn',text:nm(x.path)}),sp,
          h('span',{class:'dl'},[h('span',{text:fmt1(a,metric==='mean'?2:0)+' → '+fmt1(z,metric==='mean'?2:0)}),h('span',{class:up?'up':'dn',text:(up?'▲ +':(dl===0?'■ ':'▼ -'))+pctTxt(dl)})])]));});}
    draw();
    b.appendChild(srTable(t('h_complexity'),[t('path'),t('first'),t('last')],TR.map(x=>[x.path,num(x.points[0].total),num(x.points[x.points.length-1].total)])));}
  if(FL.length){const rows=FL.map(f=>({path:f.path,kind:kindOf(f.path,f),total:num(f.total),mean:num(f.mean),max:num(f.max)}));
    let kd=rows.some(r=>r.kind==='code')?'code':'all';
    const ksel=selectBox(kindFilterOptions(FL,f=>f.path),kd,v=>{kd=v;tbl.setRows(rows.filter(r=>kd==='all'||r.kind===kd));},t('kind_filter'));
    const tbl=makeTable([{key:'path',label:t('path'),cls:'path',file:true},{key:'kind',label:t('kind'),render:r=>chipEl(kindLabel(r.kind))},
      {key:'total',label:t('cx_total'),num:true,render:r=>fmt(Math.round(r.total))},{key:'mean',label:t('cx_mean'),num:true,render:r=>r.mean.toFixed(2)},{key:'max',label:t('cx_max'),num:true,render:r=>fmt1(r.max,1)}],
      rows.filter(r=>kd==='all'||r.kind===kd),{search:['path'],label:t('cx_table_h'),onRow:r=>openFile(r.path),caption:t('cx_table_h'),toolsExtra:h('label',{style:'font-size:13px;color:var(--muted)'},[t('kind_filter')+': ',ksel])});
    b.appendChild(h('div',{class:'card',style:'margin-top:16px'},[h('h3',{text:t('cx_table_h')}),h('p',{class:'note',style:'margin:0 0 8px',text:t('cx_def')}),tbl.el]));}
});
