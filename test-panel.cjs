const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
const elements={},out=[],timeline=[];
const layer={id:10,kind:1,name:'photo',visible:true,bounds:{left:11,top:12,right:13,bottom:14}};
const doc={mode:1,bitsPerChannel:8,width:100,height:100,id:1,activeHistoryState:{id:3},layers:[layer,{...layer,id:11,kind:2},{...layer,id:12}]};
doc.activeLayers=doc.layers;
let changed=false,abort=false,modal=false;
const ps={app:{activeDocument:doc,documents:[doc]},constants:{DocumentMode:{RGB:1},LayerKind:{NORMAL:1},BitsPerChannelType:{EIGHT:8}},action:{batchPlay:async ([a])=>[{layerID:a._target[0]._id,hasUserMask:false}]},core:{executeAsModal:async fn=>{assert(!modal);modal=true;try{await fn({hostControl:{suspendHistory:async()=>1,resumeHistory:async(h,ok)=>timeline.push(ok)}})}finally{modal=false}}},imaging:{getPixels:async o=>({sourceBounds:o.sourceBounds,imageData:{width:2,height:2,components:3,getData:async()=>new Uint8Array(12).fill(doc.activeHistoryState.id),dispose(){}}}),createImageDataFromBuffer:async()=>({dispose(){}}),putLayerMask:async o=>{out.push([o.layerID,o.targetBounds.left,o.targetBounds.top]);if(abort)throw Error('write failure')}}};
const obj=()=>({style:{},insertBefore(){},addEventListener(k,f){this[k]=f}});
const ctx={require:n=>n==='photoshop'?ps:{storage:{secureStorage:{getItem:async()=>'key'}}},document:{getElementById:id=>elements[id]??=obj(),createElement:obj},setTimeout,clearTimeout,Uint8Array,fetch:async (url,opts)=>{assert(!modal);if(url.endsWith('/status')&&!opts.headers?.Authorization)return {status:401,json:async()=>({detail:'Copy a new pairing code from the LocalCutout tray icon'})};if(changed&&url.endsWith('/mask'))doc.activeHistoryState.id++;return {ok:true,json:async()=>({id:123,memory:true,phase:url.endsWith('/status')?'ready':'done'}),arrayBuffer:async()=>new ArrayBuffer(4)}}};
for(const [api,name] of [[ps.action,'batchPlay'],[ps.imaging,'getPixels'],[ps.imaging,'createImageDataFromBuffer'],[ps.imaging,'putLayerMask']]){
 const orig=api[name];api[name]=async opts=>{assert(modal,name+' outside modal');return orig(opts)}
}
vm.runInNewContext(fs.readFileSync(__dirname+'/plugin/main.js','utf8'),ctx);
(async()=>{await new Promise(r=>setImmediate(r));assert.equal(elements.go.disabled,false);assert.notEqual(elements['support-popup']?.style.display,'block');elements.support.click();assert.equal(elements['support-popup'].style.display,'block');elements['support-close'].click();assert.equal(elements['support-popup'].style.display,'none');assert.equal(elements.go.textContent,'Remove background');elements.lang.click();assert.equal(elements.go.textContent,'一键抠图');await elements.go.click();elements.lang.click();assert.equal(elements.go.textContent,'Remove background');assert.deepEqual(out,[[10,11,12],[12,11,12]]);changed=true;await elements.go.click();assert.equal(out.length,2);changed=false;abort=true;await elements.go.click();assert.deepEqual(timeline,[true,true,false,false]);abort=false;
const previousFetch=ctx.fetch;
let rejectAI=true;
ctx.fetch=async (url,opts)=>{
 if(url.endsWith('/status')&&opts.headers?.Authorization)
   return {ok:true,json:async()=>({memory:true,aiMemory:false,quickPixels:100,phase:'ready'})};
 if(url.endsWith('/jobs/123')&&opts.method==='GET'&&rejectAI){
   rejectAI=false;
   return {ok:true,json:async()=>({phase:'failed',error:'AI needs 2 GB of available memory. Free RAM and retry.'})}
 }
 return previousFetch(url,opts)
};
const n=out.length;
await elements.go.click();
assert.equal(rejectAI,false);
assert.equal(out.length,n+1);
assert.equal(out[n][0],12);
elements.force.checked=true;
await elements.go.click();
assert.equal(out.length,n+1);
console.log('Low RAM: skipped AI, continued white layer, blocked forced AI');
console.log('Panel mocks: mixed selection, offsets, conflict skip, history rollback passed')})()
