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
CATALOG_TAGS = CATALOG.rsplit('/',1)[0] + '/tags.json'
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

# Preserve LLM4Bio's curated labels exactly, including explicit empty overrides.
# Other sources use the same English vocabulary but never infer a curator's name.
TAG_NAMES = {'抗体':'Antibody','蛋白质':'Protein'}
RULES = {
    'Agent':'agent|agents|agentic|multiagent|multi agent|multi agents',
    'AI4Science':'ai for science|ai4science|scientific discovery|scientific agents|ai scientists|ai scientist',
    'AI4Discovery':'ai for discovery|ai4discovery',
    'Benchmark':'benchmark|benchmarks|benchmarking|leaderboard',
    'Reasoning':'reasoning|chain of thought|test time scaling',
    'RAG':'rag|retrieval augmented generation',
    'Multimodal':'multimodal|multi modal|vision language',
    'RL':'reinforcement learning|rlhf|rlvr|reinforcement fine tuning',
    'Hallucination':'hallucination|hallucinations|hallucinating',
    'Self-Evolving':'self evolving|self evolution',
    'Automation':'automation|automated laboratory|autonomous laboratory',
    'Design':'design|designing|designed|designs',
    'De novo':'de novo',
    'Engineering':'engineering|engineered',
    'Optimization':'optimization|optimisation|optimizing|optimising',
    'Mutation':'mutation|mutations|mutagenesis|mutational|mutants',
    'VHH':'vhh|vhhs|nanobody|nanobodies|single domain antibody|single domain antibodies',
    'BsAb':'bsab|bispecific antibody|bispecific antibodies',
    'Developability':'developability|self association|ac sins|aggregation propensity|polyreactivity|antibody viscosity|antibody solubility',
    'Affinity':'binding affinity|affinity|affinities|affinity maturation',
    'Binder':'binder|binders|bindcraft',
    'Folding':'folding|refolding|alphafold|alphafold2|alphafold3|esmfold',
    'Inverse Folding':'inverse folding',
    'Structure':'structure|structures|structural prediction|structural biology',
    'Dynamics':'dynamics|dynamic ensembles',
    'Conformation':'conformation|conformations|conformational',
    'AIVC':'virtual cell|virtual cells|aivc',
    'Enzyme':'enzyme|enzymes|enzymatic',
    'Peptide':'peptide|peptides|peptidic',
    'Cyclic Peptide':'cyclic peptide|cyclic peptides',
    'DNA':'dna', 'RNA':'rna|mrna|ncrna|sirna|mirna',
    'GLM':'genome language model|genome language models|genomic language model|genomic language models',
    'ProteinMPNN':'proteinmpnn','MSA':'msa|multiple sequence alignment',
    'Cryo-EM':'cryo em|cryo electron microscopy',
    'Ligand':'ligand|ligands', 'Pocket':'binding pocket|binding pockets',
    'SPR':'surface plasmon resonance',
    'IDP':'intrinsically disordered protein|intrinsically disordered proteins',
    'Drug discovery':'drug discovery', 'Drug':'drug|drugs',
    'Clinical':'clinical|patient|patients', 'Review':'review|meta analysis',
    'Chemistry':'chemistry|chemical reactions', 'Biology':'biology|biological',
    'Biomedical':'biomedical', 'Immunology':'immunology|immunological',
    'Database':'database|databases', 'Bioinformatics':'bioinformatics',
    'Claude':'claude','OpenAI':'openai|chatgpt','Google':'google deepmind|gemini|deepmind',
    'QWen':'qwen', 'Phylo':'phylo bio', 'Nvidia':'nvidia',
}
LABELS={name:keywords(words.split('|')) for name,words in RULES.items()}

def external_labels(title, source, interests):
    labels = {TAG_NAMES.get(x,x) for x in interests}
    subject = norm(title)
    labels.update(k for k,rx in LABELS.items() if rx.search(subject))
    if source in ('OpenAI','DeepMind'):
        labels.add('OpenAI' if source=='OpenAI' else 'Google')
    if re.match(r'^nature(?:\s|$)',source,re.I):
        labels.add('Nature')
    return sorted(labels)

def catalog(raw, overrides=None):
    overrides = overrides or {}
    for item in json.loads(raw):
        if isinstance(item, dict):
            yield (item.get('title'), item.get('url'), item.get('date'),
                   item.get('source') or 'LLM4Bio',
                   overrides.get(item.get('id'), item.get('tags')) or [],
                   'refs' if item.get('collection')=='refs' else 'main')

