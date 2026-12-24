from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree as ET

import rss


def record(**overrides):
    return dict(dict(title='A & B <example>', origin='LLM4Bio', source='Journal & Lab',
                     tags=['Antibody','PLM'], collection='main', date='2026-01-07',
                     url='https://doi.org/10.123/xyz'),**overrides)


class PublicRSS(TestCase):
    def make(self,*records):
        data=dict(items=list(records),updated='2026-01-08',papers=['SECRET'],queue=['SECRET'])
        with TemporaryDirectory() as d:
            assets=rss.export(data,Path(d))
            for name,raw in assets.items():
                self.assertEqual(raw,(Path(d)/name).read_bytes())
                self.assertNotIn(b'SECRET',raw)
            return {name:ET.fromstring(raw) for name,raw in assets.items()}

    def test_public_metadata_only(self):
        assets=self.make(record(summary='SECRET',sections=['SECRET'],html='SECRET',score=92),
                         record(origin='private',url='https://example.org/hidden',title='SECRET'),
                         record(collection='refs',title='SECRET'),record(collection='queue',title='SECRET'),
                         record(url='javascript:alert(1)',title='SECRET'),
                         record(url='https://github.com/sunhuaicheng/papers-private/blob/main/x',title='SECRET'),
                         record(url='https://u:p@example.org/a',title='SECRET'),
                         record(date='2026-01-09',title='SECRET'),record(date='unknown',title='SECRET'))
        items=assets['rss.xml'].findall('channel/item')
        self.assertEqual(len(items),1)
        item=items[0]
        self.assertEqual(item.findtext('title'),'A & B <example>')
        self.assertEqual(item.findtext('link'),record()['url'])
        self.assertEqual(parsedate_to_datetime(item.findtext('pubDate')).date(),date(2026,1,7))
        self.assertEqual(item.findtext('guid'),'doi:10.123/xyz')
        self.assertEqual(item.find('guid').get('isPermaLink'),'false')
        self.assertIn('Journal &amp; Lab',item.findtext('description'))

    def test_guid_and_order(self):
        r=self.make(record(),record(url='https://dx.doi.org/10.123/XYZ'),
                    record(url='https://arxiv.org/pdf/2611.12345v2.pdf',date='2026-01-08'),
                    record(url='https://arxiv.org/abs/2611.12345v1?x=3',date='2026-01-05'))
        self.assertEqual([x.text for x in r['rss.xml'].findall('./channel/item/guid')],
                         ['arxiv:2611.12345','doi:10.123/xyz'])

    def test_filters_and_bulk_import(self):
        out=self.make(record(),record(title='LLM agents',tags=['LLM'],url='https://example.org/ai'),
                      record(title='VHH benchmark',tags=['VHH'],url='https://example.org/b'))
        self.assertEqual(len(out),7)
        for path,count in [('rss.xml',3),('feeds/llm.xml',1),('feeds/ai.xml',1),
                           ('feeds/plm.xml',1),('feeds/antibody.xml',2),('feeds/protein.xml',1)]:
            self.assertEqual(out[path].find('channel/{'+rss.ATOM+'}link').get('href'),rss.BASE+path)
            self.assertEqual(len(out[path].findall('channel/item')),count)
        links={x.get('xmlUrl') for x in out['feeds.opml'].findall('.//outline[@type="rss"]')}
        self.assertEqual(links,{rss.BASE+path for path in out if path.startswith('feeds/')})

    def test_empty_and_invalid_xml(self):
        with self.assertRaises(ValueError):
            self.make()
        out=self.make(record(title='A\x00B',tags=['<test>','a&b']))
        self.assertEqual(out['rss.xml'].findtext('channel/item/title'),'AB')
        self.assertNotIn('<test>',out['rss.xml'].findtext('channel/item/description'))
