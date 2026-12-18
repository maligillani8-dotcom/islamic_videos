# -*- coding: utf-8 -*-
"""
ٹک ٹاک آٹو اپلوڈر
- فولڈر سے اگلی نہ اپلوڈ ہوئی ویڈیو اٹھاتا ہے (قسط نمبر کی ترتیب سے)
- کیپشن خود بناتا ہے
- ایک بار چلانے پر ایک ویڈیو اپلوڈ کرتا ہے

پہلی بار:        python tiktok_uploader.py --login
ٹیسٹ (پوسٹ نہیں): python tiktok_uploader.py            (اگلی ویڈیو اور کیپشن دکھاتا ہے، TikTok نہیں کھولتا)
اصل پوسٹ:        python tiktok_uploader.py --post
"""
import os
import re
import sys
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# ---------------- ترتیبات ----------------
BASE = Path(__file__).parent
# ویڈیوز اس فولڈر میں رکھیں (ریپو کے اندر `videos/`)۔ کہیں اور رکھنی ہوں تو TIKTOK_VIDEO_DIR سیٹ کریں۔
VIDEO_DIR = Path(os.environ.get("TIKTOK_VIDEO_DIR") or BASE / "videos")
PROFILE_DIR = BASE / "tiktok_profile"      # لاگ اِن سیشن یہاں محفوظ رہے گا
LOG_FILE = BASE / "uploaded.json"          # اپلوڈ ہو چکی ویڈیوز کا ریکارڈ
CHECK_FILE = BASE / "needs_check.json"     # وہ ویڈیوز جن کی کامیابی کی تصدیق نہیں ہوئی (ہاتھ سے دیکھیں)
UPLOAD_URL = "https://www.tiktok.com/tiktokstudio/upload?lang=en"
EXTS = {".mp4", ".mov", ".mkv", ".webm"}

CAPTION_TEMPLATE = (
    "حضرت یوسف علیہ السلام کا واقعہ | قسط نمبر {n}\n"
    "مکمل واقعہ سننے کے لیے فالو کریں 🌙\n\n"
    "#islamicstories #hazratyousuf #qissaulanbiya "
    "#اسلامی_واقعات #قصص_الانبیاء #urdu #fyp"
)
# -----------------------------------------

DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
# نام میں یہ عدد قسط نہیں: 4K، 1080p، 720p، 60fps، سال وغیرہ
NOISE = re.compile(r"(?i)\b(?:\d+k|\d{3,4}p|\d+fps|(?:19|20)\d{2})\b")


def episode_number(name: str):
    """ترتیب: 'نمبر N' / 'قسط N' / 'episode N' / 'ep N' -> نام کے شروع کا عدد -> کوئی نہیں (ویڈیو چھوڑ دی جاتی ہے)۔"""
    name = name.translate(DIGITS)
    m = (re.search(r"(?:نمبر|قسط)\s*[:\-_]?\s*(\d+)", name)
         or re.search(r"(?i)\b(?:episode|ep|part)[\s._\-]*(\d+)", name))
    if m:
        return int(m.group(1))
    m = re.match(r"\s*(\d+)(?!\d*[kKpP])", NOISE.sub(" ", name))
    return int(m.group(1)) if m else None


def _load_list(path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def _save_list(path, items):
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def load_log():
    return _load_list(LOG_FILE)


def save_log(items):
    _save_list(LOG_FILE, items)


def next_video():
    if not VIDEO_DIR.is_dir():
        VIDEO_DIR.mkdir(parents=True, exist_ok=True)
        print(f"ویڈیو فولڈر نہیں تھا، بنا دیا گیا: {VIDEO_DIR}\nاپنی ویڈیوز اس میں رکھیں۔")
        return None, None
    done = set(load_log())
    pending = set(_load_list(CHECK_FILE))
    files = []
    for f in sorted(VIDEO_DIR.iterdir()):
        if f.suffix.lower() not in EXTS or f.name in done:
            continue
        if f.name in pending:
            print(f"چھوڑ دی (تصدیق باقی ہے، TikTok Studio میں دیکھیں): {f.name}")
            continue
        n = episode_number(f.stem)
        if n is None:
            print(f"چھوڑ دی (نام میں قسط نمبر نہیں ملا): {f.name}\n   مثال: قسط 3.mp4  یا  episode 3.mp4")
            continue
        files.append((n, f))
    files.sort(key=lambda x: x[0])
    if len({n for n, _ in files}) != len(files):
        print("خبردار: دو ویڈیوز کا قسط نمبر ایک ہی ہے، نام ٹھیک کر لیں۔")
    return files[0] if files else (None, None)


def login_mode():
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROFILE_DIR), headless=False, viewport={"width": 1280, "height": 800}
        )
        page = ctx.new_page()
        page.goto("https://www.tiktok.com/login")
        input("براؤزر میں لاگ اِن مکمل کر لیں، پھر یہاں Enter دبائیں... ")
        ctx.close()
    print("لاگ اِن سیشن محفوظ ہو گیا۔")


