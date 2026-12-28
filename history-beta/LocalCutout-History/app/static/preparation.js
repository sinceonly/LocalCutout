// The waiting batch belongs to this page. Keep files local until the engine is ready.
function queueSelection(on){
  const zh=document.documentElement.lang==='zh-CN';
  waiting=on;
  ++historyViewRequest;
  busy(on);
  const n=selected.length;
  $('summary').textContent=on?(zh?n+' 张图片等待抠图':n+' image(s) waiting'):(zh?'已选择 '+n+' 张图片':'Selected: '+n);
  $('hint').textContent=on?(zh?'引擎就绪后自动开始，请保持页面打开。':'Keep this page open. Processing will start automatically.'):(zh?'已取消等待，图片仍保留在工作区。':'Wait cancelled. Your images are still here.');
  if(on){
    message('');
    $('cancel').textContent=zh?'取消等待':'Cancel wait';
    if(!jobId)for(const c of cards)c.querySelector('.badge').textContent=zh?'等待抠图':'Waiting';
  }else if(!jobId)for(const c of cards)c.querySelector('.badge').textContent=labels.queued;
}
(() => {
  const zh=document.documentElement.lang==='zh-CN';
  const t=(en,cn)=>zh?cn:en;
  const banner=$('preparation-banner'), info=$('preparation-text'), meta=$('prep-meta'),pct=$('prep-pct');
  const retry=$('preparation-retry'),bar=$('preparation-progress');
  let timer, generation=0, pending=0, previous,lastUpdate,lastBytes='';
  async function request(method){
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),5000);
    try{
      const res=await fetch('/api/preparation'+(method==='POST'?'/retry':''),{method,signal:controller.signal,cache:'no-store'});
      if(!res.ok)throw Error('HTTP '+res.status);
      return await res.json();
    }finally{clearTimeout(timeout)}
  }
  function show(title,details,value,failed=false){
    banner.hidden=false;
    banner.className=failed?'warning':'';
    info.textContent=title;
    meta.textContent=details;
    pct.textContent=value==null?'':value+'%';
    if(value==null)bar.removeAttribute('value');else bar.value=value;
    retry.hidden=!failed;
    retry.disabled=!!pending;
  }
  function render(s){
    lastUpdate=s.updated;
    preparationReady=s.phase==='ready';
    if(preparationReady){
      pending=0;banner.hidden=true;lastBytes='';
      if(waiting){
        waiting=false;
        $('summary').textContent=t('Sending images to local engine…','正在提交到本机引擎…');
        $('hint').textContent='';
        submitSelection();
      }
      return;
    }
    if(pending&&lastUpdate!==previous)pending=0;
    if(pending){
      if(Date.now()-pending<15000)return;
      pending=0;
      return show(t('No response','后台未响应'),t('Restart LocalCutout from the tray.','请从托盘退出并重新启动。'),null,true);
    }
    const age=Date.now()/1000-(s.updated||Date.now()/1000);
    const downloading=s.phase==='downloading';
    const value=downloading&&Number.isFinite(s.percent)?Math.min(99,Math.max(0,Math.floor(s.percent))):null;
    if(downloading&&s.downloaded!=null){
      lastBytes=Math.floor(s.downloaded/1e6)+(s.total?' / '+Math.round(s.total/1e6):'')+' MB';
    }
    if(s.phase==='error'||s.phase==='cancelled'||age>=25){
      const title=age>=25&&s.phase!=='error'?t('No recent progress','准备进度暂未更新'):t('Engine not ready','引擎准备未完成');
      return show(title,(lastBytes?lastBytes+' · ':'')+t('Check network and disk space, then retry.','请检查网络和磁盘空间后重试。'),value,true);
    }
    if(s.phase==='retrying')return show(t('Reconnecting…','正在自动重连…'),lastBytes||t('Please keep this page open.','请保持页面打开。'),null);
    if(s.phase==='verifying'||s.phase==='cached'||s.phase==='migrating')
      return show(t('Checking engine files','正在检查引擎文件'),t('You can select images now.','可先选图并提交任务。'),null);
    const name=t('First engine download','首次下载抠图引擎');
    if(downloading&&s.speed>0){
      let seconds=Math.max(1,Math.ceil(s.eta));
      const eta=s.eta==null?t('Estimating…','估算中'):seconds>=60?t('~'+Math.ceil(seconds/60)+' min','约剩 '+Math.ceil(seconds/60)+' 分钟'):t('~'+seconds+' s','约剩 '+seconds+' 秒');
      const speed=s.speed<1e5?Math.ceil(s.speed/1000)+' KB/s':(s.speed/1e6).toFixed(1)+' MB/s';
      return show(name,age>8?lastBytes+t(' · Slow connection',' · 网络较慢'):[lastBytes,speed,eta].filter(Boolean).join('  ·  '),value);
    }
    show(downloading?name:t('Starting engine','正在启动引擎'),downloading?t('Connecting · About 224 MB','正在连接 · 约 224 MB'):t('You can select images now.','可先选图并提交任务。'),null);
  }
  function unavailable(){
    pending=0;preparationReady=false;
    show(t('Local service unavailable','本机服务未响应'),t('Check LocalCutout in the tray.','请检查托盘中的 LocalCutout 是否运行。'),null,true);
  }
  async function poll(){
    const seq=++generation;
    try{const s=await request('GET');if(seq===generation)render(s)}
    catch(e){if(seq===generation)unavailable()}
    if(seq===generation)timer=setTimeout(poll,1500);
  }
  retry.onclick=async()=>{
    if(pending)return;
    ++generation;clearTimeout(timer);previous=lastUpdate;pending=Date.now();
    show(t('Retrying…','正在重试…'),lastBytes,null);
    try{await request('POST')}catch(e){unavailable()}
    timer=setTimeout(poll,800);
  };
  poll();
})();
