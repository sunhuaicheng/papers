"""Compile a local lecture and figure ledger into a validated standalone JSON and offline proof."""
import argparse, base64, hashlib, io, json, re
from pathlib import Path
from checks import check, validate, SLUG

def raster(f, base, pages):
    # Resolve local inputs under the draft folder. PDF crop coordinates in points.
    from PIL import Image, ImageOps
    if 'file' in f:
        path=(base/f.pop('file')).resolve()
        check(path.is_relative_to(base) and path.is_file(),'image outside draft folder')
        with Image.open(path) as im:
            check(im.width*im.height<=32_000_000,'image too large')
            im=ImageOps.exif_transpose(im).convert('RGBA')
    else:
        import fitz
        item=f.pop('crop')
        check(len(item)==5 and type(item[0]) is int and 1<=item[0]<=len(pages),'invalid crop page')
        page=pages[item[0]-1]
        rect=fitz.Rect(*item[1:])
        check(rect in page.rect and not rect.is_empty and rect.get_area()<4_000_000,'invalid crop box')
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),clip=rect,alpha=False)
        im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples).convert('RGBA')
    im.thumbnail((1800,2000),Image.Resampling.LANCZOS)
    canvas=Image.new('RGB',im.size,'white')
    canvas.paste(im,mask=im.getchannel('A'))
    check(canvas.convert('L').getextrema()[0]!=canvas.convert('L').getextrema()[1],'blank image')
    out=io.BytesIO()
    canvas.quantize(colors=256,dither=Image.Dither.NONE).save(out,format='PNG',optimize=True)
    f['png']=base64.b64encode(out.getvalue()).decode('ascii')

def compile_record(draft,ledger,pages):
    record=json.loads(draft.read_text(encoding='utf-8'))
    check(record.get('status') in ('local','ready'),'unexpected status')
    entries=json.loads(ledger.read_text(encoding='utf-8'))
    check(isinstance(entries,list) and 0<len(entries)<=100,'missing figure map')
    found=[]
    for i,s in enumerate(record['sections'],1):
        for j,f in enumerate(s.get('figures',[]),1):
            found.append((i,j,f))
    check(len(found)==len(entries),'PDF and web figure counts differ')
    previous=0
    for (i,j,f),row in zip(found,entries):
        page=row['page']
        check(type(page) is int and max(previous,1)<=page<=len(pages),'check PDF page/order')
        previous=page
        check(row.get('checked') is True and (row['section'],row['figure'],row['source'])==(i,j,f['source']),
              f'check figure at section {i}, position {j}')
        if 'crop' in f:
            check(f['crop'][0]==page,'wrong crop page')
        if 'file' in f or 'crop' in f:
            raster(f,draft.resolve().parent,pages)
        if 'png' in f:
            from PIL import Image
            with Image.open(io.BytesIO(base64.b64decode(f['png'],validate=True))) as img:
                check(img.format=='PNG' and img.width*img.height<=8_000_000 and img.width>=240 and img.height>=100,'small or invalid PNG')
                img.load()
                lo,hi=img.convert('L').getextrema()
                check(lo<hi,'blank PNG')
        else:
            check(any(m[0]!='text' for m in f['marks']),'labels alone do not constitute a diagram')
    validate({**record,'status':'ready'})
    raw=json.dumps(record,ensure_ascii=False,separators=(',',':'))
    check(len(raw.encode())<=2_000_000,'oversize lecture: compress or redraw, never discard figures')
    return raw

def main():
    import fitz
    parser=argparse.ArgumentParser()
    for key in ('draft','ledger','pdf','output'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    out=args.output
    check(out.suffix=='.json' and SLUG.fullmatch(out.stem) and len(out.stem)<=100,'bad output slug')
    check(out.resolve() not in {args.draft.resolve(),args.ledger.resolve()},'use a separate output file')
    with fitz.open(args.pdf) as doc:
        check(doc.is_pdf and len(doc)>0 and not doc.needs_pass,'invalid PDF')
        raw=compile_record(args.draft,args.ledger,doc)
        count=len(json.loads(args.ledger.read_text(encoding='utf-8')))
        print('Pages:',len(doc),'Figures:',count,'Bytes:',len(raw.encode()),'SHA256:',hashlib.sha256(raw.encode()).hexdigest())
    js=Path(__file__).with_name('preview.js').read_text(encoding='utf-8')
    page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src data:;style-src 'unsafe-inline';script-src 'unsafe-inline';base-uri 'none'">
<title>Inspecting…</title><style>main{max-width:785px;margin:auto;font:17px/1.9 sans-serif;overflow-wrap:anywhere}p{white-space:pre-wrap}figure{margin:20px 0;break-inside:avoid}img{width:100%}figcaption{font-size:14px;color:#565648}</style>
<main></main><script>const lecture="""+raw.replace('<',r'\u003c')+';\n'+js+'</script></html>'
    out.with_suffix('.html').write_text(page,encoding='utf-8')
    out.write_bytes(raw.encode())

if __name__=='__main__':
    main()
