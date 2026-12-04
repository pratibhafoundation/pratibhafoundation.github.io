'use strict';
const menu=document.querySelector('.menu'), nav=document.querySelector('#navigation');
function closeMenu(){nav?.classList.remove('open');menu?.setAttribute('aria-expanded','false');}
menu?.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));});
nav?.querySelectorAll('a').forEach(a=>a.addEventListener('click',closeMenu));
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav?.classList.contains('open')){closeMenu();menu.focus();}});
document.querySelectorAll('img[src]').forEach(i=>{const fail=()=>{i.hidden=true;};i.addEventListener('error',fail);if(i.complete&&!i.naturalWidth&&i.getAttribute('src'))fail();});
const filter=document.querySelector('#gallery-filter');filter?.addEventListener('input',()=>{let n=0;document.querySelectorAll('[data-filter]').forEach(el=>{el.hidden=!el.dataset.filter.includes(filter.value.trim().toLowerCase());if(!el.hidden)n++;});document.querySelector('#gallery-count').textContent=n+' albums';});
const dialog=document.querySelector('.gallery-dialog');if(dialog&&dialog.showModal){document.querySelectorAll('.photo-link').forEach(a=>a.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;e.preventDefault();const img=dialog.querySelector('img');img.src=a.href;img.alt=a.querySelector('img').alt;dialog.showModal();}));dialog.querySelector('button').addEventListener('click',()=>dialog.close());dialog.addEventListener('close',()=>dialog.querySelector('img').removeAttribute('src'));}
const search=document.querySelector('#site-search');if(search){fetch('../search-index.json').then(r=>{if(!r.ok)throw Error('Search unavailable');return r.json();}).then(data=>{const results=document.querySelector('#results'),status=document.querySelector('#search-status');function update(){const q=search.value.trim().toLowerCase();results.replaceChildren();const matches=data.filter(x=>!['admin','search'].includes(x.path)&&(!q||(x.title+' '+x.description).toLowerCase().includes(q)));for(const x of matches){const a=document.createElement('a');a.className='panel';a.href='../'+(x.path?x.path+'/':'');const h=document.createElement('h3');h.textContent=x.title;const p=document.createElement('p');p.textContent=x.description;a.append(h,p);results.append(a);}status.textContent=matches.length+' pages found';}search.addEventListener('input',update);update();}).catch(()=>{document.querySelector('#search-status').textContent='Search is unavailable. Use the navigation menu.';});}

/* Hybrid carousel. Permanent programme messages stay available in the
   programme cards below; only the selected message is keyboard-accessible. */
