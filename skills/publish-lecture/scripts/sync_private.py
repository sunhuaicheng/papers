"""Optional desktop uploader. Requires Python 3.10+ and gh logged into github.com.
No token arguments. No file edits. Creates one new lecture only with --submit.
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

from html_lecture import read_html, check_map
from checks import SLUG, check, validate

REPO = 'sunhuaicheng/papers-private'
MAX = 2_000_000
SHA = re.compile('[a-f0-9]{40}')


def api(path, payload=None):
    cmd = ['gh', 'api', '--hostname', 'github.com', 'repos/' + REPO + path]
    data = None
    if payload is not None:
        cmd += ['-X', 'PUT', '--input', '-']
        data = json.dumps(payload).encode('ascii')
    p = subprocess.run(cmd, input=data, capture_output=True, timeout=90)
    if p.returncode:
        status = re.search(rb'HTTP (\d{3})', p.stderr)
        raise ValueError('GitHub request failed: ' + (status[0].decode() if status else 'check gh login and access'))
    return json.loads(p.stdout)


def parse(raw):
    def unique(pairs):
        obj = dict(pairs)
        check(len(obj) == len(pairs), 'duplicate JSON keys')
        return obj
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)


def inspect(file, ledger, expected):
    check(file.suffix in ('.json','.html') and SLUG.fullmatch(file.stem) and len(file.stem) <= 100, 'invalid filename')
    check(not file.is_symlink() and file.is_file() and 0 < file.stat().st_size <= MAX, 'bad input size or type')
    raw = file.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    check(0 < len(raw) <= MAX and (expected is None or digest == expected.lower()), 'size or SHA256 mismatch')
    if file.suffix=='.html':
        meta, doc = read_html(raw)
        check(ledger.is_file() and not ledger.is_symlink() and ledger.stat().st_size <= 300_000, 'missing/invalid verified-map.json')
        check_map(doc.figures, parse(ledger.read_bytes()))
        print('Bytes:', len(raw), 'Sections:', doc.sections, 'Figures:', len(doc.figures), 'SHA256:', digest)
        return raw
    record = parse(raw)
    validate(record)
    figures = [(i, j, f) for i, s in enumerate(record['sections'], 1)
               for j, f in enumerate(s.get('figures', []), 1)]
    check(ledger.is_file() and not ledger.is_symlink() and ledger.stat().st_size <= 300_000, 'missing/invalid verified-map.json')
    rows = parse(ledger.read_bytes())
    check(isinstance(rows, list) and len(rows) == len(figures) > 0, 'figure count differs from verified map')
    last = 1
    for (i, j, f), row in zip(figures, rows):
        check(all(type(row.get(k)) is int for k in ('page', 'section', 'figure'))
              and row['page'] >= last and row.get('checked') is True
              and (row['section'], row['figure'], row.get('source')) == (i, j, f['source']),
              'invalid figure ledger entry')
        last = row['page']
        if 'marks' in f:
            check(any(m[0] != 'text' for m in f['marks']), 'text-only figure')
        else:
            image = base64.b64decode(f['png'], validate=True)
            check(int.from_bytes(image[16:20], 'big') >= 240 and int.from_bytes(image[20:24], 'big') >= 100, 'small image')
    print('Bytes:', len(raw), 'Sections:', len(record['sections']), 'Figures:', len(rows), 'SHA256:', digest)
    return raw


def identity(record):
    u = urlsplit(record['url'])
    host = (u.hostname or '').lower().removeprefix('www.')
    path = unquote(u.path).casefold().rstrip('/')
    if host in ('doi.org', 'dx.doi.org'):
        key = 'doi.org' + path
    elif host in ('arxiv.org', 'export.arxiv.org'):
        key = 'arxiv.org/' + re.sub(r'v[0-9]+$', '', re.sub('^/(abs|pdf)/', '', path.removesuffix('.pdf')))
    else:
        key = host + path + ('?' + u.query if u.query else '')
    title = ''.join(c for c in unicodedata.normalize('NFKC', record['original']).casefold() if c.isalnum())
    return key, title


def private():
    info = api('')
    check(info['full_name'] == REPO and info['private'] is True and info['visibility'] == 'private'
          and info.get('fork') is False and info['default_branch'] == 'main', 'unexpected repository')
    return info


def read_blob(sha):
    check(SHA.fullmatch(sha), 'invalid blob SHA')
    b = api('/git/blobs/' + sha)
    check(b['sha'] == sha and b['encoding'] == 'base64' and 0 < b['size'] <= MAX, 'unexpected blob metadata')
    raw = base64.b64decode(''.join(b['content'].split()), validate=True)
    check(len(raw) == b['size'], 'incomplete blob')
    return raw


def sync(file, raw, submit):
    dest = 'papers/' + file.name
    url, title = identity(read_html(raw)[0] if file.suffix=='.html' else parse(raw))
    private()
    tree = api('/git/trees/main?recursive=1')
    check(tree['truncated'] is False and SHA.fullmatch(tree['sha']), 'incomplete Git tree')
    check(any(x['path'] == 'papers' and x['type'] == 'tree' for x in tree['tree']), 'missing papers directory')
    total = len(raw)
    for item in tree['tree']:
        name = item['path']
        if not (name.startswith('papers/') and name.endswith(('.json', '.html'))):
            continue
        check(item['mode'] == '100644' and item['type'] == 'blob' and 0 < item['size'] <= MAX, 'invalid remote file')
        existing = read_blob(item['sha'])
        if name == dest:
            check(existing == raw, 'filename conflict; no overwrite')
            print('Already present, identical bytes. No write.')
            return
        check(Path(name).stem != file.stem, 'same lecture ID in another format')
        total += len(existing)
        old_url, old_title = identity(read_html(existing)[0] if name.endswith('.html') else parse(existing))
        check(url != old_url and (not title or title != old_title), 'possible duplicate URL, paper version or title')
    check(total <= 24_000_000, 'shelf size exceeded')
    if not submit:
        print('Read-only checks passed. Use --submit to create the file.')
        return
    info = private()
    check(info.get('permissions', {}).get('push') is True, 'push permission not confirmed')
    check(api('/git/trees/main')['sha'] == tree['sha'], 'main changed, recheck')
    payload = {'branch': 'main', 'message': 'Add illustrated lecture ' + file.stem,
               'content': base64.b64encode(raw).decode('ascii')}
    print('Creating one file. If interrupted, verify the remote file before retrying.', flush=True)
    result = api('/contents/' + dest, payload)
    commit = result['commit']['sha']
    check(SHA.fullmatch(commit), 'unconfirmed commit')
    print('Committed: https://github.com/' + REPO + '/commit/' + commit, flush=True)
    saved = api('/contents/' + dest + '?ref=' + commit)
    check(saved['type'] == 'file' and saved['path'] == dest and saved['sha'] == result['content']['sha']
          and read_blob(saved['sha']) == raw, 'committed but byte verification failed; do not retry')
    print('Exact bytes verified. Deployment is separate.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    p.add_argument('--map', type=Path, help='default: verified-map.json next to lecture')
    p.add_argument('--sha256', help='expected SHA256 from the packing receipt')
    p.add_argument('--submit', action='store_true', help='allow a single create-only commit')
    args = p.parse_args()
    raw = inspect(args.file, args.map or args.file.with_name('verified-map.json'), args.sha256)
    sync(args.file, raw, args.submit)


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as err:
        sys.exit('Stopped: ' + (str(err) if type(err) is ValueError else type(err).__name__))
