'use strict';
const $ = id => document.getElementById(id);
const selected = [];
let jobId = null, active = false, pollTimer = null, cards = [], urls = [], submitting = false, cancelAfterUpload = false;
let historyOffset=0, historyTotal=0, historyViewRequest=0, preparationReady=false, waiting=false;
const labels = {queued:'Waiting',running:'Processing',done:'Done',failed:'Failed',cancelled:'Cancelled'};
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
function busy(value) { active=value;$('start').textContent=jobId?retryLabel():'Remove background ↗';$('start').hidden=value;for(const b of document.querySelectorAll('.remove-pending'))b.hidden=!!(value||jobId);$('cancel').hidden=!value;$('cancel').disabled=false;$('cancel').textContent='Cancel batch';$('start').disabled=value || (!selected.length&&!retryBatch?.items.length);$('files').disabled=value;$('model').disabled=value;$('edge').disabled=value;$('compute').disabled=value;$('dpi').disabled=value;$('clear').disabled=value || (!jobId && selected.length===0);$('drop').classList.toggle('busy',value);$('drop').setAttribute('aria-disabled',String(value)); }
function revoke() { urls.forEach(url=>URL.revokeObjectURL(url));urls=[]; }
function draw(items) { $('results').replaceChildren();cards=[];$('empty').hidden=items.length>0;for(const item of items) { const card=$('card-template').content.firstElementChild.cloneNode(true);card.querySelector('strong').textContent=item.name;card.querySelector('strong').title=item.name;const img=card.querySelector('.original img');img.src=item.url;img.onerror=()=>{img.hidden=true;};card.querySelector('.output').className='preview output '+$('backdrop').value;cards.push(card);$('results').append(card); } }
function choose(files) { if(active) return;const input=Array.from(files);if(input.length && selected.length && !jobId)input.unshift(...selected);if(!input.length)return; if(input.length>50){message('Select up to 50 images per batch.');return;}for(const file of input){if(!/\.(jpe?g|png|webp)$/i.test(file.name)){message('Choose JPG, PNG or WebP images.');return;}if(!file.size || file.size>20*1024*1024){message('Use nonempty files up to 20 MB. ');return;}}clearSelection();selected.push(...input);draw(selected.map(f=>{const url=URL.createObjectURL(f);urls.push(url);return {name:f.name,url};}));$('summary').textContent=`Selected: ${selected.length} images`;$('hint').textContent='Select Start to process images as soon as the engine is ready.';busy(false);message(''); }
function clearSelection(removeStored=true){retryBatch=null;if(pollTimer)clearTimeout(pollTimer);revoke();selected.length=0;jobId=null;cards=[];$('files').value='';$('results').replaceChildren();$('empty').hidden=false;$('summary').textContent='No images selected';$('hint').textContent='Local processing. No credits or per-image fees.';$('progress-wrap').hidden=true;link($('download-all'),'',false);if(removeStored)localStorage.removeItem('cutout-job');busy(false);}
async function json(url,options){const r=await fetch(url,options);let value;try{value=await r.json();}catch{throw new Error('Unexpected service response. Check the tray or export logs.');}if(!r.ok)throw new Error(typeof value.detail==='string'?value.detail:'Request failed. Check your files.');return value;}
function duration(seconds) { const n=Math.max(0,Math.round(seconds));return n<60?`${n} s`:`${Math.floor(n/60)} min ${n%60} s`; }
const phases={queued:'Waiting for earlier batches',initializing:'Starting engine',model_loading:'Loading model (first use requires a download)',inference:'Identifying subject and edges',refining:'Smoothing edges and reducing color fringes',exporting:'Exporting transparent PNG',cancelling:'Cancelling current image…',cancelled:'Batch cancelled',done:'Finished'};
function showTiming(state){
 $('device-text').textContent=state.backend?(state.backend==='DirectML'?'GPU provider: DirectML':'Device: CPU')+(state.backend_reason?' · '+state.backend_reason:''):' CPU mode · Starting engine';
 const item=state.items.find(i=>i.state==='running');
 $('phase-text').textContent=(phases[state.phase]||'Processing')+(item?` · Image ${item.index+1} / ${state.total}: ${item.name}`:'');
 const estimate=state.eta_seconds==null?'Estimate available after the first image':state.state==='done'?'Finished':`About ${duration(state.eta_seconds)} left`;
 $('timing-text').textContent=`Batch ${duration(state.elapsed_seconds||0)}`+(item?` · Current image ${duration(state.current_elapsed_seconds||0)}`:'')+` · ${estimate}`;
 $('activity-text').textContent=state.state==='done'?'':state.state==='queued'?'Queued. Processing has not started.':`Connected · Updated ${new Date().toLocaleTimeString()}. Batch progress counts completed images.`+(state.current_elapsed_seconds>300?' Over 5 minutes. Check logs and use Task Manager to inspect Python CPU, memory and network activity. Elapsed time alone does not show progress.':'');
}
function update(state){showTiming(state);$('progress-wrap').hidden=false;const percent=Math.round((state.cancelled?state.items.filter(i=>i.state==='done'||i.state==='failed').length:state.completed)/state.total*100);$('progress').value=percent;$('progress-number').textContent=state.cancelled?'Stopped':percent+'%';const done=state.items.filter(i=>i.state==='done').length,failed=state.items.filter(i=>i.state==='failed').length;$('progress-text').textContent=state.state==='done'?`${state.cancelled?'Cancelled':'Finished'} · Saved ${done} ${failed?` / Failed ${failed} `:''}`:`Processed ${state.completed} / ${state.total} `;$('summary').textContent=state.state==='done'?`${done} cutouts ready`:`Processing ${state.total} images`;
state.items.forEach((item,i)=>{const card=cards[i];if(!card)return;const badge=card.querySelector('.badge');badge.className='badge '+item.state;badge.textContent=labels[item.state];const placeholder=card.querySelector('.placeholder');placeholder.textContent=labels[item.state];const img=card.querySelector('.output img');if(item.state==='done'){const url=`/api/jobs/${jobId}/result/${i}`;if(!img.getAttribute('src'))img.src=url;img.hidden=false;placeholder.hidden=true;link(card.querySelector('.single'),url+'?download=1',true,item.output_name.replace(/\.png$/i,'')+'_cutout.png');}card.querySelector('.metrics').textContent=(item.backend?'Device: '+item.backend+' · ':'')+(item.model_load_seconds!=null?'Load '+duration(item.model_load_seconds)+' · ':'')+(item.stage_seconds?Object.entries(item.stage_seconds).map(([k,v])=>({load:'Init/load',inference:'Subject',edges:'Edges',export:'PNG export'}[k])+': '+v.toFixed(1)+' s').join(' · '):(item.inference_seconds!=null?'Processing '+duration(item.inference_seconds):''));const error=card.querySelector('.error');error.hidden=!item.error;error.textContent=item.error||'';if(/(?:ConnectionError|SSLError|ReadTimeout|HTTPSConnectionPool)/i.test(item.error||'')){
 error.textContent=retryZH?'模型下载中断，请检查网络后重试。':'Model download interrupted. Check your network and retry.';
 }});const finished=state.state==='done';link($('download-all'),`/api/jobs/${jobId}/zip`,finished&&done>0,`cutouts_${jobId.slice(0,8)}_cutout.zip`);if(finished)recordBatch(state);busy(!finished);if(state.cancel_requested&& !finished){$('cancel').disabled=true;$('cancel').textContent='Cancelling…';}
if(state.history_error)message(state.history_error);
if(finished){$('device-text').textContent='CPU';$('hint').textContent=state.cancelled?'Completed results are in history. Add unfinished images again.':'Results saved locally. Clear the workspace to start again.';if(failed){
 $('hint').textContent=retryZH?'可以直接重试，已成功的图片保留在历史记录。':'Retry failed images. Successful images stay in history.';
 if(!done)$('summary').textContent=retryZH?'本批图片处理失败':'Batch failed';
 }
 $('clear').disabled=false;if(state.history_error)$('hint').textContent='History unavailable. Save your results now.';}}
