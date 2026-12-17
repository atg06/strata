/* ===== 90 yönlendirme: bölümler, tembel çizim, scroll-spy, derin bağlantı, klavye ===== */
const state={section:null,file:null,author:null};
const SECBY={};let navLock=0;
function renderSec(sec){
  if(!sec||sec.done)return;sec.done=true;sec.box.classList.remove('pending');
  try{sec.render(sec.box);}catch(err){clear(sec.box);empty(sec.box,t('render_err'));try{console.warn('strata:',sec.id,err);}catch(e){}}}
function renderSectionById(id){renderSec(SECBY[id]);}
function normSection(v){v=String(v||'').replace(/^#/,'').replace(/^sec-/,'');return SECBY[v]?v:null;}
function enc(v){return encodeURIComponent(v).replace(/%2F/gi,'/').replace(/%20/g,'%20');}
function buildHash(){
  if(state.file)return '#file='+enc(state.file);
  const p=[];if(state.section)p.push('section='+state.section);if(state.author&&state.section==='knowledge')p.push('author='+enc(state.author));
  return p.length?'#'+p.join('&'):'';}
let hashTimer=0;
function syncHash(){try{const hs=buildHash(),cur=location.hash;if(hs===cur||(hs===''&&cur===''))return;
  history.replaceState(null,'',hs?hs:location.pathname+location.search);}catch(e){}}
function parseHash(){const out={},hs=location.hash.replace(/^#/,'');if(!hs)return out;
  if(hs.indexOf('=')<0){const k=normSection(hs);if(k)out.section=k;return out;}
  hs.split('&').forEach(kv=>{const i=kv.indexOf('=');if(i<1)return;let v=kv.slice(i+1);try{v=decodeURIComponent(v.replace(/\+/g,'%2B'));}catch(e){}out[kv.slice(0,i)]=v;});
  return out;}
function setActiveNav(key){
  document.querySelectorAll('#navlinks a').forEach(a=>{const on=a.getAttribute('data-sec')===key;if(on){a.setAttribute('aria-current','true');
    const box=$('navlinks'),l=a.offsetLeft-box.clientWidth/2+a.clientWidth/2;try{box.scrollTo({left:Math.max(0,l),behavior:RM?'auto':'smooth'});}catch(e){box.scrollLeft=Math.max(0,l);}}
    else a.removeAttribute('aria-current');});}
function goSection(key){
  const sec=SECBY[key];if(!sec)return;renderSec(sec);state.section=key;if(key!=='knowledge')state.author=null;setActiveNav(key);navLock=performance.now()+900;
  function jump(){const top=sec.el.getBoundingClientRect().top+window.pageYOffset-62;window.scrollTo({top:Math.max(0,top),behavior:'instant'});}
  jump();setTimeout(()=>{if(performance.now()<navLock)jump();},250);setTimeout(()=>{if(performance.now()<navLock+200)jump();},700);
  sec.el.classList.remove('flash');void sec.el.offsetWidth;sec.el.classList.add('flash');
  const hd=sec.el.querySelector('h2');if(hd){hd.setAttribute('tabindex','-1');try{hd.focus({preventScroll:true});}catch(e){}}
  if(state.file){/* çekmece açıkken bölüme gitmek çekmeceyi kapatmaz */}
  syncHash();}
function goTop(){state.section=null;setActiveNav(null);navLock=performance.now()+600;window.scrollTo({top:0,behavior:'instant'});syncHash();}
function applyHash(){const q=parseHash();
  if(q.section&&normSection(q.section))goSection(normSection(q.section));
  if(q.author){selectAuthor(q.author,true);}
  if(q.file){openFile(q.file);}
  else if(!drawer.hidden&&!q.file&&location.hash==='')closeDrawer();}
window.addEventListener('hashchange',applyHash);

/* ---------- klavye ---------- */
const GMAP={};Object.keys(SECKEY).forEach(k=>{GMAP[SECKEY[k]]=k;});
let gPending=0;
function isTyping(el){if(!el)return false;const tg=el.tagName;if(tg==='TEXTAREA'||tg==='SELECT'||el.isContentEditable)return true;if(tg==='INPUT'){const ty=(el.type||'').toLowerCase();return !(ty==='range'||ty==='checkbox'||ty==='button'||ty==='radio');}return false;}
document.addEventListener('keydown',e=>{
  const k=e.key,mod=e.ctrlKey||e.metaKey;
  if(mod&&!e.altKey&&k.toLowerCase()==='k'){e.preventDefault();pal.hidden?openPalette():closePalette();return;}
  if(k==='Escape'){if(!helpEl.hidden){closeHelp();e.preventDefault();return;}if(!pal.hidden){closePalette();e.preventDefault();return;}if(!drawer.hidden){closeDrawer();e.preventDefault();}return;}
  if(mod||e.altKey)return;
  if(!pal.hidden||!helpEl.hidden)return;
  if(isTyping(e.target))return;
  if(gPending){const key=GMAP[k.toLowerCase()];gPending=0;if(key){e.preventDefault();goSection(key);return;}}
  if(k==='?'){e.preventDefault();openHelp();return;}
  if(k==='/'){e.preventDefault();openPalette();return;}
  if(k==='g'||k==='G'){gPending=1;clearTimeout(hashTimer);hashTimer=setTimeout(()=>{gPending=0;},1200);return;}
  if((k==='ArrowLeft'||k==='ArrowRight')&&tmNav&&e.target.type!=='range'&&(state.section==='timemachine'||tmNav.el.contains(e.target))){e.preventDefault();tmNav.step(k==='ArrowLeft'?-1:1);}
});

/* ---------- tembel çizim + scroll-spy ---------- */
function setupObservers(){
  const links=document.querySelectorAll('#navlinks a');
  links.forEach(a=>a.addEventListener('click',ev=>{if(ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.button)return;const key=a.getAttribute('data-sec');if(key){ev.preventDefault();goSection(key);}}));
  const brand=document.querySelector('nav.top .brand');if(brand)brand.addEventListener('click',ev=>{ev.preventDefault();goTop();});
  const hc=$('heroHealth');if(hc)hc.addEventListener('click',ev=>{ev.preventDefault();goSection('health');});
  const sk=document.querySelector('.skip');if(sk)sk.addEventListener('click',ev=>{ev.preventDefault();goSection('health');});
  if(!('IntersectionObserver' in window)){SECS.forEach(renderSec);return;}
  const lazy=new IntersectionObserver(es=>{es.forEach(en=>{if(en.isIntersecting){const sec=SECBY[en.target.getAttribute('data-sec')];if(sec&&!sec.done){/* ana iş parçacığını bölmemek için bir sonraki boşta çiz */renderSec(sec);}lazy.unobserve(en.target);}});},{rootMargin:'700px 0px'});
  const spy=new IntersectionObserver(es=>{if(performance.now()<navLock)return;
    let hit=null;es.forEach(en=>{if(en.isIntersecting)hit=en.target.getAttribute('data-sec');});
    if(window.pageYOffset<120){if(state.section){state.section=null;setActiveNav(null);syncHash();}return;}
    if(hit&&hit!==state.section){state.section=hit;if(hit!=='knowledge')state.author=null;setActiveNav(hit);syncHash();}},{rootMargin:'-30% 0px -65% 0px'});
  SECS.forEach(sec=>{if(!sec.done)lazy.observe(sec.el);spy.observe(sec.el);});}

/* ---------- yazdırma: tüm bölümler çizilir ---------- */
window.addEventListener('beforeprint',()=>{SECS.forEach(renderSec);if(tmNav)tmNav.stop();});
