// Only locked/index.html is published. No dependency or network access needed.
import { randomBytes, pbkdf2Sync, createCipheriv, createDecipheriv } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, rmSync, readdirSync } from 'node:fs';
import { strict as assert } from 'node:assert';
const password = process.env.SHELF_PASSWORD;
if (!password?.trim()) throw Error('Set a nonblank SHELF_PASSWORD in Actions secrets.');
const page=readFileSync(process.argv[2]==='--stdin' ? 0 : 'dist/index.html');
if (!page.length) {
  console.error('No page received. Keeping the previous deployment.');
  process.exit(1);
}
assert(page.includes('id="reader"') && page.includes('id="localFile"'));
const salt=randomBytes(16),iv=randomBytes(12),iterations=1800000;
const key=pbkdf2Sync(password,salt,iterations,32,'sha256');
const cipher=createCipheriv('aes-256-gcm',key,iv);
const encrypted=Buffer.concat([cipher.update(page),cipher.final(),cipher.getAuthTag()]);
const box=JSON.stringify({iterations,salt:salt.toString('base64'),iv:iv.toString('base64'),data:encrypted.toString('base64')});
const check=createDecipheriv('aes-256-gcm',key,iv);
check.setAuthTag(encrypted.subarray(-16));
assert(Buffer.concat([check.update(encrypted.subarray(0,-16)),check.final()]).equals(page));
// Check the output structure, since short strings may occur coincidentally in base64.
const template=readFileSync('web/lock.html','utf8');
// Copy only the opaque, fixed-format deployment marker into the public shell.
const marker=page.subarray(0,140).toString('ascii').match(/^<!--shelf-v1:[a-f0-9]{32}:[a-f0-9]{64}-->/)?.[0]??'';
const shell=template.replace('<head>','<head>'+marker);
const locked=shell.replace('/*SEALED*/',box);
assert.deepEqual(Object.keys(JSON.parse(box)),['iterations','salt','iv','data']);
assert(locked.replace(box,'/*SEALED*/')===shell);
assert(locked.includes(box) && !locked.includes('const config={"papers"'));
rmSync('locked',{recursive:true,force:true});
mkdirSync('locked');
writeFileSync('locked/index.html',locked);
assert.deepEqual(readdirSync('locked'),['index.html']);
console.log('Encrypted page round trip verified. Deployment contains one locked index only.');
