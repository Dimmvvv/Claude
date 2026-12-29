"""Small review sheets and version comparisons. The full QC sheet remains available."""
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw


def movie_frame(path, seconds):
    data = subprocess.check_output(['ffmpeg','-v','error','-ss',f'{seconds:.6f}','-i',str(path),
                                    '-frames:v','1','-pix_fmt','rgba','-f','rawvideo','-'])
    return Image.frombytes('RGBA',(3840,2160),data)


def rgb(im):
    if im.mode!='RGBA':
        return im.convert('RGB')
    bg = Image.new('RGB',im.size,'#585663')
    bg.paste(im,mask=im.getchannel('A'))
    return bg


def regions(boxes, offset, scale):
    return [[round(offset[i%2]+v*scale) for i,v in enumerate(box)] for box in boxes]


def union(boxes, pad=30):
    l,t,r,b = zip(*boxes)
    return max(0,min(l)-pad),max(0,min(t)-pad),min(3840,max(r)+pad),min(2160,max(b)+pad)


def compact(dest,meta,frame):
    end = (round(meta['duration']*meta['fps'])-1)/meta['fps']
    focus = meta.get('focus',[])
    stamps = [.25,.8,end]
    if not focus:
        stamps += meta['times'][2:]
    else:
        stamps += meta.get('context_times',[])
    stamps = sorted({min(max(0,t),end) for t in stamps})
    width = 720
    rows = []
    def tile(im, t, w, h):
        im = rgb(im)
        im.thumbnail((w,h),Image.Resampling.LANCZOS)
        card = Image.new('RGB',(w,im.height+19),'#17171c')
        card.paste(im,((w-im.width)//2,0))
        ImageDraw.Draw(card).text((6,im.height+1),f'{t:.2f} s',fill='white',font_size=13)
        return card
    for i in range(0,len(stamps),3):
        row = Image.new('RGB',(width,154),'#17171c')
        for j,t in enumerate(stamps[i:i+3]):
            row.paste(tile(frame(t),t,240,135),(j*240,0))
        rows.append(row)
    for t,box in focus:
        t = min(t,end)
        rows.append(tile(frame(t).crop(box),t,width,320))
    final = frame(end)
    last = Image.new('RGB',(720,222),'#17171c')
    last.paste(tile(final,end,360,203))
    if meta.get('source_box'):
        source = final.crop(union([meta['source_box']],10))
        source.thumbnail((356,124),1)
        last.paste(rgb(source),(362,100))
    if meta.get('pill'):
        title = final.crop(union([meta['pill']],18))
        title.thumbnail((356,94),1)
        last.paste(rgb(title),(362,0))
    rows.append(last)
    out = Image.new('RGB',(width,sum(row.height for row in rows)),'#17171c')
    y = 0
    for row in rows:
        out.paste(row,(0,y))
        y += row.height
    out.save(dest/'quick.jpg',quality=94,subsampling=0)


def changes(a,b,key=''):
    if isinstance(a,dict) and isinstance(b,dict):
        for k in sorted(set(a)|set(b)):
            yield from changes(a.get(k),b.get(k),f'{key}.{k}'.strip('.'))
    elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        for i,(x,y) in enumerate(zip(a,b)):
            yield from changes(x,y,f'{key}.{i}')
    elif a!=b:
        yield dict(field=key,old=a,new=b)


def read(path):
    return json.loads(path.read_text())


def has_movie(folder):
    return any((folder/name).is_file() for name in ('video.mp4','overlay.mov','frames.npz'))


def samples(folder,meta):
    if (folder/'frames.npz').exists():
        with np.load(folder/'frames.npz') as cache:
            return cache['frames']
    # Read legacy exports without modifying their folders.
    alpha = meta['alpha']
    movie = folder/('overlay.mov' if alpha else 'video.mp4')
    data = subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0',
        '-vf','scale=384:216:flags=area','-fps_mode','passthrough',
        '-pix_fmt','rgba' if alpha else 'rgb24','-f','rawvideo','-'])
    frames = np.frombuffer(data,np.uint8).reshape(-1,216,384,4 if alpha else 3)
    return np.stack([np.asarray(Image.fromarray(f).resize((192,108),Image.Resampling.BOX)) for f in frames])


