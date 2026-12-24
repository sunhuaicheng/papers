import base64
import json
import unittest
from unittest.mock import patch
from build import ROOT,render
from private_shelf import lectures, REPO, is_current, reader_token, stamp, snapshot, live_prefix

diagram=dict(alt='Diagram preview',caption='No remote image <img src=x>',source='Fig. 1, p. 3',height=200,
  marks=[['box',20,40,220,110,'#dcefee'],['text',32,105,24,'start','A & B < C','#145c61'],
         ['line',250,95,580,95,4,'#145c61'],['dot',603,95,19,'#145c61']])
raster=dict(alt='Raster preview',caption='Pixel check',source='Page 4',png='iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAIAAAAC64paAAAAHUlEQVR4nGOsUQhhIBcwka1zVPOo5lHNo5qpohkA2lgBGJe+0MsAAAAASUVORK5CYII=')

class PrivateShelf(unittest.TestCase):
    def setUp(self):
        self.info=dict(full_name=REPO,private=True,visibility='private',fork=False)
        self.record=json.loads((ROOT/'examples/esmfold.json').read_text())
        section=self.record['sections'][0]
        self.record.update(status='ready',sections=[dict(section,heading=f'Lesson {i}') for i in range(1,19)])
        self.entry=dict(type='blob',mode='100644',path='papers/test-reading.json',sha='a'*40)
        self.calls=[]

    def get(self,path):
        self.calls.append(path)
        raw=json.dumps(self.record,ensure_ascii=False).encode()
        if not path:
            return self.info
        if path=='/git/trees/main?recursive=1':
            return dict(truncated=False,tree=[dict(path='papers/test.pdf'),dict(path='.github/workflows/test.yml'),
                    dict(path='outside.json'),dict(self.entry,size=len(raw))])
        if path=='/git/blobs/'+'a'*40:
            return dict(sha='a'*40,encoding='base64',content=base64.encodebytes(raw).decode())
        self.fail('unexpected request')

    def test_snapshot(self):
        for status in ['local','private','ready']:
            self.record.update(status=status,summary='</script><script>unsafe()</script>')
            records=lectures(self.get)
            self.assertEqual(len(records),1)
            self.assertEqual(records[0]['status'],'private')
            self.assertEqual(records[0]['sections'],self.record['sections'])
            self.assertNotIn('pdf',records[0])
            page=render(records,False,'sunhuaicheng/papers','main',True)
            self.assertIn('Lesson 18',page)
            self.assertNotIn('<script>unsafe()',page)
            self.assertIn('"privateSync": true',page)

    def test_refuse_public_or_wrong_source_before_download(self):
        for wrong in [dict(private=False),dict(visibility='public'),dict(fork=True),dict(full_name='someone/other')]:
            with self.assertRaises(ValueError):
                lectures(lambda path:{**self.get(path),**wrong})
        self.assertEqual(self.calls,['']*4)

    def test_refuse_unsafe_lecture_or_path(self):
        for changes in [dict(status='draft'),dict(url='javascript:alert(1)'),dict(sections=[])]:
            original=self.record
            self.record={**original,**changes}
            with self.assertRaises(ValueError):
                lectures(self.get)
            self.record=original
        for path in ['papers/../forbidden.json','papers/abc/def.json']:
            self.entry['path']=path
            with self.assertRaises(ValueError):
                lectures(self.get)
        self.entry.update(path='papers/test.json',mode='120000')
        with self.assertRaises(ValueError):
            lectures(self.get)

    def test_figures(self):
        section=self.record['sections'][0]
        section['figures']=[diagram,raster]
        self.assertEqual(lectures(self.get)[0]['sections'][0]['figures'],[diagram,raster])
        for bad in [[],[dict(diagram,src='https://example.com')],[dict(raster,png=raster['png'][:-8])],
                    [dict(diagram,marks=[['html',0,0,1,'#aaaaaa']]*2)],
                    [dict(diagram,marks=[['text',10,30,16,'start','bad','url(x)']]*2)],
                    [dict(diagram,height=10000)],[dict(raster,source='')]]:
            section['figures']=bad
            with self.assertRaises(ValueError):
                lectures(self.get)

    def test_only_deployed_json_controls_sync(self):
        token='test-only'
        self.info['pushed_at']='2020-01-01T00:00:00Z'
        first=snapshot(self.get)
        self.assertEqual(len(first),1)
        self.assertNotIn('/git/blobs/'+'a'*40,self.calls)
        deployed=stamp(token, first)
        self.assertNotIn(first[0]['path'].encode(),deployed)
        self.assertNotIn(first[0]['sha'].encode(),deployed)
        self.assertNotIn(token.encode(),deployed)
        self.assertNotEqual(deployed,stamp(token,first))
        self.info['pushed_at']='2099-01-01T00:00:00Z'
        self.assertTrue(is_current(token,snapshot(self.get),b'<html><head>'+deployed))
        for entries in ([],[dict(first[0],sha='b'*40)], [dict(first[0],path='papers/new.json')],
                        first+[dict(first[0],path='papers/extra.json')]):
            self.assertFalse(is_current(token,entries,deployed))
            self.assertTrue(is_current(token,entries,stamp(token,entries)))
        self.assertFalse(is_current('rotated',first,deployed))
        self.assertFalse(is_current(token,first,b'old deployment without marker'))

    def test_failure_does_not_acknowledge_a_change(self):
        old=snapshot(self.get)
        live=stamp('reader',old)
        changed=[dict(old[0],sha='c'*40)]
        for _ in range(3):
            self.assertFalse(is_current('reader',changed,live))
        self.assertTrue(is_current('reader',changed,stamp('reader',changed)))
        with self.assertRaises(ValueError):
            snapshot(lambda p:self.info if not p else dict(tree=[],truncated=True))

    @patch('private_shelf.build_opener')
    def test_anonymous_probe(self,opener):
        stream=opener.return_value.open.return_value.__enter__.return_value
        stream.read.return_value=b'prefix'
        self.assertEqual(live_prefix(),b'prefix')
        request=opener.return_value.open.call_args.args[0]
        self.assertTrue(request.full_url.startswith('https://sunhuaicheng.github.io/papers/?check='))
        self.assertNotIn('Authorization',request.headers)
        stream.read.assert_called_once_with(1024)

    def test_reader_input(self):
        self.assertEqual(reader_token('  '),'')
        for value in ['example_only', 'Bearer example_only', '  "example_only"  ', 'Authorization: Bearer example_only', 'SHELF_READ_TOKEN="example_only"']:
            self.assertEqual(reader_token(value),'example_only')
        for value in ['wrong\nvalue', 'SHELF_READ_TOKEN', 'https://example.org', '""', 'SHELF_READ_TOKEN=']:
            with self.assertRaises(SystemExit) as exc:
                reader_token(value)
            self.assertNotIn('wrong',str(exc.exception))
