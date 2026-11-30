<h1 align="center">Smart-Screen</h1>

<p align="center"><a href="https://hits.sh/github.com/Plus98ir/Smart-Screen/"><img src="https://hits.sh/github.com/Plus98ir/Smart-Screen.svg?style=for-the-badge&label=views&color=2563eb" alt="Views"></a> <a href="https://corenetbase.com/#support"><img src="https://img.shields.io/badge/support-buy%20me%20a%20coffee-e11d2a?style=for-the-badge&logo=buymeacoffee&logoColor=white" alt="Support"></a> <a href="https://github.com/Plus98ir/Smart-Screen/releases/latest"><img src="https://img.shields.io/github/release-date/Plus98ir/Smart-Screen?style=for-the-badge&label=latest%20build&color=8b7cf6" alt="Latest build"></a> <a href="https://github.com/Plus98ir/Smart-Screen/releases/latest/download/Smart-Screen-Setup.exe"><img src="https://img.shields.io/github/downloads/Plus98ir/Smart-Screen/total?style=for-the-badge&label=downloads&color=2ea44f" alt="Downloads"></a></p>

<div align="center">

[<img src="https://flagcdn.com/w40/us.png" width="20" alt=""> &nbsp;**English**](README.md) &nbsp;&nbsp;|&nbsp;&nbsp; [<img src="https://flagcdn.com/w40/ir.png" width="20" alt=""> &nbsp;**فارسی**](README.fa.md)

</div>

<details>
<summary><b>☕ Support · حمایت</b> — USDT (TRC20) / TRX</summary>
<br>
<p align="center"><img src="https://raw.githubusercontent.com/Plus98ir/.github/main/tron-qr.png" width="200" alt="TRON address QR"></p>

```
TA53aFyGNfSAcrCaJi9QmA9x5W47nPJcf7
```

> [!WARNING]
> **TRON network only.** Sending from ERC20 / BEP20 will lose the funds.<br>
> **فقط شبکه‌ی TRON.** ارسال از ERC20 یا BEP20 پول را از بین می‌برد.

</details>

<div dir="rtl">

<div align="center">

**جایگزین مدرن برنامهٔ «UsbMonitor» برای نمایشگرهای ۳٫۵ اینچی USB مانیتورینگ سیستم (Turing Smart Screen نسخهٔ rev A و مشابه‌ها).**

