# -*- coding: utf-8 -*-
"""
ٹک ٹاک آٹو اپلوڈر
- فولڈر سے اگلی نہ اپلوڈ ہوئی ویڈیو اٹھاتا ہے (قسط نمبر کی ترتیب سے)
- کیپشن خود بناتا ہے
- ایک بار چلانے پر ایک ویڈیو اپلوڈ کرتا ہے

پہلی بار:   python tiktok_uploader.py --login
روزانہ:     python tiktok_uploader.py
"""
import re
import sys
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# ---------------- ترتیبات ----------------
VIDEO_DIR = Path(r"C:\Users\hp\Videos\4K Video Downloader+")
BASE = Path(__file__).parent
PROFILE_DIR = BASE / "tiktok_profile"      # لاگ اِن سیشن یہاں محفوظ رہے گا
LOG_FILE = BASE / "uploaded.json"          # اپلوڈ ہو چکی ویڈیوز کا ریکارڈ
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


def episode_number(name: str):
    name = name.translate(DIGITS)
    m = re.search(r"نمبر\s*(\d+)", name) or re.search(r"(\d+)", name)
    return int(m.group(1)) if m else None


def load_log():
    if LOG_FILE.exists():
        return json.loads(LOG_FILE.read_text(encoding="utf-8"))
    return []


def save_log(items):
    LOG_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def next_video():
    done = set(load_log())
    files = []
    for f in VIDEO_DIR.iterdir():
        if f.suffix.lower() in EXTS and f.name not in done:
            n = episode_number(f.stem)
            if n is not None:
                files.append((n, f))
    files.sort(key=lambda x: x[0])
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
        return ok


def main():
    if "--login" in sys.argv:
        login_mode()
        return

    n, video = next_video()
    if not video:
        print("کوئی نئی ویڈیو نہیں ملی۔")
        return

    if upload(n, video):
        log = load_log()
        log.append(video.name)
        save_log(log)
        print(f"کامیاب: قسط {n} اپلوڈ ہو گئی۔")
    else:
        print("اپلوڈ کامیاب نہیں ہوا۔ ریکارڈ میں درج نہیں کیا گیا، اگلی بار دوبارہ کوشش ہو گی۔")


if __name__ == "__main__":
    main()
