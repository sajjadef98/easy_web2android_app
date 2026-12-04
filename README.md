<div align="center">
<img width="1672" height="941" alt="Easy Web 2 Android App Banner" src="https://github.com/user-attachments/assets/9cc27447-f5be-4edf-849b-8ef0f8a8e31c" />

# Easy Web 2 Android App

### Convert Any Website into an Android App

[فارسی](#فارسی) | [English](#english)

</div>

---

# فارسی

## تبدیل سایت به اپلیکیشن اندروید

با استفاده از Easy Web 2 Android App می‌توانید وب‌سایت خود را بدون نیاز به برنامه‌نویسی اندروید به یک اپلیکیشن تبدیل کنید و خروجی APK یا AAB بگیرید.

## ۱. پیش‌نیازها

برای استفاده از برنامه، ابزارهای زیر باید روی ویندوز نصب باشند:

| ابزار | نسخه موردنیاز |
|---|---|
| Windows | 10 یا 11 |
| Python | 3.9 یا جدیدتر |
| JDK | 17 |
| Android SDK Platform | 36 |
| Android SDK Build-Tools | نصب‌شده |

برای نصب ابزارهای اندروید می‌توانید از Android Studio استفاده کنید:

https://developer.android.com/studio

در Android Studio وارد مسیر زیر شوید:

`Tools → SDK Manager`

در بخش SDK Platforms، گزینه Android 16 (API 36) را نصب کنید.

در بخش SDK Tools نیز موارد زیر را نصب کنید:

- Android SDK Build-Tools
- Android SDK Platform-Tools
- Android SDK Command-line Tools

## ۲. اجرای برنامه

مخزن را دانلود و از حالت فشرده خارج کنید.

فایل زیر را اجرا کنید:

`run.bat`

## ۳. تنظیم پیش‌نیازها

قبل از اولین خروجی گرفتن:

1. وارد تب «پیش‌نیازها» شوید.
2. مسیر اصلی Android SDK را انتخاب کنید.
3. مسیر JDK را بررسی کنید.
4. روی دکمه اسکن پیش‌نیازها کلیک کنید.
5. مطمئن شوید ابزارهای موردنیاز شناسایی شده‌اند.
6. تنظیمات را ذخیره کنید.

مسیر معمول Android SDK در ویندوز:

`C:\Users\YOUR_USERNAME\AppData\Local\Android\Sdk`

به‌جای `YOUR_USERNAME` نام کاربری ویندوز خود را قرار دهید.

## ۴. تبدیل وب‌سایت به اپلیکیشن

وارد بخش «پروژه» شوید و تنظیمات زیر را انجام دهید:

**نوع منبع:** گزینه URL را انتخاب کنید.

**آدرس سایت:** آدرس کامل وب‌سایت خود را وارد کنید. برای مثال:

`https://example.com`

**نام برنامه:** نامی را وارد کنید که زیر آیکون برنامه در گوشی نمایش داده می‌شود.

**Package Name:** یک شناسه منحصربه‌فرد برای برنامه تعیین کنید. برای مثال:

`com.example.mywebsite`

**Version Name:** شماره نسخه برنامه، مانند `1.0.0`.

**Version Code:** شماره نسخه عددی؛ برای مثال `1`.

**Output Directory:** پوشه‌ای را برای ذخیره فایل خروجی انتخاب کنید.

در صورت نیاز می‌توانید آیکون برنامه، تصویر شروع، رنگ‌ها، نوار عنوان، منوی برنامه و تنظیمات WebView را نیز تغییر دهید.

پس از تکمیل تنظیمات، پروژه را ذخیره کنید.

## ۵. ساخت فایل APK

از دکمه «ساخت APK» در نوار بالای برنامه استفاده کنید.

پس از پایان عملیات، فایل APK در پوشه خروجی انتخاب‌شده ذخیره می‌شود.

فایل APK را به گوشی اندرویدی منتقل و نصب کنید.

## ۶. ساخت فایل AAB

برای انتشار برنامه در Google Play از خروجی AAB استفاده کنید.

برای ساخت AAB علاوه بر پیش‌نیازهای APK، باید ابزارهای زیر را نیز تنظیم کنید:

- bundletool
- Maven AAPT2
- Java و JDK

این ابزارها را می‌توانید از تب پیش‌نیازها دریافت یا انتخاب کنید.

سپس روی «ساخت AAB» کلیک کنید.

## ۷. استفاده از سایت محلی (HTML)

اگر به‌جای یک سایت اینترنتی می‌خواهید فایل‌های HTML خود را به اپلیکیشن تبدیل کنید:

1. در بخش پروژه، نوع منبع را روی Local قرار دهید.
2. پوشه اصلی فایل‌های سایت را انتخاب کنید.
3. مطمئن شوید فایل `index.html` داخل آن پوشه وجود دارد.
4. تنظیمات پروژه را تکمیل کنید.
5. خروجی APK یا AAB بگیرید.

فایل‌های CSS، JavaScript، تصاویر و سایر منابع محلی باید در پوشه پروژه موجود باشند.

## ۸. تنظیم مجوزها

اگر وب‌سایت شما به قابلیت‌هایی مانند موقعیت مکانی، دوربین یا اعلان نیاز دارد، مجوز مربوطه را در تنظیمات پروژه فعال کنید.

مجوزهای زمان اجرا باید توسط کاربر گوشی نیز تأیید شوند.

برای انتشار عمومی برنامه، از Keystore اختصاصی Release استفاده کنید. کلید Debug فقط برای آزمایش مناسب است.

---

# English

## Convert a Website into an Android App

Easy Web 2 Android App allows you to convert your website into an Android application without manually developing an Android project.

You can generate APK or AAB output.

## 1. Requirements

Install the following tools on your Windows computer:

| Tool | Required Version |
|---|---|
| Windows | 10 or 11 |
| Python | 3.9 or later |
| JDK | 17 |
| Android SDK Platform | 36 |
| Android SDK Build-Tools | Installed |

Download Android Studio:

https://developer.android.com/studio

Open:

`Tools → SDK Manager`

Under SDK Platforms, install Android 16 (API 36).

Under SDK Tools, install:

- Android SDK Build-Tools
- Android SDK Platform-Tools
- Android SDK Command-line Tools

## 2. Run the Application

Download and extract the repository.

Run:

`run.bat`

## 3. Configure the Prerequisites

Before generating your first application:

1. Open the Prerequisites tab.
2. Select your Android SDK root directory.
3. Check the JDK path.
4. Click the prerequisite scan button.
5. Make sure the required tools are detected.
6. Save the configuration.

A common Android SDK location on Windows is:

`C:\Users\YOUR_USERNAME\AppData\Local\Android\Sdk`

Replace `YOUR_USERNAME` with your Windows account name.

## 4. Convert Your Website

Open the Project section and configure the following fields:

**Source Type:** Select URL.

**Website URL:** Enter the full website address. For example:

`https://example.com`

**Application Name:** Enter the name displayed below the app icon.

**Package Name:** Enter a unique application identifier. For example:

`com.example.mywebsite`

**Version Name:** Set the application version, such as `1.0.0`.

**Version Code:** Set a numeric version code, such as `1`.

**Output Directory:** Select the folder where generated files will be saved.

You can also customize the application icon, splash screen, colors, toolbar, application menu, and WebView settings.

Save your project after configuring the settings.

## 5. Build an APK

Click the **Build APK** button in the top toolbar.

When the build process finishes, the APK file will be available in your selected output directory.

Transfer the APK to your Android device and install it.

## 6. Build an AAB

Use the AAB output when preparing your application for Google Play.

In addition to the APK requirements, AAB generation requires:

- bundletool
- Maven AAPT2
- Java and JDK

You can download or configure these tools from the Prerequisites tab.

Then click **Build AAB**.

## 7. Use Local HTML Files

To convert a local website instead of an online URL:

1. Open the Project section.
2. Set the source type to Local.
3. Select your website's main folder.
4. Make sure the folder contains `index.html`.
5. Complete the application settings.
6. Build the APK or AAB.

All required local CSS, JavaScript, images, and other website resources must be available inside the selected project folder.

## 8. Application Permissions

If your website requires access to location, camera, notifications, or other Android features, enable the corresponding permissions in the project settings.

Runtime permissions must also be granted by the Android user.

For public distribution, use your own Release Keystore. The automatically generated Debug key is intended for testing only.

---

## Repository

https://github.com/sajjadef98/easy_web2android_app
