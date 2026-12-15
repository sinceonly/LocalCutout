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
   handle=await env.showSaveFilePicker({id:'local-cutout-exports',startIn:'downloads',suggestedName:name,types:[{description:zip?'Cutouts ZIP':'Transparent PNG image',accept:{[mime]:[zip?'.zip':'.png']}}]});
  }catch(e){if(e.name==='AbortError')return {status:'cancelled',name};throw e;}
  const response=await env.fetch(url,{cache:'no-store'});
  if(!response.ok)throw new Error(`Cannot read file (HTTP ${response.status}). Refresh history and retry.`);
  if(!(response.headers.get('content-type')||'').startsWith(mime))throw new Error('Unexpected file type. Nothing saved.');
  const writable=await handle.createWritable();
  try{
   if(response.body&&typeof response.body.pipeTo==='function')await response.body.pipeTo(writable);
   else{await writable.write(await response.arrayBuffer());await writable.close();}
  }catch(e){try{await writable.abort();}catch{}throw e;}
  return {status:'saved',name:handle.name};
 }
 const api={saveOutput};if(typeof module==='object'&&module.exports)module.exports=api;else root.CutoutDownloads=api;
})(globalThis);
