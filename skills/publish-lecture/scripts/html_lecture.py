"""Paper Shelf 3. A single offline HTML document. No executable code or file references."""
import argparse
import base64
import hashlib
import json
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path

if __package__:
    from .checks import SLUG, check, validate, validate_figure
else:
    from checks import SLUG, check, validate, validate_figure

META = '<script id="paper-meta" type="application/json">'
POLICY = "default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'"
HEAD = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="' + POLICY + '">')
END = '</body></html>'
CSS = """
:root{color-scheme:light;--ink:#222d2e;--accent:#156959;--dim:#596660;--paper:#fffefa}
*{box-sizing:border-box}
body{margin:auto;padding:clamp(18px,5vw,54px);max-width:960px;background:var(--paper);color:var(--ink);
 font:17px/1.9 system-ui,"Microsoft YaHei",sans-serif;overflow-wrap:anywhere}
h1,h2,h3{line-height:1.42;text-wrap:balance;font-family:Georgia,"Songti SC",serif}
h1{font-size:clamp(26px,4.6vw,40px);margin:.5em 0}
h2{font-size:clamp(21px,3vw,28px);margin:0 0 .7em}
section{border-top:1px solid #dadfd8;margin:2.1em 0;padding-top:1.8em}
header small,aside,figcaption,footer{font-size:14px;color:var(--dim)}
header small{color:var(--accent);font-weight:650;letter-spacing:.06em}
header p{margin:.5em 0}.lead,blockquote{padding:15px 20px;background:#eef5ee;border-left:3px solid var(--accent);margin:1.3em 0}
figure{margin:1.6em 0}figcaption{padding:.7em 0}img,svg{display:block;max-width:100%;height:auto;margin:auto}
details{background:#f3f3eb;border-radius:10px;padding:12px 18px;margin:1em 0}summary{cursor:pointer;font-weight:600;color:var(--accent)}
table{border-collapse:collapse;width:100%;font-size:.91em}td,th{text-align:left;padding:.5em;border-bottom:1px solid #ddd}th{background:#eef5ee}
pre,.scroll,math[display=block]{overflow:auto;max-width:100%}math{font-size:1.2em}pre{padding:1em;background:#f4f5f1}
@media print{body{font-size:11pt;padding:0}figure,tr,math{break-inside:avoid}h2,h3{break-after:avoid}}
"""
TAGS = set("""main article div section h2 h3 h4 h5 h6 p br hr aside b i em strong small mark span sub sup cite
    abbr q blockquote code pre kbd samp var time ul ol li dl dt dd details summary figure figcaption img
    table thead tbody tfoot tr td th caption colgroup col footer
    math mrow mi mn mo ms mtext mfrac msub msup msubsup msqrt mroot mtable mtr mtd munder mover munderover mspace
    svg g title desc rect circle ellipse path line polyline polygon text tspan""".split())
ATTRS = set("""class lang dir style role aria-label aria-hidden open colspan rowspan scope start data-source
    alt width height display mathvariant stretchy viewbox preserveaspectratio x y dx dy x1 x2 y1 y2 cx cy r rx ry
    d points fill stroke stroke-width stroke-dasharray stroke-linejoin stroke-linecap transform opacity
    font-weight font-family font-size text-anchor dominant-baseline""".split())
VOID = {'hr','br','img','col'}


def safe_css(css):
    check(not re.search(r'(?i)url\s*\(|@import|image-set\s*\(|expression\s*\(|[<>]|\\|/\*',css),'unsafe CSS')


