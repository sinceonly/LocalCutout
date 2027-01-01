const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const code=fs.readFileSync('plugin/main.js','utf8');
const elements={},calls=[];
const $=id=>elements[id]??={style:{},addEventListener(k,v){this[k]=v}};
const shell={async openExternal(url){calls.push(new URL(url));return 'no client'}};
vm.runInNewContext(code.slice(code.indexOf("$('feedback').addEventListener")),{require:()=>({shell}),$,LC:(en,cn)=>cn});
(async()=>{
 assert.equal(calls.length,0);
 $('feedback').click();
 assert.equal($('fb-box').style.display,'flex');
 await $('fb-mail').click();
 assert.equal(calls[0].protocol,'mailto:');
 assert.equal(calls[0].pathname,'kristenstella688@gmail.com');
 assert.equal(calls[0].searchParams.get('subject'),'Local cutout问题反馈');
 assert.match($('fb-tip').textContent,/网页邮箱/);
 $('fb-close').click();assert.equal($('fb-box').style.display,'none');
 console.log('Feedback and fallback checks passed');
})();
