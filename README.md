# TikTok Auto Uploader

فولڈر سے ویڈیوز قسط نمبر کی ترتیب سے ٹک ٹاک پر خود بخود اپلوڈ کرنے والی Python اسکرپٹ (Playwright)۔

## سیٹ اپ
```
pip install -r requirements.txt
playwright install chromium
```
`tiktok_uploader.py` میں `CAPTION_TEMPLATE` اپنی مرضی سے بدلیں۔
ویڈیوز `videos/` فولڈر میں رکھیں (نام میں قسط نمبر ہو، مثلاً `قسط 1.mp4`)۔ کسی اور فولڈر سے لینی ہوں تو
`TIKTOK_VIDEO_DIR` سیٹ کریں۔

## استعمال
پہلی بار لاگ اِن:
```
python tiktok_uploader.py --login
```
ٹیسٹ (کچھ پوسٹ نہیں ہوتا، صرف اگلی ویڈیو اور کیپشن دکھاتا ہے):
```
python tiktok_uploader.py
```
اصل پوسٹ (ایک بار میں ایک ویڈیو):
```
python tiktok_uploader.py --post
```
روزانہ چلانے کے لیے Windows Task Scheduler میں `--post` کے ساتھ چلائیں۔

## نوٹ
- `tiktok_profile/` میں آپ کا لاگ اِن سیشن ہوتا ہے، اسے GitHub پر کبھی نہ ڈالیں (`.gitignore` میں شامل ہے)
- اگر پوسٹ کی تصدیق نہ ہو تو ویڈیو `needs_check.json` میں رکھی جاتی ہے تاکہ دوبارہ پوسٹ نہ ہو؛ TikTok Studio میں دیکھ کر فیصلہ کریں۔۔
- صرف وہی ویڈیوز اپلوڈ کریں جن کے حقوق آپ کے پاس ہوں۔