document.querySelectorAll('.hybrid-hero').forEach(root=>{
 const slides=[...root.querySelectorAll('.hero-slide')],messages=[...root.querySelectorAll('.slide-message')],tiles=[...root.querySelectorAll('.slide-tile')];
 const controls=root.querySelector('.hybrid-controls'),toggle=root.querySelector('.slider-toggle'),position=root.querySelector('.slide-position'),region=root.querySelector('.hero-copy');
 const stage=root.querySelector('.hero-grid');
 if(!slides.length||!controls||!stage)return;
 const motion=matchMedia('(prefers-reduced-motion: reduce)'),mobile=matchMedia('(max-width: 720px), (pointer: coarse)');
 let current=0,requested=0,requestVersion=0,timer=null,paused=motion.matches||mobile.matches,hover=false,focused=false,touch=null,pendingAuto=false,explicitPlay=false;
 const preparations=new Map();
 const interval=Math.max(10000,Math.min(20000,Number(root.querySelector('.hero-slider').dataset.interval)||12000));
 const eligible=()=>tiles.map((t,i)=>!t.hidden?i:-1).filter(i=>i>=0);
 function stop(){if(timer!==null){clearTimeout(timer);timer=null;}}
 function sync(){
   const available=eligible(),index=available.indexOf(current);
   toggle.textContent=paused?'Play':'Pause';
   toggle.setAttribute('aria-label',paused?'Start automatic slideshow':'Pause automatic slideshow');
   region.setAttribute('aria-live',paused?'polite':'off');
   position.textContent=(index+1)+' / '+available.length;
   controls.hidden=available.length<2;
 }
 // Prime eligible photos at low priority; never fade into an undecoded image.
 function prepare(i){
   if(preparations.has(i))return preparations.get(i);
   const slide=slides[i],image=slide.querySelector('img');
   if(!image){slide.dataset.imageState='ready';return Promise.resolve();}
   slide.dataset.imageState='loading';
   if(image.hasAttribute('data-src')){
     image.src=image.dataset.src;
     image.removeAttribute('data-src');
   }
   const ready=image.decode().then(()=>{
     slide.dataset.imageState='ready';
   },()=>{
     image.hidden=true;
     slide.dataset.imageState='error';
   });
   preparations.set(i,ready);
   return ready;
 }
 function commit(i){
   const previous=current;
   current=i;requested=i;pendingAuto=false;
   messages.forEach((m,k)=>{m.classList.toggle('is-active',k===i);m.setAttribute('aria-hidden',String(k!==i));m.inert=k!==i;});
   // Only the incoming slide animates. Keep an opaque outgoing layer beneath it.
   slides.forEach((s,k)=>{
     s.classList.toggle('is-underlay',k===previous&&k!==i&&!s.hidden);
     s.classList.toggle('is-active',k===i);
     s.setAttribute('aria-hidden',String(k!==i));
   });
   tiles.forEach((t,k)=>t.setAttribute('aria-current',String(k===i)));
   sync();
 }
 function show(i,automatic=false){
   if(!eligible().includes(i))return;
   requested=i;pendingAuto=false;
   const version=++requestVersion;
   if(i===current){sync();prepare(i);return;}
   const slide=slides[i];
   if(slide.dataset.imageState==='ready'||slide.dataset.imageState==='error'){
     commit(i);return;
   }
   pendingAuto=automatic;
   prepare(i).then(()=>{
     if(version===requestVersion&&eligible().includes(i)){commit(i);schedule();}
   });
 }
 function step(dir,automatic=false){
   const available=eligible(),i=available.indexOf(requested);
   if(available.length)show(available[((i<0?0:i)+dir+available.length)%available.length],automatic);
 }
 function cancelPendingAuto(){
   if(pendingAuto){++requestVersion;requested=current;pendingAuto=false;}
 }
 function schedule(){
   // Routine event refreshes and duplicate focus notifications must not
   // postpone an already scheduled rotation. Only a real pause cancels it.
   if(paused||(!explicitPlay&&hover)||focused||document.hidden||eligible().length<2){
     stop();cancelPendingAuto();return;
   }
   if(timer===null&&!pendingAuto)timer=setTimeout(()=>{
     timer=null;step(1,true);schedule();
   },interval);
 }
 function pause(){
   paused=true;explicitPlay=false;stop();cancelPendingAuto();sync();
 }
 function manual(i){pause();show(i);schedule();}
 function manualStep(dir){pause();step(dir);schedule();}
 function todayIST(){const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());const value=k=>parts.find(p=>p.type===k).value;return value('year')+'-'+value('month')+'-'+value('day');}
 function refreshCampaign(){
   const today=todayIST();
   let chosen=false;
   tiles.forEach((t,i)=>{
     if(!t.dataset.start)return;
     const available=!chosen&&t.dataset.start<=today&&today<=t.dataset.end;
     if(available)chosen=true;
     if(!available&&(messages[i].contains(document.activeElement)||t===document.activeElement))tiles[0].focus();
     t.hidden=messages[i].hidden=slides[i].hidden=!available;
   });
   const available=eligible();
   if(!available.includes(requested)){requested=current;++requestVersion;pendingAuto=false;}
   // An expired campaign must not remain active while its replacement loads.
   if(!available.includes(current)){
     const first=available[0];
     if(first!==undefined){stop();++requestVersion;commit(first);prepare(first);}
   }else sync();
   available.forEach(prepare);
   schedule();
 }
 slides.forEach(s=>{const image=s.querySelector('img');if(image){const fail=()=>{image.hidden=true;};image.addEventListener('error',fail);if(image.hasAttribute('src')&&image.complete&&!image.naturalWidth)fail();}});
 root.querySelector('[data-prev]').addEventListener('click',()=>manualStep(-1));
 root.querySelector('[data-next]').addEventListener('click',()=>manualStep(1));
 tiles.forEach((t,i)=>t.addEventListener('click',()=>manual(i)));
 toggle.addEventListener('click',()=>{
   if(!paused){pause();return;}
   // Play is an explicit command, not merely a timer permission. Advance
   // immediately to give visible feedback, then use the configured interval.
   // Incidental mouse hover cannot override deliberate playback.
   paused=false;explicitPlay=true;focused=false;
   stop();++requestVersion;requested=current;pendingAuto=false;
   sync();
   if(!document.hidden&&eligible().length>1)step(1,true);
   schedule();
 });
 // Controls are deliberately outside the hover/focus pause region.
 // A visitor need not move the pointer or blur Play for rotation to resume.
 stage.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'){hover=true;schedule();}});
 stage.addEventListener('pointerleave',()=>{hover=false;schedule();});
 stage.addEventListener('focusin',()=>{focused=true;schedule();});
 stage.addEventListener('focusout',e=>{if(!stage.contains(e.relatedTarget)){focused=false;schedule();}});
 root.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();manualStep(e.key==='ArrowLeft'?-1:1);}});
 root.addEventListener('touchstart',e=>{const p=e.changedTouches[0];touch={x:p.clientX,y:p.clientY};},{passive:true});
 root.addEventListener('touchend',e=>{if(!touch)return;const p=e.changedTouches[0],dx=p.clientX-touch.x,dy=p.clientY-touch.y;touch=null;if(Math.abs(dx)>55&&Math.abs(dx)>Math.abs(dy)*1.5)manualStep(dx>0?-1:1);},{passive:true});
 root.addEventListener('touchcancel',()=>{touch=null;},{passive:true});
 document.addEventListener('visibilitychange',refreshCampaign);
 for(const q of [motion,mobile])q.addEventListener('change',e=>{if(e.matches)pause();else sync();schedule();});
 if(tiles.some(t=>t.dataset.start))setInterval(refreshCampaign,60000);
 refreshCampaign();show(0);schedule();
});

