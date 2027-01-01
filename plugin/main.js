const {app,core,imaging,action,constants}=require('photoshop');
const vault=require('uxp').storage.secureStorage;
const $=id=>document.getElementById(id), wait=ms=>new Promise(r=>setTimeout(r,ms));
const translations={"Unsupported processing mode": "不支持的计算模式", "Unexpected device in CPU mode. Processing stopped.": "CPU-only 模式检测到非预期推理设备，已停止", "Unsupported edge mode": "不支持的边缘模式", "Use JPG, PNG or WebP.": "仅支持 JPG、PNG、WebP 图片", "Resize this image to 25 MP or less.": "图片超过 2500 万像素，请先缩小图片", "Choose CPU mode.": "请选择自动加速或 CPU 兼容模式", "Unsupported model": "不支持的本地模型", "The model stopped, possibly due to low memory. Try the Lite model.": "模型进程已退出，可能是内存不足。请选择轻量模型后重试。", "Unexpected model response. Restart LocalCutout.": "模型返回异常，请重启程序后重试", "Model processing failed": "模型处理失败", "Task cancelled": "任务已取消", "Shutting down": "程序正在关闭", "Model unavailable. Try Lite.": "模型进程不可用，请选择轻量模型并重试", "Previous session ended early. Add this image again.": "上次程序已停止，此图片未完成；可重新上传处理", "Saved result moved or deleted.": "历史结果文件已被移走或删除", "Image": "图片", "History could not be saved. Check disk space and permissions. Download finished results now.": "历史保存失败，请检查磁盘空间和权限，并立即下载已完成的结果。", "Cancelled before processing": "已取消，未处理", "Shutting down. Restart LocalCutout.": "程序正在关闭，请重新启动", "Choose a supported edge mode.": "请选择支持的边缘模式", "Choose a supported model.": "请选择支持的本地模型", "Select 1–50 images.": "每批请选择 1–50 张图片", "Only JPG, PNG and WebP are supported.": "仅支持 JPG、PNG、WebP 文件", "Choose nonempty images up to 20 MB each.": "每张图片必须非空且不超过 20 MB", "Three batches are waiting. Let one finish first.": "已有 3 个批次等待处理，请等当前批次完成", "Result is not a transparent PNG.": "抠图结果不是透明 PNG", "Current image cancelled": "已取消当前图片", "Check image format, disk space and network, then retry.": "图片损坏、格式不支持，或模型下载/磁盘操作失败。请检查图片与网络后重试。", "Model download or processing failed. Check network and available RAM, or try Lite.": "模型下载或处理失败。首次使用请检查网络与可用内存，稍后重试或选择轻量模型。", "Wait for at least one successful result.": "请等待处理结束；需要至少一张成功结果", "Unknown download type": "未知下载类型", "Stopped before processing this image.": "程序正在关闭，该图片未处理", "Exited before processing": "程序已退出，未处理", "Copy a new pairing code from the LocalCutout tray icon": "请从LocalCutout托盘重新复制配对码", "Invalid or expired code. Copy a new code.": "配对码无效或已过期，请重新复制", "Less than 2 GB of available RAM or memory check failed. Retry later.": "系统可用内存不足 2 GB，请稍后重试", "Mask size mismatch": "蒙版尺寸不匹配", "Processing failed: ": "处理失败：", "Invalid dimensions or channels": "尺寸或通道无效", "Model not ready. Check the LocalCutout tray icon.": "模型准备中，请查看LocalCutout托盘", "Memory check failed or less than 2 GB available": "可用内存不足 2 GB", "Previous job still active. Retry shortly or wait 10 minutes for cleanup.": "上一任务未释放，请稍后重试或等待 10 分钟自动清理", "Too much pixel data": "像素数据过长", "Pixel length mismatch": "像素长度不匹配", "Job expired": "任务已释放", "Mask not ready": "蒙版未就绪"};
Object.assign(translations,{
 'Not enough memory for this layer. Free RAM and retry.':'当前可用内存不足以处理此图层，请释放内存再试。',
 'AI needs 2 GB of available memory. Free RAM and retry.':'此图需要 AI，请释放内存至可用 2 GB 后重试。',
 'Cannot check available memory. Please retry.':'无法读取当前可用内存，请稍后重试。'
});
function messageText(s){
 if(!s)return s;
 if(Object.prototype.hasOwnProperty.call(translations,s))return translations[s];
 return String(s).replace("Downloading model: ","下载模型：").replace(/About (\d+) s left/,"预计剩余 $1 秒").replace(/Download interrupted. Retrying \((\d+)\/5\) from the last checkpoint/,"连接中断，正在续传（$1/5）").replace("Model download failed after five attempts. Check your connection and retry to resume. Details: ","下载失败，请检查网络后重试。").replace(/CPU · (\d+) threads · GPU off/,"CPU · $1 线程 · GPU 已关闭").replace("Processing failed","处理失败").replace("Export logs below for details.","请导出日志查看详情。")
}

