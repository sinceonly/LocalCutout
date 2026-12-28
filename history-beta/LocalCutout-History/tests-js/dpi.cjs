const assert = require('node:assert/strict'), fs=require('fs'), vm=require('vm');
const root=__dirname+'/../app/static/';
async function check(lang,dpi) {
 const html=fs.readFileSync(root+'index'+lang+'.html','utf8');
 const select=html.match(/<select id="dpi">(.+?)<\/select>/)[1];
 assert.deepEqual(Array.from(select.matchAll(/value="([^"]+)"/g),m=>m[1]),['source','72','300']);
 const elements={};
 for(const m of html.matchAll(/ id="([^"]+)"/g)){
  elements[m[1]]={addEventListener(event,fn){this[event]=fn},classList:{toggle(){}},dataset:{},setAttribute(){},removeAttribute(){},replaceChildren(){}};
 }
 let posted;
 const context=vm.createContext({
  FormData,localStorage:{getItem(){return null}},
  document:{querySelectorAll:()=>[],getElementById:id=>elements[id],addEventListener(){}},
  fetch:async (url,opts)=>{
    if(url==='/api/jobs'){posted=opts.body;return {ok:false,json:async()=>({detail:'test'})}}
    return {ok:true,json:async()=>({total:0,items:[]})};
  }
 });
 vm.runInContext(fs.readFileSync(root+'app'+lang+'.js','utf8'),context);
 vm.runInContext("selected.push('image'); preparationReady=true",context);
 elements.dpi.value=dpi;
 await elements.start.click();
 assert.equal(posted.get('dpi'),dpi);
 assert.equal(elements.dpi.disabled,false);
}
(async()=>{for(const lang of ['','-zh'])for(const dpi of ['source','72','300'])await check(lang,dpi);console.log('6 browser form mocks passed')})();
