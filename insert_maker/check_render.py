"""Local QC of every frame plus full-size checks via scene metadata."""
import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def layout(meta):
    problems = []
    for l,t,r,b in meta.get('boxes',[]):
        if not (0<=l<r<=3840 and 0<=t<b<=2160):
            problems.append(f'За кадром: {l,t,r,b}')
        x,y,right,bottom = meta.get('pill') or [0,0,0,0]
        if l<right and r>x and t<bottom and b>y:
            problems.append('Проверь зазор до плашки')
    if meta.get('min_text_height',100)<32:
        problems.append('Проверь мелкий текст в 4K')
    if meta.get('ratio',1)<.9:
        problems.append('Перевод меньше 90% оригинала')
    events = meta.get('marks',[])
    for i,event in enumerate(events):
        for earlier in events[:i]:
            if event[2]==earlier[2]:
                problems.append('Повтор выделения '+str(event[2]))
    return problems


def sheet(pairs,path):
    pairs = list(pairs)
    w,h = (225,400) if pairs[0][1].height>pairs[0][1].width else (480,270)
    out = Image.new('RGB',(3*w,((len(pairs)+2)//3)*(h+24)),'#16161c')
    draw = ImageDraw.Draw(out)
    for i,(t,im) in enumerate(pairs):
        x,y = i%3*w,i//3*(h+24)
        if im.mode=='RGBA':
            canvas = Image.new('RGB',im.size,'#585663')
            canvas.paste(im,mask=im.getchannel('A'))
            im = canvas
        out.paste(im.resize((w,h),1),(x,y))
        draw.text((x+8,y+h+4),f'{t:.2f} s',fill='white',font_size=15)
    out.save(path,quality=92)


def check(path,meta):
    path = Path(path)
    v = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_streams','-of','json',str(path)]))['streams'][0]
    fps = float(Fraction(v['avg_frame_rate']))
    expected = meta.get('fps',30)
    duration = float(v['duration'])
    warnings = layout(meta)
    errors = []
    if [v['width'],v['height']]!=meta.get('size',[3840,2160]):
        errors.append('Разрешение')
    if abs(fps-expected)>.001:
        errors.append('FPS')
    alpha = meta.get('alpha',False)
    if alpha and (not v['pix_fmt'].startswith(('yuva','rgba','gbrap','argb')) or v['codec_name']!='prores'):
        errors.append('Ожидался ProRes с альфа-каналом')
    n = round(duration*fps)
    times = meta.get('times',[]) + [0,duration*.25,duration*.5,duration*.75,duration]
    targets = {min(n-1,max(0,round(t*fps))) for t in times}
    w,h = (216,384) if v['height']>v['width'] else (384,216)
    fmt = 'rgba' if alpha else 'rgb24'
    channels = 4 if alpha else 3
    cmd = ['ffmpeg','-v','error','-i',str(path),'-map','0:v:0','-vf',f'scale={w}:{h}:flags=area',
           '-fps_mode','passthrough','-pix_fmt',fmt,'-f','rawvideo','-']
    frames, spikes, blanks = [],[],[]
    prev, count = None,0
    differences = []
    samples = []
    amin,amax = 255,0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while data:=proc.stdout.read(w*h*channels):
            arr = np.frombuffer(data,np.uint8).reshape(h,w,channels)
            if meta.get('versioned'):
                samples.append(np.array(Image.fromarray(arr).resize((192,108),Image.Resampling.BOX)))
            if count in targets:
                frames.append((count/fps,Image.fromarray(arr)))
            if alpha:
                a = arr[:,:,3]
                amin,amax = min(amin,int(a.min())),max(amax,int(a.max()))
                if not a.any():
                    blanks.append(count)
            elif arr[::3,::3].std(axis=(0,1)).max()<2:
                blanks.append(count)
            if prev is not None:
                diff = np.abs(arr.astype('int16')-prev).mean()
                differences.append((count, diff, float(arr.mean())-float(prev.mean())))
            prev = arr
            count += 1
        if proc.wait():
            raise RuntimeError('Ошибка декодирования')
    for j,(index,delta,light) in enumerate(differences):
        before = differences[j-1][1] if j else 0
        after, following = differences[j+1][1:] if j+1<len(differences) else (0,0)
        smooth_intro = (index==1 and len(differences)>=3 and
                        .65 < following/(light or 1) < 1.15 and
                        .65 < differences[2][2]/(following or 1) < 1.15)
        if (delta>max(7,3*max(before,after)) or (abs(light)>18 and not smooth_intro)
                or (abs(light)>5 and light*following<0 and abs(following)>5)):
            spikes.append(round(index/fps,3))
    if alpha and (amin==255 or amax==0):
        errors.append('Нет прозрачности или видимого объекта')
    if count!=round(meta.get('duration',duration)*expected):
        errors.append('Число кадров')
    if abs(duration-meta.get('duration',duration))>.51/expected:
        errors.append('Длительность')
    if spikes:
        warnings.append(f'Проверь скачки, с: {spikes[:12]}')
    if len(blanks)>max(2,fps*.25):
        warnings.append(f'Пустые кадры: {len(blanks)}, первый на {blanks[0]/fps:.2f} с')
    sheet(frames,path.with_suffix('.qc.jpg'))
    if samples:
        np.savez_compressed(path.parent/'frames.npz',frames=np.stack(samples))
    result = dict(frames=count,duration=duration,fps=fps,size=[v['width'],v['height']],
                  codec=v['codec_name'],pixels=v['pix_fmt'],errors=errors,warnings=warnings)
    path.with_suffix('.qc.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(f'{count} кадров | {duration:g} с | {fps:g} fps | {v["width"]}×{v["height"]} | '+(' / '.join(errors+warnings) or 'QC OK'))
    return result


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('video',type=Path)
    p.add_argument('--duration',type=float)
    p.add_argument('--fps',type=int)
    p.add_argument('--alpha',action='store_true')
    p.add_argument('--short',action='store_true')
    args = p.parse_args()
    side = args.video.parent/'meta.json'
    meta = json.loads(side.read_text()) if side.exists() else {}
    if args.alpha: meta['alpha']=True
    if args.short: meta['size']=[2160,3840]
    if args.duration: meta['duration']=args.duration
    if args.fps: meta['fps']=args.fps
    raise SystemExit(int(bool(check(args.video,meta)['errors'])))
