const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict');
async function test(zh){
 const fields={},timers=[];
 const get=id=>fields[id]??={removeAttribute(k){delete this[k]}};
 let status={phase:'downloading',message:'Connecting to the model server',attempt:2,updated:Date.now()/1000},posts=0;
 const ctx={document:{documentElement:{lang:zh?'zh-CN':'en'}},$:get,messageText:s=>s,
  active:false,selected:[1],AbortController,clearTimeout:i=>timers[i]=null,
  setTimeout:f=>timers.push(f)-1,fetch:async(path,opt)=>{
   if(opt.method==='POST'){assert.equal(path,'/api/preparation/retry');posts++}
   return {ok:true,json:async()=>status};
  }};
 get('model').value='birefnet-general-lite';
 vm.runInNewContext(fs.readFileSync('app/static/preparation.js','utf8'),ctx);
 await new Promise(setImmediate);
 const btn=get('preparation-retry');
 assert(!btn.hidden&&!btn.disabled&&get('start').disabled);
 assert.match(get('preparation-text').textContent,/2\/5/);
 await Promise.all([btn.onclick(),btn.onclick()]);
 assert.equal(posts,1);assert(btn.disabled);
 status={phase:'ready',updated:status.updated+5};
 await timers.filter(Boolean).pop()();
 assert(get('preparation-banner').hidden&&!get('start').disabled);
}
Promise.all([test(true),test(false)]).then(()=>console.log('PASS zh/en retry and readiness'));
