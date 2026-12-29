"""Open the supplied Twilight cover and reveal the cited PDF page."""
import argparse
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "insert_maker"))
from motion import ease, ease_out

HERE = Path(__file__).resolve().parent / "scene"
W, H = 3840, 2160
FPS, DURATION = 30, 12.8
PAGE_W, PAGE_H = 930, 1520
COVER_W, COVER_H = 963, 1560
COVER_TURN = (0.78, 2.58)
PAGE_TURN = (2.88, 4.03)
ZOOM_START, ZOOM_END = 4.38, 6.90
MARK_START, MARK_END = 6.99, 8.22
DIM_START, DIM_END = 7.25, 8.22
TRANSLATE_START, TRANSLATE_END = 8.66, 10.08
SOURCE_Y = 185 * 4
PAPER = (251, 243, 226)
GRAPHITE = (69, 62, 55)
FINAL = (900, 1440, 2.62, 0, 0)


def phase(t, start, end):
    return ease((t - start) / (end - start))


def load(name):
    return Image.open(HERE / name).convert("RGB")


def page_paper(size, left=False):
    w, h = size
    x = np.linspace(0, 1, w, dtype=np.float32)
    y = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    gutter = 1 - x if left else x
    tone = 1 - 0.24 * np.exp(-gutter * 39) - 0.035 * np.exp(-gutter * 5)
    color = np.array(PAPER, dtype=np.float32)
    rng = np.random.default_rng(268 if left else 914)
    grain = rng.normal(0, 0.0048, (h, w)).astype(np.float32)
    shade = (tone[None, :] - 0.024 * y ** 2 + grain)[:, :, None]
    return Image.fromarray(np.uint8(np.clip(shade * color, 0, 255)))


def corners(start, end, height, z):
    return [(start, -height / 2, z), (end, -height / 2, z),
            (end, height / 2, z), (start, height / 2, z)]


def project(points, camera):
    cx, cy, scale, yaw, tilt = camera
    result = []
    for x, y, z in points:
        u = x * math.cos(yaw) - y * math.sin(yaw)
        v = x * math.sin(yaw) + y * math.cos(yaw)
        d = 3800 / (3800 - v * math.sin(tilt) - z * math.cos(tilt))
        result.append((cx + u * d * scale,
                       cy + (v * math.cos(tilt) - z * math.sin(tilt)) * d * scale))
    return result


def surface(out, texture, quad):
    box = (max(0, math.floor(min(x for x, _ in quad))),
           max(0, math.floor(min(y for _, y in quad))),
           min(W, math.ceil(max(x for x, _ in quad))),
           min(H, math.ceil(max(y for _, y in quad))))
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    w, h = texture.size
    rows, values = [], []
    for (x, y), (u, v) in zip(quad, [(0, 0), (w, 0), (w, h), (0, h)]):
        x, y = x - box[0], y - box[1]
        rows.extend(((x, y, 1, 0, 0, 0, -u * x, -u * y),
                     (0, 0, 0, x, y, 1, -v * x, -v * y)))
        values.extend((u, v))
    matrix = np.asarray(rows)
    if abs(np.linalg.det(matrix)) < 1e-4:
        return
    piece = texture.transform((box[2] - box[0], box[3] - box[1]),
                              Image.Transform.PERSPECTIVE, np.linalg.solve(matrix, values),
                              Image.Resampling.BICUBIC)
    out.paste(piece, box[:2], piece)


