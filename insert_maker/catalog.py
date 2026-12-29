"""Build a local reference gallery from selected finished clips. No network."""
import html
import json
import os
from pathlib import Path
from PIL import Image
import subprocess

ROOT = Path(__file__).resolve().parent
DEST = ROOT/'work'/'catalog'


def main():
    DEST.mkdir(exist_ok=True,parents=True)
    rows = json.loads((ROOT/'catalog.json').read_text())
    cards = []
    thumbs = []
    for key,title,video,script,recipe,stamp in rows:
        media = ROOT/video
        thumb = DEST/(key+'.jpg')
        if not media.exists():
            print('Нет локального ролика:',media)
            continue
        if not thumb.exists() or thumb.stat().st_mtime < media.stat().st_mtime:
            subprocess.run(['ffmpeg','-v','error','-y','-ss',str(stamp),'-i',str(media),
                            '-frames:v','1','-vf','scale=640:-2','-q:v','2',str(thumb)],check=True)
        if not thumb.exists():
            raise ValueError(video)
        thumbs.append(thumb)
        links = []
        for label,f in [('Видео',video),('Скрипт',script),('Настройки',recipe)]:
            if not (ROOT/f).is_file():
                raise FileNotFoundError(f)
            links.append(f'<a href="{html.escape(os.path.relpath(ROOT/f,DEST))}">{label}</a>')
        cards.append(f'<article><a href="{os.path.relpath(media,DEST)}"><img src="{thumb.name}" alt="{html.escape(title)}"></a><h2>{html.escape(title)}</h2><nav>{" ".join(links)}</nav></article>')
    page = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Монтаж · Каталог вставок</title>
<style>
body{background:#17171c;color:#faf8f7;margin:4vw;font:16px system-ui}
main{display:grid;gap:38px 22px;grid-template-columns:repeat(auto-fit,minmax(min(335px,100%),1fr))}
h1{font-size:clamp(28px,4vw,56px);letter-spacing:-.05em;margin-bottom:10px}
h2{font-size:19px;letter-spacing:-.02em;margin:10px 0}
img{width:100%;border-radius:9px}a{color:#d3bdfb;margin-right:14px;text-underline-offset:4px}
p{color:#c5c4ca;max-width:760px;line-height:1.5;margin:0 0 36px}
</style><h1>Каталог вставок</h1>
<p>Кадры из готовых выпусков. Настройки ведут к адаптированному примеру JSON или к исходному коду архивной сцены. Для старых сцен могут понадобиться исходники из папки загрузок.</p><main>"""
    (DEST/'index.html').write_text(page+''.join(cards)+'</main></html>')
    if thumbs:
        out = Image.new('RGB',(1080,203*((len(thumbs)+2)//3)),'#17171c')
        for i,thumb in enumerate(thumbs):
            with Image.open(thumb) as im:
                out.paste(im.resize((360,203),1),(i%3*360,i//3*203))
        out.save(DEST/'contact.jpg',quality=90)
    print(len(cards),DEST/'index.html')


if __name__=='__main__':
    main()
