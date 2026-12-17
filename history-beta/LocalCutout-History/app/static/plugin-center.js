(() => {
 const t=(cn,en)=>document.documentElement.lang==='zh-CN'?cn:en;
 $('heart').onclick=()=>{
   $('qr').src='/static/support-qr.png';
   $('support').showModal();
 };
 const install=$('install'),refresh=$('refresh'),note=$('launch-note');
 const bundled='1.8.5',original=$('headline').textContent;
 let target=bundled,connected=null;
 const newer=(a,b)=>a && a.localeCompare(b,'en',{numeric:true})>0;
 async function api(path){
   const res=await fetch('/api/plugins/photoshop/'+path,{method:'POST',headers:{'X-LocalCutout':'panel'}});
   const obj=await res.json();
   if(!res.ok)throw Error(obj.detail);
   return obj;
 }
 function label(){
   install.textContent=connected===target?t('重新安装','Reinstall'):
     (newer(target,bundled)||connected)?t('更新至 ','Update to ')+target:t('安装 Photoshop 插件','Install Photoshop plugin');
   install.disabled=newer(connected,target);
   if(install.disabled)install.textContent=t('已连接更高版本','Newer panel connected');
 }
 async function lookup(force){
   if(refresh.disabled||install.dataset.busy)return;
   refresh.disabled=true;
   if(force)install.disabled=true;
   $('online').textContent=t('正在检查更新…','Checking for updates…');
   try{
     const info=await api('releases?refresh='+force);
     connected=info.connected;
     target=newer(info.latest,bundled)?info.latest:bundled;
     $('versions').textContent=t('内置 ','Included ')+bundled+(connected?t('  ·  最近连接 ','  ·  Last connected ')+connected:'')+(info.latest?t('  ·  GitHub ','  ·  GitHub ')+info.latest:'');
     const summary=info.notes?.[t('zh','en')]||info.notes?.en||info.notes?.zh;
     $('headline').textContent=target===bundled?original:t('本次更新：','New: ')+(summary||t('此版本未提供说明。','No release note provided.'));
     $('online').textContent=!info.latest?t('未找到正式发布的 CCX，可安装内置版本。','No published CCX found. Bundled version available.'):
       newer(target,connected||bundled)?t('发现可用更新','Update available'):t('暂无更高版本','No newer release');
   }catch{
     target=bundled;
     $('headline').textContent=original;
     $('versions').textContent=t('内置 ','Included ')+bundled;
     $('online').textContent=t('暂时无法连接 GitHub，仍可使用内置插件。','GitHub unavailable. The bundled panel is still available.');
   }finally{if(!install.dataset.busy){refresh.disabled=false;label()}}
 }
 install.onclick=async()=>{
   const version=target;
   install.dataset.busy='1';install.disabled=true;refresh.disabled=true;
   note.className='';
   note.textContent=t('正在校验插件和本机环境…','Checking package and compatibility…');
   try{
     await api('install?version='+encodeURIComponent(version));
     note.textContent=t('已请求打开 '+version+'，请在 Creative Cloud 中确认安装。','Requested '+version+'. Confirm installation in Creative Cloud.');
   }catch(e){
     note.className='warn';
     note.textContent=({
       photoshop:t('Photoshop 版本过低，请更新后再试。','Update Photoshop and try again.'),
       verify:t('下载或校验失败，请重新检查更新。','Download or verification failed. Check again.'),
       older:t('检测到更高版本，已停止安装。','A newer panel connected. Installation stopped.'),
       handler:t('无法打开 CCX，请检查 Creative Cloud 或从「•••」保存插件。','Cannot open CCX. Check Creative Cloud or use ••• to save the package.')
     })[e.message]||t('暂时无法安装，请稍后再试。','Installation unavailable. Please retry.');
   }finally{delete install.dataset.busy;refresh.disabled=false;label()}
 };
 document.querySelector('[data-tab="plugins"]').addEventListener('click',()=>lookup(false));
 refresh.onclick=()=>lookup(true);
 document.addEventListener('click',e=>{if(!$('more').contains(e.target))$('more').open=false});
})();
