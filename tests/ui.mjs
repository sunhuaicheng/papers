// Exercise the production inline script against a minimal, offline DOM test double.
import {randomUUID} from 'node:crypto';
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
for(const mode of ["preview","dist"]){
 const html=readFileSync(mode+"/index.html","utf8");
 const elements={},events={},memory=new Map();
 function el(id){return elements[id]??={value:"",innerHTML:"",textContent:"",classList:{toggle(){}},append(){},replaceChildren(){},insertAdjacentHTML(){},showModal(){this.open=true},close(){this.open=false},setAttribute(){},querySelector:el}}
 const ctx={URL,crypto:{randomUUID},document:{getElementById:el,querySelector:el,addEventListener:(n,fn)=>events[n]=fn,createElement:()=>el(Math.random())},location:{hash:""},window:{addEventListener:(n,fn)=>events[n]=fn,scrollTo(){},confirm:()=>true},localStorage:{get length(){return memory.size},key:i=>[...memory.keys()][i],removeItem:k=>memory.delete(k),getItem:k=>memory.get(k),setItem:(k,v)=>memory.set(k,v)}};
 runInNewContext(html.split("<script>")[1].split("</script>")[0],ctx);
 if(mode==="preview")assert.match(el('list').innerHTML,/ESMFold/);
 if(mode==="dist" && !el('list').innerHTML.includes('class="card"'))assert.match(el('list').innerHTML,/第一篇论文/);
 el('add').onclick();el('source').value='10.1126/science.ade2574';el('source').oninput();
 assert.match(el('prompt').value,/publish-lecture/);assert.match(el('prompt').value,/10.1126/);
 assert.match(el('prompt').value,/禁止调用 GitHub/);
 assert.doesNotMatch(html,/公开发布到 GitHub/);ctx.location.hash='#/discover';events.hashchange();assert.equal(el('find').hidden,false);ctx.location.hash='';events.hashchange();
 if(mode==="dist"){
   const example=JSON.parse(readFileSync('examples/esmfold.json','utf8'));
   const data={...example,status:"local",pdf:"javascript:alert(1)",title:"<svg onload=alert(1)>"};
   const upload=async x=>el('localFile').onchange({target:{files:[{size:8000,text:async()=>JSON.stringify(x)}]}});
   await upload({...data,url:'javascript:alert(1)'});
   assert.match(el('importError').textContent,/需要一篇/);assert.equal(memory.size,0);
   await upload(data);assert.equal(memory.size,1);
   await upload(data);assert.match(el('importError').textContent,/已经有/);
   ctx.location.hash='#'+ctx.location.hash;
   events.hashchange();assert.match(el('reader').innerHTML,/仅本机/);
   assert.doesNotMatch(el('reader').innerHTML,/<svg onload|javascript:alert/);
   const reload={...ctx};
   runInNewContext(html.split("<script>")[1].split("</script>")[0],reload);
   assert.equal(el('reader').hidden,false);
   el('removeLocal').onclick();assert.equal([...memory.keys()].some(x=>x.includes(':lecture:')),false);
   continue;
 }
 el('query').value='Vaswani';el('query').oninput();assert.match(el('count').textContent,/^1 /);
 el('query').value='';el('query').oninput();
 await events.click({target:{closest:()=>({dataset:{id:'esmfold'}})}});el('saved').onclick();
 assert.match(el('count').textContent,/^1 /);assert.match(el('list').innerHTML,/ESMFold/);
 ctx.location.hash="#esmfold";events.hashchange();assert.match(el("reader").innerHTML,/Fig. 1/);
 ctx.location.hash="#bad-slug";events.hashchange();assert.equal(el("reader").hidden,true);
}
console.log('Offline UI checks passed');
