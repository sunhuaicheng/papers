import json
import unittest
from datetime import date
from discover import classify,select,rss,europe,catalog

class Discovery(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify("ESM-2 protein model")[0],['蛋白质','PLM'])
        self.assertIn('抗体',classify('Nanobody design and VHH optimization')[0])
        self.assertIn('PLM',classify('AbLang2 antibody design')[0])
        self.assertNotIn('PLM',classify('Product lifecycle management (PLM)')[0])
        self.assertIn('LLM',classify('LLMs for software engineering')[0])
        self.assertGreater(classify('Antibody developability prediction')[1],classify('Antibody in patients')[1])
    def test_feeds(self):
        a=b'<rss><channel><item><pubDate>Fri, 01 May 2026 14:00:00 GMT</pubDate><title>Protein design</title><link>https://arxiv.org/abs/1</link></item></channel></rss>'
        b=b'{"resultList":{"result":[{"title":"Protein design.","doi":"10.1/protein","firstPublicationDate":"2026-05-01","source":"MED"}]}}'
        c=b'[{"title":"LLM design","url":"javascript:x","date":"2026-05-01"},{"title":"AI models","url":"https://example.org","date":"2024-05-01"}]'
        rows=select({'pmc':europe(b),'rss':rss(a,'arXiv'),'LLM4Bio':catalog(c)},date(2026,5,2))
        self.assertEqual({r['url'] for r in rows},{'https://doi.org/10.1/protein','https://example.org'})
        self.assertIn('Design',next(r['tags'] for r in rows if r['origin']=='pmc'))

    def test_curated_sections_and_overrides(self):
        raw=json.dumps([dict(id='a',title='LLM Benchmark',tags=['Old'],url='https://example.org/a',date='2022-01-01'),
                        dict(id='b',title='Antibody design',tags=['VHH'],url='https://example.org/b',date='2026-05-01',collection='refs'),
                        dict(id='c',title='Other topic',tags=['Old'],url='https://example.org/c',date='2025-02-02')])
        other=[('Antibody design','https://example.org/other','2026-05-01','Test',[]),
               ('LLM design','https://example.org/outdated','2024-03-01','Test',[])]
        rows=select({'arXiv':other, 'LLM4Bio':catalog(raw,{'a':['LLM','Benchmark'],'c':[]})},date(2026,5,2))
        self.assertEqual(len(rows),3)
        saved={p['title']:(p['collection'],p['tags']) for p in rows}
        self.assertEqual(saved['Antibody design'],('refs',['VHH']))
        self.assertEqual(saved['Other topic'],('main',[]))
        self.assertEqual(saved['LLM Benchmark'],('main',['LLM','Benchmark']))

    def test_label_external_sources(self):
        rows=select({'Europe PMC':[('VHH antibody developability benchmark','https://example.org/a','2026-04-23','Test',[])]},date(2026,5,2))
        self.assertEqual(set(rows[0]['tags']),{'Antibody','VHH','Developability','Benchmark'})

    def test_independent_rss_items(self):
        raw=b"""<rss><channel><item><title>bad</title><description>unescaped & text</description></item>
        <item><title><![CDATA[Protein & AI]]></title><link>https://example.org/p?q=1&amp;k=2</link>
        <pubDate>Fri, 01 May 2026 14:00:00 GMT</pubDate><description>oops &</description></item></channel></rss>"""
        self.assertEqual(list(rss(raw,'Test')),[('Protein & AI','https://example.org/p?q=1&k=2','2026-05-01','Test',[])])
        with self.assertRaises(ValueError):
            list(rss(b'<!ENTITY x "no">','Test'))