def compare(old,new,allowed=None):
    old,new = Path(old),Path(new)
    a,b = [read(d/'meta.json') for d in (old,new)]
    left,right = [read(d/'scene.json') for d in (old,new)]
    fields = list(changes(left,right))
    report = dict(base=str(old),changes=fields,warnings=[])
    warnings = report['warnings']
    both = all(has_movie(d) for d in (old,new))
    if both:
        arrays = [samples(old,a),samples(new,b)]
        if a['alpha']!=b['alpha']:
            arrays = [arr if arr.shape[-1]==4 else np.pad(arr,((0,0),(0,0),(0,0),(0,1)),constant_values=255) for arr in arrays]
            warnings.append('Изменён формат прозрачности')
        if a['fps']!=b['fps'] or len(arrays[0])!=len(arrays[1]):
            warnings.append('Хронометраж изменён, сравнение по общему времени')
        seconds = np.arange(min(a['duration'],b['duration']),step=1/max(a['fps'],b['fps']))
        delta = np.zeros((108,192),np.int16)
        peak = (-1,0)
        for t in seconds:
            l,r = [arr[min(len(arr)-1,round(t*m['fps']))] for arr,m in zip(arrays,(a,b))]
            diff = np.abs(l.astype('int16')-r).max(axis=2)
            np.maximum(delta,diff,out=delta)
            peak = max(peak,(int(diff.sum()),float(t)))
        t = peak[1]
        report.update(samples=len(seconds),peak=t)
        changed = delta>14
        if allowed is None and fields:
            keys = {f['field'].split('.')[0] for f in fields}
            if keys<=set(('marks','reveals','opacity','sel','ru','font','pause','ru_time')):
                allowed = a.get('regions',[])+b.get('regions',[])
            elif keys=={'source'}:
                allowed = [[0,1900,3840,2160]]
        if allowed:
            outside = changed.copy()
            for l,u,r,v in allowed:
                outside[max(0,u//20-2):v//20+3,max(0,l//20-2):r//20+3] = False
            if outside.any():
                warnings.append('Есть отличия вне ожидаемой области')
        else:
            warnings.append('Зона правки не задана, проверь всю композицию')
        if not changed.any():
            warnings.append('На уменьшенных кадрах значимых отличий нет')
        else:
            y,x = np.where(changed)
            report['bounds'] = [int(x.min()*20),int(y.min()*20),int((x.max()+1)*20),int((y.max()+1)*20)]
        pics = [rgb(movie_frame(d/('overlay.mov' if m['alpha'] else 'video.mp4'),
                    min(t,(len(arr)-1)/m['fps']))) for d,m,arr in zip((old,new),(a,b),arrays)]
    elif all((d/'final.png').exists() for d in (old,new)):
        pics = [rgb(Image.open(d/'final.png')) for d in (old,new)]
        from PIL import ImageChops
        report['bounds'] = ImageChops.difference(*pics).getbbox()
        warnings.append('Сравнены только финальные PNG. Движение проверь по рендерам')
    else:
        pics = []
        warnings.append('Нет двух сопоставимых превью или рендеров')
    if pics:
        box = union([report.get('bounds') or [0,0,3840,2160]],60)
        tiles = [im.crop(box) for im in pics]
        for tile in tiles:
            tile.thumbnail((490,360),1)
        sheet = Image.new('RGB',(980,tiles[0].height+26),'#17171c')
        for i,tile in enumerate(tiles):
            sheet.paste(tile,(i*490,26))
            ImageDraw.Draw(sheet).text((i*490+6,3),['Before','After'][i],font_size=16)
        sheet.save(new/'diff.jpg',quality=94)
    (new/'diff.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    return report