async function poll(){const requestedId=jobId;try{const state=await json(`/api/jobs/${requestedId}`);if(jobId!==requestedId)return;update(state);if(state.state!=='done')pollTimer=setTimeout(poll,1200);else refreshHistory();}catch(e){if(jobId!==requestedId)return;message(e.message+' Reconnecting…');$('activity-text').textContent='Disconnected. Times may be stale. Check the tray or export logs.';pollTimer=setTimeout(poll,4000);}}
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
 cancelAfterUpload=false;submitting=true;busy(true);$('summary').textContent='Sending to local engine…';$('hint').textContent='';message('');link($('download-all'),'',false);const form=new FormData();selected.forEach(f=>form.append('files',f));form.append('model',$('model').value);form.append('edge',$('edge').value);form.append('compute',$('compute').value);form.append('dpi',$('dpi').value);try{const result=await json('/api/jobs',{method:'POST',body:form});jobId=result.id;submitting=false;if(cancelAfterUpload)await json(`/api/jobs/${jobId}/cancel`,{method:'POST'});localStorage.setItem('cutout-job',jobId);draw(selected.map((f,i)=>({name:f.name,url:urls[i]})));poll();}catch(e){submitting=false;$('summary').textContent='Submission failed. Please retry.';message(e.message);busy(false);}}
$('clear').addEventListener('click',async()=>{if(active)return;try{clearSelection();message('');}catch(e){message(e.message);}});
(async()=>{const previous=localStorage.getItem('cutout-job');if(!previous)return;try{const state=await json(`/api/jobs/${previous}`);if(jobId||selected.length||submitting)return;jobId=previous;draw(state.items.map(i=>({name:i.name,url:`/api/jobs/${jobId}/original/${i.index}`})));$('model').value='birefnet-general-lite';$('edge').value=state.edge||'natural';$('dpi').value=state.dpi||'source';$('compute').value='cpu';$('model-help').textContent=help[$('model').value];update(state);if(state.state!=='done')poll();}catch{localStorage.removeItem('cutout-job');}})();

