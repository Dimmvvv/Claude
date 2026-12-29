"""Local index. Read source files as text only. Never execute an archived script."""
from concurrent.futures import ThreadPoolExecutor
import re
import subprocess
from pathlib import Path

from memory import read, write

ROOT = Path(__file__).resolve().parent
INDEX = ROOT/'work/local/index.json'
LABELS = ROOT/'work/local/labels.json'
ALIASES = {
    'porsche':'порше машина элис', 'alice':'элис', 'bella':'белла', 'jacob':'джейкоб',
    'edward':'эдвард', 'forks':'форкс', 'twilight':'сумерки', 'emily':'эмили в париже',
    'salary':'таблица зарплата', 'tax':'налог расчёт', 'calculator':'расчёт налог зарплата',
    'book':'книга разворот', 'overlay':'оверлей сбоку', 'translate':'перевод статья',
    'highlight':'выделение маркер', 'scroll':'прокрутка скролл', 'comparison':'сравнение',
    'ranking':'рейтинг', 'slideshow':'фотографии', 'chart':'график', 'map':'карта',
}


def duration(path):
    try:
        return round(float(subprocess.check_output(['ffprobe','-v','error','-show_entries',
            'format=duration','-of','csv=p=0',str(path)],stderr=subprocess.DEVNULL,timeout=12)),3)
    except (ValueError,subprocess.SubprocessError):
        return None


def index(silent=False):
    previous = read(INDEX,{})
    catalog = {str((ROOT/v).resolve()):(k,t,script,config)
               for k,t,v,script,config,_ in read(ROOT/'catalog.json',[])}
    states = {}
    for f in (ROOT/'work/state').glob('*.json'):
        for scene in read(f)['scenes'].values():
            if 'approved' in scene:
                states[scene['approved']] = scene.get('note','')
    labels = read(LABELS,{})
    paths = [p for p in (ROOT/'work').rglob('*') if p.suffix.lower() in
             ('.py','.sh','.mp4','.mov') and p.is_file() and not p.is_symlink()]
    paths += list(ROOT.glob('make_*.py'))+list((ROOT/'presets').glob('*.json'))
    paths += [Path(p) for p in catalog if ROOT/'work' not in Path(p).parents and Path(p).is_file()]
    import os
    def describe(p):
        key = os.path.relpath(p,ROOT)
        rev = [p.stat().st_size,p.stat().st_mtime_ns]
        row = previous.get(key,{})
        video = p.suffix.lower() in ('.mp4','.mov')
        seconds = row.get('seconds') if row.get('rev')==rev else None
        if video and seconds is None:
            seconds = duration(p)
        config = p if p.suffix=='.json' else p.parent/'scene.json'
        c = read(config,{}) if config.is_file() else {}
        tags = [key,c.get('episode',''),c.get('type',''),c.get('source','')]
        if re.match(r'work/em(ily)?\d',key):
            tags.append('emily')
        if p.suffix in ('.py','.sh'):
            src = p.read_text(errors='ignore')[:100000]
            tags += re.findall(r"""(?:--source\s+|(?:SOURCE|source)\s*=\s*)["']([^"']{2,140})""",src)
        cat = catalog.get(str(p.resolve()))
        status = 'reference' if cat else 'unknown'
        if cat:
            tags.extend(cat)
        if p.name=='approved.mp4' and 'twilight-book' in key:
            status='approved'
        parent = os.path.dirname(key)
        if parent in states and video and p.name in ('video.mp4','overlay.mov'):
            status='approved'
            tags.append(states[parent])
        label = labels.get(key,{})
        status = label.get('status',status)
        tags.append(label.get('note',''))
        raw = ' '.join(tags).casefold()
        extra = [v for k,v in ALIASES.items() if k in raw]
        return key,dict(rev=rev,seconds=seconds,status=status,text=' '.join([raw,*extra]),
                        links=cat[2:] if cat else [])
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = dict(pool.map(describe,paths))
    write(INDEX,rows)
    if not silent:
        print(f'{len(rows)} записей, видео с длительностью {sum(v["seconds"] is not None for v in rows.values())}')
    return rows


def search(query,seconds=None,status=None,limit=6):
    # Discover new renders without reopening scripts and images during every edit.
    rows = index(silent=True)
    terms = query.casefold().split()
    hits = []
    for key,r in rows.items():
        if seconds is not None and (r['seconds'] is None or abs(r['seconds']-seconds)>.05):
            continue
        if (status and r['status']!=status) or r['status']=='obsolete' and status is None:
            continue
        if not all(word in r['text'] for word in terms):
            continue
        hits.append((key,r))
    hits.sort(key=lambda pair: (['approved','reference','unknown','draft','obsolete'].index(pair[1]['status']),
                              -pair[1]['rev'][1]))
    for key,r in hits[:limit]:
        print(r['status'],r['seconds'] or '-',key,*r['links'])
    if not hits:
        print('Нет совпадений. Обнови индекс или сократи запрос.')
