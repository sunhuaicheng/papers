import os,json,secrets,subprocess,shutil,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
diagram=dict(alt='Diagram preview',caption='No remote image <img src=x>',source='Fig. 1, p. 3',height=200,
  marks=[['box',20,40,220,110,'#dcefee'],['text',32,105,24,'start','A & B < C','#145c61'],
         ['line',250,95,580,95,4,'#145c61'],['dot',603,95,19,'#145c61']])
raster=dict(alt='Raster preview',caption='Pixel check',source='Page 4',png='iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAIAAAAC64paAAAAHUlEQVR4nGOsUQhhIBcwka1zVPOo5lHNo5qpohkA2lgBGJe+0MsAAAAASUVORK5CYII=')
# Use local fixtures only. This job gets no deployment secret.
def record(title, tags, year, origin, section='main'):
 return dict(title=title,url='https://example.org/'+title.split()[0],source='Fixture',
             origin=origin,date=str(year)+'-01-01',tags=tags,collection=section)

fixture = dict(items=[
 record('Protein language model test',['PLM','Protein'],2026,'LLM4Bio'),
 record('Joint antibody test',['Antibody','LLM','Agent'],2025,'LLM4Bio'),
 record('General agent test',['Agent','LLM'],2026,'arXiv · cs.CL'),
 record('Reference test',['VHH','Antibody','Design'],2025,'LLM4Bio','refs')
],updated="2026-01-01",failed=[])
Path('discover.json').write_text(json.dumps(fixture))
subprocess.run(['python3','build.py','--repo','sunhuaicheng/papers'], check=True)
pwd=secrets.token_urlsafe(9)
def seal(pw):
 subprocess.run(['node','seal.mjs'],env=dict(os.environ,SHELF_PASSWORD=pw),check=True)