class Content(HTMLParser):
    def __init__(self, root=None):
        super().__init__()
        self.root, self.buf, self.stack, self.figures, self.words = root, [], [], [], []
        self.sections = self.number = 0

    def handle_starttag(self, tag, pairs):
        check(tag in TAGS and len(self.stack)<48, 'unsupported tag or excess nesting: '+tag)
        attrs = dict(pairs)
        check(len(attrs)==len(pairs),'duplicate attribute')
        if tag == 'section':
            check('section' not in self.stack,'do not nest sections')
            self.sections += 1
            self.number = 0
        if tag == 'figure':
            check('section' in self.stack and 'figure' not in self.stack,'put each figure inside a section')
            self.number += 1
            src=attrs.get('data-source') or ''
            check(0<len(src.strip())<=500 and self.number<=12,'missing data-source or excessive figures')
            self.figures.append((self.sections, self.number, src))
            self.visual=self.caption=False
        if tag in ('svg','img','table') and 'figure' in self.stack:
            self.visual=True
        if tag == 'figcaption':
            check('figure' in self.stack,'caption outside figure')
        if tag == 'img':
            check('figure' in self.stack and (attrs.get('alt') or '').strip(),'missing figure or alt')
            src=attrs.get('src') or ''
            prefix='data:image/png;base64,'
            if self.root and not src.startswith(prefix):
                path=(self.root/src).resolve()
                check(path.is_relative_to(self.root) and path.suffix.lower()=='.png' and path.is_file()
                      and path.stat().st_size<=1_200_000,'invalid local PNG')
                src=prefix+base64.b64encode(path.read_bytes()).decode()
                attrs['src']=src
            check(src.startswith(prefix),'inline PNG only')
            validate_figure(dict(alt=attrs['alt'],source=self.figures[-1][2],caption='image',png=src[len(prefix):]))
        if tag=='svg':
            check('figure' in self.stack and attrs.get('viewbox') and (attrs.get('aria-label') or '').strip(),'label SVG and give it a viewBox')
        self.buf.append('<'+tag)
        for k,v in attrs.items():
            check(k in ATTRS or tag=='img' and k=='src','unsupported attribute: '+k)
            if k!='src':
                safe_css(v or '')
            k={'viewbox':'viewBox','preserveaspectratio':'preserveAspectRatio'}.get(k,k)
            self.buf.append(' '+k+'="'+escape(v or '',quote=True)+'"')
        self.buf.append('>')
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        check(self.stack and self.stack.pop()==tag,'unbalanced closing tag: '+tag)
        if tag=='figure':
            check(self.visual and self.caption,'figure needs image/chart/table and caption')
        self.buf.append('</'+tag+'>')

    def handle_data(self,s):
        if s.strip():
            self.words.append(s.strip())
            if 'figcaption' in self.stack:
                self.caption=True
        self.buf.append(escape(s,quote=False))

    def read(self,fragment):
        self.feed(fragment)
        self.close()
        check(not self.stack and 1<=self.sections<=100 and 1<=len(self.figures)<=100 and self.words,'missing sections or figures')
        return ''.join(self.buf)


def header(meta, css):
    check(meta.get('status') in ('ready','local') and 'sections' not in meta,'bad metadata')
    validate(dict(meta,status='ready',sections=[dict(heading='x',body='x',source='x')]))
    safe_css(css)
    data=json.dumps(meta,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    return (HEAD+META+data+'</script><title>'+escape(meta['title'])+'</title><style>'+css+'</style></head><body>'
            +'<header><small>'+escape(meta['venue'])+'　·　'+str(meta['year'])+'</small><h1>'+escape(meta['title'])
            +'</h1><p>'+escape(meta['original'])+'</p><aside>'+escape(meta['authors'])+'</aside><p class="lead">'
            +escape(meta['summary'])+'</p></header>')


def read_html(raw, ready=True):
    check(0<len(raw)<=2_000_000,'file size')
    doc=raw.decode('utf-8').strip()
    check(doc.startswith(HEAD+META) and doc.endswith(END),'use html_lecture.py to package this document')
    meta=json.loads(doc[len(HEAD+META):].split('</script>',1)[0])
    if ready:
        check(meta['status']=='ready','draft')
    css=doc.split('<style>',1)[1].split('</style>',1)[0]
    prefix=header(meta,css)
    check(doc.startswith(prefix),'unexpected header')
    parser=Content()
    body=doc[len(prefix):-len(END)]
    check(parser.read(body)==body,'noncanonical or invalid content')
    return meta, parser


def check_map(figures, rows):
    check(isinstance(rows,list) and len(figures)==len(rows)>0,'check figure count')
    page=1
    for (i,j,src),row in zip(figures,rows):
        check(all(type(row.get(k)) is int for k in ('page','section','figure')) and row['page']>=page
              and row.get('checked') is True and (row['section'],row['figure'],row['source'])==(i,j,src),
              'check figure map at section %d figure %d'%(i,j))
        page=row['page']


def pack(meta, body, rows, root, extra=''):
    parser=Content(root)
    doc=header(meta,CSS+extra)+parser.read(body)+END
    check_map(parser.figures,rows)
    raw=doc.encode()
    read_html(raw,ready=False)
    return raw


def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('metadata','body','ledger','output'):
        a.add_argument(k,type=Path)
    a.add_argument('--css',type=Path)
    args=a.parse_args()
    out=args.output
    check(out.suffix=='.html' and SLUG.fullmatch(out.stem) and len(out.stem)<=100 and not out.exists(),'choose a new slug.html')
    read=lambda p:p.read_text(encoding='utf-8')
    rows=json.loads(read(args.ledger))
    raw=pack(json.loads(read(args.metadata)),read(args.body),rows,args.body.resolve().parent,read(args.css) if args.css else '')
    with out.open('xb') as f:
        f.write(raw)
    print('Figures:',len(rows),'Bytes:',len(raw),'SHA256:',hashlib.sha256(raw).hexdigest())


if __name__=='__main__':
    main()
