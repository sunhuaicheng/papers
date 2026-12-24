"""Export public discovery metadata only. No shelf imports, credentials or network."""
import argparse
import html
import json
import re
from datetime import date, datetime, time, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, unquote
from xml.etree import ElementTree as ET

from discover import classify, public_url, FEEDS

ROOT = Path(__file__).resolve().parent
BASE = 'https://sunhuaicheng.github.io/papers/'
ATOM = 'http://www.w3.org/2005/Atom'
ET.register_namespace('atom', ATOM)
# Path, human-readable title, classifier key, extra labels in the curated catalog.
CHANNELS = [
    ('rss.xml', '文献发现', '', ()),
    ('feeds/antibody.xml', '抗体', '抗体', ('Antibody','VHH','BsAb')),
    ('feeds/protein.xml', '蛋白质', '蛋白质', ('Protein','PLM')),
    ('feeds/plm.xml', '蛋白质语言模型', 'PLM', ('PLM',)),
    ('feeds/llm.xml', '大语言模型', 'LLM', ('LLM',)),
    ('feeds/ai.xml', '人工智能', 'AI', ('AI','LLM','AI4Science','AI4Discovery')),
]
ORIGINS = {'LLM4Bio', *FEEDS, *('Europe PMC · '+t for t in ('抗体','蛋白质','PLM'))}
BAD_XML = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


def plain(s):
    return ' '.join(BAD_XML.sub('', s).split())


def canonical(url):
    u = urlsplit(url)
    domain = u.hostname.lower().removeprefix('www.')
    path = u.path.rstrip('/')
    if domain in ('arxiv.org', 'export.arxiv.org'):
        arxiv = re.fullmatch(r'/(abs|pdf)/(.+?)(?:v\d+)?(?:\.pdf)?', path, re.I)
        if arxiv:
            return 'arxiv:' + arxiv[2].casefold()
    if domain in ('doi.org','dx.doi.org'):
        return 'doi:' + unquote(path[1:]).casefold()
    return urlunsplit(('https', u.netloc.lower(), path, u.query, ''))


def records(payload):
    today = date.fromisoformat(payload['updated'])
    results = []
    for p in payload['items']:
        if not isinstance(p,dict) or p.get('origin') not in ORIGINS or p.get('collection') != 'main':
            continue
        if not public_url(p.get('url')) or BAD_XML.search(p['url']):
            continue
        u = urlsplit(p['url'])
        if u.hostname in ('sunhuaicheng.github.io','localhost') or 'sunhuaicheng/papers-private' in unquote(p['url']).casefold():
            continue
        try:
            day = date.fromisoformat(p['date'])
        except (KeyError,TypeError,ValueError):
            continue
        if day > today or not isinstance(p.get('title'),str) or not isinstance(p.get('tags'),list):
            continue
        title = plain(p['title'])[:450]
        if not title:
            continue
        tags = list(dict.fromkeys(plain(t)[:100] for t in p['tags'] if isinstance(t,str) and plain(t)))[:50]
        topics = set(classify(title,tags)[0])
        for _,_,key,labels in CHANNELS[1:]:
            if set(labels).intersection(tags):
                topics.add(key)
        # Never copy arbitrary input fields to a feed.
        results.append(dict(title=title,link=p['url'],day=day,source=plain(p.get('source') or p['origin'])[:90],
                            tags=tags,topics=topics,guid=canonical(p['url'])))
    results.sort(key=lambda x:x['day'], reverse=True)
    unique={}
    for row in results:
        if row['guid'] in unique:
            unique[row['guid']]['topics'].update(row['topics'])
        else:
            unique[row['guid']]=row
    return list(unique.values())


def stamp(day):
    return format_datetime(datetime.combine(day,time.min,tzinfo=timezone.utc),usegmt=True)


def element(node,name,text,**attrs):
    ET.SubElement(node,name,attrs).text=text


def encode(root):
    ET.indent(root,space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)+b'\n'


def feed(spec, rows, updated):
    path,label,key,_=spec
    root=ET.Element('rss',version='2.0')
    c=ET.SubElement(root,'channel')
    element(c,'title','Paper Shelf · '+label)
    element(c,'link',BASE+'#/discover')
    element(c,'description','公开文献主库 · '+label+'。按发表日期排列，点击标题直达原文。')
    ET.SubElement(c,'{'+ATOM+'}link',href=BASE+path,rel='self',type='application/rss+xml')
    element(c,'lastBuildDate',stamp(updated))
    element(c,'ttl','720')
    for row in [r for r in rows if not key or key in r['topics']][:(100 if key else 200)]:
        item=ET.SubElement(c,'item')
        element(item,'title',row['title'])
        element(item,'link',row['link'])
        element(item,'guid',row['guid'],isPermaLink='false')
        element(item,'pubDate',stamp(row['day']))
        for t in row['tags']:
            element(item,'category',t)
        lines=[row['source']+' · '+row['day'].isoformat()]
        if row['tags']:
            lines.append(' / '.join(row['tags']))
        element(item,'description','<br/>'.join(html.escape(line) for line in lines))
    return encode(root)


def opml():
    root=ET.Element('opml',version='2.0')
    element(ET.SubElement(root,'head'),'title','Paper Shelf · 五个研究方向')
    group=ET.SubElement(ET.SubElement(root,'body'),'outline',text='Paper Shelf')
    for path,label,_,_ in CHANNELS[1:]:
        title='Paper Shelf · '+label
        ET.SubElement(group,'outline',text=title,title=title,type='rss',xmlUrl=BASE+path,htmlUrl=BASE+'#/discover')
    return encode(root)


def export(payload, dest):
    rows=records(payload)
    if not rows:
        raise ValueError('No public discovery items. Refusing to replace existing subscriptions.')
    day=date.fromisoformat(payload['updated'])
    assets={spec[0]:feed(spec,rows,day) for spec in CHANNELS}
    assets['feeds.opml']=opml()
    for path,raw in assets.items():
        xml=ET.fromstring(raw)
        out=dest/path
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(raw)
        print(path,len(xml.findall('./channel/item') if path.endswith('.xml') else xml.findall('.//outline[@xmlUrl]')))
    return assets


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    export(json.loads((ROOT/'discover.json').read_text(encoding='utf-8')),args.output)
