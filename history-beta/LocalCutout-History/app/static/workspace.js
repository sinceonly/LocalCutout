(() => {
 const zh=document.documentElement.lang==='zh-CN';
 const t=(cn,en)=>zh?cn:en;
 const tabs=document.querySelectorAll('[data-tab]');
 function tab(name){
   for(const b of tabs){
     const on=name===b.dataset.tab;
     b.classList.toggle('chosen',on);
     $(b.dataset.tab).hidden=!on;
   }
   if(name==='plugins')check();
   if(name==='history')refreshHistory();
 }
 tabs.forEach(b=>b.onclick=()=>tab(b.dataset.tab));
 window.showWorkspace=()=>tab('work');
 tab('work');

 let current,mode='result',scale=1;
 const modes=document.querySelectorAll('[data-mode]');
 function zoom(value){
   scale=Math.min(4,Math.max(.5,value));
   $('zoom').textContent=Math.round(scale*100)+'%';
   $('stack').style.width=$('stack').style.height=scale*100+'%';
   $('stack').style.setProperty('--offset',Math.max(0,(1-scale)*50)+'%');
 }
 $('minus').onclick=()=>zoom(scale-.25);
 $('plus').onclick=()=>zoom(scale+.25);
 $('zoom').onclick=()=>zoom(1);
 $('split').oninput=()=>$('canvas').style.setProperty('--split',$('split').value+'%');
 $('backdrop').addEventListener('change',render);
 modes.forEach(b=>b.onclick=()=>{mode=b.dataset.mode;render()});
 $('current').onclick=()=>current?.querySelector('.single').click();
 function select(card){
   current?.classList.remove('selected');
   current=card;
   zoom(1);
   $('split').value=50;
   $('split').oninput();
   render();
 }
 function render(){
   if(!current)return;
   const result=current.querySelector('.output img');
   const done=!result.hidden && !!result.getAttribute('src');
   const view=done?mode:'original';
   current.classList.add('selected');
   $('filename').textContent=current.querySelector('strong').textContent;
   $('status').textContent=current.querySelector('.badge').textContent;
   $('status').title=current.querySelector('.metrics').textContent;
   const err=current.querySelector('.error');
   if(!err.hidden)$('status').textContent+=' · '+err.textContent;
   const src=current.querySelector('.original img').src;
   if($('before').src!==src){$('size').textContent='';$('before').src=src}
   if(done && $('after').src!==result.src)$('after').src=result.src;
   if(!done)$('after').removeAttribute('src');
   $('canvas').className=view+' '+$('backdrop').value;
   $('split').hidden=view!=='compare';
   $('current').disabled=!done;
   for(const b of modes){
     b.disabled=b.dataset.mode!=='original'&&!done;
     b.classList.toggle('chosen',b.dataset.mode===view);
   }
 }
 $('before').onload=()=>{$('size').textContent=$('before').naturalWidth+' × '+$('before').naturalHeight};
 const film=$('results');
 function removePending(card){
   const i=cards.indexOf(card);
   if(i<0||jobId||active||submitting||cards.length!==selected.length)return;
   if(cards.length===1){clearSelection();message('');$('drop').focus();return}
   selected.splice(i,1);
   URL.revokeObjectURL(urls.splice(i,1)[0]);
   cards.splice(i,1);
   card.remove();
   $('files').value='';
   $('summary').textContent=t('已选择 '+selected.length+' 张图片','Selected: '+selected.length+' images');
   message('');
   if(current===card)select(cards[Math.min(i,cards.length-1)]);
   if(current)current.focus({preventScroll:true});
 }
 function attachRemove(card){
   if(jobId||active||!selected.length||card.querySelector('.remove-pending'))return;
   const button=document.createElement('button');
   button.type='button';
   button.className='remove-pending';
   button.textContent='×';
   button.title=t('移除此图片','Remove image');
   button.setAttribute('aria-label',button.title+' '+card.querySelector('strong').textContent);
   button.onclick=e=>{e.stopPropagation();removePending(card)};
   card.append(button);
 }

 new MutationObserver(records=>{
   if(records.some(r=>r.target===film)){
     $('viewer').hidden=!cards.length;
     $('work').classList.toggle('loaded',!!cards.length);
     for(const card of cards){
       card.tabIndex=0;
       attachRemove(card);
       card.setAttribute('role','group');
       card.title=card.querySelector('strong').textContent;
       card.onclick=e=>{if(!e.target.closest('a'))select(card)};
       card.onkeydown=e=>{if(e.target===card&&['Enter',' '].includes(e.key)){e.preventDefault();select(card)}};
     }
     if(!cards.length){
       current=null;
       $('before').removeAttribute('src');$('after').removeAttribute('src');
       $('current').disabled=true;
     }else if(!cards.includes(current))select(cards[0]);else render();
   }else render();
 }).observe(film,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden','src']});
 document.addEventListener('paste',e=>{
   if(!$('work').hidden && !active && e.clipboardData.files.length)choose(e.clipboardData.files);
 });

 function row(key,value,state=''){
   const item=document.createElement('div');
   const label=document.createElement('b');
   label.textContent=key;
   const info=document.createElement('span');
   info.textContent=value;
   info.className=state;
   item.append(label,info);$('report').append(item);
 }
 function meets(v,min){
   const parts=v.split('.').map(Number), limit=min.split('.').map(Number);
   for(let i=0;i<limit.length;i++){
     if(parts[i]!==limit[i])return parts[i]>limit[i];
   }
   return true;
 }
 async function check(){
   if($('check').disabled)return;
   $('check').disabled=true;
   const link=$('package');
   $('copy').disabled=true;
   $('report').textContent=t('正在检查本机安装环境…','Checking this computer…');
   try{
     const response=await fetch('/api/plugins/photoshop/check',{method:'POST',headers:{'X-LocalCutout':'check'}});
     if(!response.ok)throw Error();
     const {minimum,report,contact}=await response.json();
     $('report').replaceChildren();
     row('LocalCutout CCX',minimum?t('安装包校验通过 · 要求 Photoshop ','Verified · Requires Photoshop ')+minimum+'+':t('安装包缺失或损坏，请重新安装桌面端。','Package missing or damaged. Reinstall the desktop app.'),minimum?'ok':'warn');
     if(minimum){link.href='/api/plugins/photoshop/package';link.classList.remove('disabled')}
     else{link.classList.add('disabled');link.removeAttribute('href')}
     if(!report)row('Windows',t('未能完成检测，请确认 Photoshop 版本后重试。','Check the Photoshop version manually and retry.'),'warn');
     else{
       if(!report.versions.length)row('Photoshop',t('未检测到，请启动 Photoshop 后重新检测。','Not detected. Open Photoshop and check again.'),'warn');
       for(const v of report.versions){
         const pass=minimum&&meets(v,minimum);
         row('Photoshop '+v,!minimum?t('无法对比','Unknown'):pass?t('满足最低版本','Meets minimum version'):t('版本过低，请更新 Photoshop。','Update Photoshop before installing.'),pass?'ok':'warn');
       }
       row('Creative Cloud',report.cloud?t('已检测到，请确认已登录。','Detected. Check that you are signed in.'):t('未检测到，请先打开或安装 Creative Cloud 桌面版。','Not detected. Open or install Creative Cloud desktop.'),report.cloud?'':'warn');
       row(t('CCX 文件关联','CCX association'),report.association?t('已注册','Registered'):t('未检测到，若无法打开请修复 Creative Cloud。','Not detected. Repair Creative Cloud if CCX cannot open.'),report.association?'':'warn');
       if(report.running)row('Photoshop',t('正在运行。若 Adobe 提示关闭，请先保存工作。','Running. Save your work before closing if prompted.'));
     }
     row(t('本次启动后','This session'),contact?t('最近一次插件通信：','Last panel contact: ')+new Date(contact*1000).toLocaleString():t('尚未收到插件连接，安装状态待确认。','No contact yet. Installation unconfirmed.'),contact?'ok':'');
   }catch{
     $('report').textContent=t('本机服务未响应，请重启 LocalCutout 后重试。','Restart LocalCutout and try again.');
   }finally{$('check').disabled=false;$('copy').disabled=false}
 }
 $('check').onclick=check;
 $('copy').onclick=async()=>{
   try{await navigator.clipboard.writeText($('report').innerText);$('copy').textContent=t('已复制','Copied')}
   catch{$('copy').textContent=t('请手动复制','Copy manually')}
   setTimeout(()=>$('copy').textContent=t('复制检测结果','Copy report'),2000);
 };
})();