/* Preview-only design comparison; CMS controls the published default. */
(()=>{
 const valid=['roots','hope','editorial','master'],body=document.body,defaultTheme=body.dataset.theme||'editorial';
 const requested=new URLSearchParams(location.search).get('theme');
 function layout(t){
   const hero=document.querySelector('.hero-grid'),content=document.querySelector('.home-content');
   if(!hero||!content)return;
   const copy=hero.querySelector('.hero-copy'),slider=hero.querySelector('.hero-slider'),quick=hero.querySelector('.hero-quicklinks');
   if(t==='roots'){hero.append(slider,copy,quick);}
   else if(t==='hope'){hero.append(copy,quick,slider);}
   else{hero.append(copy,slider,quick);}
   const strip=content.querySelector('.strip'),mission=content.querySelector('.mission'),programmes=content.querySelector('.programme-section');
   const impact=content.querySelector('.impact-section');
   if(strip&&mission&&programmes){if(t==='roots'){strip.after(mission,programmes);if(impact)programmes.after(impact);}else if(t==='editorial'||t==='master'){strip.after(...[impact,programmes,mission].filter(Boolean));}else{strip.after(programmes,mission);if(impact)mission.after(impact);}}
 }
 const selected=valid.includes(requested)?requested:defaultTheme;
 body.dataset.theme=selected;
 layout(selected);
})();

/* Progressive impact count-up. Static final figures remain available to assistive technology. */
(()=>{const nodes=[...document.querySelectorAll('[data-count]')];if(!nodes.length||matchMedia('(prefers-reduced-motion: reduce)').matches||!('IntersectionObserver'in window))return;
 const target=document.querySelector('.impact-grid');const observer=new IntersectionObserver(entries=>{if(!entries.some(e=>e.isIntersecting))return;observer.disconnect();const start=performance.now(),duration=1000;function draw(now){const p=Math.min(1,(now-start)/duration),ease=1-Math.pow(1-p,3);nodes.forEach(el=>{const n=Number(el.dataset.count);el.textContent=p===1?el.dataset.final:Math.round(n*ease).toLocaleString('en-US')+(el.dataset.suffix||'');});if(p<1)requestAnimationFrame(draw);}nodes.forEach(el=>el.dataset.final=el.textContent);requestAnimationFrame(draw);},{threshold:.15});observer.observe(target);})();


/* Event promotion and archive lifecycle. India-local calendar dates, refreshed
   at least once per minute and when the visitor returns to the tab. */
