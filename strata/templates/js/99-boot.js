/* ===== 99 açılış ===== */
(function boot(){
  applyStatic();themeLabel();
  const M=D.meta||{};
  $('repoName').textContent=M.repo_name||'—';
  $('range').textContent=(M.first_commit||M.last_commit)?day(M.first_commit)+'  →  '+day(M.last_commit):'';
  [[M.commits,'commits'],[M.authors,'authors'],[M.files_alive,'files'],[M.lines_alive,'lines'],[M.version||'—','version']].forEach(p=>{
    $('stats').appendChild(h('div',{class:'stat'},[h('b',{text:typeof p[0]==='string'?p[0]:fmt(p[0])}),h('span',{text:t(p[1])})]));});
  $('foot').textContent=t('foot')+(M.generated_at?'  ·  '+day(M.generated_at):'');
  /* bölümleri DOM sırasına göre bağla ve numarala */
  const byId={};SECS.forEach(sc=>{byId[sc.id]=sc;});
  Array.from(document.querySelectorAll('main > section')).forEach((el,i)=>{const id=el.getAttribute('data-sec'),sc=byId[id];if(!sc)return;
    sc.el=el;sc.box=$('b-'+id);SECBY[id]=sc;const sm=el.querySelector('h2 small');if(sm)sm.textContent=(i<9?'0':'')+(i+1);});
  SECS.splice(0,SECS.length,...Array.from(document.querySelectorAll('main > section')).map(el=>byId[el.getAttribute('data-sec')]).filter(Boolean));
  SECS.forEach(sc=>{if(sc.id!=='health'&&sc.id!=='story')sc.box.classList.add('pending');});
  renderSec(SECBY.health);renderSec(SECBY.story);
  perfMark('strata-first-section');
  requestAnimationFrame(()=>perfMark('strata-first-paint'));
  setupObservers();
  if(location.hash)applyHash();
  perfMark('strata-ready');
})();
