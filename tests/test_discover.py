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
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['url'],'https://doi.org/10.1/protein')
