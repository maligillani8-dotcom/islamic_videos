# -*- coding: utf-8 -*-
"""16:9 ویڈیو کو 9:16 (1080x1920) میں بدلنے کا عام اوزار.

ترتیب (اوپر سے نیچے):  اوپر کی تصویر | ویڈیو (16:9) | اردو کیپشن کی پٹی | نیچے کی تصویر

استعمال:
  python make_vertical.py --video clip.mp4 --top top.jpg --bottom bottom.jpg --srt captions.srt --out out.mp4

* صرف وہ ویڈیو استعمال کریں جس کے حقوق/اجازت آپ کے پاس ہوں۔
* --srt اختیاری ہے (اردو کیپشن کی SRT فائل). نہ دیں تو کیپشن کی پٹی خالی (کالی) رہتی ہے.
* ffmpeg اور Pillow (libraqm کے ساتھ، اردو شکلوں کے لیے) درکار ہیں.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H = 1080, 1920
VIDEO_H = 608          # 1080 x 608 ~ 16:9
FPS = 30
BASE = Path(__file__).parent
DEFAULT_FONT = BASE / "fonts" / "Amiri-Regular.ttf"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg/ffprobe ناکام:\n" + r.stderr[-1500:])
    return r.stdout


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", str(path)]).strip())


def parse_srt(path):
    """[(start, end, text), ...] سیکنڈ میں."""
    txt = Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    out = []
    for block in re.split(r"\n\s*\n", txt.strip()):
        lines = block.split("\n")
        m = None
        for i, ln in enumerate(lines):
            m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", ln.strip())
            if m:
                g = [int(x) for x in m.groups()]
                s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                text = " ".join(x.strip() for x in lines[i + 1:] if x.strip())
                if text and e > s:
                    out.append((s, e, text))
                break
    return sorted(out)


def fit_image(path, w, h):
    """تصویر کو w x h میں بھرنا (کناروں سے کٹ کر، کھنچ کر نہیں)."""
    return ImageOps.fit(Image.open(path).convert("RGB"), (w, h), Image.Resampling.LANCZOS)


def height_for(path, w=W):
    iw, ih = Image.open(path).size
    return round(w * ih / iw / 2) * 2


def caption_png(text, cap_h, font_path, out):
    img = Image.new("RGB", (W, cap_h), (0, 0, 0))
    d = ImageDraw.Draw(img)
    for size in range(64, 27, -4):
        font = ImageFont.truetype(str(font_path), size)
        lines, cur = [], ""
        for w in text.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=font) <= W - 80 or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        lh = int(size * 1.6)
        if lh * len(lines) <= cap_h - 20:
            break
    y = (cap_h - lh * len(lines)) // 2
    for ln in lines:
        d.text((W // 2, y), ln, font=font, fill=(255, 255, 255), anchor="ma")
        y += lh
    img.save(out)


def main():
    ap = argparse.ArgumentParser(description="16:9 -> 9:16 (اوپر/نیچے تصویر + اردو کیپشن)")
    ap.add_argument("--video", required=True)
    ap.add_argument("--top", required=True, help="اوپر کی تصویر")
    ap.add_argument("--bottom", required=True, help="نیچے کی تصویر")
    ap.add_argument("--srt", help="اردو کیپشن (SRT)")
    ap.add_argument("--font", default=str(DEFAULT_FONT), help="اردو فونٹ (TTF)")
    ap.add_argument("--out", default="vertical.mp4")
    a = ap.parse_args()

    for p in (a.video, a.top, a.bottom, a.font) + ((a.srt,) if a.srt else ()):
        if not Path(p).exists():
            sys.exit(f"فائل نہیں ملی: {p}")

    top_h, bot_h = height_for(a.top), height_for(a.bottom)
    cap_h = H - top_h - VIDEO_H - bot_h
    if cap_h < 160:
        sys.exit(f"تصویریں بہت اونچی ہیں (کیپشن کے لیے صرف {cap_h}px بچتے ہیں)۔ چوڑی (افقی) تصویر استعمال کریں۔")
    dur = duration(a.video)
    print(f"ترتیب: اوپر {top_h} | ویڈیو {VIDEO_H} | کیپشن {cap_h} | نیچے {bot_h}  (کل {H})  دورانیہ {dur:.1f}s")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        fit_image(a.top, W, top_h).save(td / "top.png")
        fit_image(a.bottom, W, bot_h).save(td / "bottom.png")

        # کیپشن ٹریک: ہر کیپشن کی تصویر + خالی وقفے
        cues = parse_srt(a.srt) if a.srt else []
        Image.new("RGB", (W, cap_h), (0, 0, 0)).save(td / "blank.png")
        lines, t = [], 0.0
        for i, (s, e, text) in enumerate(cues):
            s, e = max(s, t), min(e, dur)
            if e <= s:
                continue
            if s > t:
                lines += ["file 'blank.png'", f"duration {s - t:.3f}"]
            caption_png(text, cap_h, a.font, td / f"c{i}.png")
            lines += [f"file 'c{i}.png'", f"duration {e - s:.3f}"]
            t = e
        lines += ["file 'blank.png'", f"duration {max(dur - t, 0.1):.3f}", "file 'blank.png'"]
        (td / "caps.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

        fg = (f"[0:v]scale={W}:{VIDEO_H}:force_original_aspect_ratio=decrease,"
              f"pad={W}:{VIDEO_H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={FPS},format=yuv420p[v];"
              f"[1:v]fps={FPS},format=yuv420p[t];[2:v]fps={FPS},format=yuv420p[b];"
              f"[3:v]fps={FPS},format=yuv420p[c];"
              f"[t][v][c][b]vstack=inputs=4[out]")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", a.video,
               "-loop", "1", "-i", str(td / "top.png"), "-loop", "1", "-i", str(td / "bottom.png"),
               "-f", "concat", "-safe", "0", "-i", str(td / "caps.txt"),
               "-filter_complex", fg, "-map", "[out]", "-map", "0:a?", "-t", f"{dur:.3f}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", a.out]
        run(cmd)
    print(f"تیار: {a.out}")


if __name__ == "__main__":
    main()
