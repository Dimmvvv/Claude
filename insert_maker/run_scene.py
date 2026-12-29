"""Render a versioned scene from JSON with no rewriting of previous edits."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess

from PIL import Image

from check_render import check, layout, sheet
from scenes import ROOT, KINDS, build
from local_ocr import resolve
from memory import remember, ident
from review import compact, compare, movie_frame, has_movie


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def render(frame,meta,dest):
    alpha = meta['alpha']
    fps = meta['fps']
    out = dest/('overlay.mov' if alpha else 'video.mp4')
    encoder = (['-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-alpha_bits','16'] if alpha
               else ['-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart'])
    cmd = ['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgba' if alpha else 'rgb24',
           '-s','3840x2160','-r',str(fps),'-i','-','-an',*encoder,str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        hold = meta.get('hold',meta['duration'])
        data = None
        for i in range(round(meta['duration']*fps)):
            if data is not None and i/fps>hold+1/fps:
                proc.stdin.write(data)
                continue
            im = frame(i/fps)
            if im.size!=(3840,2160) or im.mode!=('RGBA' if alpha else 'RGB'):
                raise ValueError((im.size,im.mode))
            data = im.tobytes()
            proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Ошибка FFmpeg')
    if check(out,meta)['errors']:
        raise SystemExit('Проверь отчёт QC')
    if alpha:
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color=c=0x585663:s=1280x720:r={fps}',
                        '-i',str(out),'-filter_complex',
                        '[1:v]scale=1280:720,format=yuva444p[fg];[0:v][fg]overlay=shortest=1,format=yuv420p',
                        '-c:v','libx264',str(dest/'preview.mp4')],check=True)
    return out


def main(argv=None, profiles=None):
    p = argparse.ArgumentParser()
    p.add_argument('config',type=Path)
    p.add_argument('--render',action='store_true')
    p.add_argument('--set',action='append',default=[],metavar='KEY=JSON')
    p.add_argument('--name')
    p.add_argument('--compare',type=Path,help='Папка предыдущей версии')
    p.add_argument('--area',type=json.loads,help='Ожидаемые зоны правки [[x,y,r,b]] в 4K')
    args = p.parse_args(argv)
    base = args.compare.resolve() if args.compare else None
    path = args.config.resolve()
    os.chdir(ROOT)
    c = json.loads(path.read_text())
    for item in args.set:
        key,val = item.split('=',1)
        obj = c
        parts = key.split('.')
        for part in parts[:-1]:
            obj = obj[int(part) if isinstance(obj,list) else part]
        obj[int(parts[-1]) if isinstance(obj,list) else parts[-1]] = json.loads(val)
    if c['type'] not in KINDS or c['duration']<=0:
        p.error('Проверь type и duration')
    name = args.name or c.get('name',path.stem)
    if not name or name in ('.','..') or Path(name).name!=name:
        p.error('Имя должно быть без пути')
    c['name'] = name
    if any(v.startswith('episode=') for v in args.set):
        c.pop('bg',None)
        c.pop('scene',None)
    if 'episode' not in c:
        c['episode'] = (ROOT/'episodes'/'current.txt').read_text().strip()
    epid = ident(c['episode'])
    profiles = {} if profiles is None else profiles
    if epid not in profiles:
        profiles[epid] = json.loads((ROOT/'episodes'/(epid+'.json')).read_text())
    profile = profiles[epid]
    snapshot = path.with_name('episode.json')
    if path.name=='scene.json' and snapshot.exists() and not any(v.startswith('episode=') for v in args.set):
        profile = json.loads(snapshot.read_text())
    if path.name=='scene.json' and snapshot.exists() and base is None:
        if has_movie(path.parent) or (not args.render and (path.parent/'final.png').exists()):
            base = path.parent
        elif (path.parent/'baseline.txt').exists() and (args.render or not (path.parent/'final.png').exists()):
            base = Path((path.parent/'baseline.txt').read_text())
    proofs = resolve(c)
    c.setdefault('fps',profile.get('fps',30))
    c.setdefault('bg',profile['bg'])
    if c['type']=='book':
        if 'scene' not in c:
            c['scene'] = profile['book']
    if c['fps']<=0 or round(c['fps']*c['duration'])<1:
        p.error('Проверь fps')
    meta = dict(versioned=True,proofs=proofs,alpha=c['type']=='overlay',pill=profile.get('pill') if c['type'] not in ('overlay','book') and c['bg']==profile['bg'] else None,
                marks=c.get('marks',[]),boxes=[],times=[.25,.8],duration=c['duration'],fps=c['fps'])
    frame = build(copy.deepcopy(c),profile,meta)
    if c['type'] not in ('ranking','book'):
        meta['hold'] = max([1.1,*meta['times']])
        if c['type'] in ('translate','scroll_translate'):
            meta['hold'] = max(meta['hold'],meta['times'][2]+1.1)
    problems = layout(meta)
    if problems:
        print('; '.join(problems))
        if args.render and any('Повтор' in s or 'За кадром' in s for s in problems):
            raise SystemExit('Исправь границы или дубли')
    parent = ROOT/'work'/'versions'/name
    parent.mkdir(exist_ok=True,parents=True)
    i = 1
    while (dest:=parent/f'v{i:03d}').exists():
        i += 1
    dest.mkdir()
    save(dest/'scene.json',c)
    save(dest/'meta.json',meta)
    save(dest/'episode.json',profile)
    if args.area is None and path.name=='scene.json' and (path.parent/'area.json').is_file():
        args.area = json.loads((path.parent/'area.json').read_text())
    if args.area:
        save(dest/'area.json',args.area)
    if base and has_movie(base):
        (dest/'baseline.txt').write_text(str(base))
    elif base and (base/'baseline.txt').exists():
        (dest/'baseline.txt').write_text((base/'baseline.txt').read_text())
    if args.render:
        video = render(frame,meta,dest)
        compact(dest,meta,lambda t: movie_frame(video,round(t*c['fps'])/c['fps']))
    else:
        end = c['duration']-1/c['fps']
        times = sorted({round(min(end,max(0,t)),4) for t in meta['times']+[end,c['duration']/2]})
        pairs = []
        for t in times:
            im = frame(t)
            pairs.append((t,im.resize((480,270),1)))
        im.save(dest/'final.png')
        sheet(pairs,dest/'preview.jpg')
        compact(dest,meta,frame)
    if base and (args.render or not has_movie(base)):
        report = compare(base,dest,args.area)
        print('Δ',', '.join(i['field'] for i in report['changes']) or '—',*report['warnings'])
    remember(ROOT,dest,c,'render' if args.render else 'preview')
    print(video if args.render else dest/'quick.jpg')
    return dest


if __name__=='__main__':
    main()
