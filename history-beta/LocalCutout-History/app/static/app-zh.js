const translations={"Cannot save startup status. Check permissions.": "无法写入启动状态，请检查文件权限", "Verifying model": "校验模型文件", "Model verification failed. See the log for its path. The original is unchanged.": "已有模型校验失败，请查看日志中的路径。原文件未修改。", "Using the cached model": "已复用本机模型，无需重新下载", "Existing download verified": "已完成的下载通过校验，无需重新下载", "Connecting to the model server": "连接模型下载服务器", "Invalid resume position. Model not written.": "服务器返回了不匹配的断点位置，未写入模型", "Unexpected response from the model server": "模型服务器响应异常", "Incomplete download. Restart to resume.": "下载不完整，已保留断点；重新启动可重试", "Download verification failed. Try again.": "下载文件校验失败，请重试", "Model downloaded and verified": "模型下载并校验完成", "Copying and verifying your existing model": "复制并校验已有模型到所选安装盘", "Starting the local service. The engine loads on first use.": "正在启动网页服务；推理库会在首次抠图时按需加载", "Startup failed. Check service-error.log": "网页服务启动失败，请查看 service-error.log", "Startup timed out. Check the logs.": "网页启动超时，请查看日志", "You can select files and view history while the default model is being checked.": "网页已就绪，可查看历史与选择图片；正在后台确认默认模型", "Local service stopped. Check the logs.": "本地服务已退出，请查看日志", "Ready. The first cutout loads the model. Later images reuse it.": "已就绪。模型计算将在首次抠图时加载，后续图片复用会话。", "Stopped. Download progress and history saved.": "已停止；模型下载断点和已保存历史会保留", "Unsupported processing mode": "不支持的计算模式", "Unexpected device in CPU mode. Processing stopped.": "CPU-only 模式检测到非预期推理设备，已停止", "Unsupported edge mode": "不支持的边缘模式", "Use JPG, PNG or WebP.": "仅支持 JPG、PNG、WebP 图片", "Resize this image to 25 MP or less.": "图片超过 2500 万像素，请先缩小图片", "Choose CPU mode.": "请选择自动加速或 CPU 兼容模式", "Unsupported model": "不支持的本地模型", "The model stopped, possibly due to low memory. Try the Lite model.": "模型进程已退出，可能是内存不足。请选择轻量模型后重试。", "Unexpected model response. Restart LocalCutout.": "模型返回异常，请重启程序后重试", "Model processing failed": "模型处理失败", "Task cancelled": "任务已取消", "Shutting down": "程序正在关闭", "Model unavailable. Try Lite.": "模型进程不可用，请选择轻量模型并重试", "Previous session ended early. Add this image again.": "上次程序已停止，此图片未完成；可重新上传处理", "Saved result moved or deleted.": "历史结果文件已被移走或删除", "Image": "图片", "History could not be saved. Check disk space and permissions. Download finished results now.": "历史保存失败，请检查磁盘空间和权限，并立即下载已完成的结果。", "Cancelled before processing": "已取消，未处理", "Shutting down. Restart LocalCutout.": "程序正在关闭，请重新启动", "Choose a supported edge mode.": "请选择支持的边缘模式", "Choose a supported model.": "请选择支持的本地模型", "Select 1–50 images.": "请选择 1–50 张图片", "Only JPG, PNG and WebP are supported.": "仅支持 JPG、PNG、WebP 文件", "Choose nonempty images up to 20 MB each.": "每张图片必须非空且不超过 20 MB", "Three batches are waiting. Let one finish first.": "已有 3 个批次等待处理，请等当前批次完成", "Result is not a transparent PNG.": "抠图结果不是透明 PNG", "Current image cancelled": "已取消当前图片", "Check image format, disk space and network, then retry.": "图片损坏、格式不支持，或模型下载/磁盘操作失败。请检查图片与网络后重试。", "Model download or processing failed. Check network and available RAM, or try Lite.": "模型下载或处理失败。首次使用请检查网络与可用内存，稍后重试或选择轻量模型。", "Wait for at least one successful result.": "请等待处理结束；需要至少一张成功结果", "Unknown download type": "未知下载类型", "Stopped before processing this image.": "程序正在关闭，该图片未处理", "Exited before processing": "程序已退出，未处理", "Copy a new pairing code from the LocalCutout tray icon": "请从LocalCutout托盘重新复制配对码", "Invalid or expired code. Copy a new code.": "配对码无效或已过期，请重新复制", "Less than 2 GB of available RAM or memory check failed. Retry later.": "系统可用内存不足 2 GB，请稍后重试", "Mask size mismatch": "蒙版尺寸不匹配", "Processing failed: ": "处理失败：", "Invalid dimensions or channels": "尺寸或通道无效", "Model not ready. Check the LocalCutout tray icon.": "模型准备中，请查看LocalCutout托盘", "Memory check failed or less than 2 GB available": "可用内存不足 2 GB", "Previous job still active. Retry shortly or wait 10 minutes for cleanup.": "上一任务未释放，请稍后重试或等待 10 分钟自动清理", "Too much pixel data": "像素数据过长", "Pixel length mismatch": "像素长度不匹配", "Job expired": "任务已释放", "Mask not ready": "蒙版未就绪", "Local requests only": "仅允许本地网页操作", "Cross-site request denied": "拒绝跨站请求", "Upload too large": "上传内容过大", "Invalid request length": "无效的请求长度", "_cutout.png": "_抠图.png", "_cutout.zip": "_抠图.zip", "LocalCutout": "本地抠图", "Launch LocalCutout from the desktop shortcut.": "请从桌面快捷方式启动程序", "Running": "运行中", "Starting service": "正在启动后台", "Use the desktop shortcut.": "请从桌面快捷方式启动", "Three batches are active or waiting. Try again later.": "已有 3 个批次上传或等待处理，请稍后重试", "Invalid model": "模型选择无效", "Invalid edge mode": "边缘选择无效", "Default model loading. See progress above. History remains available.": "默认模型仍在后台准备，请查看页面顶部进度；历史记录可正常使用。", "Invalid processing mode": "计算模式无效", "Maximum 20 MB per image": "每张图片不能超过 20 MB", "Image.png": "图片.png", "Limit each batch to 50 images.": "每批最多 50 张图片，请检查上传文件", "Invalid history page": "历史分页参数无效", "Job not found": "任务不存在", "Job removed. Add the images again.": "任务不存在或已清空，请重新上传", "Image not found": "图片不存在", "Result not ready": "结果尚不可用", "Wait for processing and downloads to finish.": "当前批次正在处理或下载，请完成后再清空"};
Object.assign(translations,{'Processing timed out. Retry this image. The next image starts a fresh engine.':'处理超时，请重试此图片。下一张会自动重启抠图引擎。','Not enough disk space. Free space on the installation drive and retry.':'安装盘空间不足，请腾出空间后重试。','Installation path too long. Choose a shorter folder.':'安装路径太长，请选择更短的目录。','Upload failed. Check free disk space and folder permissions.':'导入失败，请检查磁盘空间和目录写入权限。','Batch interrupted. Add this image again.':'任务中断，请重新添加此图片。'});
function messageText(s){
 if(!s)return s;
 if(Object.prototype.hasOwnProperty.call(translations,s))return translations[s];
 return String(s).replace("Downloading model: ","下载模型：").replace(/About (\d+) s left/,"预计剩余 $1 秒").replace(/Download interrupted. Retrying \((\d+)\/5\) from the last checkpoint/,"连接中断，正在续传（$1/5）").replace("Model download failed after five attempts. Check your connection and retry to resume. Details: ","下载失败，请检查网络后重试。").replace(/CPU · (\d+) threads · GPU off/,"CPU · $1 线程 · GPU 已关闭").replace("Processing failed","处理失败").replace("Export logs below for details.","请导出日志查看详情。")
}
'use strict';
const $ = id => document.getElementById(id);
const selected = [];
let jobId = null, active = false, pollTimer = null, cards = [], urls = [], submitting = false, cancelAfterUpload = false;
let historyOffset=0, historyTotal=0, historyViewRequest=0, preparationReady=false, waiting=false;
const labels = {queued:'等待处理',running:'处理中',done:'完成',failed:'失败',cancelled:'已取消'};
const help = {'birefnet-general-lite':'BiRefNet Lite'};
function message(text) { $('message').textContent=text; $('message').hidden=!text; }
function link(el, href, enable, filename=null) { if(filename)el.dataset.filename=filename;if(enable) el.href=href; else el.removeAttribute('href'); el.classList.toggle('disabled',!enable);el.setAttribute('aria-disabled',String(!enable)); }
let retryBatch=null;
const retryZH=document.documentElement.lang==='zh-CN';
function retryLabel(){
 const n=retryBatch?.failed;
 if(n)return retryZH?'重试失败的 '+n+' 张':'Retry failed ('+n+')';
 return retryZH?'重新抠图':'Process again';
}
function recordBatch(state){
 const failed=state.items.filter(item=>item.state==='failed');
 retryBatch={id:jobId,failed:failed.length,items:failed.length?failed:state.items};
}
async function restoreOriginals(){
 const batch=retryBatch;
 if(!batch || batch.id!==jobId)return false;
 ++historyViewRequest;
 submitting=true;cancelAfterUpload=false;busy(true);
 const files=[];
 try{
   for(const item of batch.items){
     if(cancelAfterUpload||batch!==retryBatch)return false;
     let file=selected[item.index];
     if(!file){
       const response=await fetch('/api/jobs/'+encodeURIComponent(batch.id)+'/original/'+item.index,
          {cache:'no-store',signal:AbortSignal.timeout(30000)});
       if(!response.ok)throw Error();
       const blob=await response.blob();
       if(!blob.size||blob.size>20*1024*1024)throw Error();
       file=new File([blob],item.name,{type:blob.type});
     }
     files.push(file);
   }
   if(cancelAfterUpload||batch!==retryBatch)return false;
 }catch{
   message(retryZH?'无法读取本机原图。请检查本机服务或重新添加原图。':'Cannot read local originals. Check the service or add the images again.');
   return false;
 }finally{
   submitting=false;busy(false);
 }
 // Preserve the previous history pointer until a new job is accepted.
 clearSelection(false);
 selected.push(...files);
 draw(files.map(f=>{const url=URL.createObjectURL(f);urls.push(url);return {name:f.name,url};}));
 busy(false);
 return true;
}
function busy(value) { active=value;$('start').textContent=jobId?retryLabel():'开始抠图 ↗';$('start').hidden=value;for(const b of document.querySelectorAll('.remove-pending'))b.hidden=!!(value||jobId);$('cancel').hidden=!value;$('cancel').disabled=false;$('cancel').textContent='取消当前批次';$('start').disabled=value || (!selected.length&&!retryBatch?.items.length);$('files').disabled=value;$('model').disabled=value;$('edge').disabled=value;$('compute').disabled=value;$('dpi').disabled=value;$('clear').disabled=value || (!jobId && selected.length===0);$('drop').classList.toggle('busy',value);$('drop').setAttribute('aria-disabled',String(value)); }
function revoke() { urls.forEach(url=>URL.revokeObjectURL(url));urls=[]; }
function draw(items) { $('results').replaceChildren();cards=[];$('empty').hidden=items.length>0;for(const item of items) { const card=$('card-template').content.firstElementChild.cloneNode(true);card.querySelector('strong').textContent=item.name;card.querySelector('strong').title=item.name;const img=card.querySelector('.original img');img.src=item.url;img.onerror=()=>{img.hidden=true;};card.querySelector('.output').className='preview output '+$('backdrop').value;cards.push(card);$('results').append(card); } }
function choose(files) { if(active) return;const input=Array.from(files);if(input.length && selected.length && !jobId)input.unshift(...selected);if(!input.length)return; if(input.length>50){message('每批最多 50 张，请减少图片后重试。');return;}for(const file of input){if(!/\.(jpe?g|png|webp)$/i.test(file.name)){message('请选择 JPG、PNG 或 WebP 图片。');return;}if(!file.size || file.size>20*1024*1024){message('每张图片必须非空且不超过 20 MB。');return;}}clearSelection();selected.push(...input);draw(selected.map(f=>{const url=URL.createObjectURL(f);urls.push(url);return {name:f.name,url};}));$('summary').textContent=`已选择 ${selected.length} 张图片`;$('hint').textContent='点击开始抠图，准备完成后自动处理。';busy(false);message(''); }
function clearSelection(removeStored=true){retryBatch=null;if(pollTimer)clearTimeout(pollTimer);revoke();selected.length=0;jobId=null;cards=[];$('files').value='';$('results').replaceChildren();$('empty').hidden=false;$('summary').textContent='还没有选择图片';$('hint').textContent='在你的电脑上完成抠图，无积分、无按张收费。';$('progress-wrap').hidden=true;link($('download-all'),'',false);if(removeStored)localStorage.removeItem('cutout-job');busy(false);}
async function json(url,options){const r=await fetch(url,options);let value;try{value=await r.json();}catch{throw new Error('服务响应异常，请查看托盘面板或导出错误日志。');}if(!r.ok)throw new Error(typeof messageText(value.detail)==='string'?messageText(value.detail):'请求失败，请检查上传内容。');return value;}
function duration(seconds) { const n=Math.max(0,Math.round(seconds));return n<60?`${n} 秒`:`${Math.floor(n/60)} 分 ${n%60} 秒`; }
const phases={queued:'等待前面的批次完成',initializing:'正在初始化抠图引擎',model_loading:'正在准备模型（缓存未命中时会联网下载，随后加载）',inference:'正在计算主体与边缘',refining:'正在优化边缘：抗锯齿与去杂色',exporting:'正在导出透明 PNG',cancelling:'正在取消当前图片，请稍候',cancelled:'已取消批次',done:'处理结束'};
function showTiming(state){
 $('device-text').textContent=state.backend?(state.backend==='DirectML'?'GPU 加速提供程序：DirectML':'计算设备：CPU')+(messageText(state.backend_reason)?' · '+messageText(state.backend_reason):''):'纯 CPU 模式 · 正在准备引擎';
 const item=state.items.find(i=>i.state==='running');
 $('phase-text').textContent=(phases[state.phase]||'正在处理')+(item?` · 第 ${item.index+1} / ${state.total} 张：${item.name}`:'');
 const estimate=state.eta_seconds==null?'剩余时间暂无法估算（需先完成一张图片）':state.state==='done'?'已完成':`预计剩余约 ${duration(state.eta_seconds)}（仅供参考）`;
 $('timing-text').textContent=`整批已用时 ${duration(state.elapsed_seconds||0)}`+(item?` · 当前图片 ${duration(state.current_elapsed_seconds||0)}`:'')+` · ${estimate}`;
 $('activity-text').textContent=state.state==='done'?'':state.state==='queued'?'当前批次排队中，尚未开始计算。':`网页已连接本地服务 · 状态更新于 ${new Date().toLocaleTimeString()}。单张推理没有精确百分比，整批进度按完成张数计算。`+(state.current_elapsed_seconds>300?' 当前图片已超过 5 分钟；请查看托盘面板或导出错误日志的下载日志，以及任务管理器里的 Python CPU、内存和网络活动。耗时增长本身不能证明模型仍在推进。':'');
}
function update(state){showTiming(state);$('progress-wrap').hidden=false;const percent=Math.round((state.cancelled?state.items.filter(i=>i.state==='done'||i.state==='failed').length:state.completed)/state.total*100);$('progress').value=percent;$('progress-number').textContent=state.cancelled?'已停止':percent+'%';const done=state.items.filter(i=>i.state==='done').length,failed=state.items.filter(i=>i.state==='failed').length;$('progress-text').textContent=state.state==='done'?`${state.cancelled?'已取消':'处理结束'} · 成功 ${done} 张${failed?` / 失败 ${failed} 张`:''}`:`已处理 ${state.completed} / ${state.total} 张`;$('summary').textContent=state.state==='done'?`${done} 张透明素材已就绪`:`正在处理 ${state.total} 张图片`;
state.items.forEach((item,i)=>{const card=cards[i];if(!card)return;const badge=card.querySelector('.badge');badge.className='badge '+item.state;badge.textContent=labels[item.state];const placeholder=card.querySelector('.placeholder');placeholder.textContent=labels[item.state];const img=card.querySelector('.output img');if(item.state==='done'){const url=`/api/jobs/${jobId}/result/${i}`;if(!img.getAttribute('src'))img.src=url;img.hidden=false;placeholder.hidden=true;link(card.querySelector('.single'),url+'?download=1',true,item.output_name.replace(/\.png$/i,'')+'_抠图.png');}card.querySelector('.metrics').textContent=(item.backend?'计算：'+item.backend+' · ':'')+(item.model_load_seconds!=null?'本次加载 '+duration(item.model_load_seconds)+' · ':'')+(item.stage_seconds?Object.entries(item.stage_seconds).map(([k,v])=>({load:'初始化/加载',inference:'主体识别',edges:'边缘处理',export:'PNG 导出'}[k])+': '+v.toFixed(1)+' 秒').join(' · '):(item.inference_seconds!=null?'计算与修边 '+duration(item.inference_seconds):''));const error=card.querySelector('.error');error.hidden=!messageText(item.error);error.textContent=messageText(item.error)||'';if(/(?:ConnectionError|SSLError|ReadTimeout|HTTPSConnectionPool)/i.test(item.error||'')){
 error.textContent=retryZH?'模型下载中断，请检查网络后重试。':'Model download interrupted. Check your network and retry.';
 }});const finished=state.state==='done';link($('download-all'),`/api/jobs/${jobId}/zip`,finished&&done>0,`cutouts_${jobId.slice(0,8)}_抠图.zip`);if(finished)recordBatch(state);busy(!finished);if(state.cancel_requested&& !finished){$('cancel').disabled=true;$('cancel').textContent='正在取消…';}
if(messageText(state.history_error))message(messageText(state.history_error));
if(finished){$('device-text').textContent='CPU';$('hint').textContent=state.cancelled?'已完成结果已保留在历史中，未完成图片可重新上传。':'本批结果已保存在本机历史，可清空工作区后继续处理。';if(failed){
 $('hint').textContent=retryZH?'可以直接重试，已成功的图片保留在历史记录。':'Retry failed images. Successful images stay in history.';
 if(!done)$('summary').textContent=retryZH?'本批图片处理失败':'Batch failed';
 }
 $('clear').disabled=false;if(messageText(state.history_error))$('hint').textContent='历史保存失败，请先下载已完成结果。';}}
