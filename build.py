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


def validate_figure(fig):
    check(isinstance(fig,dict), 'invalid figure')
    common={'caption','alt','source'}
    for key in common:
        string(fig.get(key))
    if set(fig)==common|{'png'}:
        import base64, struct, zlib
        data=fig['png']
        check(isinstance(data,str) and len(data)<=1_600_000, 'oversize PNG')
        raw=base64.b64decode(data,validate=True)
        check(len(raw)>=45 and raw.startswith(b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR'), 'bad PNG signature')
        w,h=struct.unpack_from('>II',raw,16)
        check(0<w<=4096 and 0<h<=4096 and w*h<=8_000_000,'bad PNG dimensions')
        pos=8
        pixels=False
        while pos<len(raw):
            check(pos+12<=len(raw), 'truncated PNG')
            n,tag=struct.unpack_from('>I4s',raw,pos)
            end=pos+12+n
            check(end<=len(raw) and tag!=b'acTL' and
                  zlib.crc32(raw[pos+4:end-4])==int.from_bytes(raw[end-4:end],'big'),'bad PNG chunk')
            pixels |= tag==b'IDAT' and n>0
            if tag==b'IEND':
                check(end==len(raw) and n==0 and pixels,'invalid PNG end')
                return
            pos=end
        raise ValueError('unfinished PNG')
    check(set(fig)==common|{'height','marks'},'invalid figure fields')
    h,marks=fig['height'],fig['marks']
    check(type(h)==int and 100<=h<=1000 and isinstance(marks,list) and 2<=len(marks)<=500,'invalid drawing')
    def coord(x,limit):
        return type(x)==int and 0<=x<=limit
    for m in marks:
        check(isinstance(m,list) and len(m)>=5,'bad shape')
        kind,x,y,*v=m
        check(coord(x,800) and coord(y,h) and isinstance(v[-1],str)
              and re.fullmatch('#[0-9a-fA-F]{6}',v[-1]), 'invalid point or color')
        if kind=='text':
            check(len(v)==4 and coord(v[0],56) and v[0]>=14 and v[1] in ('start','middle','end'),'bad label')
            string(v[2],80)
        elif kind=='dot':
            check(len(v)==2 and coord(v[0],80) and v[0]>0,'bad dot')
        elif kind=='box':
            check(len(v)==3 and coord(v[0],800-x) and coord(v[1],h-y) and min(v[:2])>0,'bad box')
        else:
            check(kind=='line' and len(v)==4 and coord(v[0],800) and coord(v[1],h)
                  and coord(v[2],24) and v[2]>0,'bad line')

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
        check(isinstance(sec,dict) and set(sec) in ({'heading','body','source'}, {'heading','body','source','figures'}), 'section needs heading, body and source')
        string(sec['heading'],160)
        string(sec['body'],30000)
        string(sec['source'],500)
        if 'figures' in sec:
            figures=sec['figures']
            check(isinstance(figures,list) and 1<=len(figures)<=12,'invalid figures')
            for fig in figures:
                validate_figure(fig)
    check(sum(len(s.get('figures',[])) for s in x['sections'])<=100,'too many figures')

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