def upload(n, video: Path):
    caption = CAPTION_TEMPLATE.format(n=n)
    print(f"اپلوڈ شروع: قسط {n} -> {video.name}")

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROFILE_DIR), headless=False, viewport={"width": 1280, "height": 800}
        )
        page = ctx.new_page()
        page.goto(UPLOAD_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)

        if "login" in page.url:
            print("لاگ اِن نہیں ہے۔ پہلے  python tiktok_uploader.py --login  چلائیں۔")
            ctx.close()
            return False

        # ویڈیو فائل منتخب کریں
        page.wait_for_selector('input[type="file"]', state="attached", timeout=60000)
        page.set_input_files('input[type="file"]', str(video))

        # کیپشن لکھیں
        editor = page.locator('div[contenteditable="true"]').first
        editor.wait_for(timeout=90000)
        editor.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        for line in caption.split("\n"):
            page.keyboard.type(line, delay=25)
            page.keyboard.press("Enter")
            page.wait_for_timeout(300)
        page.keyboard.press("Escape")

        # ویڈیو کے مکمل اپلوڈ ہونے کا انتظار (زیادہ سے زیادہ 15 منٹ)
        post_btn = page.locator('button[data-e2e="post_video_button"]')
        post_btn.wait_for(timeout=60000)
        t0 = time.time()
        while time.time() - t0 < 900:
            if post_btn.is_enabled() and post_btn.get_attribute("aria-disabled") != "true":
                break
            page.wait_for_timeout(3000)
        else:
            print("اپلوڈ وقت پر مکمل نہیں ہوا۔")
            ctx.close()
            return False

        page.wait_for_timeout(2000)
        # بٹن دبانے سے پہلے درج کر لیں: تصدیق نہ ہوئی تو یہی ویڈیو دوبارہ پوسٹ نہ ہو
        _save_list(CHECK_FILE, _load_list(CHECK_FILE) + [video.name])
        post_btn.click()

        # اگر "Post now" کا ڈائیلاگ آئے
        try:
            page.get_by_role("button", name=re.compile("Post now", re.I)).click(timeout=8000)
        except PWTimeout:
            pass

        # کامیابی کی تصدیق
        ok = False
        try:
            page.wait_for_url(re.compile(r"tiktokstudio/(content|manage)"), timeout=90000)
            ok = True
        except PWTimeout:
            try:
                page.get_by_text(re.compile("uploaded|posted|Manage your posts", re.I)).first.wait_for(timeout=15000)
                ok = True
            except PWTimeout:
                pass

        ctx.close()
        if ok:
            _save_list(CHECK_FILE, [x for x in _load_list(CHECK_FILE) if x != video.name])
        return ok


def main():
    if "--login" in sys.argv:
        login_mode()
        return

    n, video = next_video()
    if not video:
        print("کوئی نئی ویڈیو نہیں ملی۔")
        return

    if "--post" not in sys.argv:
        print("ٹیسٹ (کچھ پوسٹ نہیں ہوا)۔ اگلی ویڈیو:")
        print(f"   قسط {n}  ->  {video.name}  ({video.stat().st_size / 1_048_576:.1f} MB)")
        print("   کیپشن:\n" + "\n".join("      " + ln for ln in CAPTION_TEMPLATE.format(n=n).split("\n")))
        print("\nاصل پوسٹ کے لیے:  python tiktok_uploader.py --post")
        return

    if upload(n, video):
        log = load_log()
        log.append(video.name)
        save_log(log)
        print(f"کامیاب: قسط {n} اپلوڈ ہو گئی۔")
    else:
        print("کامیابی کی تصدیق نہیں ہوئی۔ ویڈیو ممکن ہے پوسٹ ہو گئی ہو: TikTok Studio میں دیکھیں۔\n"
              f"دہرا پوسٹ روکنے کے لیے اسے {CHECK_FILE.name} میں رکھا گیا ہے؛ پوسٹ نہ ہوئی ہو تو وہاں سے نام ہٹا دیں۔")


if __name__ == "__main__":
    main()