def rss(raw, source):
    if b'<!ENTITY' in raw.upper():
        raise ValueError('unexpected XML entities')
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        # Recover independent RSS items when a single post has malformed XML.
        # Parse just title, link and publication date; ignore HTML descriptions.
        root = ET.Element('rss')
        for block in raw.split(b'<item')[1:]:
            if b'</item>' not in block:
                continue
            block = block.split(b'</item>',1)[0]
            record = ET.Element('item')
            for field in (b'title', b'link', b'pubDate'):
                match = re.search(b'<'+field+rb'(?:\s[^>]*)?>(.*?)</'+field+b'>', block, re.S)
                if not match:
                    break
                value = match[1].strip()
                if value.startswith(b'<![CDATA[') and value.endswith(b']]>'):
                    value = value[9:-3]
                ET.SubElement(record,field.decode()).text=html.unescape(value.decode('utf8','replace'))
            else:
                root.append(record)
        if not len(root):
            raise
        print('Recovered RSS metadata:',source,len(root))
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
    # Curated tags and section win for cross-posted papers, regardless of fetch order.
    for origin in sorted(groups,key=lambda name:name!="LLM4Bio"):
        rows=groups[origin]
        for title, url, day, source, extra, *section in rows:
            curated = origin=='LLM4Bio'
            try:
                published = date.fromisoformat(day)
            except (ValueError,TypeError):
                continue
            if not public_url(url) or (not curated and not 0 <= (today-published).days <= 60):
                continue
            title = clean(title)[:450]
            if not title or not isinstance(extra,list):
                continue
            original=list(dict.fromkeys(x.strip()[:100] for x in extra[:50] if isinstance(x,str) and x.strip()))
            interests,score = classify(title,original)
            if not curated and not interests:
                continue
            source=clean(source)[:90]
            tags=original if curated else external_labels(title,source,interests)
            k = re.sub(r'[\W_]', '', title.casefold())
            u = url.split('#')[0].split('?')[0].rstrip('/').casefold()
            if 'arxiv.org/abs/' in u:
                u = re.sub(r'v\d+$','',u)
            old = by_url.get(u) or by_title.get(k)
            if old:
                if old['origin']!='LLM4Bio':
                    old['tags'] = list(dict.fromkeys(old['tags']+tags))
                old['score'] = max(old['score'],score)
                continue
            row = dict(title=title,url=url,date=published.isoformat(),source=source,origin=origin,
                       collection='refs' if section==['refs'] else 'main',
                       tags=tags,score=score,interests=interests)
            items.append(row)
            by_url[u] = by_title[k] = row
    # Keep separate budgets so a busy cs.AI day can't replace all the biology.
    items.sort(key=lambda x:(x['score'] - (today-date.fromisoformat(x['date'])).days/4, x['date']),reverse=True)
    chosen={x['url']:x for x in items if x['origin']=='LLM4Bio'}
    for topic in TOPICS:
        subset = [x for x in items if topic in x['interests'] and x['origin']!='LLM4Bio']
        for item in subset[:65] + sorted(subset,key=lambda x:x['date'],reverse=True)[:25]:
            chosen[item['url']]=item
    result=[x for x in items if x['url'] in chosen]
    for x in result:
        del x['interests']
    return result

def collect(today):
    failed=[]
    overrides={}
    for attempt in range(2):
        try:
            labels=json.loads(fetch(CATALOG_TAGS))
            if not isinstance(labels,dict):
                raise ValueError('expected a mapping of IDs to labels')
            overrides={k:v for k,v in labels.items() if isinstance(v,list)}
            break
        except Exception:
            if attempt:
                failed.append('LLM4Bio 标签')
            else:
                time.sleep(2)
    sources = {'LLM4Bio': (CATALOG, lambda raw:catalog(raw,overrides))}
    for name,url in epmc_urls(today):
        sources[name] = (url, europe)
    for name,url in FEEDS.items():
        sources[name] = (url, lambda raw,n=name: rss(raw,n))
    groups = {}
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
    return dict(items=select(groups,today),updated=today.isoformat(),failed=failed,
                sources={k:len(v) for k,v in groups.items()})

if __name__=='__main__':
    data=collect(datetime.now(CN).date())
    print('Source counts:',data['sources'])
    curated=[p for p in data['items'] if p['origin']=='LLM4Bio']
    print('Selected:',len(data['items']),'LLM4Bio main',sum(p['collection']=='main' for p in curated),
          'Refs',sum(p['collection']=='refs' for p in curated),'curated tags',len({t for p in curated for t in p['tags']}))
    (ROOT/'discover.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
