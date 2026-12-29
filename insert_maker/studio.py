"""Small local commands for a new production, shot briefs, batches and revisions."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime
import json
import os
from pathlib import Path
import re
import traceback

from PIL import Image, ImageDraw, ImageChops

import archive
import make_insert as mi
from memory import ident, read, write, remember
from review import compare
from run_scene import main as run, ROOT
from scenes import KINDS

GUIDES = {
    'translate':'Фиолетовый проход, приглушение, замена построчно. Сверь шрифт и размер ≥90%.',
    'scroll_translate':'Собери страницу без дублей и курсора. Останови скролл до маркера и перевода.',
    'highlight':'Жёлтый 40%, один проход и удержание. Сверь единицу измерения.',
    'salary':'Строка должности и сумм за один проход. Сверь период и валюту.',
    'calculator':'Поля reveals по порядку реплик, итог marks после цифр. Сверь брутто и нетто.',
    'overlay':'Проверь на стоп-кадре ведущей. MOV с альфой и MP4. См. OVERLAYS.md.',
    'comparison':'Два объекта, VS в зазоре, подписи по центру. См. MOTION.md.',
    'ranking':'Шаги по репликам, проверь круги портретов. См. MOTION.md.',
    'slideshow':'Сначала покажи каждое фото, затем акцент. Проверь стыки и поля.',
    'book':'Копия scene с подготовленными страницами. Проверь оборот и карандаш. См. BOOKS.md.',
    'custom':'Отдельный сценарий под озвучку. См. MOTION.md и STYLE.md. Проверь check_render.py.'
}


def current():
    return (ROOT/'episodes/current.txt').read_text().strip()


def profile(key):
    return read(ROOT/'episodes'/(ident(key)+'.json'))


def create(key,title,background,activate):
    path = ROOT/'episodes'/(ident(key)+'.json')
    if path.exists():
        raise ValueError('Такой профиль уже существует')
    mi.set_format('long')
    base = mi.load_bg('grid-'+background)
    bg = mi.draw_pill(base,title)
    bounds = ImageChops.difference(base,bg).getbbox()
    if not bounds or bounds[2]>bg.width-100:
        raise ValueError('Нужна более короткая подпись выпуска')
    target = Path('../brand/backgrounds')/('pill_show_'+key+'.png')
    with target.open('xb') as fp:
        bg.save(fp,format='PNG')
    write(path,dict(title=title,bg=str(target),pill=bounds,characters={},assets={},fps=30))
    if activate:
        (ROOT/'episodes/current.txt').write_text(key+'\n')
    print(path)


def choose(text):
    if text in GUIDES:
        return text
    t = text.casefold()
    if re.search('перев[ео]|перевод',t) and not re.search('без перевод|не перев',t):
        return 'scroll_translate' if re.search('лист|скрол|прокрут',t) else 'translate'
    for pattern,name in [('оверлей|поверх|сбоку','overlay'),('книг|разворот','book'),
                         ('расч[её]т|калькулятор','calculator'),('фото.*лист|лист.*фото','slideshow'),
                         ('сравн| vs ','comparison'),('рейтинг','ranking'),
                         ('таблиц|строк.*(зарплат|зп|должност)','salary'),
                         ('выдел|ж[её]лт','highlight')]:
        if re.search(pattern,t):
            return name
    return 'custom'


def brief(text,key):
    kind = choose(text)
    data = profile(key)
    if not data:
        raise ValueError('Для нового выпуска сначала выполни studio.py new')
    duration = re.search(r'(\d+(?:[.,]\d+)?)\s*с(?:ек\w*)?\b',text)
    print(kind,key,data['title'],duration[0] if duration else 'тайминг по реплике',data['bg'])
    print(GUIDES[kind])
    if kind in KINDS:
        print('Пример структуры, замени выпуск и материалы:', 'presets/'+kind+'.json')
    if kind in ('translate','scroll_translate'):
        for path in ('../CLAUDE.md','README.md','../references/ARTICLES.md'):
            source = Path(path).read_text()
            print(path,source.split('<!-- brief -->')[1].strip())
    print('run_scene.py CONFIG → quick.jpg → --render. Проверь QC, при сомнении полный лист.')


def state(key):
    data = profile(key)
    if not data:
        raise ValueError('Нет профиля')
    print(key,data['title'],data['bg'],data.get('fps',30),'fps',', '.join(data.get('characters',{})))
    s = read(ROOT/'work/state'/(key+'.json'),{})
    if 'archive' in s:
        print('Архив',s['archive'])
    for tag in ('preview','render','approved'):
        name = s.get('last_'+tag)
        if name:
            row = s['scenes'][name]
            print(tag,row['type'],row[tag],row.get('note','')[:150])
    if s.get('last_render'):
        last = s['scenes'][s['last_render']]['render']
        diff = read(ROOT/last/'diff.json',{})
        print('Менялись поля:',', '.join(f['field'] for f in diff.get('changes',[])[:6]) or '—')


def batch(path,render):
    doc = read(path)
    dest = ROOT/'work/batches'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    dest.mkdir(parents=True)
    profiles,rows,thumbs = {},[],[]
    if not doc or not doc.get('scenes'):
        raise ValueError('Пустой пакет')
    for n,item in enumerate(doc['scenes'],1):
        row = {'number':n}
        log = dest/f'{n:03d}.log'
        with log.open('w') as stream,redirect_stdout(stream),redirect_stderr(stream):
            try:
                if 'config' in item:
                    args = [item['config']]
                else:
                    c = dict(item)
                    c.setdefault('name',path.stem+'-'+str(n))
                    if 'episode' in doc:
                        c.setdefault('episode',doc['episode'])
                    cfg = dest/f'{n:03d}.json'
                    write(cfg,c)
                    args = [str(cfg)]
                if 'name' in item:
                    args += ['--name',item['name']]
                if render:
                    args.append('--render')
                overrides = dict(item.get('set',{})) if 'config' in item else {}
                if 'config' in item and 'episode' in doc and read(Path(item['config'])).get('episode')!=doc['episode']:
                    overrides.setdefault('episode',doc['episode'])
                for k,v in overrides.items():
                    args += ['--set',k+'='+json.dumps(v)]
                version = run(args,profiles)
                meta = read(version/'meta.json')
                media = ('overlay.mov' if meta['alpha'] else 'video.mp4') if render else 'quick.jpg'
                row.update(file=str(version/media),scene=str(version/'scene.json'),warnings=[])
                if render:
                    row['warnings'] += read((version/media).with_suffix('.qc.json'))['warnings']
                else:
                    from check_render import layout
                    row['warnings'] += layout(meta)
                row['warnings'] += read(version/'diff.json',{}).get('warnings',[])
                if (version/'diff.jpg').exists():
                    row['diff'] = str(version/'diff.jpg')
                with Image.open(version/'quick.jpg') as im:
                    tiles = im.crop((0,im.height-222,360,im.height-19))
                    thumbs.append((n,tiles))
            except (Exception,SystemExit) as exc:
                row.update(error=str(exc)[:250],log=str(log))
                traceback.print_exc()
        rows.append(row)
        write(dest/'report.json',rows)
    if thumbs:
        sheet = Image.new('RGB',(720,226*((len(thumbs)+1)//2)),'#16161c')
        for i,(n,tile) in enumerate(thumbs):
            x,y = i%2*360,i//2*226
            sheet.paste(tile,(x,y))
            ImageDraw.Draw(sheet).text((x+6,y+205),f'#{n}',font_size=15)
        sheet.save(dest/'contact.jpg',quality=93)
    md = ['# Проверка вставок','']
    for row in rows:
        n = row['number']
        if 'error' in row:
            md.append(f"- [{n} · Ошибка]({n:03d}.log) {row['error']}")
        else:
            file = Path(row['file'])
            md.append(f"- [{n} · {file.parent.parent.name}](<{file}>) · [Кадры](<{file.parent/'quick.jpg'}>) "+' '.join(row['warnings']))
            if 'diff' in row:
                md[-1] += f" · [Изменения](<{row['diff']}>)"
    (dest/'report.md').write_text('\n'.join(md)+'\n')
    errors = sum('error' in r for r in rows)
    print(f'{len(rows)} сцен, ошибок {errors}, с предупреждениями {sum(bool(r.get("warnings")) for r in rows)}',dest/'report.md')
    if errors:
        raise SystemExit(1)


def main():
    os.chdir(ROOT)
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='command',required=True)
    q = sub.add_parser('new')
    q.add_argument('key')
    q.add_argument('title')
    q.add_argument('--color',choices=mi.BG_NAMES,required=True)
    q.add_argument('--activate',action='store_true')
    for op in ('state','brief'):
        q = sub.add_parser(op)
        q.add_argument('--episode')
        if op=='brief':
            q.add_argument('text')
    q = sub.add_parser('batch')
    q.add_argument('path',type=Path)
    q.add_argument('--render',action='store_true')
    q = sub.add_parser('diff')
    q.add_argument('old',type=Path)
    q.add_argument('new',type=Path)
    q.add_argument('--area',type=json.loads)
    sub.add_parser('index')
    q = sub.add_parser('search')
    q.add_argument('query')
    q.add_argument('--seconds',type=float)
    q.add_argument('--status')
    q.add_argument('--limit',type=int,default=6)
    q = sub.add_parser('label')
    q.add_argument('file',type=Path)
    q.add_argument('status',choices=['approved','obsolete','draft','reference','unknown'])
    q.add_argument('--note',default='')
    a = p.parse_args()
    if a.command=='new':
        create(a.key,a.title,a.color,a.activate)
    elif a.command=='state':
        state(ident(a.episode or current()))
    elif a.command=='brief':
        brief(a.text,a.episode or current())
    elif a.command=='index':
        archive.index()
    elif a.command=='search':
        archive.search(a.query,a.seconds,a.status,a.limit)
    elif a.command=='diff':
        report = compare(a.old,a.new,a.area)
        print(a.new/'diff.json',*report['warnings'])
    elif a.command=='label':
        f = a.file.resolve(strict=True)
        if not f.is_file() or ROOT/'work' not in f.parents:
            raise ValueError('Укажи файл внутри work')
        key = os.path.relpath(f,ROOT)
        labels = read(archive.LABELS,{})
        labels[key] = dict(status=a.status,note=a.note)
        write(archive.LABELS,labels)
        if a.status=='approved' and f.name in ('video.mp4','overlay.mov') and ROOT/'work/versions' in f.parents:
            remember(ROOT,f.parent,read(f.parent/'scene.json'),'approved',a.note)
        archive.index()
    elif a.command=='batch':
        batch(a.path,a.render)


if __name__=='__main__':
    main()
