"""Layout and small-range pointer snapping for the generation workspace."""

from .models import PASS_SCORE

STUDIO_VIEW_CSS = """
.gradio-container { max-width: 1600px !important; padding: 24px 4vw !important; }
#editor-page, #results-page { gap: 20px !important; }
#editor-page .row { gap: 20px !important; }
#editor-page textarea { line-height: 1.65 !important; }
#editor-page .block:not(.gr-accordion) { padding: 16px !important; }
.results-nav { align-items: center !important; justify-content: space-between; }
#result-gallery { padding:0 !important; width:100% !important; min-width:0 !important; box-sizing:border-box !important; }
#result-gallery .gallery-container {width:100% !important; height:100% !important; min-height:0 !important; overflow:hidden; isolation:isolate; border-radius:inherit;}
#result-gallery .grid-wrap {width:100% !important; height:100% !important; min-height:0 !important; box-sizing:border-box;}
#result-gallery .preview {position:absolute !important; inset:0 !important; width:100% !important; height:100% !important; max-width:none !important; box-sizing:border-box; background:var(--background-fill-primary) !important;}
#result-gallery .preview > .icon-button-wrapper.top-panel {top:16px !important; right:16px !important; gap:12px !important; padding:6px !important; border-radius:12px !important; background:var(--background-fill-primary) !important; box-shadow:0 2px 10px #0002; opacity:1 !important;}
#result-gallery .preview > .icon-button-wrapper.top-panel .icon-button {width:48px !important; height:48px !important; min-width:48px !important; padding:12px !important; flex:0 0 48px !important; border-radius:8px !important; box-sizing:border-box !important;}
#result-gallery .preview > .icon-button-wrapper.top-panel .icon-button svg {width:24px !important; height:24px !important;}
#result-gallery .preview > .icon-button-wrapper.top-panel .icon-button > div {width:24px !important; height:24px !important; min-width:24px !important; flex:0 0 24px !important;}
#result-gallery .preview .media-button > .result-delete-icon {top:92px !important; right:22px !important; width:48px !important; height:48px !important; padding:12px !important; border-radius:9px !important;}
#result-gallery .preview .media-button > .result-delete-icon svg {width:24px !important; height:24px !important;}
#result-gallery .preview ~ .grid-wrap {visibility:hidden !important; pointer-events:none !important;}
#result-gallery.fullscreen {inset:0 !important; width:100vw !important; height:100dvh !important; max-width:none !important; border:0 !important; border-radius:0 !important; z-index:10000 !important; background:var(--background-fill-primary) !important;}
#result-gallery.fullscreen .gallery-container {border-radius:0 !important;}
body:has(#result-gallery.fullscreen) {overflow:hidden;}
#results-page:has(> #result-gallery.fullscreen) > :not(#result-gallery) {visibility:hidden !important; pointer-events:none !important;}
.supervisor-image-lightbox {position:fixed; inset:0; z-index:11000; display:flex; align-items:center; justify-content:center; padding:5vh 5vw; background:rgba(15,23,42,.48); backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px);}
.supervisor-image-panel {position:relative; display:flex; flex-direction:column; width:90vw; height:90dvh; border-radius:18px; border:1px solid #ffffff38; box-shadow:0 24px 90px #0008; overflow:hidden; background:var(--background-fill-primary);}
.supervisor-image-toolbar {display:flex; align-items:center; justify-content:space-between; flex:0 0 56px; padding:4px 12px 4px 20px; gap:12px; color:var(--body-text-color); font-size:13px;}
.supervisor-image-close {width:48px; height:48px; border:0; border-radius:8px; font-size:28px; color:var(--body-text-color); background:var(--button-secondary-background-fill); cursor:pointer;}
.supervisor-image-canvas > img {display:block; width:100%; min-height:0; flex:1 1 0; object-fit:contain; padding:0 12px 12px; box-sizing:border-box;}
.supervisor-image-canvas {position:relative; display:flex; flex:1 1 0; min-height:0; overflow:hidden;}
.supervisor-image-canvas > img {padding:0 64px 12px;}
.supervisor-image-prev,.supervisor-image-next {position:absolute; top:50%; transform:translateY(-50%); z-index:1; width:48px; height:64px; border:1px solid var(--border-color-primary); border-radius:10px; background:var(--button-secondary-background-fill); color:var(--body-text-color); font-size:36px; cursor:pointer;}
.supervisor-image-prev {left:8px;} .supervisor-image-next {right:8px;}
.supervisor-image-prev:disabled,.supervisor-image-next:disabled {opacity:.3; cursor:default;}
.supervisor-image-caption {overflow:hidden; text-overflow:ellipsis; white-space:nowrap;}
#result-gallery img {cursor:zoom-in;}
body:has(.supervisor-image-lightbox) {overflow:hidden;}
.pass-slider input[type=range] { margin-top: 24px !important; }
.pass-marker { position: absolute; width: 0; height: 16px; border-left: 2px dashed #92989d; pointer-events: none; z-index: 2; }
.pass-marker span { position: absolute; top: -21px; left: 0; transform: translateX(-50%); white-space: nowrap; font-size: 12px; color: #7e858b; }
@media(max-width:700px) {
 .gradio-container { padding: 16px !important; }
 #editor-page .block:not(.gr-accordion) { padding: 12px !important; }
 #result-gallery:not(.fullscreen) { height: 70vh !important; }
}
"""