async function poll(){const requestedId=jobId;try{const state=await json(`/api/jobs/${requestedId}`);if(jobId!==requestedId)return;update(state);if(state.state!=='done')pollTimer=setTimeout(poll,1200);else refreshHistory();}catch(e){if(jobId!==requestedId)return;message(e.message+' 正在尝试重新连接…');$('activity-text').textContent='与本地服务连接中断，显示的耗时可能已过期，请查看托盘面板或导出错误日志。';pollTimer=setTimeout(poll,4000);}}
$('files').addEventListener('change',e=>choose(e.target.files));$('drop').addEventListener('click',()=>{if(!active)$('files').click();});$('drop').addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();if(!active)$('files').click();}});for(const event of ['dragenter','dragover'])$('drop').addEventListener(event,e=>{e.preventDefault();if(!active)$('drop').classList.add('drag');});for(const event of ['dragleave','drop'])$('drop').addEventListener(event,e=>{e.preventDefault();$('drop').classList.remove('drag');if(event==='drop')choose(e.dataTransfer.files);});
$('model').addEventListener('change',()=>{$('model-help').textContent=help[$('model').value];busy(active);});$('backdrop').addEventListener('change',()=>{document.querySelectorAll('.output').forEach(e=>e.className='preview output '+$('backdrop').value);});
$('start').addEventListener('click',async()=>{
 if(active||submitting)return;
 if(jobId && !await restoreOriginals())return;
 if(active||!selected.length)return;
 if(!preparationReady && $('model').value==='birefnet-general-lite'){
   queueSelection(true);
   return;
 }
 return submitSelection();
});
async function submitSelection(){
 if(submitting||!selected.length)return;
 cancelAfterUpload=false;submitting=true;busy(true);$('summary').textContent='正在提交到本机引擎…';$('hint').textContent='';message('');link($('download-all'),'',false);const form=new FormData();selected.forEach(f=>form.append('files',f));form.append('model',$('model').value);form.append('edge',$('edge').value);form.append('compute',$('compute').value);form.append('dpi',$('dpi').value);try{const result=await json('/api/jobs',{method:'POST',body:form});jobId=result.id;submitting=false;if(cancelAfterUpload)await json(`/api/jobs/${jobId}/cancel`,{method:'POST'});localStorage.setItem('cutout-job',jobId);draw(selected.map((f,i)=>({name:f.name,url:urls[i]})));poll();}catch(e){submitting=false;$('summary').textContent='提交失败，请重试';message(e.message);busy(false);}}
