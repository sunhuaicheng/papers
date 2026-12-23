// Exercise the production inline script against a minimal, offline DOM test double.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
for(const mode of ["preview","dist"]){
 const html=readFileSync(mode+"/index.html","utf8");
 const elements={},events={},memory=new Map();
 function el(id){return elements[id]??={value:"",innerHTML:"",textContent:"",classList:{toggle(){}},append(){},replaceChildren(){},insertAdjacentHTML(){},showModal(){this.open=true},close(){this.open=false},setAttribute(){}}}
 const ctx={document:{getElementById:el,querySelector:el,addEventListener:(n,fn)=>events[n]=fn,createElement:()=>el(Math.random())},location:{hash:""},window:{addEventListener:(n,fn)=>events[n]=fn,scrollTo(){}},localStorage:{getItem:k=>memory.get(k),setItem:(k,v)=>memory.set(k,v)}};
 runInNewContext(html.split("<script>")[1].split("</script>")[0],ctx);
 if(mode==="preview")assert.match(el('list').innerHTML,/ESMFold/);
 if(mode==="dist" && !el('list').innerHTML.includes('class="card"'))assert.match(el('list').innerHTML,/第一篇论文/);
 el('add').onclick();el('source').value='10.1126/science.ade2574';el('source').oninput();
 assert.match(el('prompt').value,/publish-lecture/);assert.match(el('prompt').value,/10.1126/);
 if(mode==="dist")continue;
 el('query').value='Vaswani';el('query').oninput();assert.match(el('count').textContent,/^1 /);
 el('query').value='';el('query').oninput();
 events.click({target:{closest:()=>({dataset:{id:'esmfold'}})}});el('saved').onclick();
 assert.match(el('count').textContent,/^1 /);assert.match(el('list').innerHTML,/ESMFold/);
 ctx.location.hash="#esmfold";events.hashchange();assert.match(el("reader").innerHTML,/Fig. 1/);
 ctx.location.hash="#bad-slug";events.hashchange();assert.equal(el("reader").hidden,true);
}
console.log('Offline UI checks passed');