def shadow(out, quads, scale, opacity):
    step = 8
    mask = Image.new("L", (W // step, H // step))
    pen = ImageDraw.Draw(mask)
    for quad in quads:
        pen.polygon([(x / step, (y + 30 * scale) / step) for x, y in quad],
                    fill=round(125 * opacity))
    mask = mask.filter(ImageFilter.GaussianBlur(4.8 * scale)).resize((W, H), Image.Resampling.BILINEAR)
    out.paste((54, 40, 30), (0, 0), mask)


def raised_corners(width, height, position, z):
    theta = math.pi * position
    tip = width * math.cos(theta)
    rise = width * math.sin(theta)
    pts = corners(0, tip, height, z)
    for index in (1, 2):
        x, y, base = pts[index]
        pts[index] = (x, y, base + rise)
    return pts


def leaf(out, face, back, width, height, position, z, camera):
    pts = raised_corners(width, height, position, z)
    quad = project(pts, camera)
    (x, y), (u, v), _, (a, b) = quad
    forward = (u - x) * (b - y) > (v - y) * (a - x)
    surface(out, face if forward else back, quad if forward else [quad[i] for i in (1, 0, 3, 2)])


def turn_progress(t, interval):
    start, end = interval
    progress = min(1, max(0, (t - start) / (end - start)))
    return progress * progress * (3 - 2 * progress)


def curl_page(out, face, back, progress, z, camera):
    theta = math.pi * progress
    bend = 0.69 * math.sin(theta)
    if bend < 0.02:
        leaf(out, face, back, PAGE_W, PAGE_H, progress, z, camera)
        return
    start = theta - bend / 2
    divisions = 6
    edges = []
    for i in range(divisions + 1):
        rotation = start + bend * i / divisions
        x = PAGE_W * (math.sin(rotation) - math.sin(start)) / bend
        height = z + PAGE_W * (math.cos(start) - math.cos(rotation)) / bend
        edges.append(((x, -PAGE_H / 2, height), (x, PAGE_H / 2, height)))

    _, _, _, yaw, tilt = camera
    strips = []
    for i in range(divisions):
        left, right = edges[i:i + 2]
        points = (left[0], right[0], right[1], left[1])
        depth = sum((x * math.sin(yaw) + y * math.cos(yaw)) * math.sin(tilt)
                    + height * math.cos(tilt) for x, y, height in points) / 4
        strips.append((depth, i, project(points, camera)))
    for _, i, quad in sorted(strips):
        (x0, y0), (x1, y1), _, (x3, y3) = quad
        is_front = (x1 - x0) * (y3 - y0) - (y1 - y0) * (x3 - x0) > 0
        texture = face if is_front else back
        column = i if is_front else divisions - i - 1
        first = round(column * texture.width / divisions)
        last = round((column + 1) * texture.width / divisions)
        strip = texture.crop((first, 0, last, texture.height))
        surface(out, strip, quad if is_front else [quad[j] for j in (1, 0, 3, 2)])


def pencil_mask(size, rows, field):
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    rng = np.random.default_rng(1508)
    for row in rows:
        start, end, baseline = row["start"] - 3, row[field] + 4, row["baseline"]
        samples = np.linspace(0, 1, max(6, round((end - start) / 11)))
        base = baseline + 17
        points = []
        widths = []
        for fraction in samples:
            wave = 1.4 * math.sin(fraction * math.tau * 1.5 + start) + 0.8 * math.sin(fraction * 21)
            x = start + (end - start) * fraction
            y = base + 1.5 * fraction + wave + rng.uniform(-0.55, 0.55)
            pressure = math.sin(math.pi * fraction) ** 0.28
            points.append((x, y))
            widths.append(1.0 + 2.5 * pressure + rng.uniform(0, 0.9))
        top = [(x, y - width / 2) for (x, y), width in zip(points, widths)]
        bottom = [(x, y + width / 2) for (x, y), width in zip(points, widths)]
        draw.polygon(top + list(reversed(bottom)), fill=218)
        draw.line([(x + 1, y + 1.9) for x, y in points[1:-1]], fill=150, width=1)
    grain = rng.uniform(0.62, 1.0, (size[1], size[0]))
    return Image.fromarray(np.uint8(np.asarray(mask) * grain)).filter(ImageFilter.GaussianBlur(0.32))


def quote_frames(paper):
    original = load("type_quote_orig.png")
    russian = load("type_quote_ru.png")
    rows = json.loads((HERE / "type_quote_rows.json").read_text())
    box = (0, SOURCE_Y, original.width, SOURCE_Y + original.height)
    paper = paper.crop(box)
    faded = Image.blend(original.filter(ImageFilter.GaussianBlur(1.25)),
                        Image.new("RGB", original.size, "white"), 0.65)
    keep = Image.new("L", original.size)
    keep_draw = ImageDraw.Draw(keep)
    for row in rows:
        keep_draw.rectangle((row["start"] - 4, row["baseline"] - 49,
                             max(row["english_end"], row["russian_end"]) + 5, row["baseline"] + 18), fill=255)
    keep = keep.filter(ImageFilter.GaussianBlur(1.5))
    quiet = Image.composite(original, faded, keep)
    translated = Image.composite(russian, faded, keep)
    english_marks = pencil_mask(original.size, rows, "english_end")
    russian_marks = pencil_mask(original.size, rows, "russian_end")
    graphite = Image.new("RGB", original.size, GRAPHITE)
    settled_translation = Image.composite(graphite, translated, russian_marks)
    xs = np.arange(original.width, dtype=np.float32)

    def sweep(progress, feather, top, bottom):
        mask = np.zeros((original.height, original.width), np.uint8)
        spans = [(row["start"] - 6, max(row["english_end"], row["russian_end"]) + 8, row["baseline"]) for row in rows]
        distance = progress * sum(right - left + feather for left, right, _ in spans)
        for left, right, baseline in spans:
            front = left + distance - feather / 2
            row_mask = np.clip((front - xs) / feather + 0.5, 0, 1)
            row_mask *= (xs >= left) & (xs < right)
            stripe = mask[baseline + top:baseline + bottom]
            np.maximum(stripe, np.round(row_mask * 255).astype(np.uint8), out=stripe)
            distance -= right - left + feather
        return Image.fromarray(mask)

    @lru_cache(maxsize=5)
    def quote(dim, highlight, replace):
        panel = Image.blend(original, quiet, dim)
        if highlight:
            revealed_marks = ImageChops.multiply(english_marks, sweep(highlight, 12, 10, 25))
            panel = Image.composite(graphite, panel, revealed_marks)
        if replace >= 1:
            panel = settled_translation
        elif replace:
            panel = Image.composite(settled_translation, panel, sweep(replace, 22, -49, 25))
        return ImageChops.multiply(panel, paper)

    return quote, box


def make_frame():
    bg = load("twilight_beige.png")
    cover = load("twilight_cover.png").resize((COVER_W, COVER_H), Image.Resampling.LANCZOS).convert("RGBA")
    back = Image.new("RGBA", cover.size, (34, 27, 27, 255))
    binding = Image.new("RGBA", (23, COVER_H), (55, 39, 36, 255))
    right_scan = load("book_type_08.png")
    left_scan = load("book_type_07.png")
    paper_right = page_paper(right_scan.size)
    paper_left = page_paper(left_scan.size, left=True)

    def print_page(scan, paper, fade=0, blur=0):
        ink = scan.filter(ImageFilter.GaussianBlur(blur)) if blur else scan
        if fade:
            ink = Image.blend(ink, Image.new("RGB", scan.size, "white"), fade)
        return ImageChops.multiply(ink, paper).convert("RGBA")

    left_page = print_page(left_scan, paper_left)
    right_page = print_page(right_scan, paper_right)
    first_left = print_page(load("book_type_05.png"), paper_left)
    second_right = print_page(load("book_type_06.png"), paper_right)
    cover_inside = back.copy()
    page_size = (PAGE_W, PAGE_H)
    cover_inside.paste(first_left.resize(page_size, Image.Resampling.LANCZOS),
                       (COVER_W - PAGE_W, (COVER_H - PAGE_H) // 2))
    final_left = print_page(left_scan, paper_left, 0.78, 2.6)
    final_right = print_page(right_scan, paper_right, 0.84, 2.2)
    quote, quote_box = quote_frames(paper_right)
    trim = 36
    clip = (trim, 0, quote_box[2] - trim, quote_box[3] - quote_box[1])
    final_right.paste(quote(0, 0, 0).crop(clip), (trim, SOURCE_Y))
    paper_edges = Image.new("RGBA", (20, 64), (207, 186, 148, 255))
    edge_pen = ImageDraw.Draw(paper_edges)
    for y in (4, 9, 17, 25, 30, 40, 43, 54, 60):
        edge_pen.line((0, y, 20, y), fill=(176, 151, 119, 255), width=1)
    edge_pen.line((0, 0, 20, 0), fill=(245, 228, 193, 255), width=3)
    y_edge = paper_edges.transpose(Image.Transpose.ROTATE_90)
    title = bg.crop((279, 151, 663, 261)).convert("RGBA")
    title_mask = Image.new("L", title.size)
    ImageDraw.Draw(title_mask).rounded_rectangle((1, 1, 381, 109), radius=54, fill=255)
    title.putalpha(title_mask)

    def draw_book(camera, opened, turned, close, opacity=1):
        out = bg.copy()
        right_foot = project(corners(0, COVER_W, COVER_H, -56), camera)
        moving_foot = project(raised_corners(COVER_W, COVER_H, opened, 0), camera)
        shadow(out, [right_foot, moving_foot], camera[2], opacity)
        surface(out, back, right_foot)
        block_bottom = corners(6, PAGE_W, PAGE_H, -46)
        block_top = corners(6, PAGE_W, PAGE_H, 0)
        surface(out, paper_edges, project([block_top[i] for i in (3, 2)] +
                                          [block_bottom[i] for i in (2, 3)], camera))
        surface(out, y_edge, project([block_top[1], block_bottom[1],
                                      block_bottom[2], block_top[2]], camera))
        right = second_right if turned == 0 else right_page
        if close:
            right = Image.blend(right_page, final_right, close)
        surface(out, right, project(corners(0, PAGE_W, PAGE_H, 0), camera))
        leaf(out, cover, cover_inside, COVER_W, COVER_H, opened, 14 * (1 - opened), camera)
        if turned >= 1:
            left = Image.blend(left_page, final_left, close) if close else left_page
            surface(out, left, project(corners(-PAGE_W, 0, PAGE_H, 0), camera))
        elif turned > 0:
            curl_page(out, second_right, left_page, turned, 3 * math.sin(math.pi * turned), camera)
        if opened >= 1:
            surface(out, binding, project(corners(-4, 4, COVER_H, 1), camera))
        if opacity < 1:
            out = Image.blend(bg, out, opacity)
        return out

    final_book = draw_book(FINAL, 1, 1, 1)
    ql, qt, qr, qb = quote_box
    ql, qr = ql + trim, qr - trim
    def quote_x(px):
        return round(FINAL[0] + px / right_scan.width * PAGE_W * FINAL[2])

    def quote_y(px):
        return round(FINAL[1] + (px / right_scan.height - 0.5) * PAGE_H * FINAL[2])

    q_pos = (quote_x(ql), quote_y(qt))
    q_size = (quote_x(qr) - q_pos[0], quote_y(qb) - q_pos[1])

    @lru_cache(maxsize=5)
    def close_frame(dim, mark, replace):
        out = final_book.copy()
        out.paste(quote(dim, mark, replace).crop(clip).resize(q_size, Image.Resampling.LANCZOS), q_pos)
        out.paste(title, (279, 151), title)
        return out

    def frame(t):
        if t >= ZOOM_END:
            return close_frame(round(phase(t, DIM_START, DIM_END), 4),
                               round(phase(t, MARK_START, MARK_END), 4),
                               round(phase(t, TRANSLATE_START, TRANSLATE_END), 4))

        enter = ease_out(t / 0.41)
        opened = turn_progress(t, COVER_TURN)
        turned = turn_progress(t, PAGE_TURN)
        progress = min(1, max(0, (t - ZOOM_START) / (ZOOM_END - ZOOM_START)))
        push = progress ** 3 * (10 - 15 * progress + 6 * progress ** 2)
        wide = (1730, 1220, 0.90, math.radians(-5), math.radians(18))
        camera = tuple(start + (end - start) * push for start, end in zip(wide, FINAL))
        out = draw_book(camera, opened, turned, push, enter)
        out.paste(title, (279, 151), title)
        return out

    return frame


def main():
    parser = argparse.ArgumentParser()
    global HERE, SOURCE_Y, FINAL
    parser.add_argument("--scene", type=Path, default=HERE)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    HERE = args.scene.resolve()
    top = json.loads((HERE / "focus.json").read_text())["top"]
    cx, cy, scale, yaw, tilt = FINAL
    FINAL = (cx, cy - (top - SOURCE_Y) * PAGE_H * scale / 2404, scale, yaw, tilt)
    SOURCE_Y = top
    frame = make_frame()
    if args.preview:
        times = (0.5, 1.22, 1.68, 2.24, 2.88, 3.65, 4.0, 4.61, 5.72, 6.55, 7.65, 10.5)
        sheet = Image.new("RGB", (1440, 1080))
        for i, t in enumerate(times):
            tile = frame(t).resize((480, 270), Image.Resampling.LANCZOS)
            sheet.paste(tile, ((i % 3) * 480, (i // 3) * 270))
        sheet.save(HERE / "book_contact.jpg", quality=91)
        frame(10.5).resize((1280, 720), Image.Resampling.LANCZOS).save(HERE / "book_final.jpg", quality=95)
        return

    output = HERE / "rendered.mp4"
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
               "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p",
               "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
               "-preset", "fast", "-crf", "15", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for index in range(round(DURATION * FPS)):
            if index / FPS <= TRANSLATE_END + 1 / FPS:
                pixels = frame(index / FPS).tobytes()
            encoder.stdin.write(pixels)
            if index % 60 == 0:
                print(f"{index}/{round(DURATION * FPS)}", flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("Не удалось закодировать вставку.")


if __name__ == "__main__":
    main()
