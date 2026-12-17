/* ===== 10 sağlık ===== */
const GRADES=[['A',85,100],['B',70,85],['C',55,70],['D',40,55],['F',0,40]];
function gradeOf(sc){sc=num(sc);for(let i=0;i<GRADES.length;i++)if(sc>=GRADES[i][1])return GRADES[i][0];return 'F';}
const HC_SEC={bus_factor:'bedrock',abandonment:'knowledge',hotspot_concentration:'erosion',fix_trend:'defects',coupling_density:'faults',complexity:'complexity'};
function hcValue(c){const v=c.value;if(v==null)return '—';
  switch(c.id){
    case 'bus_factor':return fmt(v);
    case 'abandonment':case 'hotspot_concentration':return p100(v);
    case 'fix_trend':{const x=num(v)*100;return (x>0?'+':'')+fmt1(x,1)+' '+t('pp');}
    case 'coupling_density':return num(v).toFixed(2);
    case 'complexity':return num(v).toFixed(2);}
  return String(v);}
function gaugeSvg(score,grade){
  const R=88,C=2*Math.PI*R,RB=108,CB=2*Math.PI*RB;
  const svg=s('svg',{viewBox:'0 0 240 240',class:'gauge g-'+grade,role:'img','aria-label':t('gauge_aria',{score:Math.round(score),grade:grade})});
  GRADES.forEach(g=>{const len=(g[2]-g[1])/100*CB;
    svg.appendChild(s('circle',{class:'band',cx:120,cy:120,r:RB,'stroke-width':6,stroke:'var(--g-'+g[0].toLowerCase()+')','stroke-dasharray':Math.max(0,len-3).toFixed(2)+' '+CB.toFixed(2),'stroke-dashoffset':(-g[1]/100*CB).toFixed(2),transform:'rotate(-90 120 120)',opacity:g[0]===grade?1:.55}));});
  svg.appendChild(s('circle',{class:'trk',cx:120,cy:120,r:R,'stroke-width':16}));
  const arc=s('circle',{class:'arc',cx:120,cy:120,r:R,'stroke-width':16,transform:'rotate(-90 120 120)','stroke-dasharray':'0 '+C.toFixed(2)});svg.appendChild(arc);
  const mk=s('g',{class:'mk'},[s('circle',{cx:120,cy:120-RB,r:7})]);mk.style.transform='rotate(0deg)';svg.appendChild(mk);
  const sc=s('text',{class:'sc',x:120,y:132,text:'0'});svg.appendChild(sc);
  svg.appendChild(s('text',{class:'gr',x:120,y:160,text:grade}));
  function go(){const len=clamp(score,0,100)/100*C;arc.style.strokeDasharray=len.toFixed(2)+' '+C.toFixed(2);mk.style.transform='rotate('+(clamp(score,0,100)*3.6).toFixed(1)+'deg)';}
  if(RM){go();sc.textContent=String(Math.round(score));}
  else{requestAnimationFrame(()=>requestAnimationFrame(go));const t0=performance.now(),dur=1100;
    (function tick(now){const f=clamp((now-t0)/dur,0,1),e=1-Math.pow(1-f,3);sc.textContent=String(Math.round(score*e));if(f<1)requestAnimationFrame(tick);})(t0);}
  return svg;}

defSection('health',function(b){
  const H=D.health;if(!H||typeof H!=='object'||H.score==null)return empty(b);
  const score=clamp(num(H.score),0,100),grade=H.grade&&/^[A-F]$/.test(H.grade)?H.grade:gradeOf(score);
  const comps=arr(H.components).filter(c=>c&&c.id);
  const worst=comps.slice().sort((a,c)=>num(a.score)-num(c.score)).slice(0,2).filter(c=>num(c.score)<70);
  const gcard=h('div',{class:'card gauge-card g-'+grade},[gaugeSvg(score,grade),
    h('p',{class:'verdict',text:t('grade_'+grade)}),
    h('div',{class:'scale',role:'img','aria-label':t('scale_aria')},GRADES.slice().reverse().map(g=>h('span',{class:'s-'+g[0]+(g[0]===grade?' on':''),text:g[0]}))),
    h('div',{class:'scale-n','aria-hidden':'true'},[h('span',{text:'0'}),h('span',{text:'40'}),h('span',{text:'55'}),h('span',{text:'70'}),h('span',{text:'85'}),h('span',{text:'100'})]),
    worst.length?h('div',{class:'weak'},[h('span',{class:'note',text:t('weakest')+':'})].concat(worst.map(c=>h('button',{type:'button',class:'chip bad',style:'cursor:pointer',onclick:()=>goSection(HC_SEC[c.id]||'health'),text:hcLabel(c)+' '+Math.round(num(c.score))})))):null]);
  const weakId=comps.length?comps.slice().sort((a,c)=>num(a.score)-num(c.score))[0].id:null;
  const cards=h('div',{class:'hcards'},comps.map(c=>{
    const sc=clamp(num(c.score),0,100),g=gradeOf(sc),loss=num(c.weight)*(100-sc);
    const bar=h('i');setTimeout(()=>{bar.style.width=sc+'%';},RM?0:60);if(RM)bar.style.transition='none';
    return h('article',{class:'hc g-'+g+(sc<45?' low':''),'aria-label':hcLabel(c)+' '+Math.round(sc)},[
      c.id===weakId&&sc<70?h('span',{class:'badge',text:t('weakest_link')}):null,
      h('header',null,[h('h3',{text:hcLabel(c)}),h('span',{class:'w',text:t('weight')+' '+Math.round(num(c.weight)*100)+'%'})]),
      h('div',{class:'sv'},[h('b',{text:String(Math.round(sc))}),h('span',{text:g+' · '+t('value')+': '+hcValue(c)})]),
      h('div',{class:'mb',role:'img','aria-label':Math.round(sc)+'/100'},[bar]),
      h('p',{text:c.explanation||''}),
      c.advice?h('div',{class:'adv'},[h('b',{text:t('advice')+': '}),c.advice]):null,
      HC_SEC[c.id]?h('button',{type:'button',class:'lnk more',onclick:()=>goSection(HC_SEC[c.id]),text:t('details')+' →'}):null,
      h('div',{class:'sr-only',text:t('loss')+': '+loss.toFixed(1)})]);}));
  b.appendChild(h('div',{class:'hlth'},[gcard,comps.length?cards:h('div',{class:'empty',text:t('empty')})]));
  b.appendChild(srTable(t('h_health'),[t('component'),t('score'),t('weight'),t('value')],comps.map(c=>[hcLabel(c),Math.round(num(c.score)),Math.round(num(c.weight)*100)+'%',hcValue(c)])));
  const chip=$('heroHealth');if(chip){chip.hidden=false;chip.className='hchip g-'+grade;clear(chip);chip.appendChild(h('b',{text:grade}));chip.appendChild(document.createTextNode(t('health_chip',{score:Math.round(score)})));}
});
function hcLabel(c){const k='hc_'+c.id;return T[LANG][k]||T.tr[k]?t(k):String(c.label||c.id);}
