(()=>{'use strict';const zh=document.documentElement.lang.startsWith('zh'),reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;const motion=(el,frames,options={})=>{if(!reduce&&el&&el.animate)el.animate(frames,{duration:900,easing:'cubic-bezier(.2,.75,.2,1)',...options})};const sections=document.querySelectorAll('.site-home main>section');const io=new IntersectionObserver(entries=>entries.forEach(({target:s,isIntersecting:v})=>{if(!v)return;io.unobserve(s);if(s.matches('.workflow-section')){s.querySelectorAll('article').forEach((a,i)=>motion(a,[{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0 0 0)'}],{delay:i*130,fill:'backwards'}))}else if(s.matches('.layers-section')){s.querySelectorAll('article').forEach((a,i)=>motion(a,[{transform:'translateX('+((i%2?1:-1)*32)+'px) scale(.97)'},{transform:'none'}],{delay:i*90,fill:'backwards'}))}else if(s.matches('.principle-section,.manifesto-band')){motion(s.querySelector('p,.principle-quote'),[{clipPath:'inset(0 0 100% 0)'},{clipPath:'inset(0 0 0 0)'}],{duration:1100})}else if(s.matches('.architecture-section')){motion(s.querySelector('.architecture-visual'),[{clipPath:'inset(0 48% 0 48%)'},{clipPath:'inset(0 0 0 0)'}])}else if(s.matches('.ingot-hero')){motion(s.querySelector('h1'),[{clipPath:'inset(0 0 100% 0)'},{clipPath:'inset(0 0 0 0)'}]);motion(s.querySelector('.specimen'),[{transform:'scale(.94)'},{transform:'none'}],{duration:1400})}}),{threshold:.18});sections.forEach(s=>io.observe(s));document.querySelectorAll('.atlas-strip').forEach(strip=>{const bar=document.createElement('div');bar.className='atlas-controls';for(const dir of [-1,1]){const b=document.createElement('button');b.type='button';b.textContent=dir<0?'←':'→';b.setAttribute('aria-label',dir<0?(zh?'上一张':'Previous diagram'):(zh?'下一张':'Next diagram'));b.onclick=()=>strip.scrollBy({left:dir*strip.clientWidth*.75,behavior:reduce?'instant':'smooth'});bar.append(b)}strip.before(bar)});document.querySelectorAll('.docs article pre').forEach(pre=>{const b=document.createElement('button');b.type='button';b.className='copy-code';b.textContent=zh?'复制':'Copy';b.onclick=async()=>{try{await navigator.clipboard.writeText(pre.querySelector('code')?.textContent||pre.textContent.replace(b.textContent,''));b.textContent=zh?'已复制':'Copied'}catch{b.textContent=zh?'复制失败':'Failed'}setTimeout(()=>b.textContent=zh?'复制':'Copy',1500)};pre.append(b)});document.querySelectorAll('.docs-atlas-figure img').forEach(img=>{if(img.closest('a'))return;const a=document.createElement('a');a.href=img.src;a.target='_blank';a.rel='noopener';img.replaceWith(a);a.append(img);a.setAttribute('aria-label',img.alt||'Open SVG')})})();
(()=>{'use strict';const zh=document.documentElement.lang.startsWith('zh'),reduced=matchMedia('(prefers-reduced-motion: reduce)');const filter=document.querySelector('#doc-filter');if(filter){const links=[...document.querySelectorAll('.sidebar nav a')],status=document.querySelector('#doc-filter-status');filter.addEventListener('input',()=>{const q=filter.value.trim().toLowerCase();let n=0;links.forEach(a=>{const show=(a.textContent+' '+a.getAttribute('href')).toLowerCase().includes(q);a.hidden=!show;if(show)n++});status.textContent=q?(zh?n+' 项匹配':n+' matching pages'):''})}const article=document.querySelector('.docs article');if(article){const headings=[...article.querySelectorAll('h2[id],h3[id]')];if(headings.length>1){const toc=document.createElement('nav');toc.className='page-toc';toc.setAttribute('aria-label',zh?'本页目录':'On this page');const label=document.createElement('strong');label.textContent=zh?'本页目录':'On this page';toc.append(label);const items=headings.map(h=>{const a=document.createElement('a');a.href='#'+encodeURIComponent(h.id);a.textContent=h.textContent.replace(/¶$/,'').trim();if(h.tagName==='H3')a.className='toc-sub';toc.append(a);return a});article.after(toc);const update=()=>{let active=0;headings.forEach((h,i)=>{if(h.getBoundingClientRect().top<130)active=i});items.forEach((a,i)=>{if(i===active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')})};let queued=false;window.addEventListener('scroll',()=>{if(!queued){queued=true;requestAnimationFrame(()=>{update();queued=false})}},{passive:true});update()}}})();
(()=>{
const sidebar=document.querySelector('.docs>.sidebar'),nav=document.querySelector('header .nav');
if(!sidebar||!nav)return;
const zh=document.documentElement.lang.startsWith('zh'),mobile=matchMedia('(max-width:700px)');
const trigger=document.createElement('button');trigger.type='button';trigger.className='doc-drawer-trigger';trigger.textContent=zh?'☰ 文档':'☰ Docs';trigger.setAttribute('aria-expanded','false');trigger.setAttribute('aria-controls','doc-drawer');
const drawer=document.createElement('dialog');drawer.id='doc-drawer';drawer.className='doc-drawer';drawer.setAttribute('aria-label',zh?'文档导航':'Documentation navigation');
const head=document.createElement('div');head.className='doc-drawer-head';const title=document.createElement('strong');title.textContent=zh?'文档导航':'Documentation';const close=document.createElement('button');close.type='button';close.className='doc-drawer-close';close.textContent=zh?'关闭':'Close';head.append(title,close);drawer.append(head);document.body.append(drawer);nav.prepend(trigger);
const anchor=document.createComment('desktop navigation');sidebar.before(anchor);
let closing=false;let closeTimer;const dismiss=()=>{if(!drawer.open||closing)return;closing=true;drawer.classList.remove('drawer-visible');const finish=()=>{clearTimeout(closeTimer);if(drawer.open)drawer.close();closing=false};if(matchMedia('(prefers-reduced-motion: reduce)').matches)finish();else closeTimer=setTimeout(finish,260)};
const sync=()=>{if(mobile.matches){drawer.append(sidebar)}else{if(drawer.open)drawer.close();anchor.after(sidebar)}};
trigger.addEventListener('click',()=>{if(!drawer.open){drawer.showModal();drawer.getBoundingClientRect();drawer.classList.add('drawer-visible');trigger.setAttribute('aria-expanded','true');close.focus()}});
close.addEventListener('click',dismiss);
drawer.addEventListener('cancel',e=>{e.preventDefault();dismiss()});
drawer.addEventListener('close',()=>{clearTimeout(closeTimer);closing=false;drawer.classList.remove('drawer-visible');trigger.setAttribute('aria-expanded','false');if(mobile.matches)trigger.focus()});
drawer.addEventListener('click',e=>{if(e.target===drawer){const r=drawer.getBoundingClientRect();if(e.clientX>r.right||e.clientX<r.left||e.clientY>r.bottom||e.clientY<r.top)dismiss()}});
sidebar.addEventListener('click',e=>{if(drawer.open&&e.target.closest('nav a'))drawer.close()});
mobile.addEventListener('change',sync);sync();
})();

(()=> {
  const main=document.querySelector('.site-home main');
  if(!main)return;
  const pages=[...main.querySelectorAll(':scope > section')];
  if(!pages.length)return;
  const contents=pages.map(page=>{const content=document.createElement('div');content.className='chapter-content';while(page.firstChild)content.append(page.firstChild);page.append(content);return content});
  const fit=()=>{contents.forEach((content,i)=>{const page=pages[i];const scale=Math.min(1,page.clientHeight/Math.max(1,content.offsetHeight),page.clientWidth/Math.max(1,content.offsetWidth));content.style.setProperty('--chapter-scale',String(scale))})};
  const observer=new ResizeObserver(fit);contents.forEach(content=>observer.observe(content));observer.observe(main);document.fonts.ready.then(fit);fit();
  let index=0, gesture=null, wheelTime=0, wheelLocked=false;
  const go=(i,smooth=true)=>{
    index=Math.max(0,Math.min(pages.length-1,i));
    main.scrollTo({top:index*main.clientHeight,behavior:smooth&&!matchMedia('(prefers-reduced-motion: reduce)').matches?'smooth':'instant'});
  };
  const canScroll=()=>false;
  main.style.scrollSnapType='none';
  main.style.overflowY='hidden';
  main.addEventListener('touchstart',e=>{
    gesture=e.touches.length===1?{x:e.touches[0].clientX,y:e.touches[0].clientY,i:index,mode:null}:null;
  },{passive:true});
  main.addEventListener('touchmove',e=>{
    if(!gesture||e.touches.length!==1)return;
    const dy=gesture.y-e.touches[0].clientY,dx=gesture.x-e.touches[0].clientX;
    if(!gesture.mode&&Math.max(Math.abs(dx),Math.abs(dy))>8)
      gesture.mode=Math.abs(dx)>=Math.abs(dy)?'horizontal':canScroll(pages[gesture.i],dy)?'inside':'page';
    if(gesture.mode==='page'&&e.cancelable)e.preventDefault();
  },{passive:false});
  main.addEventListener('touchend',e=>{
    if(!gesture)return;
    const g=gesture;gesture=null;
    const dy=g.y-e.changedTouches[0].clientY;
    if(g.mode==='page'&&Math.abs(dy)>40){if(e.cancelable)e.preventDefault();go(g.i+Math.sign(dy))}
  },{passive:false});
  main.addEventListener('touchcancel',()=>{gesture=null},{passive:true});
  main.addEventListener('wheel',e=>{
    if(e.ctrlKey||Math.abs(e.deltaX)>Math.abs(e.deltaY))return;
    const now=performance.now();
    if(now-wheelTime>240)wheelLocked=false;
    wheelTime=now;
    if(!wheelLocked&&canScroll(pages[index],e.deltaY))return;
    e.preventDefault();
    if(wheelLocked||Math.abs(e.deltaY)<3)return;
    wheelLocked=true;go(index+Math.sign(e.deltaY));
  },{passive:false});
  main.addEventListener('keydown',e=>{
    if(e.target.closest('input,textarea,select,button,a'))return;
    const d={ArrowDown:1,PageDown:1,ArrowUp:-1,PageUp:-1}[e.key];
    if(d&&!canScroll(pages[index],d)){e.preventDefault();go(index+d)}
  });
  main.tabIndex=0;
  new ResizeObserver(()=>go(index,false)).observe(main);
})();