(()=>{
 const nodes=[...document.querySelectorAll('[data-event-surface]')];
 if(!nodes.length)return;
 const hiddenKeys=new Set();
 function stored(key){try{return sessionStorage.getItem(key)==='1'||hiddenKeys.has(key);}catch{return hiddenKeys.has(key);}}
 function remember(key){hiddenKeys.add(key);try{sessionStorage.setItem(key,'1');}catch{}}
 function key(el,kind){return 'pratibha-event-'+kind+'-'+el.dataset.eventId;}
 function todayIST(){const p=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());const v=k=>p.find(x=>x.type===k).value;return v('year')+'-'+v('month')+'-'+v('day');}
 function past(el,today){return el.dataset.eventArchived==='true'||el.dataset.eventDate<today;}
 function active(el,today){return !past(el,today)&&!!el.dataset.eventStart&&el.dataset.eventStart<=today&&today<=el.dataset.eventEnd;}
 function load(el){el.querySelectorAll('img[data-event-src]').forEach(img=>{img.addEventListener('error',()=>{img.hidden=true;},{once:true});img.src=img.dataset.eventSrc;img.removeAttribute('data-event-src');});}
 const homepage=!!document.querySelector('.home-content');
 let priorFocus=null,popupTimer=null,shownThisPage=false;
 function refresh(){
   const today=todayIST();
   const directory=document.querySelector('.event-directory');
   let barShown=false,homeCount=0;
   for(const el of nodes){
     const kind=el.dataset.eventSurface,isPast=past(el,today),isActive=active(el,today);
     const reg=el.querySelector('.event-register'),closed=el.querySelector('.event-closed-note');
     const registrationOpen=!isPast&&el.dataset.eventClosed!=='true'&&!!el.dataset.eventDeadline&&today<=el.dataset.eventDeadline;
     if(reg)reg.hidden=!registrationOpen;
     if(closed)closed.hidden=isPast||registrationOpen;
     if(kind==='archive'){
       const target=directory?.querySelector(isPast?'.event-past-list':'.event-upcoming-list');
       if(target&&el.parentElement!==target)target.append(el);
       const state=el.querySelector('.event-state');if(state)state.textContent=isPast?'Past event':registrationOpen&&reg?'Registrations open':reg?'Registration closed':'Upcoming';
     }else if(kind==='home'){
       el.hidden=!isActive;if(isActive){homeCount++;load(el);}
     }else if(kind==='bar'){
       el.hidden=!isActive||barShown||stored(key(el,'bar'));if(!el.hidden)barShown=true;
     }else if(kind==='popup'&&el.open&&!isActive){el.close();}
   }
   const home=document.querySelector('.upcoming-events');if(home)home.hidden=homeCount===0;
   if(directory){
     for(const [selector,empty] of [['.event-upcoming-list','.no-upcoming'],['.event-past-list','.no-past']]){
       const list=directory.querySelector(selector);const ordered=[...list.children].sort((a,b)=>selector.includes('past')?b.dataset.eventDate.localeCompare(a.dataset.eventDate):a.dataset.eventDate.localeCompare(b.dataset.eventDate));ordered.forEach(el=>list.append(el));directory.querySelector(empty).hidden=ordered.length>0;
     }
   }
   if(homepage&&!shownThisPage&&!popupTimer&&!document.hidden&&typeof HTMLDialogElement!=='undefined'){
     const popup=nodes.find(el=>el.dataset.eventSurface==='popup'&&active(el,today)&&!stored(key(el,'popup')));
     if(popup&&typeof popup.showModal==='function')popupTimer=setTimeout(()=>{
       popupTimer=null;
       if(document.hidden||!active(popup,todayIST())||stored(key(popup,'popup'))||document.querySelector('dialog[open]'))return;
       // Avoid interrupting users who are already interacting with the page.
       if(document.activeElement&&document.activeElement!==document.body&&document.activeElement!==document.documentElement)return;
       load(popup);priorFocus=document.activeElement;popup.showModal();shownThisPage=true;remember(key(popup,'popup'));
     },2500);
   }
 }
 nodes.forEach(el=>{
   el.querySelector('.event-dismiss-bar')?.addEventListener('click',()=>{remember(key(el,'bar'));el.hidden=true;document.querySelector('.brand')?.focus();refresh();});
   if(el.dataset.eventSurface==='popup'){
     el.querySelectorAll('.event-dismiss-popup').forEach(button=>button.addEventListener('click',()=>el.close()));
     el.addEventListener('close',()=>{if(priorFocus&&priorFocus!==document.body&&priorFocus.isConnected)priorFocus.focus();else document.querySelector('.brand')?.focus();priorFocus=null;});
   }
   // Check registration deadline at the moment of clicking too.
   el.querySelector('.event-register')?.addEventListener('click',event=>{const today=todayIST();if(past(el,today)||el.dataset.eventClosed==='true'||!el.dataset.eventDeadline||today>el.dataset.eventDeadline){event.preventDefault();refresh();}});
 });
 refresh();setInterval(refresh,60000);document.addEventListener('visibilitychange',refresh);
})();
