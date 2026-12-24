"""Convert an existing checked lecture without resampling any embedded images."""
import argparse
import json
import hashlib
from pathlib import Path
from html import escape
from checks import validate,check,SLUG
from html_lecture import pack


def visual(f):
    alt=escape(f['alt'])
    if 'png' in f:
        return '<img alt="'+alt+'" src="data:image/png;base64,'+f['png']+'">'
    parts=[f'<svg viewBox="0 0 800 {f["height"]}" aria-label="{alt}">']
    for mark in f['marks']:
        kind,x,y,*v=mark
        color=v[-1]
        if kind=='text':
            size,anchor,label,_=v
            item=f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{escape(label)}</text>'
        elif kind=='box':
            item=f'<rect x="{x}" y="{y}" width="{v[0]}" height="{v[1]}" fill="{color}"/>'
        elif kind=='dot':
            item=f'<circle cx="{x}" cy="{y}" r="{v[0]}" fill="{color}"/>'
        else:
            item=f'<line x1="{x}" y1="{y}" x2="{v[0]}" y2="{v[1]}" stroke-width="{v[2]}" stroke="{color}"/>'
        parts.append(item)
    return ''.join(parts)+'</svg>'


def convert(record, rows):
    validate(dict(record,status='ready'))
    meta={k:v for k,v in record.items() if k!='sections'}
    parts=[]
    for s in record['sections']:
        parts.extend(['<section><h2>',escape(s['heading']),'</h2><p style="white-space:pre-wrap">',escape(s['body']),'</p>'])
        for f in s.get('figures',[]):
            source=escape(f['source'])
            parts.extend(['<figure data-source="',source,'">',visual(f),'<figcaption>',escape(f['caption']),'<br>',source,'</figcaption></figure>'])
        parts.extend(['<aside>依据　',escape(s['source']),'</aside></section>'])
    return pack(meta,''.join(parts),rows,None)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('lecture',type=Path)
    p.add_argument('ledger',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    check(args.output.suffix=='.html' and SLUG.fullmatch(args.output.stem) and len(args.output.stem)<=100,'invalid output name')
    record=json.loads(args.lecture.read_text(encoding='utf-8-sig'))
    rows=json.loads(args.ledger.read_text(encoding='utf-8-sig'))
    raw=convert(record,rows)
    with args.output.open('xb') as f:
        f.write(raw)
    print('Sections:',len(record['sections']),'Figures:',len(rows),'Bytes:',len(raw),'SHA256:',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    main()
