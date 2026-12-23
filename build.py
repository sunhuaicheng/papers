"""Compile validated lecture records. Python 3.10 or later."""
import argparse
import json
import re
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
FIELDS = {'title','original','authors','year','venue','url','date','tags','summary','sections','status'}
def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def string(x, limit=500):
    check(isinstance(x,str) and 0 < len(x.strip()) <= limit, f'expected text, max {limit} characters')

def validate(x, demo=False):
    check(isinstance(x,dict) and set(x)==FIELDS, 'expected fields: '+', '.join(sorted(FIELDS)))
    for k in ['title','original','authors','venue','url','summary','date']:
        string(x[k], 1600 if k=='authors' else 500)
    check(x['status']==('demo' if demo else 'ready'), 'only ready lectures may be published')
    check(type(x['year']) is int and 1500 <= x['year'] <= 2200, 'year must be an integer')
    check(date.fromisoformat(x['date']).isoformat()==x['date'], 'use YYYY-MM-DD')
    u=urlsplit(x['url'])
    check(u.scheme=='https' and u.hostname and not u.username and not u.password
          and not any(c.isspace() or c in '<>\\' for c in x['url']), 'expected public HTTPS paper URL')
    check(isinstance(x['tags'],list) and 1<=len(x['tags'])<=6,'use 1 to 6 tags')
    for t in x['tags']:
        string(t,32)
    check(len(set(x['tags']))==len(x['tags']),'duplicate tag')
    check(isinstance(x['sections'],list) and 1<=len(x['sections'])<=100,'missing or too many sections')
    for sec in x['sections']:
        check(isinstance(sec,dict) and set(sec)=={'heading','body','source'}, 'section needs heading, body and source')
        string(sec['heading'],160)
        string(sec['body'],30000)
        string(sec['source'],500)

def collect(folder, demo=False):
    result=[]
    urls=set()
    for path in sorted(folder.glob('*.json')):
        try:
            check(SLUG.fullmatch(path.stem) and len(path.stem)<=100, 'invalid slug')
            check(not path.is_symlink() and path.stat().st_size<=2_000_000,'invalid record file')
            x=json.loads(path.read_text(encoding='utf-8'))
            validate(x,demo)
            key=x['url'].rstrip('/').casefold()
            check(key not in urls,'duplicate paper URL')
            urls.add(key)
            x['id']=path.stem
            pdf=path.with_suffix('.pdf')
            if pdf.exists():
                check(not pdf.is_symlink() and pdf.is_file() and pdf.stat().st_size<=50_000_000, 'bad PDF size or type')
                with pdf.open('rb') as f:
                    check(f.read(5)==b'%PDF-', 'invalid PDF header')
                x['pdf']='lectures/'+pdf.name
            result.append(x)
        except Exception as e:
            raise ValueError(f'{path}: {e}') from e
    return sorted(result,key=lambda x:x['date'],reverse=True)

def render(papers,demo,repo,branch,private_sync=False):
    source=ROOT/'discover.json'
    feed=json.loads(source.read_text(encoding='utf8')) if source.exists() else dict(items=[],topics=[],failed=[],updated='')
    config=dict(papers=papers,repo=repo,branch=branch,demo=demo,discover=feed,privateSync=private_sync)
    data=json.dumps(config,ensure_ascii=False).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    page=(ROOT/'web/template.html').read_text(encoding='utf-8').replace('/*SHELF_DATA*/',data)
    return page

def build(demo=False,repo='',branch='main'):
    if repo:
        check(re.fullmatch(r'[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+',repo),'invalid repository name')
    check(re.fullmatch(r'[a-zA-Z0-9_./-]+',branch),'invalid branch')
    folder=ROOT/('examples' if demo else 'papers')
    papers=collect(folder,demo)
    page=render(papers,demo,repo,branch)
    target=ROOT/('preview' if demo else 'dist')
    if target.exists():
        shutil.rmtree(target)
    (target/'lectures').mkdir(parents=True)
    for x in papers:
        if 'pdf' in x:
            shutil.copyfile(folder/(x['id']+'.pdf'),target/x['pdf'])
    (target/'index.html').write_text(page,encoding='utf-8')
    print(f'{len(papers)} records -> {target}/index.html')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--demo',action='store_true')
    p.add_argument('--repo',default='')
    p.add_argument('--branch',default='main')
    build(**vars(p.parse_args()))