<a href="https://github.com/Plus98ir/Smart-Screen/releases/latest/download/Smart-Screen-Setup.exe"><b>⬇ دانلود Smart-Screen v1.0 build 6</b></a> (نصب‌کنندهٔ ویندوز، ۳۰ مگابایت) · [وب‌سایت](https://corenetbase.com/Smart-Screen/)

<img src="docs/screenshots/carbon-landscape.png" alt="Smart-Screen با تم Carbon" width="100%">

</div>

## با چه نمایشگرهایی کار می‌کند؟

Smart-Screen با **پروتکل سریال rev A** (USB CDC، سرعت 115200) با نمایشگر صحبت می‌کند و مخصوص این مدل‌هاست:

| نمایشگر | اندازه / رزولوشن | چطور بشناسیم |
|---|---|---|
| **Turing Smart Screen 3.5"** (اصلی، rev A) | ۳٫۵ اینچ، 320×480 | شناسهٔ USB در Device Manager: `VID_1A86 & PID_5722` |
| **نمایشگرهای IPS سه‌ونیم اینچی «UsbMonitor» / «UsbPCMonitor»** (مدل‌های علی‌اکسپرس و آمازون، معمولاً با نام «3.5 inch IPS USB-C computer monitor / AIDA64 sub-screen») | ۳٫۵ اینچ، 320×480 | همراهش برنامهٔ **UsbMonitor.exe** آمده؛ شمارهٔ سریال USB: `USB35INCHIPSV2` |

هر دو خودکار پیدا می‌شوند (با شناسهٔ USB یا شمارهٔ سریال). اگر نمایشگر شما روی پورت COM دیگری بود، در **Settings → Screen port** دستی انتخابش کنید.

**پشتیبانی نمی‌شود (پروتکل متفاوت):** Turing مدل‌های ۲٫۱، ۵ و ۸٫۸ اینچ (rev C)، XuanFang سه‌ونیم اینچ (rev B)، Kipye و WeAct (rev D). برای این‌ها از [turing-smart-screen-python](https://github.com/mathoudebine/turing-smart-screen-python) استفاده کنید.

**کامپیوتر:** ویندوز ۱۰ یا ۱۱ (۶۴ بیتی). با نصب‌کننده به پایتون نیازی نیست (پایتون 3.10 به بالا فقط برای «اجرا از سورس» لازم است).

> اول برنامهٔ سازنده یعنی **UsbMonitor.exe** را ببندید. پورت COM نمایشگر فقط دست یک برنامه می‌تواند باشد؛ نصب‌کننده پیشنهاد می‌دهد اجرای خودکارش را خاموش کند.

## امکانات

- **۴ صفحه** که خودکار عوض می‌شوند یا ثابت می‌مانند:
  - **System**: گیج CPU / GPU / RAM، دما، فرکانس، توان، نمودار بار، شبکه و پینگ
  - **Network**: نمودار دانلود / آپلود، وضعیت VPN، IP عمومی و کشور، تأخیر HTTP به چند مقصد (و سرور خودتان، اختیاری)، ترافیک از زمان روشن شدن
  - **Storage**: همهٔ درایوها با نوار پرشدگی، سرعت خواندن / نوشتن دیسک، پرمصرف‌ترین برنامه‌ها، مدت روشن بودن
  - **Clock**: ساعت بزرگ، تاریخ میلادی و **شمسی**، آب‌وهوا با پیش‌بینی ۳ روزه
- **۸ تم**: HUD (قاب علمی‌تخیلی با گیج‌های حلقه‌ای، هر معیار یک رنگ)، Pulse (داشبورد یک‌تکه با گیج کمانی و نمودارهای کوچک)، Midnight، Neon (درخشان)، Ember، Frost (روشن)، Aurora و Carbon (پس‌زمینهٔ بافت‌دار که سایهٔ تصویر قبلی / سوختگی LCD را می‌پوشاند)
- **افقی و عمودی**، به‌علاوهٔ **چرخش ۱۸۰ درجه** و **آینه** (افقی / عمودی) برای نمایشگری که وارونه نصب شده یا از پشت شیشه دیده می‌شود
- **افکت عوض شدن صفحه** هنگام تغییر صفحه یا تم: Fade، Fade + dissolve، Wipe (پایین / بالا / راست / چپ)، Curtain، Iris، Diagonal، Blinds، Checkerboard، Spiral، Dissolve یا Random (پایین‌تر را ببینید)
- **اندازهٔ متن**: معمولی، بزرگ، خیلی بزرگ؛ عددها به‌جای بیرون زدن کوچک می‌شوند
- **روشنایی** و **کم‌نور شدن در شب** (بازهٔ ساعت)
- **سریع**: هر ثانیه یک فریم می‌کشد و فقط بخش‌های تغییرکرده را می‌فرستد، به‌علاوهٔ بازکشی کامل هر ۶۰ ثانیه (یا منوی آیکون ← Full redraw now) تا چیزی جا نماند
- **آیکون کنار ساعت ویندوز** برای همه‌چیز (تم، صفحه، چرخش، روشنایی، خاموش کردن نمایشگر، ری‌استارت) و **پنجرهٔ تنظیمات با پیش‌نمایش زنده**: تا Apply نزنید چیزی روی نمایشگر نمی‌رود
- **دمای واقعی** با LibreHardwareMonitor (CPU و کارت گرافیک) و `nvidia-smi` به‌عنوان پشتیبان برای کارت‌های NVIDIA
- **پینگ درست با VPN**: تأخیر به‌صورت رفت‌وبرگشت HTTP روی اتصال باز اندازه گرفته می‌شود تا VPNهای حالت TUN (v2rayN، sing-box، Clash و…) پینگ ۱ میلی‌ثانیه‌ای الکی نشان ندهند
- **آب‌وهوای مطمئن**: اگر جست‌وجوی شهر Open-Meteo روی شبکهٔ شما باز نشود، شهر از Photon / Nominatim پیدا می‌شود
- **پاک کردن سایهٔ تصویر**: چرخهٔ آرام رنگ با روشنایی کامل که به محو شدن تصویر ماندگار LCD کمک می‌کند
- **اجرا همراه ویندوز** (تسک زمان‌بندی‌شده با دسترسی ادمین که برای دمای CPU لازم است)، بدون پنجرهٔ UAC

## تصاویر

هر ۴ صفحه برای هر تم (خود برنامه با داده‌های نمونه کشیده است):

| تم | افقی (480×320) |
|---|---|
| HUD | <img src="docs/screenshots/hud-landscape.png" width="100%"> |
| Pulse | <img src="docs/screenshots/pulse-landscape.png" width="100%"> |
| Carbon | <img src="docs/screenshots/carbon-landscape.png" width="100%"> |
| Aurora | <img src="docs/screenshots/aurora-landscape.png" width="100%"> |
| Midnight | <img src="docs/screenshots/midnight-landscape.png" width="100%"> |
| Neon | <img src="docs/screenshots/neon-landscape.png" width="100%"> |
| Ember | <img src="docs/screenshots/ember-landscape.png" width="100%"> |
| Frost | <img src="docs/screenshots/frost-landscape.png" width="100%"> |

عمودی (320×480):

<img src="docs/screenshots/neon-portrait.png" width="100%">

### افکت عوض شدن صفحه

<img src="docs/screenshots/effects.gif" alt="افکت‌ها: fade، iris، spiral، dissolve، curtain، blinds، diagonal" width="100%">

از منوی آیکون ← **Page effect** یا **Settings → Display → Page effect** انتخاب کنید (پیش‌فرض: **Fade**). افکت وقتی اجرا می‌شود که صفحه یا تم عوض شود؛ به‌روزرسانی معمولی هر ثانیه همچنان سریع می‌ماند.

| افکت | چه می‌بینید |
|---|---|
| Fade | نور پس‌زمینه تا سیاه کم می‌شود، صفحهٔ جدید در تاریکی کشیده می‌شود و بعد آرام روشن می‌شود (کشیده شدن اصلاً دیده نمی‌شود) |
| Fade + dissolve | کم‌نور می‌شود، صفحهٔ جدید تکه‌تکه با ترتیب تصادفی ظاهر می‌شود، بعد روشنایی کامل |
| Wipe down / up / right / left | صفحهٔ جدید از یک لبه وارد می‌شود |
| Curtain | مثل پرده از وسط به دو طرف باز می‌شود |
| Iris | از مرکز به بیرون باز می‌شود |
| Diagonal | مورب، از گوشهٔ بالا چپ تا پایین راست |
| Blinds | مثل کرکره، همهٔ تیغه‌ها با هم |
| Checkerboard | اول خانه‌های «سفید» شطرنج، بعد «سیاه»‌ها |
| Spiral | مارپیچ از لبه‌ها به مرکز |
| Dissolve | تکه‌ها با ترتیب تصادفی |
| Random | هر بار یک افکت متفاوت |
| None | بازکشی ساده از بالا به پایین |

جهت‌ها با Flip 180° و Mirror هماهنگ‌اند؛ یعنی «Wipe down» از دید شما واقعاً از بالای نمایشگر شروع می‌شود.

**چرا چرخش / زوم / اسلاید نیست؟** این نمایشگر چیپ گرافیکی ندارد: همهٔ پیکسل‌ها از USB فرستاده می‌شوند و یک فریم کامل حدود یک ثانیه طول می‌کشد، در حالی که انیمیشن نرم ۲۵ تا ۳۰ فریم کامل در ثانیه لازم دارد. برای همین افکت‌ها از ترتیب ارسال فریم جدید و از نور پس‌زمینه (یک دستور ۶ بایتی) ساخته شده‌اند و هیچ زمان اضافه‌ای نمی‌گیرند.

پنجرهٔ تنظیمات با پیش‌نمایش زنده:

<img src="docs/screenshots/settings.png" width="100%">

## نصب

### دانلود (پیشنهادی)

<p align="center"><a href="https://github.com/Plus98ir/Smart-Screen/releases/latest/download/Smart-Screen-Setup.exe"><b>⬇ دانلود Smart-Screen v1.0 build 6</b></a><br>(نصب‌کننده، ۳۰ مگابایت، ویندوز ۱۰ / ۱۱ ۶۴ بیتی، بدون نیاز به پایتون)</p>

۱. نمایشگر را وصل کنید و **`Smart-Screen-Setup.exe`** را اجرا کنید. چون فایل امضای دیجیتال ندارد، ممکن است ویندوز بنویسد «Windows protected your PC»: روی **More info ← Run anyway** بزنید.

۲. اجازهٔ ادمین بدهید و مراحل را بروید جلو. نصب‌کننده:
   - در `C:\Program Files\Smart-Screen` نصب می‌کند
   - برنامه را هنگام ورود به ویندوز اجرا می‌کند، **بدون پنجرهٔ UAC** (تسک زمان‌بندی‌شده با دسترسی ادمین که برای دمای CPU لازم است)
   - درایور **PawnIO** را (اگر نصب نباشد) برای دمای CPU نصب می‌کند
   - UsbMonitor را می‌بندد و اجرای خودکارش را خاموش می‌کند (هر دو با هم نمی‌توانند از نمایشگر استفاده کنند)
   - به منوی Start این‌ها را اضافه می‌کند: **Smart-Screen**، **Smart-Screen Settings**، **Stop Smart-Screen**

۳. آیکون کنار ساعت ویندوز ظاهر می‌شود. راست‌کلیک ← **Settings…** برای انتخاب تم، جهت، صفحه‌ها، شهر آب‌وهوا و بقیه.

تنظیمات و گزارش در `%LOCALAPPDATA%\Smart-Screen` هستند (`config.yaml` و `smartscreen.log`) و با به‌روزرسانی یا حذف برنامه می‌مانند.
**به‌روزرسانی خودکار است:** برنامه‌ی نصب‌شده هر ۶ ساعت GitHub را چک می‌کند، نسخه‌ی جدید را دانلود می‌کند، SHA-256 آن را بررسی می‌کند و بی‌صدا نصبش می‌کند (صفحه چند ثانیه خاموش می‌شود؛ تنظیمات می‌مانند). در منوی آیکون ← **Updates** (Automatic / Ask first / Off) یا **Settings → Updates** قابل تغییر است. اگر دانلود از GitHub با اتصال مستقیم بسته باشد، از برنامه‌ی پروکسی محلی (v2rayN، Hiddify، NekoRay، Clash) یا پروکسی HTTP تنظیم‌شده در Settings → Updates استفاده می‌کند. اجرای دستی `Smart-Screen-Setup.exe` جدیدتر روی قبلی هم کار می‌کند. **حذف:** در ویندوز **Settings ← Apps ← Installed apps ← Smart-Screen**.

### اجرا از سورس (پیشرفته)

۱. **دانلود**: دکمهٔ سبز **Code** ← **Download ZIP**، بعد آن را در یک پوشهٔ دائمی باز کنید (مثلاً `Documents\Smart-Screen`).

۲. نمایشگر را وصل کنید و اگر **UsbMonitor.exe** باز است، ببندیدش.

۳. روی **`install.bat`** دوبار کلیک کنید و اجازهٔ ادمین بدهید. این کارها را انجام می‌دهد:
   - UsbMonitor را می‌بندد و پیشنهاد می‌دهد اجرای خودکارش خاموش شود
   - پایتون را پیدا یا نصب می‌کند، `.venv` می‌سازد و پکیج‌ها را نصب می‌کند (فایل‌های آفلاین برای پایتون 3.14 همراه است؛ نسخه‌های دیگر از PyPI دانلود می‌شوند)
   - درایور **PawnIO** را که LibreHardwareMonitor برای دمای CPU لازم دارد نصب می‌کند
   - تسک **«Smart-Screen»** را می‌سازد (اجرا هنگام ورود به ویندوز، با دسترسی ادمین) و برنامه را اجرا می‌کند

| فایل | کارش |
|---|---|
| `install.bat` | نصب یا به‌روزرسانی (اجرای دوباره مشکلی ندارد) |
| `start.bat` / `stop.bat` | اجرا / توقف برنامه در پس‌زمینه |
| `run-console.bat` | اجرا در پنجرهٔ کنسول برای دیدن خطاها |
| `uninstall.bat` | حذف تسک زمان‌بندی‌شده (فایل‌ها می‌مانند) |

در حالت اجرا از سورس، تنظیمات در `config.yaml` کنار `main.py` و گزارش در `smartscreen.log` ذخیره می‌شود.

## رفع مشکل

| مشکل | راه‌حل |
|---|---|
| در منوی آیکون «Screen not found» می‌بینید | UsbMonitor.exe را ببندید، کابل USB را جدا و وصل کنید، یا پورت COM را در Settings → Screen port انتخاب کنید |
| دمای CPU خالی است | برنامه باید با دسترسی ادمین اجرا شود (از منوی Start گزینهٔ **Smart-Screen** را بزنید که از تسک ادمین استفاده می‌کند، نه `python main.py`) و PawnIO نصب باشد (نصب‌کننده را دوباره اجرا کنید و گزینهٔ PawnIO را بزنید) |
| تصویر وارونه است | منوی آیکون ← Rotate / Flip ← Flip 180° |
| متن خیلی ریز است | منوی آیکون ← Text size ← Large یا Extra large |
| تصویر کم‌رنگ قبلی زیر تم‌های تیره دیده می‌شود | این تصویر ماندگار LCD از برنامهٔ قبلی است: منوی آیکون ← Clear ghost image، یا تم‌های Aurora / Carbon |
| عوض شدن صفحه کند به نظر می‌رسد | این سرعت USB است (حدود ۱ ثانیه برای هر فریم کامل). Fade کشیده شدن را بهتر از همه پنهان می‌کند؛ None همان بازکشی ساده است |
| آب‌وهوا خالی می‌ماند | نام شهر را در Settings → Weather & names بررسی کنید؛ فایل گزارش (`%LOCALAPPDATA%\Smart-Screen\smartscreen.log`) می‌گوید کدام جست‌وجو خطا داده |
| موقع اجرای نصب‌کننده ویندوز می‌نویسد «protected your PC» | فایل (فعلاً) امضای دیجیتال ندارد. روی **More info ← Run anyway** بزنید |
| چطور برنامه را متوقف / دوباره اجرا کنم؟ | منوی Start ← **Stop Smart-Screen** و بعد **Smart-Screen** (تنظیمات: **Smart-Screen Settings**) |
| با VPN پینگ زیر ۱ میلی‌ثانیه است | مقصد را آدرس URL بگذارید (پیش‌فرض)، نه آدرس محلی؛ تأخیر به همین دلیل با HTTP اندازه گرفته می‌شود |

## برای برنامه‌نویس‌ها

ساختار کد و ابزارهای تست در [README انگلیسی](README.md#for-developers) آمده است.

## سپاس و مجوز

- درایور نمایشگر: [turing-smart-screen-python](https://github.com/mathoudebine/turing-smart-screen-python) از mathoudebine (GPL-3.0)
- حسگرها: [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) (MPL-2.0) و درایور [PawnIO](https://pawnio.eu/)
- آب‌وهوا: [Open-Meteo](https://open-meteo.com/)؛ IP و کشور: Cloudflare trace
- فونت‌ها: JetBrains Mono (OFL)، Roboto (Apache 2.0)، Race Space (رایگان برای استفادهٔ غیرتجاری)

Smart-Screen با مجوز **GNU GPL v3** منتشر شده است؛ [LICENSE](LICENSE) را ببینید.

</div>
