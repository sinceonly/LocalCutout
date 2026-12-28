const assert = require('node:assert/strict'), fs = require('fs'), vm = require('vm');
async function run(approve) {
 const elements={},vault={getItem:async()=>null,setItem:async(k,v)=>{vault[k]=v}};
 const element=()=>({style:{},addEventListener(k,f){this[k]=f}});
 const ctx={document:{getElementById:id=>elements[id]??=element()},
  require:n=>n==='photoshop'?{}:{storage:{secureStorage:vault}}, setTimeout,clearTimeout,
  fetch:async(url,opts)=>{
   if(url.endsWith('/status'))return {status:401,json:async()=>({detail:'pairing code'})};
   assert(url.endsWith('/authorize/local'));
   assert.equal(opts.headers['X-LocalCutout-Panel'],'2.0');
   return {ok:approve,status:approve?200:403,json:async()=>approve?{token:'b'.repeat(64)}:{detail:'declined'}};
  }};
 vm.runInNewContext(fs.readFileSync(__dirname+'/plugin/main.js','utf8'),ctx);
 await new Promise(r=>setImmediate(r));

 assert.equal(elements.go.disabled,!approve);
 assert.equal(vault['ps-key'],approve?'b'.repeat(64):undefined);
 if(!approve){elements.manual.click(); assert.equal(elements.fallback.style.display,'block')}
}
(async()=>{await run(true);await run(false);console.log('Automatic connection, refusal, secure storage and manual fallback passed')})();