STUDIO_VIEW_JS = """() => {
 const passScore = __PASS_SCORE__;
 const mark = () => {
   document.querySelectorAll('.pass-slider input[type=range]').forEach(input => {
     const parent = input.parentElement;
     let marker = parent.querySelector('.pass-marker');
     if (!marker) {
       parent.style.position = 'relative';
       marker = document.createElement('div'); marker.className = 'pass-marker';
       marker.appendChild(document.createElement('span')); parent.appendChild(marker);
     }
     const label = window.supervisorLanguage === 'en' ? `Pass · ${passScore}` : `及格线 · ${passScore}`;
     if (marker.firstChild.textContent !== label) marker.firstChild.textContent = label;
     // Allow for the native thumb radius, so the mark matches the pass score.
     marker.style.left = `${input.offsetLeft + 8 + (input.clientWidth - 16) * passScore / 100}px`;
     marker.style.top = `${input.offsetTop + input.clientHeight / 2 - 8}px`;
   });
 };
 if (!window.supervisorPassInstalled) {
   window.supervisorPassInstalled = true;
   let pointerSlider = null;
   document.addEventListener('click', e => {
     const tab = e.target.closest?.('#editor-page [role=tab]');
     if (tab) window.supervisorReturnTab = tab.dataset.tabId;
   }, true);
   document.addEventListener('pointerdown', e => {
     pointerSlider = e.target.matches?.('.pass-slider input[type=range]') ? e.target : null;
   }, true);
   document.addEventListener('input', e => {
     // Capture before the component handler; only dragging snaps, typing and keys stay precise.
     if (e.target === pointerSlider && Math.abs(Number(e.target.value) - passScore) <= 1) e.target.value = String(passScore);
   }, true);
   document.addEventListener('pointerup', () => { pointerSlider = null; }, true);
   document.addEventListener('pointercancel', () => { pointerSlider = null; }, true);
   new MutationObserver(mark).observe(document.body, {childList:true, subtree:true});
   window.addEventListener('resize',mark);
 }
 mark();
 return [];
}""".replace('__PASS_SCORE__', str(PASS_SCORE))


