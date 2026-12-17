# TikTok Auto Uploader

فولڈر سے ویڈیوز قسط نمبر کی ترتیب سے ٹک ٹاک پر خود بخود اپلوڈ کرنے والی Python اسکرپٹ (Playwright)۔

## سیٹ اپ
```
pip install -r requirements.txt
playwright install chromium
```
`tiktok_uploader.py` میں `VIDEO_DIR` اور `CAPTION_TEMPLATE` اپنی مرضی سے بدلیں۔

## استعمال
پہلی بار لاگ اِن:
```
python tiktok_uploader.py --login
```
اپلوڈ (ایک بار میں ایک ویڈیو):
```
python tiktok_uploader.py
```
روزانہ چلانے کے لیے Windows Task Scheduler استعمال کریں۔

## نوٹ
- `tiktok_profile/` میں آپ کا لاگ اِن سیشن ہوتا ہے، اسے GitHub پر کبھی نہ ڈالیں (`.gitignore` میں شامل ہے)۔
- صرف وہی ویڈیوز اپلوڈ کریں جن کے حقوق آپ کے پاس ہوں۔
