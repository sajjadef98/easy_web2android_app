<div align="center">

# Easy Web 2 Android App

### Convert a website into an Android application

**Windows Desktop · Python / Tkinter · APK · AAB · Android Studio Project**

[فارسی](#فارسی) · [English](#english) · [GitHub Repository](https://github.com/sajjadef98/easy_web2android_app)

</div>

---

# فارسی

## معرفی

**Easy Web 2 Android App** یک ابزار دسکتاپ ویندوزی است که به شما کمک می‌کند وب‌سایت یا محتوای وب محلی را به یک اپلیکیشن اندرویدی مبتنی بر WebView تبدیل کنید.

این نرم‌افزار امکان تنظیم ظاهر برنامه، نوار عنوان، منوی شناور، صفحه خطای اینترنت، مجوزهای اندروید، دانلود فایل و تنظیمات WebView را فراهم می‌کند و می‌تواند خروجی APK، فایل AAB یا پروژه قابل بازکردن در Android Studio تولید کند.

> **نسخه مستندشده:** `2.6.1`  
> **سیستم‌عامل میزبان:** Windows 10 / Windows 11  
> **زبان رابط:** فارسی

## فهرست مطالب

- [قابلیت‌ها](#قابلیتهای-اصلی)
- [دریافت برنامه](#دریافت-و-اجرای-برنامه)
- [پیش‌نیازهای اجرای برنامه‌ساز](#پیشنیازهای-اجرای-برنامهساز)
- [نصب و تنظیم ابزارهای Android](#نصب-و-تنظیم-ابزارهای-android)
- [اجرای برنامه از سورس](#اجرای-نسخه-سورس)
- [آموزش ساخت اولین APK](#ساخت-اولین-apk)
- [ساخت AAB](#ساخت-aab-برای-انتشار)
- [خروجی Android Studio](#خروجی-پروژه-android-studio)
- [تنظیمات پروژه](#راهنمای-تنظیمات-پروژه)
- [نوار عنوان و منوی شناور](#نوار-عنوان-و-منوی-شناور)
- [صفحه آفلاین و دانلودها](#صفحه-آفلاین-و-دانلود-فایل)
- [مجوزها](#مجوزهای-اندروید)
- [امضای برنامه و Keystore](#امضا-و-انتشار-نسخه-release)
- [ساخت EXE بدون نیاز به Python](#ساخت-نسخه-exe-بدون-نیاز-به-python)
- [عیب‌یابی](#عیبیابی)
- [محدودیت‌ها](#محدودیتهای-شناختهشده)
- [مشارکت و گزارش خطا](#مشارکت-و-گزارش-خطا)
- [مجوز استفاده](#مجوز-استفاده)

## قابلیت‌های اصلی

- تبدیل URL وب‌سایت یا محتوای محلی به اپلیکیشن Android مبتنی بر WebView
- خروجی مستقیم **APK** برای نصب و آزمایش
- خروجی **AAB** برای انتشار در فروشگاه‌هایی مانند Google Play
- خروجی پروژه **Android Studio / Gradle**
- تنظیم نام برنامه، شناسه بسته (Package Name)، نسخه، جهت صفحه و پوشه خروجی
- انتخاب آیکون و تصویر Splash
- نوار عنوان سفارشی با حالت جدا از محتوا، روی محتوا و شفاف
- تنظیم رنگ، ارتفاع، اندازه نوشته و دکمه‌های نوار عنوان
- منوی شناور قابل تنظیم؛ گزینه‌ها قابل فعال‌سازی، ویرایش، حذف و مرتب‌سازی هستند
- صفحه خطای اینترنت پیش‌فرض یا HTML سفارشی
- تنظیم JavaScript، Zoom، انتخاب متن، تمام‌صفحه، Pull to Refresh و گزینه‌های WebView
- پشتیبانی از دانلود فایل از طریق DownloadManager اندروید
- تنظیم مجوزهای اینترنت، شبکه، مکان، دوربین، اعلان و ویبره
- تم روشن، تاریک و سیستمی و تنظیم اندازه متن
- ذخیره و بازکردن پروژه‌های `.ew2a`
- پنل گزارش برای کپی، ذخیره و پاک‌کردن گزارش نمایشی و بازکردن فایل لاگ

## دریافت و اجرای برنامه

به صفحه مخزن مراجعه کنید:

**[sajjadef98/easy_web2android_app](https://github.com/sajjadef98/easy_web2android_app)**

در صفحه مخزن روی **Code → Download ZIP** کلیک کنید و فایل را استخراج کنید. فایل‌های اصلی نسخه فعلی:

```text
easy_web2android_app/
├── easy_web2android_app_v2_6_1.py
├── run.bat
└── README_FA.md
```

اگر در بخش Releases فایل اجرایی منتشر شده باشد، می‌توانید نسخه آماده را از همان بخش دریافت کنید. اگر هنوز Release یا فایل EXE منتشر نشده است، نسخه سورس را طبق راهنمای پایین اجرا کنید.

## نکته مهم درباره فایل تنظیمات عمومی مخزن

در حال حاضر فایل `ew2a_config.json` در شاخه عمومی مخزن قرار گرفته است. این فایل تنظیمات شخصی برنامه را نگه می‌دارد و ممکن است مسیرهای محلی ویندوز، آدرس سایت و اطلاعات پروژه شما را نشان دهد. آن را به‌عنوان فایل نمونه عمومی نگه ندارید.

فایل `.gitignore` همراه این راهنما قرار داده شده است. آن را به ریشه مخزن اضافه کنید و فایل تنظیمات را از فهرست فایل‌های Git خارج کنید؛ این دستور فایل محلی را از کامپیوتر شما پاک نمی‌کند:

```powershell
git rm --cached ew2a_config.json
git add .gitignore README.md
git commit -m "docs: add bilingual README and ignore local settings"
git push
```

پس از این کار، برنامه می‌تواند فایل تنظیمات محلی را هنگام اجرا دوباره بسازد. توجه کنید که حذف فایل از Commit جدید، نسخه‌ای را که در Commitهای قبلی وجود داشته به‌طور خودکار از تاریخچه Git پاک نمی‌کند. فایل فعلی رمز Keystore پرشده‌ای نشان نمی‌دهد، اما بهتر است تنظیمات شخصی از مخزن عمومی خارج بماند.

## پیش‌نیازهای اجرای برنامه‌ساز

برای اجرای نسخه Python به موارد زیر نیاز دارید:

| ابزار | نیاز | توضیح |
|---|---:|---|
| Windows 10 یا 11 | ضروری | نسخه دسکتاپ ویندوز |
| Python 3.9 یا جدیدتر | ضروری برای اجرای سورس | ترجیحاً نسخه 64-bit |
| Tkinter | ضروری | معمولاً همراه نصب‌کننده رسمی Python ویندوز نصب می‌شود |
| Git | اختیاری | برای Clone و دریافت به‌روزرسانی‌ها |

برنامه در زمان اجرا از کتابخانه‌های استاندارد Python و Tkinter استفاده می‌کند؛ برای اجرای سورس، نصب بسته‌های جانبی با `pip` لازم نیست.

برای اطمینان از نصب Tkinter در PowerShell اجرا کنید:

```powershell
py -3 -m tkinter
```

اگر پنجره آزمایشی Tk باز شد، Tkinter در دسترس است.

## نصب و تنظیم ابزارهای Android

> **نکته:** نصب Android Studio برای ساخت مستقیم APK/AAB با موتور داخلی برنامه اجباری نیست؛ اما نصب Android SDK و JDK لازم است. Android Studio ساده‌ترین راه برای دریافت و مدیریت SDK است.

### ۱. نصب JDK 17

یک نسخه 64-bit از **JDK 17** نصب کنید. JDK باید ابزارهای زیر را داشته باشد:

- `java`
- `javac`
- `keytool`
- `jarsigner` (برای امضای AAB)

گزینه پیشنهادی: [Eclipse Temurin JDK 17](https://adoptium.net/temurin/releases/?version=17&os=windows&arch=x64&package=jdk)

پس از نصب، در PowerShell بررسی کنید:

```powershell
java -version
javac -version
keytool -help
```

در صورت شناسایی‌نشدن ابزارها، متغیر `JAVA_HOME` را روی پوشه اصلی JDK تنظیم کنید و مسیر `%JAVA_HOME%\bin` را به `Path` ویندوز اضافه کنید. سپس برنامه را مجدداً اجرا کنید.

### ۲. نصب Android Studio و SDK

Android Studio را از وب‌سایت رسمی دریافت کنید:

[دانلود Android Studio](https://developer.android.com/studio)

پس از نصب:

1. Android Studio را باز کنید.
2. وارد **Tools → SDK Manager** شوید.
3. از بخش **SDK Platforms**، گزینه **Android 16 / API 36** را انتخاب کنید.
4. از بخش **SDK Tools**، موارد زیر را انتخاب کنید:
   - Android SDK Build-Tools
   - Android SDK Platform-Tools
   - Android SDK Command-line Tools (latest)
5. روی Apply کلیک کنید و منتظر نصب بمانید.

برای نسخه فعلی برنامه، این مسیرها باید در SDK موجود باشند:

```text
<ANDROID_SDK>/
├── build-tools/
│   └── <version>/
│       ├── aapt2.exe
│       ├── zipalign.exe
│       ├── apksigner.bat
│       └── d8.bat
├── platforms/
│   └── android-36/
│       └── android.jar
└── platform-tools/
    └── adb.exe
```

مسیر متداول SDK در ویندوز:

```text
C:\Users\<YOUR_USER>\AppData\Local\Android\Sdk
```

مسیر دقیق را از قسمت **Android SDK Location** در SDK Manager بردارید. ممکن است مسیر نصب شما متفاوت باشد.

### ۳. تنظیم مسیر SDK در برنامه

1. برنامه Easy Web 2 Android App را اجرا کنید.
2. وارد تب **پیش‌نیازها** شوید.
3. مسیر اصلی Android SDK را انتخاب کنید؛ همان پوشه‌ای که `platforms` و `build-tools` درون آن هستند.
4. ابزارهای نصب‌شده را اسکن کنید.
5. نسخه Build-Tools و Platform را انتخاب یا تأیید کنید.
6. تنظیمات را ذخیره کنید.

برنامه باید بتواند `android.jar`، ابزارهای Build-Tools و ابزارهای JDK را پیدا کند. وجود `adb` برای نصب و عیب‌یابی دستگاه مفید است؛ موتور مستقیم ساخت APK آن را به‌عنوان ابزار کامپایل استفاده نمی‌کند.

### ۴. ابزارهای اضافی برای ساخت AAB

برای AAB دو ابزار اضافه لازم است:

- **bundletool**: فایل JAR رسمی گوگل برای ساخت/اعتبارسنجی Android App Bundle
- **Maven AAPT2**: نسخه‌ای از AAPT2 که برای ساختار protobuf موردنیاز bundletool استفاده می‌شود

دریافت bundletool:

[Google bundletool Releases](https://github.com/google/bundletool/releases)

در برنامه، از تب پیش‌نیازها و گزینه دانلود ابزارها استفاده کنید. فایل JAR دانلودشده باید قابل انتخاب یا شناسایی باشد.

**توجه مهم:** `aapt2.exe` داخل پوشه `build-tools` با Maven AAPT2 موردنیاز مسیر AAB یکی نیست. برای ساخت AAB، نسخه Maven را از گزینه مخصوص AAPT2 در تب پیش‌نیازها دریافت و مسیر آن را ثبت کنید.

### خلاصه ابزارهای موردنیاز

| ابزار | APK | AAB | توضیح |
|---|:---:|:---:|---|
| Python + Tkinter | اجرای سورس | اجرای سورس | برای اجرای برنامه‌ساز |
| JDK 17 | بله | بله | Java Compiler و ابزار امضا |
| Android SDK Platform 36 | بله | بله | شامل `android.jar` |
| Android SDK Build-Tools | بله | بله | AAPT2، D8، zipalign و apksigner |
| Android SDK Platform-Tools | پیشنهادی | پیشنهادی | شامل ADB برای اتصال دستگاه |
| bundletool | خیر | بله | ساخت و اعتبارسنجی AAB |
| Maven AAPT2 | خیر | بله | جدا از AAPT2 داخل Build-Tools |
| Android Studio | اختیاری | اختیاری | برای بازکردن و توسعه پروژه Gradle |

## اجرای نسخه سورس

روش اول:

```text
run.bat
```

روش دوم از PowerShell:

```powershell
py -3 easy_web2android_app_v2_6_1.py
```

برای بررسی نسخه Python:

```powershell
py -3 --version
```

## ساخت اولین APK

1. برنامه را اجرا کنید.
2. وارد تب **پروژه** شوید.
3. نوع منبع را انتخاب کنید:
   - **URL** برای بارگذاری وب‌سایت از اینترنت
   - **Local** برای استفاده از محتوای وب محلی
4. آدرس سایت یا مسیر محتوای محلی را وارد کنید.
5. نام اپلیکیشن را تنظیم کنید.
6. برای Package Name از شناسه یکتای معکوس دامنه استفاده کنید؛ نمونه:

   ```text
   com.example.mywebsite
   ```

   برای انتشار عمومی، شناسه‌ای انتخاب کنید که متعلق به خودتان باشد و بعداً آن را تغییر ندهید.

7. `version_name` و `version_code` را تعیین کنید.
8. آیکون و Splash را در صورت نیاز انتخاب کنید.
9. پوشه خروجی را تعیین کنید.
10. تب **پیش‌نیازها** را باز و SDK/JDK را بررسی کنید.
11. به نوار خروجی بالای برنامه برگردید و روی **ساخت فایل APK** کلیک کنید.
12. گزارش ساخت را بررسی کنید و فایل APK را از پوشه خروجی بردارید.

### APK چیست؟

APK فایل قابل نصب روی گوشی یا شبیه‌ساز اندروید است. برای نصب و تست مستقیم، معمولاً این خروجی مناسب‌تر است.

## ساخت AAB برای انتشار

AAB (Android App Bundle) قالب انتشار برنامه در Google Play است و مانند APK مستقیماً با لمس فایل روی گوشی نصب نمی‌شود.

مراحل:

1. ابتدا JDK، SDK Platform و Build-Tools را تنظیم کنید.
2. bundletool را دریافت یا از ابزار دانلود داخلی برنامه استفاده کنید.
3. Maven AAPT2 را جداگانه دریافت و مسیر آن را تعیین کنید.
4. یک Keystore اختصاصی Release انتخاب یا ایجاد کنید.
5. روی **ساخت فایل AAB** کلیک کنید.
6. پس از ساخت، اعتبارسنجی و امضای خروجی را بررسی کنید.

مستندات رسمی: [Android App Bundle و bundletool](https://developer.android.com/tools/bundletool)

## خروجی پروژه Android Studio

اگر می‌خواهید پروژه تولیدشده را در Android Studio باز کنید:

1. تنظیمات پروژه را کامل کنید.
2. روی **خروجی پروژه Android Studio / Gradle** کلیک کنید.
3. پوشه پروژه تولیدشده را در Android Studio با گزینه **Open** باز کنید.
4. منتظر Gradle Sync بمانید.
5. در صورت درخواست، نسخه‌های لازم Gradle/Android Gradle Plugin را دریافت کنید.
6. پروژه را روی Emulator یا گوشی آزمایش کنید.

برای این مسیر، Android Studio و Gradle لازم‌اند؛ ولی برای ساخت مستقیم APK با موتور داخلی برنامه، Android Studio به‌تنهایی جایگزین SDK و JDK نیست.

## راهنمای تنظیمات پروژه

### مشخصات اصلی

| تنظیم | کاربرد |
|---|---|
| نوع منبع | انتخاب وب‌سایت آنلاین یا فایل/محتوای محلی |
| URL | آدرس شروع وب‌سایت |
| عنوان برنامه | نام نمایش‌داده‌شده در لانچر اندروید |
| Package Name | شناسه یکتای برنامه |
| Version Name | نسخه قابل‌نمایش، مانند `1.0.0` |
| Version Code | عدد صحیح افزایشی برای هر انتشار |
| Orientation | حالت عمودی، افقی یا خودکار |
| Output Directory | محل ذخیره خروجی‌ها |
| Icon | آیکون برنامه |
| Splash | تصویر و متن شروع برنامه |

**نکته انتشار:** پس از انتشار عمومی، Package Name را تغییر ندهید. برای هر به‌روزرسانی نیز `version_code` باید از نسخه قبلی بزرگ‌تر باشد.

### تنظیمات WebView و نمایش

تنظیمات JavaScript، بزرگ‌نمایی، اسکرول، انتخاب متن، فرم‌ها، حالت تمام‌صفحه و Pull to Refresh را متناسب با نیاز وب‌سایت انتخاب کنید.

فعال‌کردن دسترسی‌هایی مانند File Access یا Cross-Origin می‌تواند ریسک امنیتی داشته باشد؛ فقط زمانی آن‌ها را فعال کنید که وب‌سایت واقعاً به آن‌ها نیاز دارد.

### نوار عنوان

نوار عنوان سه حالت اصلی دارد:

- **جدا از محتوا (Separate):** برای نوار عنوان فضای مستقل در نظر گرفته می‌شود و روی صفحه وب نمی‌افتد.
- **روی محتوا (Overlay):** نوار عنوان روی محتوای WebView قرار می‌گیرد.
- **شفاف (Transparent):** پس‌زمینه نوار شفاف است و محتوا می‌تواند پشت آن دیده شود.

رنگ پس‌زمینه، رنگ متن و دکمه‌ها، ارتفاع، اندازه نوشته و دکمه‌ها و نمایش/ترتیب کنترل‌ها قابل تنظیم است.

### منوی شناور

گزینه‌های پیش‌فرض و سفارشی در یک فهرست قرار دارند. می‌توانید هر گزینه را فعال یا غیرفعال کنید، عنوان یا عملکرد/لینک آن را ویرایش کنید، حذف کنید یا با فلش‌های بالا و پایین جابه‌جا کنید.

### صفحه آفلاین

اگر HTML سفارشی انتخاب نکنید، صفحه پیش‌فرض قطع اینترنت نمایش داده می‌شود و امکان تلاش مجدد دارد.

اگر فایل HTML سفارشی انتخاب کنید، همان فایل برای خطای اتصال نمایش داده می‌شود؛ برنامه نباید لینک Refresh را به محتوای سفارشی شما اضافه کند. فایل‌های محلی وابسته مانند CSS و تصاویر باید در مسیر منابع صفحه انتخاب‌شده موجود باشند تا همراه آن بسته‌بندی شوند.

### تنظیمات منو و حمایت

گزینه حمایت از سازنده به صفحه زیر متصل است:

[https://sajjadef.ir/support](https://sajjadef.ir/support)

## مجوزهای اندروید

مجوزها را فقط بر اساس قابلیت‌هایی که واقعاً استفاده می‌کنید فعال کنید:

| مجوز | کاربرد |
|---|---|
| INTERNET | اتصال WebView به اینترنت |
| ACCESS_NETWORK_STATE | بررسی وضعیت اتصال شبکه |
| VIBRATE | لرزش هنگام اجرای قابلیت‌های مربوط |
| POST_NOTIFICATIONS | اعلان‌ها در نسخه‌های اندروید مربوط |
| ACCESS_FINE_LOCATION | موقعیت دقیق، در صورت نیاز وب‌سایت |
| ACCESS_COARSE_LOCATION | موقعیت تقریبی |
| CAMERA | دسترسی به دوربین در صورت نیاز |
| READ/WRITE_EXTERNAL_STORAGE | دسترسی سازگار با نسخه‌های قدیمی اندروید؛ در نسخه‌های جدید محدودیت دارد |

فعال‌کردن مجوز در Manifest به‌تنهایی کافی نیست؛ بعضی مجوزهای زمان اجرا باید از کاربر نیز درخواست و تأیید شوند. رفتار نهایی را روی نسخه واقعی اندروید و گوشی هدف آزمایش کنید.

## امضا و انتشار نسخه Release

برای آزمایش می‌توانید از کلید Debug استفاده کنید؛ اما برای انتشار عمومی و به‌روزرسانی‌های بعدی باید از Keystore اختصاصی Release استفاده کنید.

- Keystore را در مخزن GitHub یا فایل ZIP عمومی قرار ندهید.
- رمز Keystore را در کد، README یا فایل تنظیمات عمومی ننویسید.
- حداقل یک نسخه پشتیبان آفلاین و امن از Keystore نگه دارید.
- برای تمام نسخه‌های بعدی همان Package Name و همان کلید امضا را حفظ کنید.
- گم‌کردن Keystore می‌تواند انتشار به‌روزرسانی روی همان اپ را با مشکل جدی روبه‌رو کند.

## ساخت نسخه EXE بدون نیاز به Python

کاربران نهایی برای اجرای EXE به Python نصب‌شده نیاز ندارند؛ اما ساخت EXE روی ویندوز به Python و PyInstaller نیاز دارد.

در پوشه سورس PowerShell باز کنید و اجرا کنید:

```powershell
py -3 -m pip install --upgrade pyinstaller

py -3 -m PyInstaller --noconfirm --clean --windowed --name EasyWeb2AndroidApp easy_web2android_app_v2_6_1.py
```

خروجی پیش‌فرض PyInstaller در حالت `onedir` یک پوشه کامل می‌سازد:

```text
dist/
└── EasyWeb2AndroidApp/
    ├── EasyWeb2AndroidApp.exe
    └── _internal/
        └── ...
```

**کل پوشه `EasyWeb2AndroidApp` را ZIP کنید و توزیع کنید؛ فقط EXE را از داخل آن جدا نکنید.**

در سورس فعلی مسیر فایل تنظیمات بر اساس محل فایل Python محاسبه می‌شود؛ به همین دلیل برای این نسخه روش `onedir` توصیه می‌شود. برای ساخت نسخه `onefile` بهتر است ابتدا مسیر ذخیره تنظیمات به مسیر پایدار کاربر مانند `%LOCALAPPDATA%` منتقل و سپس EXE آزمایش شود.

PyInstaller خروجی ویندوز را باید روی Windows بسازد. خروجی ساخته‌شده به نصب Python روی سیستم مقصد نیاز ندارد، اما برای ساخت APK/AAB همچنان Android SDK و JDK باید روی همان سیستم در دسترس باشند.

مستندات: [PyInstaller Usage](https://pyinstaller.org/en/stable/usage.html)

## عیب‌یابی

| خطا یا وضعیت | راه‌حل |
|---|---|
| `javac` پیدا نشد | نصب JDK 17، تنظیم `JAVA_HOME` و اجرای مجدد برنامه |
| `keytool` پیدا نشد | نصب JDK کامل، نه فقط JRE |
| `android.jar` پیدا نشد | نصب Android SDK Platform 36 و تنظیم مسیر صحیح SDK |
| `aapt2.exe` یا `zipalign.exe` پیدا نشد | نصب Android SDK Build-Tools |
| `apksigner` یا `d8` پیدا نشد | بررسی کامل‌بودن Build-Tools انتخاب‌شده |
| ساخت AAB متوقف می‌شود | مسیر bundletool و Maven AAPT2 را جداگانه بررسی کنید |
| APK نصب نمی‌شود | امضا، Package Name، نسخه Android و گزارش ساخت را بررسی کنید |
| برنامه بعد از نصب بسته می‌شود | روی دستگاه هدف آزمایش کنید و Logcat را برای خطای زمان اجرا بررسی کنید |
| فایل دانلود نمی‌شود | مجوزها، لینک HTTPS، فضای ذخیره‌سازی و رفتار DownloadManager دستگاه را بررسی کنید |

گزارش خطا در مسیر لاگ کاربر ذخیره می‌شود:

```text
%USERPROFILE%\.easy_web2android\logs\easy_web2android_app.log
```

هنگام ارسال گزارش عمومی، رمزها، مسیرهای شخصی، توکن‌ها و اطلاعات محرمانه را حذف کنید.

## محدودیت‌های شناخته‌شده

- اعلان محلی با Push Notification مبتنی بر Firebase Cloud Messaging (FCM) یکسان نیست.
- فعال‌کردن گزینه تبلیغات به‌تنهایی اتصال کامل AdMob یا تنظیم حساب تبلیغاتی را ایجاد نمی‌کند.
- برخی قابلیت‌های WebView، مجوزها، دانلود و اعلان‌ها به نسخه Android، سازنده گوشی و سیاست‌های صرفه‌جویی باتری وابسته‌اند.
- خروجی APK/AAB را قبل از انتشار روی چند دستگاه یا Emulator آزمایش کنید.
- وب‌سایت‌هایی که به APIهای خاص مرورگر، DRM، سرویس‌های پس‌زمینه یا رفتارهای اختصاصی مرورگر دسکتاپ متکی هستند، ممکن است در WebView دقیقاً مانند مرورگر کامل عمل نکنند.

## مشارکت و گزارش خطا

برای گزارش باگ یا پیشنهاد قابلیت:

[Issues](https://github.com/sajjadef98/easy_web2android_app/issues)

هنگام ثبت Issue نسخه برنامه، نسخه Windows، مرحله بازتولید خطا و گزارش مرتبط را درج کنید. اطلاعات شخصی و رمزها را پیش از ارسال حذف کنید.

## مجوز استفاده

در حال حاضر فایل License در مخزن قرار داده نشده است. تا زمان افزودن مجوز رسمی، حقوق کد محفوظ است و نباید فرض کرد که اجازه بازنشر یا استفاده تجاری از سورس داده شده است.

---

# English

## Overview

**Easy Web 2 Android App** is a Windows desktop utility that helps you package a website or local web content into an Android application powered by WebView.

It provides controls for the app identity, toolbar, floating menu, offline error page, Android permissions, downloads, and WebView behavior. The builder can generate an APK, an Android App Bundle (AAB), or an Android Studio / Gradle project.

> **Documented version:** `2.6.1`  
> **Host OS:** Windows 10 / Windows 11  
> **Application UI:** Persian

## Table of contents

- [Features](#features)
- [Download and run](#download-and-run)
- [Builder requirements](#builder-requirements)
- [Install Android build tools](#install-android-build-tools)
- [Run from source](#run-from-source)
- [Build your first APK](#build-your-first-apk)
- [Build an AAB](#build-an-aab-for-release)
- [Export an Android Studio project](#export-an-android-studio-project)
- [Project configuration](#project-configuration)
- [Android permissions](#android-permissions)
- [Release signing](#release-signing-and-keystore)
- [Build a Windows EXE](#build-a-windows-exe)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [Contributing](#contributing)
- [License](#license)

## Features

- Convert a website URL or local web content into an Android WebView app
- Build an **APK** for direct installation and testing
- Build an **AAB** for distribution through stores such as Google Play
- Export an **Android Studio / Gradle** project
- Configure app name, package ID, version, orientation, and output directory
- Select an app icon and splash image
- Custom toolbar modes: separate, overlay, and transparent
- Customize toolbar colors, dimensions, text, and buttons
- Manage floating-menu items: enable, disable, edit, delete, and reorder
- Use the default offline page or select a custom HTML error page
- Configure JavaScript, zoom, text selection, fullscreen, pull-to-refresh, and WebView options
- Download files through Android DownloadManager
- Configure network, location, camera, notification, and vibration permissions
- Light, dark, and system themes; adjustable text size
- Save and reopen `.ew2a` projects
- Copy, save, and clear the visible build log, and open the diagnostic log file

## Download and run

Open the repository:

**[sajjadef98/easy_web2android_app](https://github.com/sajjadef98/easy_web2android_app)**

Choose **Code → Download ZIP**, extract the archive, and locate the current source files:

```text
easy_web2android_app/
├── easy_web2android_app_v2_6_1.py
├── run.bat
└── README_FA.md
```

If a packaged executable is available under **Releases**, download it there. If no EXE release is available yet, run the source as described below.

## Important: keep personal configuration out of the public repository

The current public repository includes `ew2a_config.json`. This file stores local application settings and can expose Windows paths, website addresses, and project preferences. Do not keep your personal configuration as a public example file.

The accompanying `.gitignore` file excludes this configuration and common project/signing files. Add it to the repository root, then untrack the already committed configuration file. This command removes it from Git tracking but keeps your local copy on disk:

```powershell
git rm --cached ew2a_config.json
git add .gitignore README.md
git commit -m "docs: add bilingual README and ignore local settings"
git push
```

The application can recreate a local configuration file when it runs. Removing the file in a new commit does not automatically erase copies from previous Git commits. The currently published configuration does not show populated Keystore passwords, but personal configuration should still stay out of a public repository.

## Builder requirements

| Tool | Required? | Purpose |
|---|---:|---|
| Windows 10 or 11 | Yes | Desktop host |
| Python 3.9+ | Yes for source | Runs the builder |
| Tkinter | Yes for source | Desktop user interface |
| Git | Optional | Clone and update the repository |

The current source uses Python standard-library modules and Tkinter. No third-party `pip` package is required to run the source.

Check Tkinter from PowerShell:

```powershell
py -3 -m tkinter
```

A small Tk test window should open.

## Install Android build tools

> **Important:** Android Studio is not mandatory for the builder's direct APK/AAB pipeline. Android SDK packages and a JDK are required. Android Studio is the easiest way to install and manage the SDK.

### 1. Install JDK 17

Install a 64-bit **JDK 17** distribution. The builder needs these tools:

- `java`
- `javac`
- `keytool`
- `jarsigner` (for AAB signing)

Recommended distribution: [Eclipse Temurin JDK 17](https://adoptium.net/temurin/releases/?version=17&os=windows&arch=x64&package=jdk)

Verify the installation:

```powershell
java -version
javac -version
keytool -help
```

If the tools cannot be located, set `JAVA_HOME` to the JDK installation directory and add `%JAVA_HOME%\bin` to the Windows `Path`. Restart the builder afterwards.

### 2. Install Android Studio and SDK packages

Download Android Studio from:

[Android Studio](https://developer.android.com/studio)

Then:

1. Open Android Studio.
2. Go to **Tools → SDK Manager**.
3. Under **SDK Platforms**, select **Android 16 / API 36**.
4. Under **SDK Tools**, select:
   - Android SDK Build-Tools
   - Android SDK Platform-Tools
   - Android SDK Command-line Tools (latest)
5. Click Apply and wait for installation to finish.

The current builder expects the following SDK components:

```text
<ANDROID_SDK>/
├── build-tools/
│   └── <version>/
│       ├── aapt2.exe
│       ├── zipalign.exe
│       ├── apksigner.bat
│       └── d8.bat
├── platforms/
│   └── android-36/
│       └── android.jar
└── platform-tools/
    └── adb.exe
```

A common Windows SDK path is:

```text
C:\Users\<YOUR_USER>\AppData\Local\Android\Sdk
```

Use the exact **Android SDK Location** shown in SDK Manager. Your installation path may be different.

### 3. Set the SDK path in the builder

1. Launch Easy Web 2 Android App.
2. Open the **Prerequisites** tab.
3. Select the Android SDK root directory — the folder containing `platforms` and `build-tools`.
4. Scan the installed tools.
5. Select or confirm the Build-Tools and Platform versions.
6. Save the settings.

The builder must be able to locate `android.jar`, the required Build-Tools executables, and the JDK tools. ADB is useful for device installation and debugging, but the direct APK compiler does not use it as a compiler.

### 4. Additional tools for AAB

AAB generation requires two additional components:

- **bundletool**: Google's JAR utility for Android App Bundle generation and validation
- **Maven AAPT2**: the AAPT2 distribution used to produce the protobuf resource format required by the builder's bundletool pipeline

Download bundletool from:

[Google bundletool Releases](https://github.com/google/bundletool/releases)

Use the download controls in the builder's **Prerequisites** tab where available, then make sure the downloaded JAR is detected or selected.

**Important:** `aapt2.exe` inside Android Build-Tools is not interchangeable with the Maven AAPT2 required by this AAB pipeline. Download and configure Maven AAPT2 separately using the dedicated AAPT2 option in the Prerequisites tab.

### Tool requirements at a glance

| Tool | APK | AAB | Notes |
|---|:---:|:---:|---|
| Python + Tkinter | Run source | Run source | Runs the desktop builder |
| JDK 17 | Yes | Yes | Java compiler and signing tools |
| Android SDK Platform 36 | Yes | Yes | Provides `android.jar` |
| Android SDK Build-Tools | Yes | Yes | AAPT2, D8, zipalign, apksigner |
| Android SDK Platform-Tools | Recommended | Recommended | ADB for device connection |
| bundletool | No | Yes | AAB packaging and validation |
| Maven AAPT2 | No | Yes | Separate from Build-Tools AAPT2 |
| Android Studio | Optional | Optional | Open and develop the exported Gradle project |

## Run from source

Option 1: double-click:

```text
run.bat
```

Option 2: from PowerShell:

```powershell
py -3 easy_web2android_app_v2_6_1.py
```

Check the Python version:

```powershell
py -3 --version
```

## Build your first APK

1. Launch the builder.
2. Open the **Project** tab.
3. Select the source type:
   - **URL** for a website hosted online
   - **Local** for local web content
4. Enter the website URL or the local content path.
5. Set the application name.
6. Choose a unique reverse-domain package ID, for example:

   ```text
   com.example.mywebsite
   ```

   For public distribution, use an identifier that belongs to you and keep it unchanged after release.

7. Set `version_name` and `version_code`.
8. Select an icon and splash image if needed.
9. Choose the output directory.
10. Open **Prerequisites** and verify the SDK/JDK configuration.
11. Click **Build APK** in the top output toolbar.
12. Review the build log and locate the generated APK in the selected output directory.

### What is an APK?

An APK is an installable Android package. It is the usual choice for direct device installation and testing.

## Build an AAB for release

An Android App Bundle (AAB) is a publishing format used by Google Play. It is not normally installed on a phone by simply tapping the file.

Steps:

1. Configure the JDK, SDK Platform, and Build-Tools.
2. Download or select bundletool.
3. Download and configure Maven AAPT2 separately.
4. Select or create a dedicated Release Keystore.
5. Click **Build AAB**.
6. Review the signing and validation results.

Official documentation: [Android App Bundle and bundletool](https://developer.android.com/tools/bundletool)

## Export an Android Studio project

To open the generated project in Android Studio:

1. Complete the project settings.
2. Click **Export Android Studio / Gradle Project**.
3. Open the generated folder in Android Studio.
4. Wait for Gradle Sync to complete.
5. Allow Android Studio to download compatible Gradle and Android Gradle Plugin components if requested.
6. Test the project on an emulator or a physical device.

Android Studio and Gradle are needed for this workflow. They do not replace the SDK and JDK required by the builder's direct APK pipeline.

## Project configuration

### Main application settings

| Setting | Purpose |
|---|---|
| Source type | Online website or local web content |
| URL | Initial website address |
| App title | Name displayed by Android Launcher |
| Package Name | Unique application identifier |
| Version Name | Human-readable version, e.g. `1.0.0` |
| Version Code | Increasing integer for each release |
| Orientation | Portrait, landscape, or automatic |
| Output Directory | Destination for generated files |
| Icon | Application launcher icon |
| Splash | Startup image and text |

**Release note:** Keep the Package Name unchanged after publishing. Increase `version_code` for every subsequent update.

### WebView and display settings

Configure JavaScript, zoom, scrolling, text selection, form data, fullscreen, pull-to-refresh, and other WebView options according to your website's needs.

Enabling File Access or Cross-Origin access can increase security exposure. Enable these options only when the website requires them.

### Toolbar

The toolbar supports three main modes:

- **Separate:** the toolbar occupies its own layout space and does not cover the website.
- **Overlay:** the toolbar is placed over the WebView content.
- **Transparent:** the toolbar background is transparent, allowing the web content to appear behind it.

Toolbar background/text/button colors, height, text size, button size, visibility, and button order can be configured.

### Floating menu

Built-in and custom entries are managed in one list. Each entry can be enabled or disabled, edited, renamed, have its action or URL changed, deleted, and moved up or down.

### Offline error page

If no custom HTML file is selected, the app displays the built-in offline page with a retry action.

If a custom HTML error page is selected, that HTML file is displayed as selected; the builder should not append a Refresh link to the custom page. Keep local resources such as CSS and images in the selected page's resource path so they can be packaged with it.

### Support link

The support entry points to:

[https://sajjadef.ir/support](https://sajjadef.ir/support)

## Android permissions

Enable only permissions required by the features used by your website:

| Permission | Purpose |
|---|---|
| INTERNET | WebView network access |
| ACCESS_NETWORK_STATE | Check network connectivity |
| VIBRATE | Vibration feedback |
| POST_NOTIFICATIONS | Notifications on supported Android versions |
| ACCESS_FINE_LOCATION | Precise location, if required by the website |
| ACCESS_COARSE_LOCATION | Approximate location |
| CAMERA | Camera access, if required |
| READ/WRITE_EXTERNAL_STORAGE | Legacy storage access; restricted on newer Android versions |

Declaring a permission in the manifest is not always enough. Some runtime permissions must also be requested from and approved by the user. Test the behavior on the target Android version and device.

## Release signing and Keystore

A debug key can be used for testing. Public distribution and future updates require a dedicated Release Keystore.

- Never commit the Keystore to GitHub or include it in a public ZIP.
- Never put Keystore passwords in source code, README files, or public configuration files.
- Keep at least one secure offline backup of the Keystore.
- Preserve the same Package Name and signing key for future updates.
- Losing the Keystore can prevent you from publishing updates to the same application identity.

## Build a Windows EXE

End users do not need Python installed to run a packaged EXE. Building the EXE on Windows does require Python and PyInstaller.

Open PowerShell in the source directory and run:

```powershell
py -3 -m pip install --upgrade pyinstaller

py -3 -m PyInstaller --noconfirm --clean --windowed --name EasyWeb2AndroidApp easy_web2android_app_v2_6_1.py
```

PyInstaller's default `onedir` mode produces a complete application folder:

```text
dist/
└── EasyWeb2AndroidApp/
    ├── EasyWeb2AndroidApp.exe
    └── _internal/
        └── ...
```

**Zip and distribute the entire `EasyWeb2AndroidApp` folder. Do not copy the EXE out of the folder by itself.**

The current source resolves its settings file relative to the Python module location. For this version, `onedir` is the recommended packaging mode. Before switching to `onefile`, move configuration storage to a stable per-user location such as `%LOCALAPPDATA%`, then test the packaged application.

Build Windows executables on Windows. The resulting package does not require Python on the target computer, but Android SDK and JDK are still required on that computer when building APK/AAB files.

Documentation: [PyInstaller Usage](https://pyinstaller.org/en/stable/usage.html)

## Troubleshooting

| Error / symptom | Suggested action |
|---|---|
| `javac` not found | Install JDK 17, set `JAVA_HOME`, and restart the builder |
| `keytool` not found | Install a full JDK, not only a JRE |
| `android.jar` missing | Install Android SDK Platform 36 and check the SDK path |
| `aapt2.exe` or `zipalign.exe` missing | Install Android SDK Build-Tools |
| `apksigner` or `d8` missing | Check that the selected Build-Tools package is complete |
| AAB build fails | Check bundletool and Maven AAPT2 paths separately |
| APK cannot be installed | Check the signature, Package Name, Android version, and build log |
| App closes after installation | Test on the target device and inspect runtime errors with Logcat |
| Download does not work | Check permissions, HTTPS URL, available storage, and the device's DownloadManager behavior |

The diagnostic log is stored at:

```text
%USERPROFILE%\.easy_web2android\logs\easy_web2android_app.log
```

Remove passwords, personal paths, access tokens, and other private details before sharing logs publicly.

## Known limitations

- Local notifications are not the same as remote push notifications delivered through Firebase Cloud Messaging (FCM).
- Enabling an advertising option alone does not configure a complete AdMob integration or advertising account.
- WebView behavior, permissions, downloads, and notifications may vary by Android version, device manufacturer, and battery-management policy.
- Test generated APK/AAB files on multiple devices or emulators before public distribution.
- Websites that depend on browser-specific APIs, DRM, background services, or desktop-browser-only behavior may not work identically inside WebView.

## Contributing

To report a bug or suggest a feature, open an issue:

[GitHub Issues](https://github.com/sajjadef98/easy_web2android_app/issues)

Include the application version, Windows version, reproduction steps, and relevant log output. Remove personal data and passwords before submitting.

## License

There is currently no LICENSE file in this repository. Until an explicit license is added, all rights are reserved; do not assume that redistribution or commercial use of the source is permitted.
