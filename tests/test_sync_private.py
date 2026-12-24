"""No GitHub calls or real papers. Exercise the desktop uploader with synthetic data."""
import base64
import hashlib
import json
import struct
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/publish-lecture/scripts'))
import sync_private as u


def chunk(tag, data):
    return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))


def sample():
    header = struct.pack('>IIBBBBB', 512, 108, 8, 0, 0, 0, 0)
    pixels = (b'\0'+b'\xff'*128+b'\x55'*384)*108
    image = (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'IDAT',zlib.compress(pixels,0))+chunk(b'IEND',b''))
    fig = dict(source='test', caption='test', alt='test', png=base64.b64encode(image).decode())
    s = dict(source='test', heading='test', body='test',figures=[fig])
    return dict(title='test',original='A paper',authors='demo',venue='test',year=2026,date='2026-12-24',
                tags=['test'],summary='test',url='https://arxiv.org/abs/1234.12345v2',status='ready',sections=[s]*13)


class TestTransfer(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file=Path(tmp.name)/'example.json'
        self.ledger=self.file.with_name('verified-map.json')
        self.raw=json.dumps(sample()).encode()
        self.file.write_bytes(self.raw)
        self.rows=[dict(page=i,section=i,figure=1,source='test',checked=True) for i in range(1,14)]
        self.ledger.write_text(json.dumps(self.rows))
        self.info=dict(full_name=u.REPO, private=True, visibility='private', fork=False,
                       permissions=dict(push=True),default_branch='main')
        self.tree=dict(sha='a'*40,truncated=False,tree=[dict(path='papers',type='tree')])
        self.writes=[]
        self.storage={}
        self.saved=self.raw
        self.base='a'*40
        self.enterContext(patch.object(u,'api',self.fake))
        self.enterContext(redirect_stdout(StringIO()))

    def fake(self,path,payload=None):
        if path=='':return self.info
        if path=='/git/trees/main?recursive=1':return self.tree
        if path=='/git/trees/main':return dict(sha=self.base)
        if path.startswith('/git/blobs/'):
            sha=path.split('/')[-1]
            data=self.storage[sha]
            return dict(sha=sha,size=len(data),encoding='base64',content=base64.b64encode(data).decode())
        if payload is not None:
            self.writes.append(payload)
            self.assertEqual(path,'/contents/papers/example.json')
            self.assertNotIn('sha',payload)
            self.assertEqual(payload['branch'],'main')
            self.assertEqual(base64.b64decode(payload['content']),self.raw)
            self.storage['b'*40]=self.saved
            return dict(commit=dict(sha='c'*40),content=dict(sha='b'*40))
        self.assertEqual(path,'/contents/papers/example.json?ref='+'c'*40)
        return dict(type='file',path='papers/example.json',sha='b'*40)

    def existing(self,name,data):
        self.tree['tree'].append(dict(path='papers/'+name+'.json',mode='100644',type='blob',sha='d'*40,size=len(data)))
        self.storage['d'*40]=data

    def test_large(self):
        self.assertTrue(950000 < len(self.raw) < 1000000)
        raw=u.inspect(self.file,self.ledger,hashlib.sha256(self.raw).hexdigest())
        u.sync(self.file,raw,False)
        self.assertFalse(self.writes)
        u.sync(self.file,raw,True)
        self.assertEqual(len(self.writes),1)

    def test_reject_map(self):
        for bad in (self.rows[:-1], [dict(self.rows[0],checked=False)]+self.rows[1:]):
            self.ledger.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):u.inspect(self.file,self.ledger,None)
        with self.assertRaises(ValueError):u.inspect(self.file,self.ledger,'0'*64)

    def test_guard(self):
        for obj,key,val in [(self.info,'private',False),(self.info,'full_name','sunhuaicheng/papers'),
                            (self.tree,'truncated',True),(self.info,'visibility','public')]:
            with patch.dict(obj,{key:val}),self.assertRaises(ValueError):u.sync(self.file,self.raw,True)
        self.base='f'*40
        with self.assertRaises(ValueError):u.sync(self.file,self.raw,True)
        self.assertFalse(self.writes)

    def test_no_overwrite(self):
        self.existing('example',self.raw)
        u.sync(self.file,self.raw,True)
        with self.assertRaises(ValueError):u.sync(self.file,self.raw+b' ',True)
        self.assertFalse(self.writes)

    def test_duplicate(self):
        row=sample()
        row.update(original='other',url='https://arxiv.org/pdf/1234.12345v1.pdf')
        self.existing('other',json.dumps(row).encode())
        with self.assertRaises(ValueError):u.sync(self.file,self.raw,True)
        self.assertFalse(self.writes)

    def test_bad_readback(self):
        self.saved=b'wrong'
        with self.assertRaises(ValueError):u.sync(self.file,self.raw,True)
        self.assertEqual(len(self.writes),1)

    def test_stdin(self):
        with patch.object(u,'api',REAL_API),patch('subprocess.run') as run:
            run.return_value.returncode=0
            run.return_value.stdout=b'{}'
            u.api('/contents/papers/example.json',{'content':'dummy'})
            self.assertEqual(run.call_args.args[0][-2:],['--input','-'])
            self.assertNotIn('dummy',run.call_args.args[0])
            self.assertEqual(json.loads(run.call_args.kwargs['input'])['content'],'dummy')


REAL_API=u.api
if __name__=='__main__':
    unittest.main()