$('clear').addEventListener('click',async()=>{if(active)return;try{clearSelection();message('');}catch(e){message(e.message);}});
(async()=>{const previous=localStorage.getItem('cutout-job');if(!previous)return;try{const state=await json(`/api/jobs/${previous}`);if(jobId||selected.length||submitting)return;jobId=previous;draw(state.items.map(i=>({name:i.name,url:`/api/jobs/${jobId}/original/${i.index}`})));$('model').value='birefnet-general-lite';$('edge').value=state.edge||'natural';$('dpi').value=state.dpi||'source';$('compute').value='cpu';$('model-help').textContent=help[$('model').value];update(state);if(state.state!=='done')poll();}catch{localStorage.removeItem('cutout-job');}})();

$('edge').addEventListener('change',()=>{$('edge-help').textContent=$('edge').value==='clean'?'适合服装、商品。增加轻微平滑及边缘颜色修正，会额外耗时；细发丝和透明材质建议对比自然模式。':'保留模型输出的透明度与原图颜色，速度优先；不会另外平滑或去杂色。';});

$('cancel').addEventListener('click',async()=>{
 if(waiting){queueSelection(false);return;}
 if(!active)return;
 $('cancel').disabled=true;$('cancel').textContent='正在取消…';
 if(submitting){cancelAfterUpload=true;message('正在上传；上传提交完成后会立即取消，不开始后续图片。');return;}
 try{if(jobId)await json(`/api/jobs/${jobId}/cancel`,{method:'POST'});}
 catch(e){message(e.message);$('cancel').disabled=false;}
});
function bytes(n){return (n/1048576).toFixed(1)+' MB';}
async function openHistory(id){
 if(waiting){showWorkspace();return;}
 if(submitting){message('图片正在提交，请稍候。');return;}
 try{
  const viewRequest=++historyViewRequest;const state=await json(`/api/jobs/${id}`);if(viewRequest!==historyViewRequest)return;
  if(pollTimer)clearTimeout(pollTimer);
  clearSelection(false);jobId=id;localStorage.setItem('cutout-job',id);
  draw(state.items.map(i=>({name:i.name,url:`/api/jobs/${id}/original/${i.index}`})));
  $('model').value='birefnet-general-lite';$('edge').value=state.edge||'natural';$('dpi').value=state.dpi||'source';$('compute').value='cpu';
  update(state);if(state.state!=='done')poll();
  window.showWorkspace();
  $('progress-wrap').scrollIntoView({behavior:'smooth',block:'center'});
 }catch(e){message(e.message);}
}
async function refreshHistory(){
 try{
  const data=await json(`/api/history?offset=${historyOffset}&limit=20`);historyTotal=data.total;
  if(historyOffset>=data.total&&historyOffset>0){historyOffset=Math.max(0,historyOffset-20);return refreshHistory();}
  $('history-summary').textContent=`共 ${data.total} 个批次 · 已保存约 ${bytes(data.size_bytes)}`;
  const list=$('history-list');list.replaceChildren();list.classList.toggle('blank',!data.items.length);
  for(const item of data.items){
   const row=document.createElement('div');row.className='history-row';
   const preview=document.createElement('div');preview.className='history-preview';
   preview.textContent='▧';row.append(preview);
   if(item.preview_index!=null){
     const img=document.createElement('img');
     img.width=68;img.height=68;img.alt='';img.loading='lazy';img.decoding='async';
     img.onerror=()=>{preview.textContent='▧'};
     img.src=`/api/jobs/${item.id}/thumbnail/${item.preview_index}`;
     preview.replaceChildren(img);
   }
   const meta=document.createElement('div');meta.className='history-meta';
   const title=document.createElement('strong');title.textContent=item.name+(item.total>1?` 等 ${item.total} 张`:'');title.title=title.textContent;meta.append(title);
   const detail=document.createElement('p');detail.className='small';detail.textContent=`${new Date(item.created*1000).toLocaleString()} · ${item.state!=='done'?'处理中':item.cancelled?'已取消':'已结束'} · 成功 ${item.success}/${item.total} · ${bytes(item.size_bytes)}`;meta.append(detail);row.append(meta);
   const actions=document.createElement('div');actions.className='actions';
   const open=document.createElement('button');open.className='secondary';open.textContent='查看';open.onclick=()=>openHistory(item.id);actions.append(open);
   if(item.state==='done'&&item.success){const a=document.createElement('a');a.className='secondary';a.textContent='下载 ZIP';a.href=`/api/jobs/${item.id}/zip`;a.dataset.filename=`cutouts_${item.id.slice(0,8)}_抠图.zip`;actions.append(a);}
   if(item.state!=='done'){const cancel=document.createElement('button');cancel.className='secondary';cancel.textContent='取消';cancel.onclick=async()=>{try{await json(`/api/jobs/${item.id}/cancel`,{method:'POST'});await refreshHistory();}catch(e){$('history-summary').textContent=e.message;}};actions.append(cancel);}
   else{const del=document.createElement('button');del.className='secondary remove-history';del.textContent='删除';del.onclick=async()=>{if(!confirm('删除这个批次的历史、原图和抠图结果？已下载到其他位置的文件不受影响。'))return;try{await json(`/api/jobs/${item.id}`,{method:'DELETE'});if(jobId===item.id)clearSelection();await refreshHistory();}catch(e){$('history-summary').textContent=e.message;}};actions.append(del);}
   row.append(actions);list.append(row);
  }
  if(!data.items.length)list.textContent='还没有历史记录。处理后的图片会保存在这里。';
  $('history-prev').disabled=historyOffset===0;$('history-next').disabled=historyOffset+20>=historyTotal;
  $('history-page').textContent=`${Math.floor(historyOffset/20)+1} / ${Math.max(1,Math.ceil(historyTotal/20))}`;
 }catch(e){$('history-summary').textContent='读取历史失败：'+e.message;}
}
$('history-refresh').onclick=()=>refreshHistory();
$('history-prev').onclick=()=>{historyOffset=Math.max(0,historyOffset-20);refreshHistory();};
$('history-next').onclick=()=>{historyOffset+=20;refreshHistory();};
refreshHistory();



