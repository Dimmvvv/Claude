"""Reusable 4K scenes. Geometry uses source pixels for events, output pixels for boxes."""
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps

import make_insert as article
import make_ranking
import motion as M
from review import regions, union

ROOT = Path(__file__).resolve().parent
W, H = 3840, 2160
YELLOW = ImageColor.getrgb(json.loads((ROOT.parent/'brand/tokens.json').read_text())['color']['yellow']['hex'])
KINDS = 'highlight salary calculator slideshow comparison overlay translate scroll_translate ranking book'.split()


def photo(name, profile):
    name = profile.get('assets',{}).get(name[1:],name) if name.startswith('@') else name
    person = profile.get('characters', {}).get(name[1:]) if name.startswith('@') else None
    if name.startswith('@') and not person:
        raise ValueError('Нет фотографии ' + name)
    im = ImageOps.exif_transpose(Image.open(person['img'] if person else name)).convert('RGBA')
    if person:
        x, y, r = person['crop']
        im = im.crop((x-r, y-r, x+r, y+r))
        mask = Image.new('L', im.size)
        ImageDraw.Draw(mask).ellipse((0, 0, im.width-1, im.height-1), fill=255)
        im.putalpha(mask)
    return im


def translation(c, meta):
    args = article.parser().parse_args([c['image']])
    for k in ('sel','ru','source','font','card_w','duration','fps','bg','dim','blur',
              'detect_mask','col_x','hl_time','pause','ru_time','scroll_time','scroll_from'):
        if k in c:
            setattr(args, k, c[k])
    args.fixed_card = True
    if c['type'] == 'scroll_translate':
        args.scroll_page, args.scroll_y = c['scroll_page'], c['scroll_y']
        page = Image.open(args.scroll_page)
        h = Image.open(args.image).height
        if min(args.scroll_y,args.scroll_from)<0 or max(args.scroll_y,args.scroll_from)+h>page.height:
            raise ValueError('Окно прокрутки выходит за границы страницы')
    if not args.sel or not args.ru or len(set(args.sel)) != len(args.sel):
        raise ValueError('Проверь пары sel и ru, повторное выделение')
    frame, _, data = article.build(args)
    cw,ch = data['card']
    meta['boxes'].append([(W-cw)//2,(H-ch)//2,(W+cw)//2,(H+ch)//2])
    meta['ratio'] = float(data['ratio'])
    scale = cw/Image.open(args.image).width
    meta['min_text_height'] = float(min(b-y for _,y,_,b in data['selections'])*scale*data['ratio'])
    if c.get('source'):
        width = ImageFont.truetype(article.body_font_path(),44).getlength(c['source'])
        meta['source_box'] = [338,1987,round(650+width),2047]
        meta['boxes'].append(meta['source_box'])
    meta['times'] += [float(t + data['shift']) for k in ('t_hl','t_ru')
                      for t in (data[k][0],sum(data[k])/2,data[k][1])]
    boxes = regions(data['selections'],meta['boxes'][0],scale)
    meta['regions'] = boxes
    box = union(boxes,50)
    meta['focus'] = [(meta['times'][i],box) for i in (3,4,6)] + [(c['duration'],box)]
    if args.scroll_page:
        meta['context_times'] = [.5+args.scroll_time/2,.5+args.scroll_time]
        meta['times'] += [.5+args.scroll_time/2,.5+args.scroll_time]
    if max(meta['times']) >= c['duration']:
        raise ValueError('Перевод обрывается. Уменьши hl_time, pause или ru_time')
    return frame


def book(c, meta):
    spec = importlib.util.spec_from_file_location('twilight_book', ROOT.parent/'references/twilight-book/render.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.HERE = Path(c['scene']).resolve()
    top = json.loads((mod.HERE/'focus.json').read_text())['top']
    x,y,s,a,b = mod.FINAL
    mod.FINAL = x,y-(top-mod.SOURCE_Y)*mod.PAGE_H*s/2404,s,a,b
    mod.SOURCE_Y = top
    draw = mod.make_frame()
    scale = mod.DURATION/c['duration']
    meta['times'] += [t/scale for t in (1.6,3.6,5.6,7.7,9.35,10.2)]
    return lambda t: draw(t*scale)


def put(out, im, center, alpha):
    if alpha <= 0:
        return
    mask = im.getchannel('A')
    if alpha < 1:
        mask = mask.point(lambda n: round(n*alpha))
    xy = tuple(round(v-d/2) for v,d in zip(center,im.size))
    if out.mode == 'RGBA':
        layer = im.copy()
        layer.putalpha(mask)
        out.alpha_composite(layer,xy)
    else:
        out.paste(im,xy,mask)


def caption(bg, c, meta):
    if not c.get('source'):
        return
    layer = Image.new('RGBA',bg.size)
    d = ImageDraw.Draw(layer)
    label, ink, line = article.caption_colors(bg)
    x,y = 338,2017
    f = ImageFont.truetype(article.body_font_path(),34)
    for ch in 'ИСТОЧНИК':
        d.text((x,y),ch,font=f,anchor='lm',fill=label)
        x += f.getlength(ch)+6
    x += 28
    d.line((x,y-30,x,y+30),fill=line,width=2)
    font = ImageFont.truetype(article.body_font_path(),44)
    d.text((x+32,y),c['source'],font=font,anchor='lm',fill=ink)
    meta['boxes'].append([338,1987,round(x+32+font.getlength(c['source'])),2047])
    meta['source_box'] = meta['boxes'][-1]
    bg.paste(layer,mask=layer.getchannel('A'))


def effects(im, c, t):
    out = im.copy()
    for start,length,box,*options in c.get('reveals',[]):
        p = M.ease((t-start)/length)
        if p < 1:
            orig = im.crop(box)
            color = options[0] if options else orig.getpixel((0,0))
            out.paste(Image.blend(Image.new('RGB',orig.size,color),orig,p),box[:2])
    for start,length,box,*options in c.get('marks',[]):
        x,y,r,b = box
        end = x+round((r-x)*M.ease((t-start)/length))
        if end <= x:
            continue
        a = np.asarray(out.crop((x,y,end,b)),dtype=np.float32)
        if options and options[0]=='dark':
            k = np.clip((a[:,:,0:1]-70)/185,0,1)
            a = (1-k)*[255,235,79]+k*[18,45,100]
        else:
            a *= 1-c.get('opacity',.4)*(1-np.array(YELLOW)/255)
        out.paste(Image.fromarray(a.astype('uint8')),(x,y))
    return out


def cards(c,meta,bg):
    images = [Image.open(p).convert('RGB') for p in (c['images'] if c['type']=='slideshow' else [c['image']])]
    base = images[-1]
    k = min(W*c.get('card_w',.91)/base.width,H*c.get('card_h',.66)/base.height)
    size = w,h = round(base.width*k),round(base.height*k)
    x,y = (W-w)//2,(H-h)//2
    meta['boxes'].append([x,y,x+w,y+h])
    starts = c.get('starts',[i*c['duration']/len(images) for i in range(len(images))])
    fade = c.get('transition',.4)
    if (len(starts)!=len(images) or starts[0]!=0 or fade<=0 or
        any(b-a<fade for a,b in zip(starts,starts[1:])) or starts[-1]+fade>c['duration']):
        raise ValueError('Проверь starts и transition')
    for s in starts[1:]:
        meta['times'] += [s+fade/2,s+fade]
    if c['type'] in ('highlight','salary') and not c.get('marks'):
        raise ValueError('Нужно задать marks')
    for key in ('marks','reveals'):
        for at,length,box,*_ in c.get(key,[]):
            l,u,r,b = box
            if not (0<=l<r<=base.width and 0<=u<b<=base.height):
                raise ValueError(f'{key} вне скриншота {base.size}: {box}')
            if length<=0 or at<starts[-1] or at+length>c['duration']:
                raise ValueError('Событие вне кадра')
            meta['times'] += [at+length/2,at+length]
    meta['context_times'] = [s+fade for s in starts[1:]]
    meta['regions'] = []
    meta['focus'] = []
    for key in ('reveals','marks'):
        for at,length,box,*_ in c.get(key,[]):
            area = regions([box],(x,y),k)[0]
            meta['regions'].append(area)
            meta['focus'].append((at+length,union([area],42)))
    slides = [ImageOps.pad(i,size,Image.Resampling.LANCZOS,color='white') for i in images[:-1]]
    mask = Image.new('L',size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),round(.012*w),fill=255)
    from PIL import ImageFilter
    shadow = Image.new('L',bg.size)
    shadow.paste(mask,(x,y+round(.02*h)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(.025*w))
    fixed = bg.copy()
    fixed.paste((0,0,0),mask=shadow.point(lambda n:round(.58*n)))
    def frame(t):
        i = max(j for j,s in enumerate(starts) if s<=t)
        img = slides[i] if i<len(slides) else effects(base,c,t).resize(size,1)
        if i and t<starts[i]+fade:
            offset = round(w*M.ease((t-starts[i])/fade))
            view = Image.new('RGB',size)
            view.paste(slides[i-1],(-offset,0))
            view.paste(img,(w-offset,0))
            img = view
        out = fixed.copy()
        out.paste(img,(x,y),mask)
        return Image.blend(bg,out,M.ease_out(t/M.CARD_FADE)) if t<M.CARD_FADE else out
    return frame


def build(c, profile, meta):
    kind = c['type']
    article.set_format('long')
    if kind in ('translate','scroll_translate'):
        return translation(c,meta)
    if kind=='book':
        return book(c,meta)
    if kind=='ranking':
        if len({step['sel'] for step in c['steps']}) != len(c['steps']):
            raise ValueError('Повтор выделения в рейтинге')
        for step in c['steps']:
            if step['t']<0 or step['t']+M.HIGHLIGHT>c['duration']:
                raise ValueError('Выделение вне ролика')
            meta['times'].append(step['t']+M.HIGHLIGHT)
            if isinstance(step.get('face'),str):
                step['face'] = dict(profile['characters'][step['face']])
        w,h = Image.open(c['image']).size
        k = min(W*c.get('card_w',.62)/w,H*c.get('card_h',.78)/h)
        meta['boxes'].append([round((W-w*k)/2),round((H-h*k)/2),round((W+w*k)/2),round((H+h*k)/2)])
        return make_ranking.build(c)
    if kind=='overlay':
        x,y,r,b = c['box']
        meta['boxes'].append(c['box'])
        im = ImageOps.contain(photo(c['image'],profile),(r-x,b-y),1)
        def overlay(t):
            out = Image.new('RGBA',(W,H))
            put(out,im,((x+r)/2,(y+b)/2),M.ease_out(t/M.CARD_FADE))
            return out
        return overlay
    bg = article.load_bg(c['bg'])
    caption(bg,c,meta)
    if kind!='comparison':
        return cards(c,meta,bg)
    vertical = c.get('vertical',False)
    centers = [(1920,570),(1920,1450)] if vertical else [(1070,950),(2770,950)]
    side = 550 if vertical else 970
    font = ImageFont.truetype(article.body_font_path(),c.get('font_size',92))
    ink = article.caption_colors(bg)[1]
    layers = []
    if len(c['images'])!=2 or len(c['labels'])!=2:
        raise ValueError('Для сравнения нужны два фото и две подписи')
    for (x,y),name,label in zip(centers,c['images'],c['labels']):
        layer = Image.new('RGBA',bg.size)
        im = ImageOps.contain(photo(name,profile),(side,side),1)
        put(layer,im,(x,y),1)
        ImageDraw.Draw(layer).text((x,y+side//2+85),label,font=font,anchor='mm',fill=ink)
        bounds = ImageDraw.Draw(layer).textbbox((x,y+side//2+85),label,font=font,anchor='mm')
        if bounds[0]<0 or bounds[2]>W or (not vertical and bounds[0]<2020 and bounds[2]>1820):
            raise ValueError('Подпись не помещается, сократи или уменьши font_size')
        meta['boxes'].append(list(layer.getbbox()))
        layers.append(layer)
    def comparison(t):
        out = bg.copy()
        for i,layer in enumerate(layers):
            put(out,layer,(W/2,H/2),M.ease_out((t-.24*i)/M.CARD_FADE))
        if t>.45:
            vs = Image.new('RGBA',(420,200))
            ImageDraw.Draw(vs).text((210,100),'VS',font=font,fill=ink,anchor='mm')
            put(out,vs,(1920,1080),M.ease_out((t-.45)/.38))
        return out
    return comparison
