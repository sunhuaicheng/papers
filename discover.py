"""Build the public reading list. Only public bibliographic metadata is retained."""
import html
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent
TOPICS = json.loads((ROOT / 'topics.json').read_text(encoding='utf8'))
CN = timezone(timedelta(hours=8))
CATALOG = 'https://raw.githubusercontent.com/llm4bio/llm4bio.github.io/main/paper-collection/papers.json'
EPMC = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?'
FEEDS = {
    'arXiv · cs.AI': 'https://rss.arxiv.org/rss/cs.AI',
    'arXiv · cs.CL': 'https://rss.arxiv.org/rss/cs.CL',
    'arXiv · q-bio.BM': 'https://rss.arxiv.org/rss/q-bio.BM',
    'OpenAI': 'https://openai.com/news/rss.xml',
    'DeepMind': 'https://deepmind.google/blog/rss.xml',
}

def clean(value):
    return ' '.join(re.sub(r'<[^>]*>', ' ', html.unescape(str(value or ''))).split())

def norm(value):
    return re.sub(r'[-_‐‑–—/]+', ' ', value).casefold()

def keywords(words):
    return re.compile(r'(?<![a-z0-9])(?:' + '|'.join(re.escape(norm(w)) for w in words) + r')(?![a-z0-9])')

PATTERNS = {topic: keywords(words) for topic, words in TOPICS.items()}
FOCUS = re.compile(r'developability|self.association|aggregation|solubility|viscosity|stability|affinity|optimi[sz]ation|design|engineer|prediction|predicting|binding|de novo|humanization|benchmark|agentic|reasoning|tool use|scientific discovery|post.training|representation|inverse folding|generation|structure prediction|multi.agent')
CLINICAL = re.compile(r'phase (?:[123]|i+|iv)\b|clinical trial|case report|in patients|randomi[sz]ed trial|seroprevalence')

def classify(title, tags=()):
    s = norm(title + ' ' + ' '.join(tags))
    found = {k for k, p in PATTERNS.items() if p.search(s)}
    if re.search(r'\bplms?\b', s) and ('蛋白质' in found or '抗体' in found or 'PLM' in tags):
        found.add('PLM')
    if '蛋白质' in found and 'diffusion language model' in s:
        found.add('PLM')
    if 'PLM' in found:
        found.add('蛋白质')
    if 'LLM' in found:
        found.add('AI')
    if not found:
        return [], 0
    life = bool(found & {'抗体', '蛋白质'})
    score = 5 * ('PLM' in found) + 4 * ('抗体' in found) + 2 * life
    score += 4 * (life and 'AI' in found) + min(3, len(set(FOCUS.findall(s)))) * 2
    score -= 7 * bool(CLINICAL.search(s))
    return [k for k in TOPICS if k in found], score

def fetch(url):
    request = Request(url, headers={'User-Agent':'PaperShelf/1.0 (+https://github.com/sunhuaicheng/papers)'})
    with urlopen(request, timeout=18) as response:
        data = response.read(8_000_001)
    if len(data) > 8_000_000:
        raise ValueError('feed too large')
    return data

def catalog(raw):
    for item in json.loads(raw):
        if isinstance(item, dict):
            yield (item.get('title'), item.get('url'), item.get('date'),
                   item.get('source') or 'LLM4Bio', item.get('tags') or [])

def rss(raw, source):
    if b'<!ENTITY' in raw.upper():
        raise ValueError('unexpected XML entities')
    root = ET.fromstring(raw)
    channel_date = root.findtext('.//channel/pubDate') or root.findtext('.//channel/lastBuildDate')
    for item in root.iter('item'):
        stamp = item.findtext('pubDate') or item.findtext('{http://purl.org/dc/elements/1.1/}date') or channel_date
        try:
            day = date.fromisoformat(stamp[:10]) if stamp and stamp[:4].isdigit() else parsedate_to_datetime(stamp).date()
        except (TypeError, ValueError, AttributeError):
            continue
        yield item.findtext('title'), item.findtext('link'), day.isoformat(), source, []

def europe(raw):
    for item in json.loads(raw)['resultList']['result']:
        doi = item.get('doi')
        link = 'https://doi.org/'+doi if doi else 'https://europepmc.org/article/'+item['source']+'/'+item['id']
        venue = item.get('journalTitle') or ('预印本' if item['source']=='PPR' else 'Europe PMC')
        yield item['title'], link, item.get('firstPublicationDate'), venue, []

