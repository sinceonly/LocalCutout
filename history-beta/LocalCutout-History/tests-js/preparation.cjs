const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict');
async function test(zh){
 const fields={},timers=[];
 const get=id=>fields[id]??={removeAttribute(k){delete this[k]}};
 let status={phase:'downloading',message:'Connecting to the model server',attempt:2,updated:Date.now()/1000},posts=0;
 const ctx={waiting:false,document:{documentElement:{lang:zh?'zh-CN':'en'}},$:get,messageText:s=>s,
  active:false,selected:[1],AbortController,clearTimeout:i=>timers[i]=null,
  setTimeout:f=>timers.push(f)-1,fetch:async(path,opt)=>{
   if(opt.method==='POST'){assert.equal(path,'/api/preparation/retry');posts++}
   return {ok:true,json:async()=>status};
  }};
 get('model').value='birefnet-general-lite';
 vm.runInNewContext(fs.readFileSync('app/static/preparation.js','utf8'),ctx);
 await new Promise(setImmediate);
 const btn=get('preparation-retry');
 assert(btn.hidden&&!get('start').disabled);
 assert.doesNotMatch(get('preparation-text').textContent,/model|GitHub|模型/i);
 for(const percent of [0,7,32,94]){
   status={...status,percent,speed:3200000,total:224000000,downloaded:2240000*percent,eta:41};
   await timers.filter(Boolean).pop()();
   assert(get('prep-pct').textContent.includes(percent+'%'));
   assert.equal(get('preparation-progress').value,percent);
   assert(btn.hidden&&!get('start').disabled);
 }
 status={phase:'error',updated:status.updated+1,message:'Model download failed'};
 await timers.filter(Boolean).pop()();
 assert(!btn.hidden&&!btn.disabled&&!get('start').disabled);
 assert.doesNotMatch(get('preparation-text').textContent,/model|GitHub|模型/i);
 await Promise.all([btn.onclick(),btn.onclick()]);
 assert.equal(posts,1);assert(btn.disabled);
 status={phase:'ready',updated:status.updated+5};
 await timers.filter(Boolean).pop()();
 assert(get('preparation-banner').hidden&&!get('start').disabled);
}
Promise.all([test(true),test(false)]).then(()=>console.log('PASS zh/en retry and readiness'));