$('edge').addEventListener('change',()=>{$('edge-help').textContent=$('edge').value==='clean'?'For apparel and products. Try Natural for fine hair and glass.':'Keep original colors and mask detail without extra smoothing.';});

$('cancel').addEventListener('click',async()=>{
 if(waiting){queueSelection(false);return;}
 if(!active)return;
 $('cancel').disabled=true;$('cancel').textContent='Cancelling…';
 if(submitting){cancelAfterUpload=true;message('Cancelling after transfer. Remaining images will not start.');return;}
 try{if(jobId)await json(`/api/jobs/${jobId}/cancel`,{method:'POST'});}
 catch(e){message(e.message);$('cancel').disabled=false;}
});
function bytes(n){return (n/1048576).toFixed(1)+' MB';}
async function openHistory(id){
 if(waiting){showWorkspace();return;}
 if(submitting){message('Sending images to the local engine…');return;}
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
  $('history-summary').textContent=`Total: ${data.total} batches · Stored ${bytes(data.size_bytes)}`;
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
   const title=document.createElement('strong');title.textContent=item.name+(item.total>1?` · ${item.total} images`:'');title.title=title.textContent;meta.append(title);
   const detail=document.createElement('p');detail.className='small';detail.textContent=`${new Date(item.created*1000).toLocaleString()} · ${item.state!=='done'?'Processing':item.cancelled?'Cancelled':'Finished'} · Saved ${item.success}/${item.total} · ${bytes(item.size_bytes)}`;meta.append(detail);row.append(meta);
   const actions=document.createElement('div');actions.className='actions';
   const open=document.createElement('button');open.className='secondary';open.textContent='View';open.onclick=()=>openHistory(item.id);actions.append(open);
   if(item.state==='done'&&item.success){const a=document.createElement('a');a.className='secondary';a.textContent='Save ZIP';a.href=`/api/jobs/${item.id}/zip`;a.dataset.filename=`cutouts_${item.id.slice(0,8)}_cutout.zip`;actions.append(a);}
   if(item.state!=='done'){const cancel=document.createElement('button');cancel.className='secondary';cancel.textContent='Cancel';cancel.onclick=async()=>{try{await json(`/api/jobs/${item.id}/cancel`,{method:'POST'});await refreshHistory();}catch(e){$('history-summary').textContent=e.message;}};actions.append(cancel);}
   else{const del=document.createElement('button');del.className='secondary remove-history';del.textContent='Delete';del.onclick=async()=>{if(!confirm('Delete this batch, including originals and results? Files saved elsewhere will stay intact.'))return;try{await json(`/api/jobs/${item.id}`,{method:'DELETE'});if(jobId===item.id)clearSelection();await refreshHistory();}catch(e){$('history-summary').textContent=e.message;}};actions.append(del);}
   row.append(actions);list.append(row);
  }
  if(!data.items.length)list.textContent='No history yet. Your batches will appear here.';
  $('history-prev').disabled=historyOffset===0;$('history-next').disabled=historyOffset+20>=historyTotal;
  $('history-page').textContent=`${Math.floor(historyOffset/20)+1} / ${Math.max(1,Math.ceil(historyTotal/20))}`;
 }catch(e){$('history-summary').textContent='Cannot load history: '+e.message;}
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
 const label=a.textContent;a.dataset.saving='true';a.setAttribute('aria-busy','true');a.textContent='Save as…';
 try{
  const result=await CutoutDownloads.saveOutput(a.href,a.dataset.filename);
  if(result.status==='saved')saveNotice('Saved: '+result.name+'. Look in the folder you selected, not the browser download list.');
  else if(result.status==='cancelled')saveNotice('Save cancelled. Results are still in history.');
  else saveNotice('Browser download: '+result.name+'. Press Ctrl+J, and select Show in folder.');
 }catch(e){saveNotice('Save failed: '+e.message+'. Retry from history.');}
 finally{delete a.dataset.saving;a.removeAttribute('aria-busy');a.textContent=label;}
});

$('locale').onclick=()=>{
 const zh=document.documentElement.lang==='zh-CN';
 if(waiting||submitting||document.querySelector('[data-saving="true"]'))return message(zh?'请等待文件传输完成。':'Wait for the file transfer to finish.');
 if(selected.length&&!jobId&&!confirm(zh?'切换语言后需重新选择图片。继续吗？':'Switch language? You will need to select your files again.'))return;
 try{localStorage.setItem('lc-language',zh?'en':'zh')}catch(e){}
 location.assign(zh?'/?v=18r2':'/static/index-zh.html?v=18r2');
};
