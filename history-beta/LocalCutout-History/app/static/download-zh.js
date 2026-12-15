(function(root){
 'use strict';
 async function saveOutput(url,name,env=root){
  if(typeof env.showSaveFilePicker!=='function'||!env.isSecureContext){
   const a=env.document.createElement('a');a.href=url;a.download=name;
   env.document.body.append(a);a.click();a.remove();
   return {status:'browser',name};
  }
  const zip=name.toLowerCase().endsWith('.zip');
  const mime=zip?'application/zip':'image/png';
  let handle;
  try{
   // The picker must be called during the original click, before any fetch.
   handle=await env.showSaveFilePicker({id:'local-cutout-exports',startIn:'downloads',suggestedName:name,types:[{description:zip?'抠图结果 ZIP':'透明 PNG 图片',accept:{[mime]:[zip?'.zip':'.png']}}]});
  }catch(e){if(e.name==='AbortError')return {status:'cancelled',name};throw e;}
  const response=await env.fetch(url,{cache:'no-store'});
  if(!response.ok)throw new Error(`文件读取失败（HTTP ${response.status}），请刷新历史后重试。`);
  if(!(response.headers.get('content-type')||'').startsWith(mime))throw new Error('文件响应格式异常，未保存。');
  const writable=await handle.createWritable();
  try{
   if(response.body&&typeof response.body.pipeTo==='function')await response.body.pipeTo(writable);
   else{await writable.write(await response.arrayBuffer());await writable.close();}
  }catch(e){try{await writable.abort();}catch{}throw e;}
  return {status:'saved',name:handle.name};
 }
 const api={saveOutput};if(typeof module==='object'&&module.exports)module.exports=api;else root.CutoutDownloads=api;
})(globalThis);
