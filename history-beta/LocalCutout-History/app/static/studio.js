// Three-column desktop shell. Reuse the original controls and local-job handlers.
(() => {
 const zh=document.documentElement.lang==='zh-CN';
 const t=(cn,en)=>zh?cn:en;
 function node(tag,cls,text){
   const el=document.createElement(tag);
   el.className=cls;
   if(text)el.textContent=text;
   return el;
 }
 const work=$('work'),panel=work.querySelector('aside'),settings=panel.querySelector('.settings');
 const files=$('results'),controls=panel.querySelector('.controls');
 const info=node('div','file-info'),add=node('button','import',t('⊞  导入 / 粘贴','⊞  Import / Paste'));
 add.title=t('点击选择图片，也可以按 Ctrl+V 粘贴','Choose files or paste with Ctrl+V').replace('Ctrl+V',navigator.platform.startsWith('Mac')?'⌘V':'Ctrl+V');
 add.onclick=()=>$('drop').click();
 info.append($('filename'),$('size'),add);
 document.querySelector('nav').after(info);
 const rail=node('section','rail'),heading=node('div','queue-title');
 const title=node('strong',''),count=node('small','count');
 heading.append(title,count);
 const more=node('button','more-files',t('＋   添加更多图片','＋   Add images'));
 more.onclick=add.onclick;
 rail.append(heading,files,more,node('small','formats',t('支持 JPG、PNG、WebP 拖拽导入','Drop JPG, PNG or WebP')));
 work.prepend(rail);
 for(const type of ['dragover','drop'])work.addEventListener(type,e=>{
   if($('drop').contains(e.target)||!e.dataTransfer)return;
   e.preventDefault();
   if(type==='drop'&&e.dataTransfer.files.length)choose(e.dataTransfer.files);
 });
 files.addEventListener('load',e=>{
   if(!e.target.matches('.original img'))return;
   e.target.closest('.card').querySelector('.card-title').dataset.size=e.target.naturalWidth+' × '+e.target.naturalHeight;
 },true);
 const tool=$('minus').parentNode,tabs=work.querySelector('.tabs');
 tool.classList.add('viewtools');
 const result=tabs.querySelector('[data-mode=result]');
 result.textContent=t('透明','Result');tabs.prepend(result);tool.prepend(tabs);
 const prev=node('section','backgrounds'),swatches=node('div','swatches');
 prev.append(node('h2','',t('背景预览','Background preview')),swatches);
 swatches.append(work.querySelector('label[for=backdrop]'),$('backdrop'));
 panel.prepend(prev);
 $('backdrop').add(new Option(t('浅灰蓝','Periwinkle'),'ice'));
 const colors=['checker','white','ice','dark'];
 colors.forEach(color=>{
   const title=[...$('backdrop').options].find(o=>o.value===color).text;
   const b=node('button','swatch '+color);b.title=title;b.setAttribute('aria-label',title);
   b.onclick=()=>{$('backdrop').value=color;$('backdrop').dispatchEvent(new Event('change'))};
   swatches.append(b);
 });
 function mark(){
   swatches.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(colors[i]===$('backdrop').value)));
 }
 $('backdrop').addEventListener('change',mark);mark();
 const ai=settings.querySelector('h2');
 ai.textContent=t('AI 抠图设置','AI cutout');
 ai.append($('status'));
 settings.querySelector('label[for=model]').textContent=t('识别模型 · 免费版','Model · Free');
 const edge=node('details','edge');
 $('edge').before(edge);
 edge.append(node('summary','',t('边缘优化选项','Edge refinement')),settings.querySelector('label[for=edge]'),$('edge'),$('edge-help'));
 edge.after($('start'),$('cancel'));
 const dpi=$('dpi'),group=node('div','density');
 dpi.tabIndex=-1; $('backdrop').tabIndex=-1;
 settings.querySelector('label[for=dpi]').textContent=t('分辨率 (DPI)','Resolution (DPI)');
 group.title=t('仅调整印刷密度，像素尺寸不变','Print density only. Pixels stay unchanged.');
 dpi.after(group);
 for(const opt of dpi.options){
   const b=node('button','density-choice',opt.value==='source'?t('原始 DPI','Original'):opt.text);
   b.onclick=()=>{dpi.value=opt.value;dpi.dispatchEvent(new Event('change',{bubbles:true}));syncDensity()};
   group.append(b);
 }
 function syncDensity(){
   [...group.children].forEach((b,i)=>{
     b.disabled=dpi.disabled;b.setAttribute('aria-pressed',String(i===dpi.selectedIndex));
   });
 }
 dpi.addEventListener('change',syncDensity);
 new MutationObserver(syncDensity).observe(dpi,{attributes:true,attributeFilter:['disabled']});
 const feedback=node('div','feedback');
 feedback.setAttribute('aria-live','polite');
 feedback.append($('preparation-banner'),$('progress-wrap'),$('summary').parentNode);
 work.querySelector('.content').append(feedback);
 const zip=$('download-all');
 rail.insertBefore($('clear'),more);
 controls.replaceChildren($('current'),zip);
 const local=document.querySelector('.local');
 function engine(){
   local.textContent=$('preparation-banner').hidden?t('本机引擎已连接','Engine connected'):t('本机处理 · CPU','Local · CPU');
 }
 new MutationObserver(engine).observe($('preparation-banner'),{attributes:true,attributeFilter:['hidden']});engine();
 function refresh(){
   const n=files.children.length,done=files.querySelectorAll('.badge.done').length;
   title.textContent=t('批处理队列','Batch queue')+' ('+n+')';
   count.textContent=!n?'':done===n?t('全部完成','All done'):done+' / '+n;
   zip.textContent=t('全部导出为 ZIP','Export ZIP')+' ('+done+')';
   for(const c of files.children)c.setAttribute('aria-label',c.title+' '+c.querySelector('.badge').textContent);
   syncDensity();
 }
 new MutationObserver(refresh).observe(files,{childList:true,subtree:true});
 function syncBusy(){more.disabled=add.disabled=$('files').disabled}
 new MutationObserver(syncBusy).observe($('files'),{attributes:true,attributeFilter:['disabled']});
 refresh();syncBusy();
 const image=$('before'),canvas=$('canvas'),viewer=$('viewer');
 function fit(){
   if(!image.naturalHeight||!viewer.clientWidth)return;
   const space=viewer.clientHeight-tool.offsetHeight-24;
   const margin=viewer.clientWidth>600&&space>600 ? 0.73 : 0.9;
   const scale=Math.min(viewer.clientWidth*margin/image.naturalWidth,Math.max(120,space*margin)/image.naturalHeight);
   canvas.style.width=Math.round(scale*image.naturalWidth)+'px';
   canvas.style.height=Math.round(scale*image.naturalHeight)+'px';
 }
 image.addEventListener('load',fit);
 new ResizeObserver(fit).observe(viewer);
})();

