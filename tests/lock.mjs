// Run the actual Web Crypto unlock flow with a disposable, unrelated password.
import assert from 'node:assert/strict';
import { randomBytes, webcrypto } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { execFileSync } from 'node:child_process';
const password=randomBytes(32).toString('hex');
const page=readFileSync('dist/index.html','utf8');
function build(pass){
 execFileSync(process.execPath,['seal.mjs'],{env:{SHELF_PASSWORD:pass}});
 const page=readFileSync('locked/index.html','utf8');
 assert(!page.includes(pass)&&!page.includes('id="reader"')&&!page.includes('id="localFile"'));
 return page.split('<script>')[1].split('</script>')[0]
}
const base='shelf:sunhuaicheng/papers',legacy=base+':lecture:legacy';
const localStorage=Object.create({getItem(k){return this[k]??null},setItem(k,v){this[k]=v},removeItem(k){delete this[k]}});
localStorage[legacy]='private lecture';
async function open(code,pass,prev=''){
 const nodes={},el=id=>nodes[id]??={focus(){},value:''};
 let source='',displayed='',lock=false;
 const window={localStorage,addEventListener(){}};
 const document={getElementById:el,head:{replaceChildren(){}},body:{replaceChildren(){},append(a){source=a.textContent}},
 createElement:()=>({remove(){}}),addEventListener(){},documentElement:{replaceChildren(){lock=true}}};
 class DOMParser{parseFromString(html){
  displayed=html;
  return {head:{childNodes:[]},body:{childNodes:[]},querySelector(){return {textContent:html.split('<script>')[1].split('</script>')[0],remove(){}}}}
 }}
 runInNewContext(code,{TextEncoder,TextDecoder,crypto:webcrypto,btoa,atob,window,document,DOMParser,location:{reload(){}},setTimeout(){},clearTimeout(){}});
 el('pass').value=pass;el('previous').value=prev;
 await el('unlock').onsubmit({preventDefault(){}});
 if(!source){assert.equal(displayed,'');return null}
 assert.equal(displayed,page);
 assert.equal(source,page.split('<script>')[1].split('</script>')[0]);
 assert.equal(el('pass').value,'');
 window.lockShelf();assert(lock);
 return window.shelfStore
}
const code=build(password);
assert.equal(await open(code,'wrong'),null);
const first=await open(code,password);
assert.equal(first.getItem(legacy),'private lecture');
await first.setItem(base,'my favorites');
assert(!JSON.stringify(localStorage).match(/private lecture|my favorites/));
const next=build(password+'!');
assert.equal(await open(next,password+'!'),null);
assert.equal((await open(next,password+'!',password)).getItem(base),'my favorites');
assert.equal((await open(next,password+'!')).getItem(legacy),'private lecture');
console.log('Web Crypto checks passed: wrong password, unlock, relock, local encryption, password rotation');