RESULT_PREVIEW_JS = """() => {
 if(window.supervisorResultPreviewInstalled) return;
 window.supervisorResultPreviewInstalled=true;
 window.supervisorPreviewClosed=false;
 let opened=false,previousY=0,origin=null,queued=false,lightbox=null,enlargeOrigin=null,currentId=null,navigating=false;
 const images=()=>{try{return JSON.parse(document.querySelector('#result-image-map textarea, #result-image-map input')?.value || '{}').images || [];}catch{return [];}};
 const recordFor=image=>{
   let url=image?.currentSrc || image?.src || '';
   try{url=decodeURIComponent(url);}catch{}
   return images().find(item=>url.includes(item.filename));
 };
 const thumbnailFor=record=>Array.from(document.querySelectorAll('#result-gallery .grid-wrap button[aria-label^="Thumbnail"]')).find(button=>recordFor(button.querySelector('img'))?.asset_id===record.asset_id);
 const closeLightbox=()=>{
   lightbox?.remove();lightbox=null;currentId=null;
   if(enlargeOrigin?.isConnected) enlargeOrigin.focus({preventScroll:true});
 };
 const show=record=>{
   const thumbnail=thumbnailFor(record);
   const image=thumbnail?.querySelector('img') || document.querySelector('#result-gallery .preview > .media-button img');
   if(!image || recordFor(image)?.asset_id!==record.asset_id) return false;
   currentId=record.asset_id;
   const copy=lightbox.querySelector('.supervisor-image-canvas img');
   const src=image.currentSrc || image.src;
   if(copy.src!==src) copy.src=src;
   copy.alt=record.caption || '';
   const list=images(),index=list.findIndex(item=>item.asset_id===currentId);
   const caption=lightbox.querySelector('.supervisor-image-caption');
   const text=`${index+1} / ${list.length} · ${record.caption || ''}`;
   if(caption.textContent!==text) caption.textContent=text;
   lightbox.querySelector('.supervisor-image-prev').disabled=index<=0;
   lightbox.querySelector('.supervisor-image-next').disabled=index>=list.length-1;
   return true;
 };
 const move=direction=>{
   const list=images(),index=list.findIndex(item=>item.asset_id===currentId),record=list[index+direction];
   const focused=document.activeElement;
   if(index<0 || !record || !show(record)) return;
   const thumbnail=thumbnailFor(record);
   if(thumbnail){navigating=true;thumbnail.click();navigating=false;}
   requestAnimationFrame(()=>{
     if(!lightbox) return;
     (lightbox.contains(focused) && !focused.disabled ? focused : lightbox.querySelector('.supervisor-image-close')).focus({preventScroll:true});
   });
 };
 const enlarge=(image,button)=>{
   const record=recordFor(image);
   if(!record) return;
   if(lightbox){show(record);return;}
   enlargeOrigin=button;
   const en=window.supervisorLanguage==='en';
   lightbox=document.createElement('div');lightbox.className='supervisor-image-lightbox';
   lightbox.setAttribute('role','dialog');lightbox.setAttribute('aria-modal','true');lightbox.setAttribute('aria-label',en?'Enlarged image':'放大图片');
   const panel=document.createElement('div');panel.className='supervisor-image-panel';
   const toolbar=document.createElement('div');toolbar.className='supervisor-image-toolbar';
   const caption=document.createElement('span');caption.className='supervisor-image-caption';caption.setAttribute('aria-live','polite');
   const close=document.createElement('button');close.type='button';close.className='supervisor-image-close';close.textContent='×';close.setAttribute('aria-label',en?'Close enlarged image':'关闭放大图片');close.addEventListener('click',closeLightbox);
   toolbar.append(caption,close);
   const canvas=document.createElement('div');canvas.className='supervisor-image-canvas';
   const copy=document.createElement('img');
   const nav=(direction,label,symbol)=>{
     const button=document.createElement('button');button.type='button';button.className=direction<0?'supervisor-image-prev':'supervisor-image-next';button.textContent=symbol;button.setAttribute('aria-label',label);button.addEventListener('click',()=>move(direction));return button;
   };
   canvas.append(nav(-1,en?'Previous image':'上一张','‹'),copy,nav(1,en?'Next image':'下一张','›'));
   panel.append(toolbar,canvas);lightbox.append(panel);
   lightbox.addEventListener('click',event=>{if(event.target===lightbox) closeLightbox();});
   document.body.append(lightbox);show(record);close.focus({preventScroll:true});
 };
 const update=()=>{
   queued=false;
   const gallery=document.getElementById('result-gallery');
   const visible=!!gallery && gallery.getBoundingClientRect().height>0;
   const preview=visible && gallery.querySelector('.preview');
   if(preview && window.supervisorPreviewClosed){preview.style.visibility='hidden';preview.querySelector('button[aria-label="Close"]')?.click();return;}
   if(preview) preview.style.visibility='';
   if(lightbox){
     const record=images().find(item=>item.asset_id===currentId);
     if(!visible || !record) closeLightbox(); else show(record);
   }
   if(preview && !opened){
     opened=true;
     if(!lightbox){gallery.scrollIntoView({behavior:'auto',block:'start'});(preview.querySelector('button[aria-label="Close"]') || preview.querySelector('.media-button'))?.focus({preventScroll:true});}
     else lightbox.querySelector('.supervisor-image-close').focus({preventScroll:true});
   }else if(!preview && opened){
     opened=false;
     if(visible && !lightbox){window.scrollTo({top:previousY,behavior:'auto'});if(origin?.isConnected) origin.focus({preventScroll:true});}
   }
 };
 const schedule=()=>{if(!queued){queued=true;requestAnimationFrame(update);}};
 document.addEventListener('click',event=>{
   const previewImage=event.target.matches?.('#result-gallery .preview > .media-button img') && event.target;
   if(previewImage){event.preventDefault();event.stopImmediatePropagation();enlarge(previewImage,previewImage.closest('button'));return;}
   const close=event.target.closest?.('#result-gallery .preview button[aria-label="Close"]');
   if(close){window.supervisorPreviewClosed=true;closeLightbox();}
   const thumbnail=event.target.closest?.('#result-gallery .grid-wrap button[aria-label^="Thumbnail"]');
   if(thumbnail && !event.target.closest?.('.result-delete-icon, .result-retry-icon')){
     window.supervisorPreviewClosed=false;
     if(!opened && (event.isTrusted || !origin?.isConnected)){previousY=window.scrollY;origin=thumbnail;}
     if(!navigating) enlarge(thumbnail.querySelector('img'),thumbnail);
   }
 },true);
 document.addEventListener('keydown',event=>{
   if(lightbox){
     if(event.key==='Escape'){event.preventDefault();event.stopImmediatePropagation();closeLightbox();}
     else if(event.key==='ArrowLeft' || event.key==='ArrowRight'){event.preventDefault();event.stopImmediatePropagation();move(event.key==='ArrowLeft'?-1:1);}
     else if(event.key==='Tab'){
       const controls=Array.from(lightbox.querySelectorAll('button:not([disabled])')),index=controls.indexOf(document.activeElement);
       event.preventDefault();event.stopImmediatePropagation();controls[(index+(event.shiftKey?-1:1)+controls.length)%controls.length].focus();
     }
     return;
   }
   const gallery=document.getElementById('result-gallery');
   if(event.key==='Escape' && gallery?.querySelector('.preview')){event.preventDefault();event.stopImmediatePropagation();gallery.querySelector('button[aria-label="Close"]')?.click();}
 },true);
 document.addEventListener('focusin',event=>{
   // Native gallery updates can focus its thumbnail after our image switch.
   if(lightbox && !lightbox.contains(event.target)) lightbox.querySelector('.supervisor-image-close').focus({preventScroll:true});
 },true);
 new MutationObserver(()=>{
   const preview=document.querySelector('#result-gallery .preview');
   if(preview && window.supervisorPreviewClosed) preview.style.visibility='hidden';
   schedule();
 }).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['class','src']});
 document.addEventListener('input',event=>{if(event.target.closest?.('#result-image-map')) schedule();});
 schedule();
}
"""