let saveStatusTimer=null;
function saveNotice(text){
 const el=$('save-status');el.hidden=false;el.textContent=text;
 if(saveStatusTimer)clearTimeout(saveStatusTimer);
 saveStatusTimer=setTimeout(()=>{el.hidden=true;},14000);
}
document.addEventListener('click',async event=>{
 const a=event.target.closest('a[data-filename]');if(!a)return;
 event.preventDefault();
 if(a.classList.contains('disabled')||a.dataset.saving==='true')return;
 const label=a.textContent;a.dataset.saving='true';a.setAttribute('aria-busy','true');a.textContent='选择位置并保存…';
 try{
  const result=await CutoutDownloads.saveOutput(a.href,a.dataset.filename);
  if(result.status==='saved')saveNotice('已保存：'+result.name+'。位置为你刚才选择的文件夹；此方式不在浏览器下载列表中显示。');
  else if(result.status==='cancelled')saveNotice('已取消保存，抠图结果仍保留在历史中。');
  else saveNotice('已交给浏览器下载：'+result.name+'。按 Ctrl+J，再选择“在文件夹中显示”查看保存位置。');
 }catch(e){saveNotice('保存失败：'+e.message+'。结果仍保留在历史中，可重新保存。');}
 finally{delete a.dataset.saving;a.removeAttribute('aria-busy');a.textContent=label;}
});

$('locale').onclick=()=>{
 const zh=document.documentElement.lang==='zh-CN';
 if(waiting||submitting||document.querySelector('[data-saving="true"]'))return message(zh?'请等待文件传输完成。':'Wait for the file transfer to finish.');
 if(selected.length&&!jobId&&!confirm(zh?'切换语言后需重新选择图片。继续吗？':'Switch language? You will need to select your files again.'))return;
 try{localStorage.setItem('lc-language',zh?'en':'zh')}catch(e){}
 location.assign(zh?'/?v=18r2':'/static/index-zh.html?v=18r2');
};
