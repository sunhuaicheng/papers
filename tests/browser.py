import os,json,secrets,subprocess,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
# Use local fixtures only. This job gets no deployment secret.
fixture = dict(items=[dict(title="Protein language model test",url="https://example.org/test",
               source="Fixture",origin="Fixture",date="2026-01-01",tags=["PLM","蛋白质"])],
               topics=["抗体","蛋白质","PLM","LLM","AI"],updated="2026-01-01",failed=[])
Path('discover.json').write_text(json.dumps(fixture))
subprocess.run(['python3','build.py','--repo','sunhuaicheng/papers'], check=True)
pwd=secrets.token_urlsafe(27)
def seal(pw):
 subprocess.run(['node','seal.mjs'],env=dict(os.environ,SHELF_PASSWORD=pw),check=True)
seal(pwd)
page=Path('locked/index.html').read_text()
assert not any(k in page for k in ['Protein language model test','Biomni 精读',pwd])
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('google-chrome'),args=['--no-sandbox'])
 p=browser.new_page(viewport={'width':1300,'height':850})
 errors=[]
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.set_default_timeout(15000)
 p.goto(Path('locked/index.html').resolve().as_uri())
 def enter(userpass):
  p.fill('#pass',userpass)
  p.click('#enter')
 enter('bad')
 p.wait_for_selector('#err:not(:empty)')
 assert not p.locator('#find').count()
 enter(pwd)
 p.wait_for_selector('.paperrow')
 p.get_by_role('button',name='PLM',exact=False).first.click()
 assert p.locator('.paperrow').count()>0
 p.click('[data-queue="0"]')
 p.wait_for_selector('[data-queue="0"][aria-pressed="true"]')
 p.click('[data-study="0"]')
 assert 'https://' in p.input_value('#prompt') and '禁止调用 GitHub' in p.input_value('#prompt')
 p.click('#close')
 p.click('#add')
 x=json.loads(Path('examples/esmfold.json').read_text());x['status']='local'
 p.set_input_files('#localFile',{'name':'demo.json','mimeType':'application/json','buffer':json.dumps(x).encode()})
 p.wait_for_selector('#reader h1')
 raw=p.evaluate('JSON.stringify(localStorage)')
 assert 'Protein language model test' not in raw and 'ESMFold' not in raw and 'v1.' in raw
 p.click('#lock');p.wait_for_selector('#pass')
 enter(pwd);p.wait_for_selector('#reader h1')
 p.click('#discover')
 p.set_viewport_size({'width':375,'height':760})
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#topics button').last.click()
 assert p.locator('.paperrow').count()==1
 seal(pwd+'A')
 p.reload();enter(pwd+'A')
 p.fill('#previous',pwd);p.click('#enter');p.wait_for_selector('.paperrow')
 p.reload();enter(pwd+'A');p.wait_for_selector('.paperrow')
 assert not errors,errors
 browser.close()
 print('Password, lock, query, encrypted local records, rotation, mobile layout verified')