WORKSPACE_JS = """() => {
 if (window.supervisorWorkspaceInstalled) return;
 window.supervisorWorkspaceInstalled = true;
   const disclosureButtons = new WeakSet();
   const setExpanded = button => button.setAttribute('aria-expanded', String(button.classList.contains('open')));
   const disclosureChanges = new MutationObserver(records => {
     records.forEach(({target}) => setExpanded(target));
   });
   const bindDisclosures = () => {
     document.querySelectorAll('#editor-page .gr-accordion > button.label-wrap, #results-page .gr-accordion > button.label-wrap').forEach(button => {
       if (disclosureButtons.has(button)) return;
       disclosureButtons.add(button);
       setExpanded(button);
       disclosureChanges.observe(button, {attributes:true, attributeFilter:['class']});
     });
   };
   bindDisclosures();
   new MutationObserver(bindDisclosures).observe(document.body, {childList:true, subtree:true});
}"""


WORKSPACE_CSS = """
/* Page chrome, work areas and task controls. Detail widgets keep their own styles. */
.gradio-container {
  --workspace-panel: var(--glass-panel);
  --workspace-line: #d8dfda;
  --workspace-quiet: #57645d;
  --workspace-tint: #e9f0eb;
  --workspace-danger: #a52b2f;
  --workspace-radius: 12px;
  --block-info-text-color: var(--workspace-quiet);
  --input-placeholder-color: var(--workspace-quiet);
  font-family: "Segoe UI", "Microsoft YaHei UI", system-ui, sans-serif;
  font-variant-numeric: tabular-nums;
  padding: 24px clamp(16px, 3.4vw, 48px) 32px !important;
}
.dark .gradio-container {
  --workspace-line: #3e4a43;
  --workspace-quiet: #b3c0b8;
  --workspace-tint: #252e28;
  --workspace-danger: #ffaaa7;
}
#editor-page, #results-page { gap: 12px !important; }
#editor-page .row, #results-page .row { gap: 12px !important; }
#editor-page .block:not(.gr-accordion) { padding: 8px !important; }
#editor-page #reference-count-header .block { padding: 0 !important; }
#editor-page .block.workspace-heading-block, #results-page .block.workspace-heading-block {
  padding: 0 !important; border: 0; background: transparent;
}
.workspace-heading { font-size: 18px; line-height: 1.4; font-weight: 600; margin: 0; }
.workspace-heading span[lang=en] { display: none; }
html[lang=en] .workspace-heading span[lang=en] { display: inline; }
html[lang=en] .workspace-heading span[lang=zh] { display: none; }

#top-toolbar, #results-page > .results-nav {
  align-items: center; justify-content: space-between; flex-wrap: nowrap;
  min-height: 60px; padding: 8px 0 12px; border-bottom: 1px solid var(--workspace-line);
}
#top-toolbar { position: relative; z-index: 50; overflow: visible; }
#editor-page #top-toolbar > .compact-title, #results-page .results-nav > .workspace-heading-block {
  padding: 0 !important; flex: 1 1 auto; width: auto; max-width: none !important; min-width: 0;
  border: 0; background: transparent; align-self: center;
}
#editor-page .app-title { display: flex; align-items: center; gap: 12px; padding: 0; }
#editor-page .app-title h1 {
  font-size: clamp(17px, 2.2vw, 28px); line-height: 1.2; font-weight: 600; white-space: nowrap;
}
#editor-page #top-toolbar .html-container, #editor-page .workspace-heading-block .html-container,
#results-page .workspace-heading-block .html-container { padding: 0 !important; }
.workflow-mark {
  position: relative; flex: 0 0 32px; width: 32px; height: 32px;
  border-radius: 8px; background: var(--page-accent); color: var(--page-on-accent, #fff);
}
.workflow-mark::before, .workflow-mark::after {
  content: ""; position: absolute; left: 10px; width: 12px; height: 1px; background: currentColor;
  transform-origin: left;
}
.workflow-mark::before { top: 11px; transform: rotate(30deg); }
.workflow-mark::after { top: 21px; transform: rotate(-30deg); }
.workflow-mark i {
  position: absolute; z-index: 1; width: 5px; height: 5px; border-radius: 1px; background: currentColor;
}
.workflow-mark i:nth-child(1) { left: 7px; top: 9px; }
.workflow-mark i:nth-child(2) { left: 7px; top: 19px; }
.workflow-mark i:nth-child(3) { left: 19px; top: 14px; }
#editor-page .header-actions {
  flex: 0 0 auto; width: auto; align-items: center; justify-content: flex-end; flex-wrap: nowrap;
}
#open-results, #back-to-editor {
  flex: 0 0 auto !important; width: max-content !important; min-width: 0 !important;
  min-height: 36px; padding: 6px 12px; white-space: nowrap !important;
  font-size: 13px; border: 1px solid var(--workspace-line) !important;
}
#open-results { background: var(--workspace-tint) !important; color: var(--page-tab-accent, #287b62) !important; }
#appearance-compact {
  position: relative; overflow: visible !important; min-width: 0 !important; width: auto !important;
  flex: 0 0 auto !important; background: transparent !important; border: 0 !important;
}
#appearance-compact > button.label-wrap, .toolbar-disclosure > button.label-wrap {
  min-height: 36px; padding: 6px 10px; gap: 8px; white-space: nowrap !important;
}
#editor-page .gr-accordion > button.label-wrap .icon,
#results-page .gr-accordion > button.label-wrap .icon {
  display: block; flex: 0 0 7px; width: 7px; height: 7px; font-size: 0;
  border-right: 1.5px solid currentColor; border-bottom: 1.5px solid currentColor;
  transform: rotate(-45deg) !important;
}
#editor-page .gr-accordion > button.label-wrap.open .icon,
#results-page .gr-accordion > button.label-wrap.open .icon { transform: rotate(45deg) !important; }
#appearance-compact > [data-testid=accordion-content] {
  position: absolute; z-index: 55; top: calc(100% + 4px); right: 0;
  width: min(328px, calc(100vw - 24px)); max-height: min(70vh, 500px); overflow: auto;
  border: 1px solid var(--workspace-line); padding: 12px;
  backdrop-filter: blur(var(--glass-blur, 20px));
}
#appearance-compact #language-switch, #appearance-compact #appearance-switch {
  min-width: 0 !important; width: 100% !important;
}

#editor-page .task-strip {
  align-items: center; min-width: 0; background: var(--workspace-panel);
  border: 1px solid var(--workspace-line); border-radius: var(--workspace-radius); padding: 8px 12px;
}
#editor-page .task-strip > .form { flex: 2 1 420px; min-width: 0; }
#editor-page .task-strip > .queue-strip { flex: 1 1 320px; min-width: 0; gap: 0 !important; }
#editor-page .task-strip .block, #results-page .result-monitor .block, #result-history-filter {
  background: transparent; box-shadow: none;
}
#editor-page .task-strip .block:not(.gr-accordion), #results-page .result-monitor .block:not(.gr-accordion) {
  padding: 4px !important;
}
#queue-status, #result-queue-status { min-width: 0 !important; }
#queue-status .prose, #result-queue-status .prose, .workspace-meta .prose {
  color: var(--workspace-quiet); font-size: 13px; overflow-wrap: anywhere;
}
#queue-status p, #result-queue-status p, .workspace-meta p { margin: 0; }
.toolbar-disclosure { border-color: transparent !important; }
.toolbar-disclosure > button.label-wrap { padding-inline: 4px; color: var(--workspace-quiet); }
.toolbar-disclosure > [data-testid=accordion-content] { padding: 4px 4px 8px; }
#editor-page .task-commands, #results-page .task-commands { flex-wrap: wrap; gap: 8px !important; }
.task-commands button, .output-path button {
  min-width: 0 !important; min-height: 36px;
  padding: 6px 12px; border: 1px solid var(--workspace-line) !important;
}
.task-commands .stop:not(:disabled) {
  background: transparent !important; color: var(--workspace-danger) !important;
  border-color: color-mix(in srgb, var(--workspace-danger) 38%, transparent) !important;
}
.task-commands .stop:hover:not(:disabled) {
  background: color-mix(in srgb, var(--workspace-danger) 9%, transparent) !important;
}
#editor-page #workspace-status, #results-page .result-monitor .status-band {
  padding: 8px 12px !important; background: var(--workspace-tint) !important;
  border-radius: 8px !important; border-left-width: 2px;
}
.status-band .prose p { margin: 0; }

#workspace-tabs { min-width: 0; border: 0; background: transparent; }
#editor-page #workspace-tabs > .tab-wrapper > [role=tablist] {
  gap: 4px; padding: 0 0 4px; border-bottom: 1px solid var(--workspace-line);
}
#editor-page #workspace-tabs > .tab-wrapper > [role=tablist] button {
  min-height: 36px; padding: 6px 12px; border: 1px solid transparent !important; white-space: nowrap !important;
  color: var(--workspace-quiet); font-weight: 500; opacity: 1;
}
#editor-page #workspace-tabs > .tab-wrapper > [role=tablist] button:hover { background: var(--workspace-panel); }
#editor-page #workspace-tabs > .tab-wrapper > [role=tablist] button[aria-selected=true] {
  color: var(--page-tab-accent, #287b62) !important; background: var(--workspace-tint);
  border-color: var(--workspace-line) !important; box-shadow: inset 0 -2px var(--page-accent);
}
#editor-page #workspace-tabs > .tabitem { padding: 12px 0 0 !important; border: 0; background: transparent; }
#editor-page .workspace-grid {
  display: grid !important; grid-template-columns: minmax(0, 1.8fr) minmax(310px, 1fr);
  align-items: start; gap: 16px !important;
}
#editor-page .workspace-main, #editor-page .workspace-rail { gap: 12px !important; }
#editor-page .workspace-panel {
  padding: 16px; gap: 8px !important; min-width: 0;
  border: 1px solid var(--workspace-line); border-radius: var(--workspace-radius);
  background: var(--workspace-panel);
}
body[data-appearance=custom] #editor-page .workspace-panel {
  backdrop-filter: blur(var(--glass-blur, 20px));
}
#editor-page .workspace-panel .block:not(.gr-accordion) { background: transparent; border: 0; padding: 0 !important; }
#editor-page .workspace-panel .form { gap: 8px; }
#editor-page #studio-composer {
  padding: 0; gap: 0 !important; overflow: visible;
}
#editor-page #studio-inputs {
  display: grid !important; grid-template-columns: minmax(0, .92fr) minmax(0, 1.08fr);
  gap: 0 !important; align-items: start;
}
#editor-page .studio-input-pane { min-width: 0; gap: 8px !important; padding: 12px 20px; }
#editor-page .studio-input-pane + .studio-input-pane {
  border-left: 1px solid var(--workspace-line); align-self: stretch;
}
#editor-page #studio-theme-count { gap: 8px !important; }
#editor-page #studio-theme-count > .form { flex: 1; min-width: 0; }
#editor-page #studio-group-status { color: var(--workspace-quiet); }
#editor-page #reference-source-settings { align-items: end; }
#editor-page #studio-reference-footer { align-items: center; gap: 4px !important; }
#editor-page #studio-reference-footer > .workspace-meta { flex: 1 1 120px; min-width: 0; }
#editor-page #reference-preview-panel {
  flex: 0 0 auto; width: auto; min-width: 0; margin-top: 0;
  border-color: transparent !important; background: transparent;
}
#editor-page #reference-preview-panel:has(> button.open) {
  flex: 1 1 100%; border-color: var(--workspace-line) !important;
}
#editor-page #studio-delivery {
  padding: 12px 20px; border-top: 1px solid var(--workspace-line);
  gap: 4px !important; background: color-mix(in srgb, var(--workspace-tint) 36%, transparent);
  border-radius: 0 0 var(--workspace-radius) var(--workspace-radius);
}
#editor-page #studio-delivery-line { align-items: end; }
#editor-page #studio-destination { flex: 1 1 360px; min-width: 0 !important; }
#editor-page #studio-delivery-format {
  flex: 0 0 auto; width: auto; align-self: end; min-height: 40px; display: flex; align-items: center;
}
#editor-page #studio-delivery-format label { margin: 0; }
#editor-page #studio-start { flex: 0 0 auto !important; width: auto !important; padding: 8px 24px; }
#editor-page #studio-delivery .task-commands { justify-content: flex-end; }
#editor-page #studio-delivery .task-commands button {
  flex: 0 0 auto !important; width: auto !important; white-space: nowrap !important;
  min-height: 32px; padding-block: 4px; font-weight: 500;
}
#editor-page #studio-advanced { border-color: var(--workspace-line); }
#editor-page #studio-advanced-grid {
  display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: start;
}
#editor-page #studio-advanced-grid > .gr-accordion:has(> button.open) { grid-column: 1 / -1; }
#runtime-generation-meter:not(:has(.generation-meter)) { display: none !important; }
#editor-page #reference-source-settings { gap: 8px !important; }
#editor-page #studio-reference-count { flex: 1 1 290px !important; width: auto !important; min-width: min(290px,100%) !important; }
#editor-page #reference-count-header { gap: 4px !important; }
#editor-page #reference-count-slider { min-width: 48px !important; }
#editor-page #studio-references {
  padding: 16px 8px 4px !important;
  border: 1px dashed var(--workspace-line); border-radius: 8px !important;
  background: color-mix(in srgb, var(--workspace-tint) 65%, transparent);
}
#editor-page #studio-references .file-preview { background: var(--glass-field); }
#editor-page #reference-preview-panel > button { min-height: 32px; padding: 4px 8px; align-items: center; gap: 8px; }
#editor-page .workspace-launch { border-top: 2px solid var(--page-accent); }
#editor-page .workspace-launch .task-commands > button { flex: 1 1 135px; }
#editor-page .output-path { align-items: end; gap: 8px !important; }
#editor-page .output-path > button { align-self: end; flex: 0 0 auto; font-size: 13px; font-weight: 500; }
#studio-start, #direct-start { min-height: 44px; font-weight: 600; }
#studio-start:hover:not(:disabled), #direct-start:hover:not(:disabled) {
  background: color-mix(in srgb, var(--page-accent) 88%, #000) !important;
}
#studio-start-status:has(.startup-card[hidden]):not(:has(.startup-local-feedback)),
#direct-start-status:has(.startup-card[hidden]):not(:has(.startup-local-feedback)),
#editor-page .workspace-feedback:not(:has(.prose > *)),
#result-generation-meter:not(:has(.generation-meter)) { display: none !important; }

#editor-page #caption-panel { max-width: none; gap: 12px !important; }
#editor-page #caption-panel > .column {
  flex: 1 1 200px !important; width: auto !important; min-width: 0 !important; max-width: none !important;
  gap: 8px !important;
}
#editor-page #caption-panel .block { padding: 0 !important; }
#editor-page #caption-panel .block.image-prompt-note { padding: 4px 0 !important; }
#editor-page #caption-panel > .column .gr-accordion { padding: 0 !important; }

#results-page .results-nav .workspace-heading { font-size: clamp(22px, 3vw, 30px); }
#results-page .result-monitor {
  background: var(--workspace-panel); border: 1px solid var(--workspace-line);
  border-radius: var(--workspace-radius); padding: 12px; gap: 4px !important;
}
#results-page .result-queue-summary { align-items: start; gap: 4px !important; }
#results-page .result-queue-summary > .toolbar-disclosure { flex: 0 0 auto; width: auto; min-width: 0; }
#results-page .result-queue-summary > .toolbar-disclosure:has(> button.open) { flex: 1 0 100%; }
#results-page .result-queue-summary > #result-queue-status { flex: 1 1 240px; align-self: center; }
#results-page .result-monitor .html-container { padding: 0; }
#result-group-progress .group-queue-note { margin: 0; }
#result-progress .prose p { margin: 0; overflow-wrap: anywhere; }
#result-history-filter { padding: 4px !important; border: 0; }
#result-gallery:not(.fullscreen) { height: clamp(416px, 68vh, 760px) !important; }
#result-gallery .grid-wrap { background: var(--workspace-tint); }
#result-gallery .preview .grid-wrap { background: transparent; }
#results-page > .block:has(> .prose):not(#result-progress) { overflow-wrap: anywhere; }

@media (min-width: 1100px) {
  #editor-page #studio-references .upload-container { height: 168px !important; }
}
@media (max-width: 920px) {
  #editor-page .workspace-grid { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 760px) {
  #editor-page #studio-inputs, #editor-page #studio-advanced-grid { grid-template-columns: minmax(0, 1fr); }
  #editor-page .studio-input-pane, #editor-page #studio-delivery { padding: 12px; }
  #editor-page .studio-input-pane + .studio-input-pane {
    border-left: 0; border-top: 1px solid var(--workspace-line);
  }
  #editor-page #studio-references .upload-container { height: 96px !important; }
  #editor-page #studio-destination { flex-basis: 100%; }
  #editor-page #studio-start { margin-left: auto; }
  .gradio-container { padding: 12px !important; }
  #editor-page .task-strip > .form, #editor-page .task-strip > .queue-strip { flex-basis: 100%; }
  #editor-page .task-strip > .queue-strip { align-items: flex-start; }
  #editor-page .task-strip > .queue-strip > .toolbar-disclosure { width: 100%; }
  #editor-page #workspace-tabs > .tab-wrapper { height: auto !important; }
  #editor-page #workspace-tabs > .tab-wrapper > [role=tablist] {
    height: auto !important; overflow: visible; flex-wrap: wrap;
  }
  #editor-page #workspace-tabs > .tab-wrapper > [role=tablist] button { min-height: 40px; padding-inline: 8px; }
  #appearance-compact > [data-testid=accordion-content] {
    position: fixed; top: 52px; right: 0; left: auto; max-height: calc(100dvh - 72px);
  }
  #editor-page .workspace-panel { padding: 12px; }
}
@media (max-width: 460px) {
  #editor-page #top-toolbar { flex-wrap: wrap; gap: 6px !important; }
  #editor-page #top-toolbar > .compact-title { flex-basis: 100%; }
  #editor-page .header-actions { width: 100%; min-width: 0; justify-content: space-between; }
  #editor-page #workspace-task { flex: 1.7 1 0; }
  #appearance-compact > [data-testid=accordion-content] { top: 112px; right: auto; left: 12px; max-height: calc(100dvh - 124px); }
  #editor-page #caption-panel > .column { flex-basis: 100% !important; }
  #editor-page .workspace-launch .task-commands > button { flex-basis: 120px; }
}
"""