// Keep the existing local ZIP endpoint accessible above the fold.
(() => {
 const zh=document.documentElement.lang==='zh-CN';
 const label=zh?'导出错误日志':'Export logs';
 function link(className){
   const a=document.createElement('a');
   a.href='/api/diagnostics';
   a.download='LocalCutout-logs.zip';
   a.className=className;
   a.textContent=label;
   a.title=zh?'下载本机诊断 ZIP，分享前请检查文件路径':'Download local diagnostics. Review paths before sharing.';
   return a;
 }
 const style=document.createElement('style');
 style.textContent=`
 .lc-logs,.lc-failure a{font-size:13px;color:var(--blue);font-weight:500;white-space:nowrap;text-decoration:none}
 .lc-logs{order:1;border-radius:24px;border:1px solid var(--rule);padding:6px 11px}
 .lc-logs:hover,.lc-logs:focus-visible{background:var(--soft);border-color:var(--blue)}
 .lc-failure{display:none}
 #work:has(#results .badge.failed) .lc-failure{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:5px;margin:8px 0;padding:8px 10px;background:#fff4ea;color:#88370f;font-size:13px;border-radius:12px}
 .lc-failure a{text-decoration:underline;text-underline-offset:3px}
 @media(max-width:1340px){header{gap:7px}header #size{display:none}header #filename{max-width:11vw}}
 @media(max-width:1170px){header .local{display:none}header .lc-logs{margin-left:auto}header #locale{margin-left:0}}
 @media(max-width:980px){header .file-info{display:none}}
 @media(max-width:530px){header .lc-logs{font-size:12px;padding:5px 7px}header .brand{font-size:16px;padding-right:0}header{gap:5px}}
 `;
 document.head.append(style);
 document.getElementById('locale').before(link('lc-logs'));
 const notice=document.createElement('div');
 notice.className='lc-failure';
 notice.setAttribute('role','status');
 notice.append(zh?'有图片处理失败':'Processing failed',link('lc-error-export'));
 document.getElementById('cancel').after(notice);
})();

