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
 settings.querySelector('label[for=model]').textContent=t('识别模型','Model');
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

// Feedback stays local until the user sends the draft in their mail client.
(()=>{
 const zh=document.documentElement.lang==='zh-CN', t=(cn,en)=>zh?cn:en;
 const email='kristenstella688@gmail.com', subject='Local cutout问题反馈';
 const body=t('使用位置：工作台 / Photoshop 插件\r\n操作步骤：\r\n遇到的问题：\r\n预期效果：','Where: Workspace / Photoshop panel\r\nSteps:\r\nWhat happened:\r\nExpected result:')+'\r\n\r\nLocalCutout 2.0 · Windows';
 const dialog=document.createElement('dialog');
 dialog.id='feedback-dialog';dialog.setAttribute('aria-labelledby','feedback-title');
 dialog.innerHTML='<form method="dialog"><button value="close">×</button></form><h2 id="feedback-title"></h2><p></p><div class="fb-fields"></div><a class="fb-write"></a><small></small><a href="/api/diagnostics" download class="fb-export"></a><div role="status"></div>';
 const style=document.createElement('style');
 style.textContent=`
 .lc-feedback{order:1;color:var(--blue);border-radius:24px;padding:6px 10px;font-size:13px;white-space:nowrap}
 .lc-failure .lc-feedback{border:0;padding:0;background:none;text-decoration:underline;text-underline-offset:3px}
 #feedback-dialog{width:min(425px,94vw);border:1px solid #e1e8f6;border-radius:20px;padding:24px;color:var(--ink);background:white;box-shadow:0 18px 60px #14243b33}
 #feedback-dialog::backdrop{background:#14243b50}
 #feedback-dialog form{position:absolute;right:11px;top:10px}
 #feedback-dialog form button{font-size:21px;border:0;padding:3px 9px}
 #feedback-dialog h2{font-size:18px;margin:0 0 12px}
 #feedback-dialog p,#feedback-dialog small{display:block;line-height:1.6;color:#465570;margin:8px 0;font-size:13px}
 .fb-fields{margin:14px 0;background:#f4f7ff;border-radius:12px;padding:6px 12px}
 .fb-fields label{display:flex;align-items:center;gap:6px;font-size:13px;padding:7px 0}
 .fb-fields input{min-width:0;width:100%;flex:1;color:var(--ink);background:transparent;border:0;font:inherit}
 .fb-fields button{font-size:12px;color:var(--blue);border-radius:20px;padding:5px 10px}
 .fb-write{display:block;background:var(--blue);color:white!important;font-size:14px;padding:10px;text-decoration:none;text-align:center;border-radius:24px}
 .fb-export,#feedback-dialog [role=status]{font-size:13px;color:var(--blue)}
 @media(max-width:1460px){header{gap:6px}header #size{display:none}header #filename{max-width:10vw}}
 @media(max-width:1260px){header .local{display:none}header .lc-logs{margin-left:auto}header #locale{margin-left:0}}
 @media(max-width:1090px){header .file-info{display:none}}
 @media(max-width:570px){header{flex-wrap:wrap;height:auto}header .brand{width:100%;justify-content:center}header .lc-logs{margin-left:0}header .lc-feedback{font-size:12px;padding:5px 7px}}
 `;
 document.head.append(style);document.body.append(dialog);
 const q=s=>dialog.querySelector(s);
 q('form button').setAttribute('aria-label',t('关闭','Close'));
 q('h2').textContent=t('问题反馈','Send feedback');
 q('p').textContent=t('请描述操作步骤和遇到的问题。未设置邮件应用时，可复制邮箱和主题，用网页邮箱发送。','Describe what happened and how to reproduce it. For webmail, copy the address and subject below.');
 for(const [caption,value] of [[t('邮箱','To'),email],[t('主题','Subject'),subject]]){
  const row=document.createElement('label'),field=document.createElement('input'),btn=document.createElement('button');
  field.readOnly=true;field.value=value;field.setAttribute('aria-label',caption);
  btn.type='button';btn.textContent=t('复制','Copy');btn.setAttribute('aria-label',t('复制','Copy ')+caption);
  btn.onclick=async()=>{
   field.focus();field.select();
   try{await navigator.clipboard.writeText(value);q('[role=status]').textContent=caption+t('已复制',' copied');}
   catch{q('[role=status]').textContent=t('已选中，请按 Ctrl+C 复制。','Press Ctrl+C to copy the selected text.')}
  };
  row.append(caption,field,btn);q('.fb-fields').append(row);
 }
 q('.fb-write').href='mailto:'+email+'?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent(body);
 q('.fb-write').textContent=t('打开邮件草稿','Open email draft');
 q('small').textContent=t('图片和日志不会自动附加。如需提供日志，请先检查其中的文件路径和隐私信息。','No images or logs are attached automatically. Review any logs before sharing.');
 q('.fb-export').textContent=t('导出错误日志','Export logs');
 for(const target of [document.querySelector('header'),document.querySelector('.lc-failure')]){
  const btn=document.createElement('button');btn.type='button';btn.className='lc-feedback';btn.textContent=t('问题反馈','Feedback');
  btn.onclick=()=>{q('[role=status]').textContent='';dialog.showModal()};
  if(target.tagName==='HEADER')document.getElementById('locale').before(btn);else target.append(btn);
 }
})();