let chinese=false;
try{const saved=localStorage.getItem('lc-lang');chinese=saved?saved==='zh':(typeof navigator!=='undefined' && /^zh/i.test(navigator.language||''))}catch(e){}
function LC(en,zh){return chinese?zh:en}
function serverText(s){return chinese?messageText(s):s}
function renderMode(){
 const forced=$('force').checked;
 $('forceLabel').textContent=forced?LC('AI precision','AI 精抠'):LC('Smart cutout','智能抠图');
 $('modeHint').textContent=forced?LC('Hair, fur and complex edges','适合发丝、毛绒等复杂边缘'):LC('Auto · Switch on for AI only','自动判断 · 开启后仅用 AI');
 $('force').setAttribute?.('aria-label',LC('Force AI precision','仅用 AI 精抠'));
}
$('force').addEventListener('change',renderMode);
function renderLanguage(){
 renderMode(); settingsLabel(); const names={feedback:['Feedback','问题反馈'],'fb-to':['Email','邮箱'],'fb-subject':['Subject','主题'],'fb-mail':['Open email draft','打开邮件草稿'],'fb-close':['Close','关闭'],'fb-tip':['No images or logs attached.','不会自动附加图片或日志。'],authorize:['Reconnect','重新连接'],manual:['Use a pairing code','备用配对码'],support:['♡','♡'],probe:['Reconnect','重新连接'],tip:['Right-click the LocalCutout tray icon → Copy Photoshop pairing code','右键 LocalCutout 托盘图标 → 复制 Photoshop 配对码'],pair:['Connect','连接本机引擎'],go:['Remove background','一键抠图'],stop:['Cancel batch','取消当前批次'],note:['Creates an editable layer mask','生成可编辑的图层蒙版'],connect:['Reconnect','重新连接'],lang:['中文','EN']};
 for(const id of Object.keys(names))if($(id))$(id).textContent=names[id][chinese?1:0];
 if($('code').setAttribute)$('code').setAttribute('placeholder',LC('Paste 32-character code','粘贴 32 位配对码'));
}
let base='http://localhost:8769/api/ps/v1';
let online=false;
function selection(){
 if(!online||busy){$('selection').textContent='';return}
 let label=LC('Select a pixel layer','请选择图片层');
 try{
   if(app.documents.length){
    const layers=app.activeDocument.activeLayers;
    if(layers.length){
      const name=String(layers[0].name||'');
      label=LC(layers.length+' selected','已选 '+layers.length+' 个图层')+(layers.length===1?' · '+(name.length>11?name.slice(0,10)+'…':name):'');
    }
   }else label=LC('Open a document first','请先打开文档');
 }catch(_){}
 try{
   if(app.documents.length && app.activeDocument.selection?.bounds)
     label+=LC(' · Entire layer, not marquee',' · 处理整层，忽略选区');
 }catch(_){}
 $('selection').textContent=label;
}
function layout(){
 $('note').style.display=online&&!busy?'block':'none';
 $('go').style.display=online&&!busy?'flex':'none';
 $('options').style.display=online?'flex':'none';
 $('stop').textContent=LC('Processing…  ·  Cancel','正在抠图…  ·  取消');
 $('stop').style.display=busy?'flex':'none';
 $('track').style.display=busy?'block':'none';
 if(!busy)$('eta').textContent='';
 $('card').className=online?'':'warn';
 selection();
}
$('panel-content').addEventListener('mouseenter',selection);
async function detect(){
 online=false;layout();
 $('probe').style.display='none';
 $('probe').disabled=true;
 $('connect').disabled=true;
 $('go').disabled=true;
 $('pairbox').style.display='none';
 state(LC("Checking local engine…","正在检测本机引擎…"));
 const report=[];
 for(const host of ['localhost','127.0.0.1']){
  const url='http://'+host+':8769/api/ps/v1';
  let timer;
  try{
   const res=await Promise.race([fetch(url+'/status',{method:'GET'}),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('timeout')),3500)})]);
   if(res.status===401 && /配对码|pairing code/i.test(String((await res.json()).detail))){
    base=url;
    $('probe').style.display='none';
    $('connect').disabled=false;
    if(key){
     try{await api('/status','GET');pairing(false);state(LC('●  Local engine connected','●  本机引擎已连接'));return}
     catch(_){key=null}
    }
    await autoConnect();
    return;
   }
   report.push(host+' HTTP '+res.status)
  }catch(e){report.push(host+(/manifest entry not found|permission denied/i.test(e.message)?LC(" Permission denied"," 权限拒绝"):e.message==='timeout'?LC(" Timeout"," 超时"):LC(" Connection error"," 连接异常")))}
  finally{clearTimeout(timer)}
 }
 $('probe').disabled=false;$('probe').style.display='flex';
 state(LC('Cannot reach LocalCutout. Start the desktop app and retry.','未连接到本机引擎。请先启动 LocalCutout 桌面端，再点击重试。'));
}
$('probe').addEventListener('click',detect);
let key='',busy=false,cancel=false,current='';
function state(s){$('state').textContent=s}
function log(s){let p=document.createElement('p');p.textContent=s;$('log').insertBefore(p,$('log').firstChild)}
function check(){if(cancel)throw Error(LC("Cancelled","已取消"))}
function pairing(on){online=!on;layout();$('pairbox').style.display=on?'block':'none';$('go').disabled=on||busy}
async function api(path,method='GET',body,extra={}){
 let res;
 try{res=await fetch(base+path,{method,headers:{'X-LocalCutout-Panel':'2.0',...(key && path!='/pair' && !path.startsWith('/authorize/')?{Authorization:'Bearer '+key}:{}),...extra},...(body?{body}:{})})}
 catch(e){
  if(/manifest entry not found|permission denied/i.test(e.message))throw Error(LC("Photoshop blocked the local connection: ","Photoshop 拒绝本机连接：")+base+'. ');
  throw Error(LC("Cannot connect. Start LocalCutout. ","无法连接本机引擎，请确认LocalCutout桌面端已启动。")+e.message)
 }
 if(!res.ok){
  if(res.status===401)pairing(true);
  let detail;try{detail=(await res.json()).detail}catch(_){}
  throw Error(res.status===404?LC("Incompatible service or expired job","服务版本不匹配或任务已释放"):serverText(detail)||LC("Local service error ","本机服务错误 ")+res.status)
 }
 return path.endsWith('/mask')?new Uint8Array(await res.arrayBuffer()):res.json()
}
$('connect').addEventListener('click',()=>pairing(true));
async function remember(result){
  if(!result || !/^[a-f0-9]{64}$/.test(result.token))throw Error(LC("Invalid response. Update LocalCutout.","引擎返回异常，请确认LocalCutout桌面版已更新。"));
  key=result.token;
  try{await vault.setItem('ps-key',key)}catch(_){pairing(false);state(LC("Connected for this session. You may need to pair again.","本次已连接。下次打开可能需要重新配对。"));return}
  pairing(false);state(LC("●  Local engine connected","●  本机引擎已连接"))
}
$('manual').addEventListener('click',()=>{$('fallback').style.display='block'});
$('authorize').addEventListener('click',autoConnect);
async function autoConnect(){
 if($('authorize').disabled)return;
 const controls=['authorize','manual','pair','lang','connect'];
 controls.forEach(id=>$(id).disabled=true);
 try{
  state(LC('Connecting…','正在连接本机引擎…'));
  await remember(await api('/authorize/local','POST'));
 }catch(e){
  pairing(true);
  state(LC('Automatic connection unavailable. Retry or use a pairing code.','未能自动连接，请重试或使用备用配对码。'));
 }finally{controls.forEach(id=>$(id).disabled=false)}
}
$('pair').addEventListener('click',async()=>{
 try{
  let code=String($('code').value || '').trim();
  if(!code)throw Error(LC("Click the field and press Ctrl+V to paste your code.","未读取到配对码，请点击输入框并按 Ctrl+V 粘贴。"));
  if(!/^[a-f0-9]{32}$/i.test(code))throw Error(LC("Paste the full pairing code.","请粘贴完整配对码"));
  $('pair').disabled=true;
  $('code').value='';state(LC("Connecting…","正在连接本机引擎…"));
  let result=await api('/pair','POST',null,{'X-Pair':code});
  await remember(result);
 }catch(e){state(e.message)}finally{$('pair').disabled=false}
});
function sourceDocument(id){
 const d=app.documents.find(item=>item.id===id);
 if(!d)throw Error(LC("Source document closed.","原文档已关闭"));
 return d
}
function active(id){return app.documents.length>0 && app.activeDocument?.id===id}
async function whenAvailable(id,lid,label,operation,foregroundOnly=false,ready=false){
 let retryBusy=0;
 while(true){
  check();
  const d=sourceDocument(id);
  if(!d.layers.find(l=>l.id===lid))throw Error(LC("Source layer missing or grouped.","目标已删除或移入组内"));
  if(foregroundOnly&&!active(id)){
   state(label+(ready?LC(" · Return to apply mask: "," · 蒙版已就绪，切回后自动应用："):LC(" · Return to read: "," · 切回后继续读取："))+d.name);
   await wait(450);
   continue
  }
  const background=!active(id);
  try{return await operation()}
  catch(e){
   check();
   sourceDocument(id);
   if(e.uncertain)throw e;
   if((!foregroundOnly&&background)||!active(id)){
    foregroundOnly=true;
    continue
   }
   if(!e.busy||++retryBusy>10)throw e;
   state(label+LC(" · Waiting for Photoshop"," · 等待 Photoshop 空闲"));
   await wait(500)
  }
 }
}
function doc(id){
 const d=sourceDocument(id);
 if(d.mode!==constants.DocumentMode.RGB||d.bitsPerChannel!==constants.BitsPerChannelType.EIGHT)throw Error(LC("Use an 8-bit RGB document.","仅支持 RGB 8 位文档"));
 return d
}
async function inspect(id,lid){
 let d=doc(id),l=d.layers.find(x=>x.id===lid);
 if(!l)throw Error(LC("Layer missing or inside a group.","不支持组内图层或目标已删除"));
 let [a]=await action.batchPlay([{_obj:'get',_target:[{_ref:'layer',_id:lid},{_ref:'document',_id:id}]}],{});
 if(!a||a._obj==='error'||a.layerID!==lid||typeof a.hasUserMask!=='boolean')throw Error(LC("Cannot verify layer.","无法核对图层"));
 if(l.kind!==constants.LayerKind.NORMAL||!l.visible||a.hasUserMask||a.hasVectorMask||a.group||l.isClippingMask||a.layerEffects)throw Error(LC("Choose a visible pixel layer without masks, effects or clipping.","仅支持可见、无蒙版和效果的普通像素层"));
 const ix=d.layers.findIndex(x=>x.id===lid);
 if(ix>0&&d.layers[ix-1].isClippingMask)throw Error(LC("Skipped clipping base.","跳过剪贴组基底"));
 let bg=l.isBackgroundLayer;
 if(!bg&&(l.locked||Object.values(a.layerLocking||{}).some(v=>v===true)))throw Error(LC("Layer locked.","图层已锁定"));
 let b=l.boundsNoEffects||l.bounds;
 let left=Math.floor(b.left),top=Math.floor(b.top),right=Math.ceil(b.right),bottom=Math.ceil(b.bottom);
 if(left<0||top<0||right>d.width||bottom>d.height||right<=left||bottom<=top||(right-left)*(bottom-top)>25000000)throw Error(LC("Layer empty, outside the canvas or over 25 MP.","图层为空、超出画布或超过 2500 万像素"));
 return {l,bg,b:{left,top,right,bottom}}
}
async function inPS(stage,fn){
 let result;
 try{
  await core.executeAsModal(async ctx=>{
   check();
   if(ctx.isCancelled)throw Error(LC("Cancelled","已取消"));
   result=await fn(ctx);
  },{commandName:LC("LocalCutout · ","LocalCutout · ")+stage});
  return result
 }catch(e){
  const msg=String(e.message||e);
  if(e.uncertain)throw e;
  if(e.number===9)throw Object.assign(Error(stage+LC(": Photoshop is busy. Finish the current action and retry.","：Photoshop 正忙，请完成当前操作后重试")),{busy:true});
  if(/modal scope|ps_executeasmodal/i.test(msg))throw Error(stage+LC(": Photoshop denied the operation (modal scope).","：Photoshop 未允许此操作（modal scope）"));
  throw Error(stage+': '+msg)
 }
}
function read(id,lid,limit){
 return inPS(LC("Read pixels","读取图层像素"),()=>readPixels(id,lid,limit))
}
async function readPixels(id,lid,limit){
 let before=doc(id).activeHistoryState.id;
 let {b,bg}=await inspect(id,lid);
 if(Number.isFinite(limit)&&(b.right-b.left)*(b.bottom-b.top)>limit)throw Error(serverText('Not enough memory for this layer. Free RAM and retry.'));
 if(doc(id).activeHistoryState.id!==before)throw Error(LC("Layer changed during check.","检查时图层发生变化"));
 const version=doc(id).activeHistoryState.id;
 if(!Number.isFinite(version))throw Error(LC("Cannot verify history.","无法确认历史状态"));
 let {imageData:im,sourceBounds:s}=await imaging.getPixels({documentID:id,layerID:lid,sourceBounds:b,colorSpace:'RGB',colorProfile:'sRGB IEC61966-2.1',componentSize:8,applyAlpha:false});
 try{
  let w=im.width,h=im.height,c=im.components;
  if(!s||w!==s.right-s.left||h!==s.bottom-s.top||![3,4].includes(c)||w*h>25000000)throw Error(LC("Pixel bounds mismatch.","像素边界不匹配"));
  let raw=await im.getData({chunky:true});
  if(raw.byteLength!==w*h*c||doc(id).activeHistoryState.id!==version)throw Error(LC("Document changed while reading.","读取时文档发生变化"));
  return {raw,w,h,c,x:s.left,y:s.top,bg,version}
 }finally{im.dispose()}
}
async function verify(id,lid,src){
 if(doc(id).activeHistoryState.id===src.version)return src.version;
 let now=await read(id,lid);
 if(['x','y','w','h','c','bg'].some(k=>now[k]!==src[k]))throw Error(LC("Layer moved or resized.","图层位置或尺寸已改变"));
 for(let i=0;i<src.raw.length;i++){
  if(src.raw[i]!==now.raw[i])throw Error(LC("Layer content changed.","图层内容已修改"));
  if(i&&i%2000000===0){await wait(1);check()}
 }
 return now.version
}
async function write(id,lid,src,mask){
 let uncertain=false;
 try{
 if(mask.length!==src.w*src.h)throw Error(LC("Invalid mask length.","蒙版长度错误"));
 const version=await verify(id,lid,src);check();
 await inPS(LC("Apply mask","写入蒙版"),async ctx=>{
 const data=await imaging.createImageDataFromBuffer(mask,{width:src.w,height:src.h,components:1,chunky:true,colorSpace:'Grayscale',colorProfile:'Gray Gamma 2.2'});
 try{
   check();let {l,bg}=await inspect(id,lid);
   if(doc(id).activeHistoryState.id!==version||bg!==src.bg)throw Error(LC("Document changed. Retry.","文档又有变动，请重试"));
   if(bg&&!active(id))throw Error(LC("Return to source","请切回原文档"));
   let hist=await ctx.hostControl.suspendHistory({documentID:id,name:LC("LocalCutout · Remove background","LocalCutout · 一键抠图")}),ok=false;
   try{
    uncertain=true;
    let target=bg?await l.duplicate():l;
    if(bg&&target.isBackgroundLayer)throw Error(LC("Cannot duplicate background.","背景副本建立失败"));
    check();
    await imaging.putLayerMask({documentID:id,layerID:target.id,imageData:data,replace:true,targetBounds:{left:src.x,top:src.y}});
    if(bg)l.visible=false;
    check();if(ctx.isCancelled)throw Error(LC("Cancelled","已取消"));ok=true
   }finally{await ctx.hostControl.resumeHistory(hist,ok);uncertain=ok}
 }finally{data.dispose()}
 })
 }catch(e){
  // Never retry when a commit or rollback was not confirmed.
  if(uncertain)throw Object.assign(Error(String(e.message||e)),{uncertain:true});
  throw e
 }
}
const phases=()=>({white_check:LC("Checking white background","检测白底"),white_done:LC("Making mask","生成白底蒙版"),queued:LC("Queued","排队中"),reading:LC("Reading pixels","读取像素"),initializing:LC("Starting","初始化"),model_loading:LC("Loading model","加载模型"),backend_ready:LC("Model ready","模型就绪"),inference:LC("Finding subject","识别主体"),refining:LC("Refining edges","修整边缘"),exporting:LC("Creating mask","生成蒙版")});
function routeReason(key){
 const names={size:['Image dimensions','图片尺寸'],alpha:['Transparency','已有透明像素'],background:['Non-white background','背景颜色较深'],border:['Uneven border','边缘不均或主体贴边'],contrast:['Low contrast','主体对比度低'],texture:['Fine texture','背景或纹理复杂'],coverage:['Uncertain area','主体范围不确定'],detail:['Fine detail','细小结构'],soft:['Soft edges','边缘过浅或柔和'],shadow:['Shadows','阴影或背景不均']};
 return names[key]?LC(...names[key]):'';
}
async function one(id,lid,label){
 const begin=Date.now();let stats={};
 const st=await api('/status');check();
 if(st.phase!=='ready')throw Error(LC("Model not ready. Check the tray.","模型未就绪，请查看托盘"));
 if(st.memoryKnown===false)throw Error(serverText('Cannot check available memory. Please retry.'));
 const force=$('force').checked;
 if(force&&st.aiMemory===false)throw Error(LC('AI needs 2 GB free. Try automatic mode.','AI 精抠需要 2 GB 可用内存，可关闭强制 AI 后重试。'));
 if(!st.memory)throw Error(serverText('Not enough memory for this layer. Free RAM and retry.'));
 let s=await whenAvailable(id,lid,label,()=>read(id,lid,force?undefined:st.quickPixels));check();sourceDocument(id);
 let body=s.raw.byteLength===s.raw.buffer.byteLength?s.raw.buffer:s.raw.slice().buffer;
 let job=await api('/jobs?w='+s.w+'&h='+s.h+'&c='+s.c+'&auto='+($('force').checked?'false':'true'),'POST',body,{'Content-Type':'application/octet-stream'});
 current='/jobs/'+job.id;
 try{
  let start=Date.now();
  while(true){
   check();sourceDocument(id);let j=await api(current);check();
   if(j.phase==='done'){stats=j;break}
   if(!force&&j.phase==='failed'&&j.error==='AI needs 2 GB of available memory. Free RAM and retry.')
    throw Object.assign(Error(serverText(j.error)),{skipAI:true});
   if(j.phase==='failed'||j.phase==='cancelled')throw Error(serverText(j.error)||LC("Task cancelled","任务取消"));
   state(label+' · '+(j.reason?LC('Auto → AI · ','智能转 AI · '):'')+(phases()[j.phase]||LC("Processing","处理中"))+LC(" · Stage "," · 本阶段 ")+Math.floor(j.elapsed==null?(Date.now()-start)/1000:j.elapsed)+LC(" s · Total "," 秒 · 共 ")+Math.floor((Date.now()-begin)/1000)+LC(" s"," 秒"));
   await wait(Date.now()-start<3000?140:350)
  }
  let mask=await api(current+'/mask');check();state(label+LC(" · Checking layer"," · 核对图层"));
  const writing=Date.now();
  await whenAvailable(id,lid,label,()=>write(id,lid,s,mask),!!s.bg,true);
  const t=stats.times||{},sec=v=>Number(v||0).toFixed(1)+LC(" s"," 秒");
  const quick=stats.route==='white'||stats.route==='neutral';
  const why=routeReason(stats.reason);
  const info=!stats.times?LC('Legacy engine','旧引擎'):quick?
   (stats.route==='white'?LC('White cutout ','白底快抠 '):LC('Near-white cutout ','近白快抠 '))+sec(t.white_check):
   (why?LC('Auto → AI · ','智能转 AI · ')+why+' · ':LC('AI · ','AI · '))+
   LC('Load ','加载 ')+sec((t.initializing||0)+(t.model_loading||0))+LC(' · Detect ',' · 识别 ')+sec(t.inference);
  return info+LC(" · Apply "," · 核对及写入 ")+sec((Date.now()-writing)/1000)+LC(" · Total "," · 总计 ")+sec((Date.now()-begin)/1000)
 }finally{
  let path=current;current='';await api(path,'DELETE').catch(()=>{})
 }
}
$('stop').addEventListener('click',()=>{cancel=true;state(LC("Cancelling…","正在取消…"));if(current)api(current,'DELETE').catch(()=>{})});
$('go').addEventListener('click',async()=>{
 if(busy||!online||$('go').disabled)return;
 busy=true;layout();$('lang').disabled=true;$('force').disabled=true;cancel=false;$('log').textContent='';$('bar').style.width='0%';
 $('go').disabled=true;$('connect').disabled=true;$('stop').style.display='flex';
 try{
  if(!app.documents.length)throw Error(LC("Open a document first.","请先打开文档"));
  const id=app.activeDocument.id,items=doc(id).activeLayers.map(l=>({id:l.id,name:l.name}));
  if(!items.length||items.length>50)throw Error(LC("Select 1–50 layers.","请选择 1–50 个图层"));
  const batchStart=Date.now();let n=0,done=0,skipped=0;
  for(let item of items){
   if(cancel)break;
   let label=(sourceDocument(id).name||'#'+id)+' · '+(n+1)+' / '+items.length+' · '+item.name;
   state(label+LC(" · Checking layer"," · 检查图层"));
   try{
    try{await whenAvailable(id,item.id,label,()=>inPS(LC("Check layer","检查图层"),()=>inspect(id,item.id)))}catch(e){check();sourceDocument(id);skipped++;log(item.name+LC(": Skipped · ","：跳过 · ")+e.message);continue}
    const info=await one(id,item.id,label);done++;log(item.name+LC(" · Mask applied · "," · 已加蒙版 · ")+info)
   }catch(e){
    if(cancel)break;
    if(e.skipAI){skipped++;log(item.name+LC(': Skipped · ','：跳过 · ')+e.message);continue}
    log(item.name+': '+e.message);if(e.uncertain||/Source document closed|原文档已关闭|连接|内存|模型未就绪|配对|不匹配或任务|文档已切换|connect|memory|model not ready|pair|expired job|document changed/i.test(e.message))break}
   finally{
    n++;$('bar').style.width=(100*n/items.length)+'%';
    const seconds=Math.ceil((Date.now()-batchStart)*(items.length-n)/n/1000);
    $('eta').textContent=LC(n+' / '+items.length+' processed','已处理 '+n+' / '+items.length+' 张')+(seconds&&done===n?LC(' · ~'+seconds+' s left',' · 约剩 '+seconds+' 秒'):'');
   }
  }
  state((cancel?LC("Cancelled","已取消"):LC("Finished","处理结束"))+LC(" · Done "," · 成功 ")+done+' / '+items.length+LC(" · Skipped "," · 跳过 ")+skipped+LC(" · Failed or pending "," · 失败或未处理 ")+(items.length-done-skipped))
 }catch(e){state(e.message)}
 finally{busy=false;layout();$('lang').disabled=false;$('force').disabled=false;$('connect').disabled=false;$('stop').style.display='none';$('go').disabled=$('pairbox').style.display==='block'}
});
let expanded=false;
function settingsLabel(){
 $('settings').textContent=LC('More settings','更多设置')+(expanded?'   −':'   ＋');
 $('gear').setAttribute?.('aria-label',LC('Settings','设置'));
 for(const id of ['gear','settings'])$(id).setAttribute?.('aria-expanded',String(expanded));
}
for(const id of ['gear','settings'])$(id).addEventListener('click',()=>{
 expanded=!expanded;
 $('extras').style.display=expanded?'flex':'none';
 settingsLabel();
 if(expanded)$('extras').scrollIntoView?.({block:'nearest'});
});
for(const id of ['settings','gear','go','stop','lang','probe','pair','manual','authorize','support','support-close','feedback','fb-mail','fb-close']){
 const el=$(id);
 el.addEventListener('keydown',e=>{if(!el.disabled&&(e.key==='Enter'||e.key===' ')){e.preventDefault();el.click()}});
}
renderLanguage();
$('lang').addEventListener('click',()=>{
 if(busy||$('lang').disabled)return;
 chinese=!chinese;
 try{localStorage.setItem('lc-lang',chinese?'zh':'en')}catch(e){}
 renderLanguage();
 selection();state(online?LC('●  Local engine connected','●  本机引擎已连接'):LC('Please reconnect.','请重新连接。'));
 if($('probe').style.display!=='none')detect();
});
(async()=>{try{let v=await vault.getItem('ps-key');if(v)key=typeof v==='string'?v:String.fromCharCode(...v)}catch(_){}await detect()})();

// Only explicit clicks reveal the QR code; no startup or task hooks.
$('support').addEventListener('click',()=>{$('support-popup').style.display='block'});
$('support-close').addEventListener('click',()=>{$('support-popup').style.display='none'});

$('feedback').addEventListener('click',()=>{
 $('fb-box').style.display='flex';
 $('fb-box').scrollIntoView?.({block:'nearest'});
});
$('fb-close').addEventListener('click',()=>{$('fb-box').style.display='none'});
$('fb-mail').addEventListener('click',async()=>{
 const body=LC('Steps:\r\nWhat happened:\r\nExpected result:','操作步骤：\r\n遇到的问题：\r\n预期效果：')+'\r\n\r\nLocalCutout 2.0 · Photoshop';
 const url='mailto:kristenstella688@gmail.com?subject='+encodeURIComponent('Local cutout问题反馈')+'&body='+encodeURIComponent(body);
 try{
  const error=await require('uxp').shell.openExternal(url,LC('Open a feedback draft in your email app.','在邮件应用中打开问题反馈草稿。'));
  if(error)throw Error();
 }catch{
  $('fb-tip').textContent=LC('Use the address and subject above in webmail.','请复制上方邮箱和主题，用网页邮箱发送。');
 }
});
