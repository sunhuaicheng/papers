import base64
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from private_shelf import REPO, lectures, snapshot
from html_lecture import pack, read_html
from sync_private import inspect
from test_private import raster

META=dict(status='ready',title='观察样本量与误差',original='A synthetic reading',authors='Example',year=2026,
          venue='Test',date='2026-12-24',url='https://example.org/sample',tags=['Test'],summary='合成数据，仅供检查。')
BODY="""<section><h2>样本量增加四倍会怎样？</h2><p>假设各次观测独立，标准差固定为 10。均值的标准误为
<math><mfrac><mi>σ</mi><msqrt><mi>n</mi></msqrt></mfrac></math>。</p>
<figure data-source="教学算例"><svg viewBox="0 0 640 148" aria-label="标准误随样本量增加而缩小">
<text x="10" y="50" font-size="21">n = 25</text><rect x="120" y="24" width="420" height="35" fill="#176b62"/>
<text x="556" y="50" font-size="22">2.0</text>
<text x="10" y="116" font-size="21">n = 100</text><rect x="120" y="90" width="210" height="35" fill="#b7572c"/>
<text x="346" y="116" font-size="22">1.0</text></svg><figcaption>标准误从 2 降至 1。</figcaption></figure>
<details><summary>展开计算</summary><p>10 除以 5 得 2，除以 10 得 1。</p></details></section>"""
ROWS=[dict(page=1,section=1,figure=1,source='教学算例',checked=True)]


def fixture():
    return pack(META,BODY,ROWS,None)


class HTMLReading(unittest.TestCase):
    def test_offline(self):
        raw=fixture()
        data,parsed=read_html(raw)
        self.assertEqual(data,META)
        self.assertEqual(parsed.figures,[(1,1,'教学算例')])
        with TemporaryDirectory() as d:
            f=Path(d,'demo.html')
            f.write_bytes(raw)
            ledger=Path(d,'verified-map.json')
            ledger.write_text(json.dumps(ROWS))
            self.assertEqual(inspect(f,ledger,None),raw)

    def test_conversion(self):
        from convert_json import convert
        f=dict(raster,source=ROWS[0]['source'])
        rec=dict(META,sections=[dict(heading='ABC',body='Body & example',source='p.2',figures=[f])])
        raw=convert(rec,ROWS)
        self.assertIn(f['png'].encode(),raw)
        self.assertIn('Body & example',read_html(raw)[1].words)
        with self.assertRaises(ValueError):convert(rec,[])

    def test_raster(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/'x.png').write_bytes(base64.b64decode(raster['png']))
            body=BODY.replace('<svg','<img src="x.png" alt="demo"><svg')
            self.assertIn(b'data:image/png;base64,',pack(META,body,ROWS,root))
            with self.assertRaises(ValueError):pack(META,body.replace('x.png','../x.png'),ROWS,root)

    def test_reject(self):
        for tag in ['<script>alert(0)</script>', '<style>body{}</style>', '<iframe></iframe>',
                    '<meta http-equiv="refresh">','<img src="https://example.org/test.png">',
                    '<span onload="x"></span>','<a href="other">ref</a>','<div style="background:url(x)"></div>',
                    '<svg><foreignObject></foreignObject></svg>']:
            with self.subTest(tag=tag),self.assertRaises(ValueError):pack(META,BODY+tag,ROWS,None)
        with self.assertRaises(ValueError):pack(META,BODY,[],None)
        with self.assertRaises(ValueError):read_html(pack(dict(META,status='local'),BODY,ROWS,None))
        with self.assertRaises(ValueError):read_html(fixture().replace(b"script-src 'none'",b"script-src *"))

    def test_encrypted_source(self):
        raw=fixture()
        entry=dict(mode='100644',type='blob',path='papers/demo.html',size=len(raw),sha='a'*40)
        table={'':dict(full_name=REPO,private=True,visibility='private',fork=False),
               '/git/trees/main?recursive=1':dict(truncated=False,tree=[entry,dict(path='index.json')]),
               '/git/blobs/'+'a'*40:dict(sha='a'*40,encoding='base64',content=base64.b64encode(raw).decode())}
        r,=lectures(table.__getitem__)
        self.assertEqual(r['html'].encode(),raw)
        self.assertEqual(r['id'],'demo')
        self.assertIn('标准误',r['search'])
        table['/git/trees/main?recursive=1']['tree'].append(dict(entry,path='papers/demo.json'))
        with self.assertRaisesRegex(ValueError,'duplicate lecture ID'):lectures(table.__getitem__)