def epmc_urls(today):
    queries = {
        '抗体': '(TITLE:antibody OR TITLE:antibodies OR TITLE:nanobod* OR TITLE:VHH) AND (design OR developability OR engineering OR prediction OR "machine learning" OR optimization)',
        '蛋白质': 'TITLE:protein AND (TITLE:design OR TITLE:engineering OR TITLE:prediction OR TITLE:folding OR TITLE:"generative" OR TITLE:"deep learning")',
        'PLM': '('+' OR '.join('TITLE_ABS:"'+word+'"' for word in TOPICS['PLM'] if word.isascii())+')',
    }
    for topic, q in queries.items():
        span = f'[{today-timedelta(days=30)} TO {today}]'
        params = dict(query=f'(SRC:MED OR SRC:PPR) AND FIRST_PDATE:{span} AND ({q})',
                      format='json', pageSize=250, sort='FIRST_PDATE_D desc')
        yield 'Europe PMC · '+topic, EPMC+urlencode(params)

def public_url(url):
    if not isinstance(url,str) or len(url)>1000 or re.search(r'[\s<>\\\x00-\x1f]', url):
        return False
    try:
        u=urlsplit(url)
        return u.scheme=='https' and u.hostname and '.' in u.hostname and not u.username and not u.password
    except ValueError:
        return False

def select(groups, today):
    by_url, by_title, items = {}, {}, []
    for origin, rows in groups.items():
        for title, url, day, source, extra in rows:
            try:
                published = date.fromisoformat(day)
            except (ValueError,TypeError):
                continue
            if not 0 <= (today-published).days <= 60 or not public_url(url):
                continue
            title = clean(title)[:450]
            if not title or not isinstance(extra,list):
                continue
            tags,score = classify(title, [s[:50] for s in extra[:20] if isinstance(s,str)])
            if not tags:
                continue
            k = re.sub(r'[\W_]', '', title.casefold())
            u = url.split('#')[0].split('?')[0].rstrip('/').casefold()
            if 'arxiv.org/abs/' in u:
                u = re.sub(r'v\d+$','',u)
            old = by_url.get(u) or by_title.get(k)
            if old:
                old['tags'] = list(dict.fromkeys(old['tags']+tags))
                old['score'] = max(old['score'],score)
                continue
            row = dict(title=title,url=url,date=published.isoformat(),source=clean(source)[:90],
                       origin=origin,tags=tags,score=score)
            items.append(row)
            by_url[u] = by_title[k] = row
    # Keep separate budgets so a busy cs.AI day can't replace all the biology.
    items.sort(key=lambda x:(x['score'] - (today-date.fromisoformat(x['date'])).days/4, x['date']),reverse=True)
    chosen={}
    for topic in TOPICS:
        subset = [x for x in items if topic in x['tags']]
        for item in subset[:65] + sorted(subset,key=lambda x:x['date'],reverse=True)[:25]:
            chosen[item['url']]=item
    return [x for x in items if x['url'] in chosen]

def collect(today):
    sources = {'LLM4Bio': (CATALOG, catalog)}
    for name,url in epmc_urls(today):
        sources[name] = (url, europe)
    for name,url in FEEDS.items():
        sources[name] = (url, lambda raw,n=name: rss(raw,n))
    groups,failed = {},[]
    for name,(url,parse) in sources.items():
        for attempt in range(2):
            try:
                groups[name]=list(parse(fetch(url)))
                break
            except Exception as exc:
                if attempt:
                    failed.append(name)
                    print('Source unavailable:',name,type(exc).__name__)
                else:
                    time.sleep(2)
        if name.startswith('arXiv'):
            time.sleep(3)
    return dict(items=select(groups,today), updated=today.isoformat(),failed=failed,
                topics=list(TOPICS),sources={k:len(v) for k,v in groups.items()})

if __name__=='__main__':
    data=collect(datetime.now(CN).date())
    print('Source counts:',data['sources'])
    print('Selected:',len(data['items']),{t:sum(t in r['tags'] for r in data['items']) for t in TOPICS})
    (ROOT/'discover.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
