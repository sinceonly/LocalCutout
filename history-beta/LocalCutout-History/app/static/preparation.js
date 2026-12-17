// Shared by both workspaces. A retry is acknowledged only after a fresh status.
(() => {
  const zh = document.documentElement.lang === 'zh-CN';
  const t = (en,cn) => zh ? cn : en;
  const banner = $('preparation-banner'), info = $('preparation-text');
  const retry = $('preparation-retry'), bar = $('preparation-progress');
  let timer, generation=0, pending=0, previous, lastUpdate;
  async function request(method) {
    const controller = new AbortController();
    const timeout = setTimeout(()=>controller.abort(),5000);
    try {
      const res = await fetch('/api/preparation'+(method==='POST'?'/retry':''),{
        method, signal:controller.signal, cache:'no-store'
      });
      if(!res.ok) throw Error('HTTP '+res.status);
      return await res.json();
    } finally { clearTimeout(timeout); }
  }
  function enableStart() {
    $('start').disabled=active||!selected.length||(!preparationReady&&$('model').value==='birefnet-general-lite');
  }
  function unavailable(e) {
    pending=0; preparationReady=false; enableStart();
    banner.hidden=false; retry.disabled=false; retry.hidden=false;
    bar.removeAttribute('value');
    info.textContent=t('No response from LocalCutout. Check the tray and restart the desktop app. ',
                       '本机服务未响应，请从托盘退出并重启 LocalCutout。 ')+e.message;
  }
  async function poll() {
    const seq=++generation;
    try {
      const s=await request('GET');
      if(seq!==generation)return;
      preparationReady=s.phase==='ready';
      enableStart();
      banner.hidden=preparationReady;
      const age=Math.max(0,Math.floor(Date.now()/1000-(s.updated||Date.now()/1000)));
      const connecting=s.message==='Connecting to the model server';
      const stalled=age>=25 && !preparationReady;
      if(s.percent==null)bar.removeAttribute('value');else bar.value=s.percent;
      lastUpdate=s.updated;
      if(pending && (lastUpdate!==previous || preparationReady))pending=0;
      if(pending && Date.now()-pending>=15000) {
        pending=0;
        info.textContent=t('No new status. Restart LocalCutout from the tray.','后台状态未更新，请从托盘退出后重新启动。');
      } else if(!pending) {
        let msg=zh?messageText(s.message):s.message;
        if(connecting)msg=t('Connecting to GitHub','正在连接 GitHub 模型服务器')+
          ' · '+(s.attempt||1)+'/5 · '+age+' s'+(s.downloaded?' · '+(s.downloaded/1048576).toFixed(1)+' MB':'');
        if(s.message==='Restarting model connection')msg=t(s.message,'正在重新连接模型服务器');
        if(stalled && s.phase!=='error')msg+=t(' · No update for ',' · 已无更新 ')+age+' s';
        if(s.phase==='error')msg+=t(' · Check connectivity and retry.',' · 请检查下载连接后重试。');
        info.textContent=msg||t('Preparing model…','正在准备模型…');
      }
      retry.hidden=!(connecting||stalled||pending||['error','retrying','downloading'].includes(s.phase));
      retry.disabled=!!pending;
    } catch(e) { if(seq===generation)unavailable(e); }
    if(seq===generation)timer=setTimeout(poll,1500);
  }
  retry.onclick=async()=>{
    if(pending)return;
    ++generation; clearTimeout(timer);
    previous=lastUpdate; pending=Date.now(); retry.disabled=true;
    info.textContent=t('Requesting retry…','正在请求重试…');
    try {
      await request('POST');
      info.textContent=t('Retry requested. Waiting for the current network read…','已请求重试，正在等待当前网络读取结束…');
    } catch(e) {unavailable(e);}
    timer=setTimeout(poll,800);
  };
  poll();
})();
