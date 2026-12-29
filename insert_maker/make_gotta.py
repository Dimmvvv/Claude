#!/usr/bin/env python3
"""
Лист-список трат (картинка с пустыми строками) на фоне вставок: лист шлёпается, рядом поляроиды семьи,
в строки «от руки» вписываются пункты, внизу листа — итог с «ударом».

    python3 make_gotta.py scene.json [--preview]

scene.json: "sheet": {"img", "w", "at", "rot", "t", "lines": [y1, y2, ...] (базовые линии на картинке),
                      "x0": начало текста на картинке, "x1": конец строки},
            "items": [{"text", "line": 0, "t"}], "total": {"text", "line", "t", "pulse"},
            "cards": [{img, crop, caption, at, w, rot, t}], "note": {"text", "at", "t"} (подпись под карточками).
"""
import json, math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_levels as ml  # noqa: E402
import make_collage as mc  # noqa: E402
import make_taxcredit as mt  # noqa: E402
import make_polaroids as mp  # noqa: E402
import motion as M  # noqa: E402

W, H, FPS = 3840, 2160, 30
INK = (24, 30, 70)
RUB_FONT = None


def hand_font(size):
    return mp.caption_font(size)                       # Gilroy Medium Italic (бренд), иначе Inter Italic


def build(cfg, bg):
    sh = cfg["sheet"]
    src = Image.open(sh["img"]).convert("RGB")
    K = 3                                              # рисуем текст на увеличенном листе — чётче
    base = src.resize((src.width * K, src.height * K), Image.LANCZOS)
    lines = sh["lines"]; x0, x1 = sh["x0"], sh["x1"]
    gap = (lines[1] - lines[0])
    f_item = hand_font(int(gap * 0.56 * K))
    totc = cfg["total"]
    f_tot = mp._st_font(int(gap * 0.66 * K), True)
    f_tot_l = mp._st_font(int(gap * 0.66 * K), False)

    def sprite(text, font_fn, col):
        fs = [font_fn(ch) for ch in text]
        w = int(sum(f.getlength(ch) for f, ch in zip(fs, text))) + 20
        hh = int(gap * 1.4 * K)
        im = Image.new("RGBA", (w, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 6
        for f, ch in zip(fs, text):
            if ch == "₽" and RUB_FONT is not None:
                # знак рубля из той же антиквы: буква «Р» + перекладина через ножку
                rf = RUB_FONT; bb = rf.getbbox("Р", anchor="ls"); cap = -bb[1]
                x += cap * 0.1                                   # место под перекладину слева
                d.text((x, hh * 0.72), "Р", font=rf, fill=col + (255,), anchor="ls")
                stem = rf.getbbox("Р", anchor="ls")[0]
                th = max(2, round(cap * 0.085)); yb = hh * 0.72 - cap * 0.26
                d.rectangle([x + stem - cap * 0.16, yb - th / 2, x + stem + cap * 0.42, yb + th / 2], fill=col + (255,))
                x += rf.getlength("Р"); continue
            d.text((x, hh * 0.72), ch, font=f, fill=col + (255,), anchor="ls"); x += f.getlength(ch)
        return im

    items = [(it, sprite(it["text"], lambda ch: f_item, INK)) for it in cfg["items"]]
    f_sym = ImageFont.truetype(mp.mi.body_font_path(), int(gap * 0.62 * K))   # ≈ — нет в Playfair
    global RUB_FONT
    RUB_FONT = f_tot
    if totc.get("font") == "hand":                       # итог тем же шрифтом, что и пункты (есть ₽)
        RUB_FONT = None
        f_h = hand_font(int(gap * 0.66 * K))
        tot_sp = sprite(totc["text"], lambda ch: f_h, (178, 18, 22))
    else:
        tot_sp = sprite(totc["text"], lambda ch: f_sym if ch == "≈" else (f_tot if mp.mi.is_cyr(ch) else f_tot_l), (178, 18, 22))
    k = sh["w"] / src.width
    cards = []
    for i, cs in enumerate(cfg["cards"]):
        c, card, _ = mt.polaroid(cs, 5 + 4 * i, lights=False)
        cards.append((cs, card, mt.soft_shadow(card)))
    sheet_sh = mt.soft_shadow(Image.new("RGBA", (sh["w"], round(src.height * k)), (255, 255, 255, 255)))
    note = cfg.get("note")
    note_sp = ml.text_sprite(note["text"], lambda sz, ch: ml.body_font(sz), note.get("size", 80), ml.CREAM) if note else None
    _cache = {}

    def sheet_at(t):
        key = tuple(round(min(1.0, max(0.0, (t - it["t"]) / it.get("dur", 0.55))), 2) for it, _ in items) + \
              (round(min(1.0, max(0.0, (t - totc["t"]) / totc.get("dur", 0.6))), 2),)
        if key not in _cache:
            im = base.copy().convert("RGBA")
            for (it, sp), q in zip(items, key[:-1]):
                if q <= 0:
                    continue
                wq = max(1, int(sp.width * q))                      # «пишется» слева направо
                y = (lines[it["line"]] - gap * 0.08) * K
                im.alpha_composite(sp.crop((0, 0, wq, sp.height)), (int(x0 * K), int(y - sp.height * 0.72)))
            q = key[-1]
            if q > 0:
                sp = tot_sp
                if sp.width > (x1 - x0) * K:
                    s = (x1 - x0) * K / sp.width; sp = sp.resize((int(sp.width * s), int(sp.height * s)), Image.LANCZOS)
                wq = max(1, int(sp.width * q))
                y = (lines[totc["line"]] - gap * 0.08) * K
                im.alpha_composite(sp.crop((0, 0, wq, sp.height)), (int(x0 * K), int(y - sp.height * 0.72)))
            im = im.resize((sh["w"], round(src.height * k)), Image.LANCZOS)
            if len(_cache) > 40:
                _cache.clear()
            _cache[key] = im
        return _cache[key]

    def frame(t):
        out = bg.copy()
        # лист
        u = t - sh["t"]
        if u >= 0:
            p = M.pop(u, M.STICKER_POP, M.OVERSHOOT_SMALL)
            s = 1 + M.LEVEL_SLAP * (1 - p)
            pu = t - totc.get("pulse", 99)
            if 0 < pu < 0.45:
                s *= 1 + 0.04 * math.sin(math.pi * pu / 0.45)
            ang = sh.get("rot", 0) - 6 * (1 - M.ease_out(u / M.STICKER_TURN)) + 0.5 * math.sin(2 * math.pi * u / M.FACE_SWAY_PERIOD)
            mt.place(out, sheet_at(t), sheet_sh, sh["at"][0], sh["at"][1], s, ang, M.ease_out(u / M.APPEAR),
                     1 - M.ease_out(u / M.STICKER_LAND))
        # поляроиды семьи
        for cs, card, shd in cards:
            u = t - cs["t"]
            if u < 0:
                continue
            p = M.pop(u, M.STICKER_POP, M.OVERSHOOT_SMALL)
            s = M.WIN_FROM + (1 - M.WIN_FROM) * p
            ang = cs.get("rot", 0) + (10 if cs.get("rot", 0) < 0 else -10) * (1 - M.ease_out(u / M.STICKER_TURN))
            ang += M.FACE_SWAY * 0.8 * math.sin(2 * math.pi * u / M.FACE_SWAY_PERIOD + cs["at"][0])
            mt.place(out, card, shd, cs["at"][0], cs["at"][1], s, ang, M.ease_out(u / M.APPEAR), 1 - M.ease_out(u / M.STICKER_LAND))
        if note_sp is not None and t > note["t"]:
            u = t - note["t"]; q = M.pop(u, M.WORD_IN, M.OVERSHOOT_SMALL)
            im = ml.fade(note_sp, M.ease_out(u / 0.25))
            out.paste(im, (round(note["at"][0] - im.width / 2), round(note["at"][1] - im.height / 2 + 30 * (1 - q))), im)
        return out

    return frame


_F = None


def _init(cfg):
    global _F
    _F = build(cfg, mc.scene_bg(cfg))


def _render(t):
    return _F(t).tobytes()


def main():
    cfg = json.load(open(sys.argv[1], encoding="utf-8"))
    T = cfg["duration"]
    stem = os.path.splitext(cfg["out"])[0]
    if "--preview" in sys.argv:
        frame = build(cfg, mc.scene_bg(cfg))
        for i, t in enumerate(cfg.get("preview_at") or [1.0, 3.0, T - 0.05]):
            p = f"{stem}_preview_{i}.png"; frame(t).resize((W // 2, H // 2), Image.LANCZOS).save(p)
            print("->", p, f"t={t:.2f}")
        return
    n = int(round(T * FPS))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", cfg["out"]], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(4, initializer=_init, initargs=(cfg,)) as pool:
        for buf in pool.imap(_render, [k / FPS for k in range(n)], chunksize=4):
            ff.stdin.write(buf)
    ff.stdin.close(); ff.wait()
    print(f"{n}/{n} -> {cfg['out']}")


if __name__ == "__main__":
    main()