seal(pwd)
page=Path('locked/index.html').read_text()
assert not any(k in page for k in ['Protein language model test','Biomni 精读',pwd])
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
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
 assert p.locator('link[rel="alternate"]').get_attribute('href')=='https://sunhuaicheng.github.io/papers/rss.xml'
 p.click('#rssOpen')
 assert p.input_value('#rssURL')=='https://sunhuaicheng.github.io/papers/rss.xml'
 assert p.locator('#rssChoice option').count()==6
 p.select_option('#rssChoice',label='抗体 · Antibody')
 assert p.input_value('#rssURL')==p.locator('#rssLink').get_attribute('href')=='https://sunhuaicheng.github.io/papers/feeds/antibody.xml'
 assert p.locator('#rssBundle').get_attribute('href').endswith('/feeds.opml')
 p.click('#rssCopy')
 assert any(x in p.inner_text('#rssNote') for x in ['已复制','已选中'])
 p.click('#rssClose')
 assert p.locator('.paperrow').count()==3
 assert p.locator('#topics button').all_text_contents()[:2]==['LLM','Protein']
 p.click('#topics [data-tag="LLM"]')
 assert p.locator('.paperrow').count()==2
 p.click('#topics [data-tag="Antibody"]')
 assert p.locator('.paperrow h2').count()==1 and 'Joint' in p.inner_text('.paperrow h2')
 p.click('#activeTags [data-tag="Antibody"]')
 p.select_option('#pubYear','2026')
 assert p.locator('.paperrow').count()==1 and 'General' in p.inner_text('.paperrow h2')
 p.click('#clearFeed')
 assert p.locator('.paperrow').count()==3
 p.select_option('#feedFilter','LLM4Bio')
 assert p.locator('.paperrow').count()==2
 p.click('#tab-refs')
 assert 'Reference' in p.inner_text('.paperrow h2')
 p.click('.paperrow [data-tag="VHH"]')
 assert p.locator('#activeTags [data-tag="VHH"]').count()==1
 p.click('#tab-main')
 p.fill('#findq','抗体')
 assert 'Joint' in p.inner_text('.paperrow h2')
 p.click('#clearFeed')
 p.click('#topics [data-tag="PLM"]')
 assert p.locator('.paperrow').count()==1
 p.click('[data-queue="0"]')
 p.wait_for_selector('[data-queue="0"][aria-pressed="true"]')
 p.click('[data-study="0"]')
 assert 'https://' in p.input_value('#prompt') and '禁止调用 GitHub' in p.input_value('#prompt')
 p.click('#close')
 p.click('#add')
 x=json.loads(Path('examples/esmfold.json').read_text());x['status']='local'
 x['sections'][0]['figures']=[diagram,raster]
 p.set_input_files('#localFile',{'name':'demo.json','mimeType':'application/json','buffer':json.dumps(x).encode()})
 p.wait_for_selector('#reader h1')
 def check_images():
  p.wait_for_selector("figure img")
  assert p.locator("figure img").evaluate_all("async images=>{await Promise.all(images.map(i=>i.decode()));return images.length===2&&images.every(i=>i.naturalWidth>0)}")
  assert p.locator('#reader img').count()==2 and p.locator('figcaption img').count()==0
  p.locator('figure button').first.click()
  p.wait_for_selector('#zoom[open] img')
  p.click('#zoomImg')
  assert p.locator('#zoomImg.full').count()==1
  p.click('#zoomNext')
  assert p.inner_text('#zoomCount')=='2 / 2' and 'Pixel check' in p.inner_text('#zoomCaption')
  p.keyboard.press('ArrowLeft')
  assert p.inner_text('#zoomCount')=='1 / 2'
  p.click('#zoomClose')
  p.click('#showFigures')
  assert 'Diagram preview' in p.inner_text('#zoomTitle')
  p.keyboard.press('Escape')
 check_images()
 raw=p.evaluate('JSON.stringify(localStorage)')
 assert 'Diagram preview' not in raw and raster['png'] not in raw and 'Protein language model test' not in raw and 'ESMFold' not in raw and 'v2.' in raw
 p.click('#lock');p.wait_for_selector('#pass')
 enter(pwd);p.wait_for_selector('#reader h1');check_images()
 p.click('#discover')
 p.set_viewport_size({'width':375,'height':760})
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.click('#rssOpen')
 assert p.locator('#rssDialog').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
 p.keyboard.press('Escape')
 print('RSS picker and clipboard fallback verified on desktop and mobile')
 p.click('#tab-queue')
 assert p.locator('.paperrow').count()==1
 seal(pwd+'A')
 p.reload();enter(pwd+'A')
 p.fill('#previous',pwd);p.click('#enter');p.wait_for_selector('.paperrow')
 p.reload();enter(pwd+'A');p.wait_for_selector('.paperrow')
 assert not errors,errors
 # Simulate a private sync on a second device without giving the job real credentials.
 sys.path.insert(0,str(Path.cwd()))
 from build import render
 x.update(status='private',id='reading-fixture',title='Cross-device sample reading')
 x['sections'][0].pop('figures')
 x['sections']=[dict(x['sections'][0],heading=f'Section {i}') for i in range(1,19)]
 x['sections'][0]['figures']=[diagram]
 x['sections'][-1]['figures']=[raster]
 from private_shelf import stamp,is_current
 marker=stamp('test-only',[])
 from test_html import fixture
 from html_lecture import read_html
 raw_html=fixture()
 meta,parsed=read_html(raw_html)
 html_row=dict(meta,html=raw_html.decode(),id='html-sample',status='private',sections=[],search=' '.join(parsed.words),sectionCount=1,figureCount=1)
 data=marker+render([x,html_row],False,'sunhuaicheng/papers','main',True).replace('<!--SHELF_SYNC_TIME-->','2026-01-01 10:01').encode()
 subprocess.run(['node','seal.mjs','--stdin'],input=data,env=dict(os.environ,SHELF_PASSWORD=pwd),check=True)
 assert all(v not in Path('locked/index.html').read_text() for v in (meta['title'],x['title'],raster['png'],diagram['alt']))
 assert is_current('test-only',[],Path('locked/index.html').read_bytes()[:1024])
 p=browser.new_page()
 p.set_default_timeout(15000)
 p.on('pageerror',lambda err:errors.append(str(err)))
 p.goto(Path('locked/index.html').resolve().as_uri())
 enter(pwd)
 p.get_by_text(x['title'],exact=True).wait_for()
 p.wait_for_selector('#syncBar')
 assert '2026-01-01 10:01' in p.inner_text('#syncBar')
 p.fill('#query','标准误')
 p.wait_for_selector('a[href="#html-sample"]')
 assert p.locator('.card').count()==1
 p.click('a[href="#html-sample"]')
 def check_html():
  f=p.frame_locator('#lectureFrame')
  f.locator('h1').wait_for()
  assert f.locator('h1').inner_text()==meta['title']
  assert p.locator('#lectureFrame').get_attribute('sandbox')==''
  assert p.evaluate('document.querySelector("#lectureFrame").contentDocument===null')
  f.locator('summary').click()
  assert f.locator('details[open] p').is_visible()
  assert f.locator('svg rect').count()==2 and f.locator('math').count()==1
  assert f.locator('body').evaluate('el=>el.scrollWidth<=el.ownerDocument.documentElement.clientWidth+1')
 check_html()
 p.click('.back')
 p.fill('#query','')
 p.get_by_text(x['title'],exact=True).click()
 p.wait_for_selector('#reader section')
 assert p.locator('#reader section').count()==18
 assert '私有同步' in p.inner_text('#reader')
 p.set_viewport_size({'width':375,'height':760})
 check_images()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.emulate_media(media='print')
 assert p.locator('figure img:visible').count()==2 and not p.locator('.enlarge span:visible').count()
 p.emulate_media(media='screen')
 print('Encrypted inline PNG and vector figures verified for sync, local, zoom, mobile and print')
 p.click('#add')
 assert 'sunhuaicheng/papers-private' in p.input_value('#prompt') and 'papers/<slug>.html' in p.input_value('#prompt')
 prompt=p.input_value('#prompt')
 assert prompt.startswith('本次只授权同步到私有书架 sunhuaicheng/papers-private')
 assert '仅使用自定义连接器 GitHub Papers' in prompt and 'Paper Shelf v3.0' in prompt
 assert 'verified-map.json' in prompt and 'index.json' in prompt and 'literature-to-lecture v3.0' in prompt
 assert 'repo="papers-private"' in prompt and 'repo="papers"' not in prompt
 assert 'create_or_update_file' in prompt and '新建不传 sha' in prompt
 assert 'private=true' in prompt and 'visibility=private' in prompt
 assert '禁止改用内置 GitHub' in p.input_value('#prompt')
 p.select_option('#delivery','local')
 assert '禁止调用 GitHub' in p.input_value('#prompt')
 assert all(k not in p.input_value('#prompt') for k in ('GitHub Papers','papers-private','create_or_update_file'))
 assert not errors,errors
 p.click('#close')
 p.click('.back')
 p.click('a[href="#html-sample"]')
 check_html()
 p.click('#add')
 def import_html(body):
  p.set_input_files('#localFile',{'name':'demo.html','mimeType':'text/html','buffer':body})
 import_html(raw_html.replace(b'<section>',b'<section onclick="alert(0)">'))
 p.wait_for_selector('#importError:not(:empty)')
 png_tag=('<img alt="A PNG" src="data:image/png;base64,'+raster['png']+'">').encode()
 import_html(raw_html.replace(b'example.org/sample',b'example.org/another').replace(b'<svg ',png_tag+b'<svg '))
 p.wait_for_selector('#removeLocal, #importError:not(:empty)')
 assert not p.is_visible('#importError'),p.text_content('#importError')
 p.wait_for_selector('#removeLocal')
 assert p.evaluate('location.hash').startswith('#local_')
 check_html()
 p.click('#lock');p.wait_for_selector('#pass')
 assert meta['title'] not in p.evaluate('JSON.stringify(localStorage)')
 enter(pwd)
 check_html()
 assert p.frame_locator('#lectureFrame').locator('img').evaluate('async img=>{await img.decode();return img.naturalWidth}')==20
 assert not errors,errors
 print('Verified sandbox HTML, mobile, local import and relock')
 print('Verified private and local prompts, encrypted 18-section fixture on second device')
 browser.close()
 print('Verified tag intersections, year, source, Refs, reset, encrypted queue, unlock, rotation and mobile layout')
