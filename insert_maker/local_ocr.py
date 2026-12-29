"""Local Vision observations are cached by image bytes and language, never by filename."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unicodedata
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/'work/local/ocr'
DEFAULT = 'en-US,fr-FR,ru-RU'


def observe(image, languages=DEFAULT):
    src = ROOT/'tools/vision.swift'
    key = hashlib.sha256(src.read_bytes()+languages.encode()+Path(image).read_bytes()).hexdigest()
    CACHE.mkdir(parents=True,exist_ok=True)
    path = CACHE/(key+'.json')
    if not path.exists():
        exe = CACHE/('vision-'+hashlib.sha256(src.read_bytes()).hexdigest()[:12])
        tmp = CACHE/f'tmp-{os.getpid()}'
        if not exe.exists():
            subprocess.run(['swiftc','-module-cache-path',str(CACHE.parent/'swift'),str(src),'-o',str(tmp)],check=True)
            tmp.replace(exe)
        result = subprocess.run([str(exe),str(image),*languages.split(',')],capture_output=True,timeout=45)
        if result.returncode:
            raise RuntimeError('Vision: '+result.stderr.decode()[:150]+' — запусти local_ocr.py отдельно или make_insert.py --detect')
        rows = json.loads(result.stdout)
        if not rows:
            raise ValueError('Vision не нашёл текст. Используй --detect')
        tmp.write_bytes(result.stdout)
        tmp.replace(path)
    return json.loads(path.read_text()),path


def norm(s):
    return unicodedata.normalize('NFKC',s).casefold().replace('’',"'").strip('.,;:!?«»“”"()')


def find(rows, target, with_units=False):
    words = [(i,w) for i,row in enumerate(rows) for w in row['words'] if norm(w['text'])]
    query = [norm(x) for x in target.split() if norm(x)]
    if not query:
        raise ValueError('Пустой запрос')
    hits = []
    for i in range(len(words)-len(query)+1):
        span = words[i:i+len(query)]
        actual = [norm(w['text']) for _,w in span]
        if actual!=query:
            # Keep the unit in a yellow mark. Never guess a sub-word boundary.
            if not (with_units and len(query)==1 and any(n.isdigit() for n in query[0])
                    and actual[0] in [query[0]+suffix for suffix in ('/yr','/mo','/year','/an')]):
                continue
        boxes = {}
        for row,w in span:
            x,y,r,b = w['box']
            l,t,u,v = boxes.get(row,w['box'])
            boxes[row] = [min(x,l),min(y,t),max(r,u),max(b,v)]
        hits.append((list(boxes.values()),min(rows[j]['confidence'] for j in boxes)))
    return hits


def selection(lines, boxes):
    parts = []
    for x,y,r,b in boxes:
        candidates = [(i,l) for i,l in enumerate(lines,1)
                      if l['y0'] <= (y+b)/2 <= l['y1']]
        if len(candidates)!=1:
            return None
        i,line = candidates[0]
        chosen = [(j,l,u) for j,(l,u) in enumerate(line['words'],1) if x <= (l+u)/2 <= r]
        if not chosen or max(abs(chosen[0][1]-x),abs(chosen[-1][2]-r)) > (b-y)*.45:
            return None
        parts.append((i,chosen[0][0],chosen[-1][0],len(line['words'])))
    for a,b in zip(parts,parts[1:]):
        if a[0]+1!=b[0] or a[2]!=a[3] or b[1]!=1:
            return None
    return f'{parts[0][0]}:{parts[0][1]}-{parts[-1][0]}:{parts[-1][2]}'


def locate(image, target, languages=DEFAULT, translate=False):
    rows,cache = observe(image,languages)
    hits = find(rows,target,with_units=not translate)
    if not hits:
        raise ValueError(f'Нет точного совпадения. Строки: {cache}. Проверь --detect')
    im = Image.open(image).convert('RGB')
    tiles = []
    for boxes,_ in hits[:8]:
        x,y,r,b = map(list,zip(*boxes))
        crop = (max(0,min(x)-32),max(0,min(y)-32),min(im.width,max(r)+32),min(im.height,max(b)+32))
        tile = im.crop(crop)
        draw = ImageDraw.Draw(tile)
        for l,t,u,v in boxes:
            draw.rectangle((l-crop[0],t-crop[1],u-crop[0],v-crop[1]),outline='#a342cf',width=2)
        tile.thumbnail((860,300))
        tiles.append(tile)
    strip = Image.new('RGB',(max(i.width for i in tiles),sum(i.height+3 for i in tiles)),'#282828')
    offset = 0
    for tile in tiles:
        strip.paste(tile,(0,offset))
        offset += tile.height+3
    proof = cache.with_suffix('.'+hashlib.sha256(target.encode()).hexdigest()[:10]+'.png')
    strip.save(proof)
    if len(hits)!=1 or hits[0][1]<.8:
        raise ValueError(f'Нужна ручная проверка ({len(hits)} совпадений): {proof}')
    boxes = hits[0][0]
    if not translate:
        # Vision can touch the top of the glyph. Keep a narrow marker margin.
        for box in boxes:
            x,y,r,b = box
            pad = max(1,round((b-y)*.08))
            box[:] = [max(0,x-pad),max(0,y-pad),min(im.width,r+pad),min(im.height,b+pad)]
    if translate:
        import make_insert
        sel = selection(make_insert.detect_layout(im)['lines'],boxes)
        if not sel:
            raise ValueError(f'Границы не совпали с --detect: {proof}')
        return sel,proof
    return boxes,proof


def resolve(c):
    if 'queries' not in c:
        return []
    translate = c['type'] in ('translate','scroll_translate')
    if not translate and c['type'] not in ('highlight','salary'):
        raise ValueError('queries только для текста и жёлтого маркера')
    key = 'sel' if translate else 'marks'
    if key in c or c.get('detect_mask') or c.get('col_x'):
        raise ValueError('Для ручного выбора убери queries')
    c[key] = []
    proofs = []
    for q in c.pop('queries'):
        result,proof = locate(c['image'],q['text'],c.get('languages',DEFAULT),translate)
        proofs.append(str(proof))
        if translate:
            c[key].append(result)
        else:
            span = q.get('length',.7)/len(result)
            for i,box in enumerate(result):
                c[key].append([q['at']+i*span,span,box])
    return proofs


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('image')
    p.add_argument('text',nargs='?')
    p.add_argument('--languages',default=DEFAULT)
    p.add_argument('--translate',action='store_true')
    a = p.parse_args()
    try:
        if a.text:
            print(*locate(a.image,a.text,a.languages,a.translate))
        else:
            rows,path = observe(a.image,a.languages)
            print(len(rows),'строк',path)
    except (RuntimeError,ValueError,subprocess.TimeoutExpired) as e:
        p.error(str(e))
