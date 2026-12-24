"""Read HTML and legacy JSON from a fixed private GitHub repo. Never log metadata."""
import base64
import hmac
import secrets
import json
import os
import re
import sys
import stat
from datetime import datetime, timezone, timedelta
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'skills/publish-lecture/scripts'))
from html_lecture import read_html
from build import ROOT, SLUG, check, validate, render

REPO = 'sunhuaicheng/papers-private'
API = 'https://api.github.com/repos/' + REPO
MAX_BYTES = 2_000_000
MAX_TOTAL = 24_000_000

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def reader_token(raw):
    # Accept a copied header or shell assignment, never log the supplied value.
    value = raw.strip()
    if not value:
        return ''
    def unquote(text):
        if len(text)>=2 and text[0] in ('"',"'","`") and text[-1]==text[0]:
            return text[1:-1].strip()
        return text
    value = re.sub(r'^SHELF_READ_TOKEN\s*=\s*','',unquote(value),count=1)
    value = re.sub(r'^(?:Authorization:\s*)?(?:Bearer|token)\s+', '',
                   unquote(value),count=1,flags=re.I)
    value = unquote(value)
    if not value or not value.isascii() or any(c.isspace() or not c.isprintable() for c in value) or '://' in value or value=='SHELF_READ_TOKEN':
        sys.exit('Invalid SHELF_READ_TOKEN format. Paste only the generated token in the website repository Actions secret.')
    return value

def client(token):
    check(token and token.strip(), 'no token')
    opener = build_opener(NoRedirect())
    def get(path):
        request = Request(API + path, headers={
            'Authorization': 'Bearer ' + token,
            'Accept': 'application/vnd.github+json',
            'User-Agent': 'Paper-Shelf-Sync',
        })
        with opener.open(request, timeout=30) as response:
            data = response.read(8_000_001)
        check(len(data) <= 8_000_000, 'response too large')
        return json.loads(data)
    return get

def verify(get):
    info = get('')
    check(info.get('full_name') == REPO and info.get('private') is True
          and info.get('visibility') == 'private' and not info.get('fork'),
          'invalid private source')
    return info

SITE = 'https://sunhuaicheng.github.io/papers/'
STAMP = re.compile(rb'<!--shelf-v1:([a-f0-9]{32}):([a-f0-9]{64})-->')

def snapshot(get):
    verify(get)
    tree = get('/git/trees/main?recursive=1')
    check(tree.get('truncated') is False, 'truncated tree')
    entries=[]
    total=0
    for entry in tree['tree']:
        path = entry['path']
        if not path.startswith('papers/') or not path.endswith(('.json','.html')):
            continue
        slug = path[len('papers/'):-5]
        check(SLUG.fullmatch(slug) and len(slug)<=100 and entry['mode']=='100644'
              and entry['type']=='blob' and re.fullmatch('[a-f0-9]{40}',entry['sha']),
              'bad path or object')
        size = entry['size']
        total += size
        check(0 < size <= MAX_BYTES and total <= MAX_TOTAL, 'size limit')
        entries.append(entry)
    return sorted(entries,key=lambda e:e['path'])

def version(token,entries,nonce):
    # Public output never contains private paths, blob IDs, counts or stable identifiers.
    data=json.dumps([(e['path'],e['sha']) for e in entries],separators=(',',':')).encode()
    return hmac.digest(token.encode('ascii'),b'paper-shelf/v1:'+nonce+b':'+data,'sha256').hex().encode()

def stamp(token,entries):
    nonce=secrets.token_hex(16).encode()
    return b'<!--shelf-v1:'+nonce+b':'+version(token,entries,nonce)+b'-->'

def is_current(token,entries,prefix):
    match=STAMP.search(prefix)
    return bool(match and hmac.compare_digest(match[2],version(token,entries,match[1])))

def live_prefix():
    # Anonymous GET to Pages, deliberately separate from the authenticated repository client.
    url=SITE+'?check='+secrets.token_hex(8)
    request=Request(url,headers={'Cache-Control':'no-cache','User-Agent':'Paper-Shelf-Probe'})
    try:
        with build_opener(NoRedirect()).open(request,timeout=12) as response:
            return response.read(1024)
    except HTTPError as exc:
        if exc.code==404:
            return b''
        raise

def lectures(get, entries=None):
    if entries is None:
        entries=snapshot(get)
    records = []
    seen = set()
    ids = set()
    for entry in entries:
        slug=entry['path'][len('papers/'):-5]
        size=entry['size']
        # Pin reads to the tree: never execute or check out private repo files.
        blob = get('/git/blobs/' + entry['sha'])
        check(blob['encoding']=='base64' and blob['sha']==entry['sha'], 'wrong blob')
        raw = base64.b64decode(''.join(blob['content'].split()),validate=True)
        check(len(raw)==size, 'wrong length')
        check(slug not in ids,'duplicate lecture ID')
        ids.add(slug)
        if entry['path'].endswith('.html'):
            meta, parsed = read_html(raw)
            record = dict(meta, html=raw.decode('utf8'), sections=[], search=' '.join(parsed.words),
                          figureCount=len(parsed.figures), sectionCount=parsed.sections)
        else:
            record = json.loads(raw.decode('utf-8-sig'))
            check(record['status'] in ('ready','local','private'), 'draft')
            validate({**record,'status':'ready'})
        canonical = record['url'].rstrip('/').casefold()
        check(canonical not in seen,'duplicate URL')
        seen.add(canonical)
        records.append({**record,'status':'private','id':slug})
    verify(get)
    return sorted(records,key=lambda r:r['date'],reverse=True)

def main():
    token = reader_token(os.getenv('SHELF_READ_TOKEN',''))
    if sys.argv[1:] in (['--check'],['--preflight']):
        enabled = sys.argv[1]=='--preflight'
        if token:
            entries=snapshot(client(token))
            if not enabled:
                enabled=not is_current(token,entries,live_prefix())
                print('Deployment differs or is missing.' if enabled else 'Deployed lecture snapshot is current.')
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as stream:
            print('build=' + ('true' if enabled else 'false'),file=stream)
        return
    check(sys.argv[1:]==['--render'], 'invalid command')
    # stdout is a pipe to seal.mjs. Never send unencrypted records to an Actions log.
    check(stat.S_ISFIFO(os.fstat(1).st_mode),'pipe required')
    check(not any(p.suffix in ('.json','.html') for p in (ROOT/'papers').iterdir()), 'public lecture forbidden')
    rows=[]
    marker=b''
    if token:
        get=client(token)
        entries=snapshot(get)
        rows=lectures(get,entries)
        marker=stamp(token,entries)
    page = render(rows, False, 'sunhuaicheng/papers', 'main', bool(token))
    if token:
        when=datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
        page=page.replace('<!--SHELF_SYNC_TIME-->',when,1)
    sys.stdout.buffer.write(marker+page.encode('utf8'))
    print('Private source verified and loaded.' if token else 'Local import only. No private reader configured.',file=sys.stderr)

if __name__=='__main__':
    try:
        main()
    except HTTPError as exc:
        if exc.code==401:
            sys.exit('HTTP 401: GitHub rejected the reader credential. Replace SHELF_READ_TOKEN with a valid token in the website repository Actions secrets.')
        if exc.code in (403,404):
            sys.exit('HTTP %d: check private repository selection, Contents read permission and main branch.' % exc.code)
        sys.exit('Private repository read failed (HTTP %d). Check the reader permission and main branch.' % exc.code)
    except Exception:
        sys.exit('Private sync stopped. Check repository visibility, file paths and format. No deployment.')
