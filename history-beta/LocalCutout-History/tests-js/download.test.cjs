const assert=require('node:assert/strict');
const {saveOutput}=require('../app/static/download.js');
(async()=>{
 let closed=false,written=false;
 const writer={write:async b=>{written=true;},close:async()=>{closed=true;},abort:async()=>{}};
 const env={isSecureContext:true,showSaveFilePicker:async o=>{assert(o.suggestedName.endsWith('.png'));return {name:'自选文件.png',createWritable:async()=>writer};},fetch:async()=>({ok:true,headers:{get:()=> 'image/png'},arrayBuffer:async()=>new ArrayBuffer(2)})};
 const result=await saveOutput('/result?download=1','参考_抠图.png',env);
 assert.equal(result.status,'saved');assert.equal(result.name,'自选文件.png');assert(written&&closed);
 const cancel={isSecureContext:true,showSaveFilePicker:async()=>{const e=new Error('cancel');e.name='AbortError';throw e;},fetch:()=>{throw Error('must not fetch')}};
 assert.equal((await saveOutput('/result','x.png',cancel)).status,'cancelled');
 let aborted=false;
 const bad={...env,showSaveFilePicker:async()=>({name:'x.png',createWritable:async()=>({write:async()=>{throw Error('disk full')},close:async()=>{throw Error('must not close')},abort:async()=>{aborted=true;}})})};
 await assert.rejects(()=>saveOutput('/result','x.png',bad),/disk full/);assert(aborted);
 await assert.rejects(()=>saveOutput('/result','x.png',{...env,fetch:async()=>({ok:false,status:404})}),/404/);
 const clicked=[];const anchor={click:()=>clicked.push('click'),remove:()=>{}};
 const fallback={isSecureContext:false,document:{createElement:()=>anchor,body:{append:()=>{}}}};
 assert.equal((await saveOutput('/result','参考_抠图.png',fallback)).status,'browser');assert.equal(anchor.download,'参考_抠图.png');assert.equal(clicked.length,1);
 console.log('5 download scenarios passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
