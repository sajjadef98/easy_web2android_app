# -*- coding: utf-8 -*-
"""
=========================================================
 ایزی وب تو اندروید اپ (Easy Web 2 Android App)  v2.6.1
 ساخته‌شده توسط: sajjadef.ir
=========================================================
"""
import os, sys, re, json, shutil, struct, subprocess, tempfile, threading, zipfile, zlib
import copy, queue, time, logging, platform
import tkinter.font as tkfont
from pathlib import Path
from urllib.parse import urlparse
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser, scrolledtext

# Persistent diagnostics: uncaught UI/build errors are saved beside user data.
try:
    _LOG_DIR = Path.home() / ".easy_web2android" / "logs"
    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=str(_LOG_DIR / "easy_web2android_app.log"),
                        level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(threadName)s %(message)s",
                        encoding="utf-8")
except Exception:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

APP_NAME   = "ایزی وب تو اندروید اپ"
APP_VER    = "2.6.1"
AUTHOR     = "sajjadef.ir"
PROJ_EXT   = ".ew2a"

def run_cmd(cmd, cwd=None, timeout=900):
    """Run a tool without a shell, capture output, and return a stable result."""
    if not cmd:
        return 1, "فرمان خالی است."
    args = [str(x) for x in cmd]
    if os.name == "nt" and args[0].lower().endswith((".bat", ".cmd")):
        args = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", subprocess.list2cmdline(args)]
    startupinfo = None
    creationflags = 0
    if os.name == "nt":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        p = subprocess.run(args, cwd=str(cwd) if cwd else None, shell=False,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           encoding="utf-8", errors="replace", timeout=timeout,
                           startupinfo=startupinfo, creationflags=creationflags)
        return p.returncode, (p.stdout or "").strip()
    except subprocess.TimeoutExpired as e:
        out = e.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        return 124, str(out) + "\nمهلت اجرای فرمان به پایان رسید."
    except OSError as e:
        return 127, "اجرای ابزار ناموفق بود: %s" % e


def jstr(s):
    """Escape a Python string as the contents of a Java string literal."""
    return json.dumps(str(s), ensure_ascii=True)[1:-1]


def deep_merge(base, incoming):
    result = copy.deepcopy(base)
    if not isinstance(incoming, dict):
        return result
    for key, value in incoming.items():
        if isinstance(result.get(key), dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def safe_int(value, default, minimum=None, maximum=None):
    try:
        value = int(value)
    except (TypeError, ValueError, OverflowError):
        value = default
    if minimum is not None:
        value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


def java_tool(name):
    return shutil.which(name) or shutil.which(name + ".exe") or ""

def xesc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def make_png(size, bg, fg):
    rows = b""; r = size // 2
    for y in range(size):
        row = b"\x00"
        for x in range(size):
            d = ((x - r) ** 2 + (y - r) ** 2) ** 0.5
            row += bytes(fg if d < r * 0.72 else bg)
        rows += row
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))

def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def detect_android_home():
    cands = [r"C:\Android", os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
             str(Path.home() / "AppData/Local/Android/Sdk"), r"D:\Android"]
    for c in cands:
        if c and Path(c).is_dir(): return str(c)
    return ""

def detect_jdk_tool(name):
    exe_names = [name + ".exe", name + ".bat", name]
    for exe in exe_names:
        found = shutil.which(exe)
        if found:
            return found
    roots = [os.environ.get("JAVA_HOME", ""),
             r"C:\Program Files\Java", r"C:\Program Files\Eclipse Adoptium",
             r"C:\Program Files\Microsoft", r"C:\Program Files (x86)\Java"]
    for root in roots:
        if not root:
            continue
        path = Path(root)
        if path.is_file():
            path = path.parent
        candidates = [path] if path.name.lower() in ("bin", "jdk") else [path / "bin"]
        if path.is_dir():
            try:
                candidates += [x / "bin" for x in path.iterdir() if x.is_dir()]
            except OSError:
                pass
        for folder in candidates:
            for exe in exe_names:
                candidate = folder / exe
                if candidate.is_file():
                    return str(candidate)
    return ""

def detect_bundletool():
    dirs = []
    ah = detect_android_home()
    if ah: dirs += [Path(ah), Path(ah) / "cmdline-tools", Path(ah) / "tools"]
    dirs += [Path.home() / "Downloads", Path(__file__).resolve().parent]
    for d in dirs:
        try:
            for f in sorted(d.glob("bundletool*.jar")): return str(f)
        except Exception: pass
    return ""

def scan_prereqs(cfg):
    res = []; ah = cfg.get("android_home") or detect_android_home()
    res.append(("پوشه Android SDK", bool(ah), ah or "پیدا نشد"))
    bt_dir = ""
    if ah:
        bts = [p.name for p in Path(ah, "build-tools").iterdir() if re.match(r"\d+(\.\d+)+", p.name)] if Path(ah, "build-tools").is_dir() else []
        bts.sort(key=lambda v: [int(x) for x in re.findall(r"\d+", v)], reverse=True)
        bt_dir = str(Path(ah, "build-tools", bts[0])) if bts else ""
        res.append(("build-tools (aapt2/zipalign/apksigner/d8)",
                    bool(bt_dir) and all((Path(bt_dir) / t).exists()
                    for t in ["aapt2.exe", "zipalign.exe", "apksigner.bat", "d8.bat"]), bt_dir or "ندارد"))
        pls = sorted([p.name for p in Path(ah, "platforms").glob("android-*")], reverse=True) if Path(ah, "platforms").is_dir() else []
        okp = any((Path(ah, "platforms", p, "android.jar").exists()) for p in pls)
        res.append(("platforms (android.jar)", okp, ", ".join(pls) or "ندارد"))
        res.append(("platform-tools (adb)", Path(ah, "platform-tools", "adb.exe").exists(), str(Path(ah, "platform-tools"))))
    javac = cfg.get("javac_path") or detect_jdk_tool("javac")
    ktool = cfg.get("keytool_path") or detect_jdk_tool("keytool")
    res.append(("JDK (javac) [خودکار/اختیاری]", bool(javac), javac or "ندارد"))
    res.append(("keytool (امضا) [خودکار/اختیاری]", bool(ktool), ktool or "ندارد"))
    btp = cfg.get("bundletool_path") or detect_bundletool()
    if btp:
        cfg["bundletool_path"] = btp
        res.append(("bundletool (AAB)", True, btp))
    else:
        res.append(("bundletool (AAB)", "opt", "برای خروجی AAB لازم است؛ از دکمه دانلود استفاده کنید."))
    aapt2_maven = str(cfg.get("aapt2_path") or "")
    res.append(("AAPT2 سازگار با bundletool (AAB)", bool(aapt2_maven and Path(aapt2_maven).is_file()),
                aapt2_maven or "برای ساخت AAB، نسخه Maven موردنیاز است؛ از دکمه دانلود AAPT2 استفاده کنید."))
    return res, ah, bt_dir

PERM_LIST = ["INTERNET", "ACCESS_NETWORK_STATE", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION",
             "WRITE_EXTERNAL_STORAGE", "READ_EXTERNAL_STORAGE", "CAMERA", "POST_NOTIFICATIONS", "VIBRATE"]
SYNC = {"gps": ["ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION"],
        "push": ["POST_NOTIFICATIONS"]}

DEFAULTS = {
    "web_type": "url", "url": "https://sajjadef.ir", "local_path": "",
    "app_title": "ایزی وب", "toolbar_title": "", "package": "ir.sajjadef.easyweb",
    "version_name": "1.0", "version_code": 1, "orientation": "auto",
    "output_dir": str(Path.home() / "Desktop"), "icon_path": "",
    "splash_image": "", "splash_duration": 2000, "splash_text": "ساخته‌شده با ایزی وب",
    "about_text": "این برنامه با «ایزی وب تو اندروید اپ» ساخته شده است.",
    "share_text": "سلام، این برنامه را امتحان کن.",
    "exit_text": "آیا از خروج مطمئن هستید؟",
    "hide_webview_ua": False, "hide_android_ua": False, "desktop_mode": False,
    "error_page": "default", "error_html": "", "cache": "default",
    "color_primary": "#00695C", "color_dark": "#003230", "color_accent": "#4DD0E1",
    "show_toolbar": True, "live_title": False,
    "keystore_path": "", "ks_alias": "", "ks_pass": "", "kp_pass": "",
    "android_home": "", "build_tools": "", "platform": "",
    "javac_path": "", "keytool_path": "", "bundletool_path": "",
    "perms": {"INTERNET": True, "ACCESS_NETWORK_STATE": True, "ACCESS_FINE_LOCATION": False,
              "ACCESS_COARSE_LOCATION": False, "WRITE_EXTERNAL_STORAGE": False,
              "READ_EXTERNAL_STORAGE": False, "CAMERA": False,
              "POST_NOTIFICATIONS": False, "VIBRATE": True},
    "menu_items": None,
    "javascript": True, "zoom": False, "zoom_buttons": False, "scrollbars": True,
    "text_selection": True, "save_form": True, "fullscreen": False,
    "https_only": False, "allow_external": True, "confirm_exit": True,
    "gps": False, "no_screenshot": False, "file_access": False,
    "cross_origin": False, "pull_refresh": True, "deep_link": False,
    "popup_blocker": True, "admob": False,
    "push": False, "push_title": "ایزی وب", "push_message": "سلام! 👋", "push_interval": 60,
    "recent": [],
    "ui_theme": "system", "ui_font_size": 10,
    "app_theme": "system", "web_font_percent": 100,
    "support_url": "https://sajjadef.ir/support",
    "target_sdk": 36, "aapt2_path": "",
}
DEFAULT_MENU = [{"t": "خانه", "a": "home", "v": ""},
                {"t": "اشتراک‌گذاری", "a": "share", "v": ""},
                {"t": "خروج", "a": "exit", "v": ""}]
ACT_FA = {"home": "خانه", "reload": "بارگذاری مجدد", "share": "اشتراک‌گذاری",
          "exit": "خروج", "url": "لینک", "text": "متن"}
EXTRAS = [
    ("javascript", "JavaScript APIs"), ("zoom", "Support Zoom"),
    ("zoom_buttons", "Zoom Buttons"), ("scrollbars", "Side ScrollBars"),
    ("text_selection", "Text Selection"), ("save_form", "Save Form Data"),
    ("fullscreen", "Full Screen"), ("https_only", "HTTPS Only Content"),
    ("allow_external", "Allow External URLs"), ("confirm_exit", "Confirm on Exit"),
    ("gps", "Enable GPS Prompt"), ("no_screenshot", "Disable Screenshot"),
    ("file_access", "Allow File Access"), ("cross_origin", "Allow Cross-Origin"),
    ("live_title", "Live Toolbar Title"), ("pull_refresh", "Pull to Refresh"),
    ("deep_link", "Deep-linking"), ("popup_blocker", "Pop-up Blocker"),
]

# v2.5 configuration keys; deep_merge keeps old .ew2a projects compatible.
DEFAULTS.update({
    "toolbar_mode": "separate",  # separate | overlay | transparent
    "toolbar_height": 56,
    "toolbar_title_size": 18,
    "toolbar_button_size": 24,
    "toolbar_background": "#00695C",
    "toolbar_text_color": "#FFFFFF",
    "toolbar_button_color": "#FFFFFF",
    "toolbar_alpha": 92,
    "toolbar_buttons": ["back", "home", "reload", "menu"],
    "toolbar_title_visible": True,
    "menu_visibility": {"home": True, "reload": True, "display": True, "settings": True,
                        "about": True, "support": True, "share": True, "exit": True},
    "menu_order": ["home", "reload", "display", "settings", "about", "support", "share", "exit"],
    "error_html_path": "",
    "download_enabled": True,
    "vibration_enabled": True,
})

CFG_PATH = Path(__file__).resolve().with_name("ew2a_config.json")

def load_cfg():
    cfg = copy.deepcopy(DEFAULTS)
    try:
        if CFG_PATH.exists():
            loaded = json.loads(CFG_PATH.read_text("utf-8"))
            cfg = deep_merge(cfg, loaded)
    except Exception as exc:
        logging.exception("Could not load configuration")
    if not cfg.get("android_home"):
        cfg["android_home"] = detect_android_home()
    cfg["version_code"] = safe_int(cfg.get("version_code"), 1, 1)
    cfg["splash_duration"] = safe_int(cfg.get("splash_duration"), 2000, 0, 30000)
    cfg["push_interval"] = safe_int(cfg.get("push_interval"), 60, 15, 10080)
    cfg["web_font_percent"] = safe_int(cfg.get("web_font_percent"), 100, 80, 160)
    cfg["ui_font_size"] = safe_int(cfg.get("ui_font_size"), 10, 8, 18)
    cfg["target_sdk"] = safe_int(cfg.get("target_sdk"), 36, 28, 36)
    if not isinstance(cfg.get("perms"), dict):
        cfg["perms"] = copy.deepcopy(DEFAULTS["perms"])
    if not isinstance(cfg.get("recent"), list):
        cfg["recent"] = []
    return cfg


def save_cfg(cfg):
    """Atomic settings save. Passwords are intentionally not written to disk."""
    try:
        CFG_PATH.parent.mkdir(parents=True, exist_ok=True)
        data = copy.deepcopy(cfg)
        data["ks_pass"] = ""
        data["kp_pass"] = ""
        temp = CFG_PATH.with_suffix(CFG_PATH.suffix + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
        os.replace(str(temp), str(CFG_PATH))
        return True
    except Exception:
        logging.exception("Could not save configuration")
        return False

ORIENT_MAP = {"auto": "unspecified", "portrait": "portrait", "landscape": "landscape"}

def gen_manifest(cfg):
    package = str(cfg.get("package", "ir.sajjadef.easyweb"))
    if not re.match(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$", package):
        raise ValueError("نام پکیج معتبر نیست (مثل ir.sajjadef.myapp).")
    perms = dict(cfg.get("perms") or {})
    if cfg.get("gps"):
        perms["ACCESS_FINE_LOCATION"] = True
        perms["ACCESS_COARSE_LOCATION"] = True
    if cfg.get("push"):
        perms["POST_NOTIFICATIONS"] = True
        perms["RECEIVE_BOOT_COMPLETED"] = True
    allowed = set(PERM_LIST) | {"RECEIVE_BOOT_COMPLETED"}
    pl = "".join('\n  <uses-permission android:name="android.permission.%s" />' % p
                 for p, on in perms.items() if on and p in allowed)
    theme = "AppThemeLight" if cfg.get("show_toolbar") else "AppThemeLightNoActionBar"
    host = urlparse(str(cfg.get("url", ""))).hostname or ""
    deep = ""
    if cfg.get("deep_link") and cfg.get("web_type") == "url" and host:
        scheme = "https" if str(cfg.get("url", "")).startswith("https://") else "http"
        deep = ("""<intent-filter>
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="%s" android:host="%s" />
      </intent-filter>""" % (xesc(scheme), xesc(host)))
    cleartext = ' android:usesCleartextTraffic="true"' if str(cfg.get("url", "")).startswith("http://") else ' android:usesCleartextTraffic="false"'
    receivers = ""
    if cfg.get("push"):
        receivers = """
    <receiver android:name=".NotifyReceiver" android:enabled="true" android:exported="false" />
    <receiver android:name=".BootReceiver" android:enabled="true" android:exported="true">
      <intent-filter><action android:name="android.intent.action.BOOT_COMPLETED" /></intent-filter>
    </receiver>"""
    return """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
  package="%s" android:versionCode="%s" android:versionName="%s">
  <uses-sdk android:minSdkVersion="21" android:targetSdkVersion="%s" />%s
  <application android:label="@string/app_name" android:icon="@drawable/icon"
    android:allowBackup="false" android:supportsRtl="true" android:hardwareAccelerated="true"
    android:theme="@style/%s"%s>
    <activity android:name=".MainActivity" android:exported="true"
      android:screenOrientation="%s"
      android:configChanges="orientation|screenSize|keyboardHidden"
      android:windowSoftInputMode="adjustResize">
      <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" />
      </intent-filter>
      %s
    </activity>%s
  </application>
</manifest>""" % (package, safe_int(cfg.get("version_code"), 1, 1),
                  xesc(str(cfg.get("version_name", "1.0"))), safe_int(cfg.get("target_sdk"), 36, 28, 36), pl, theme,
                  cleartext, ORIENT_MAP.get(cfg.get("orientation"), "unspecified"), deep, receivers)


def gen_res(cfg):
    strings = '<resources><string name="app_name">%s</string></resources>' % xesc(cfg.get("app_title", APP_NAME))
    colors = """<resources>
  <color name="primary">%s</color><color name="primary_dark">%s</color>
  <color name="accent">%s</color>
  <color name="surface_light">#FFFFFFFF</color><color name="surface_dark">#FF202124</color>
</resources>""" % (cfg.get("color_primary", "#00695C"), cfg.get("color_dark", "#003230"), cfg.get("color_accent", "#4DD0E1"))
    styles = """<resources>
  <style name="AppThemeLight" parent="android:Theme.Material.Light.DarkActionBar">
    <item name="android:colorPrimary">@color/primary</item>
    <item name="android:colorPrimaryDark">@color/primary_dark</item>
    <item name="android:colorAccent">@color/accent</item>
    <item name="android:windowLightStatusBar">true</item>
  </style>
  <style name="AppThemeDark" parent="android:Theme.Material">
    <item name="android:colorPrimary">@color/primary</item>
    <item name="android:colorPrimaryDark">@color/primary_dark</item>
    <item name="android:colorAccent">@color/accent</item>
    <item name="android:windowLightStatusBar">false</item>
  </style>
  <style name="AppThemeLightNoActionBar" parent="android:Theme.Material.Light.NoActionBar">
    <item name="android:colorPrimary">@color/primary</item>
    <item name="android:colorPrimaryDark">@color/primary_dark</item>
    <item name="android:colorAccent">@color/accent</item>
  </style>
  <style name="AppThemeDarkNoActionBar" parent="android:Theme.Material.NoActionBar">
    <item name="android:colorPrimary">@color/primary</item>
    <item name="android:colorPrimaryDark">@color/primary_dark</item>
    <item name="android:colorAccent">@color/accent</item>
  </style>
</resources>"""
    return strings, colors, styles


def gen_java(cfg):
    g = cfg.get
    L = []
    a = L.append
    package = str(g("package", "ir.sajjadef.easyweb"))
    home = str(g("url") if g("web_type") == "url" else "file:///android_asset/www/index.html")
    title = str(g("app_title", APP_NAME))
    support_url = "https://sajjadef.ir/support"
    if g("error_page") == "custom" and str(g("error_html") or "").strip():
        err = str(g("error_html"))
        err = err.replace("__TITLE__", xesc(title))
        if "ew2a://retry" not in err:
            err += "<div style='text-align:center;margin:24px'><a href='ew2a://retry'>تلاش مجدد</a></div>"
    else:
        err = ("<!doctype html><html lang='fa' dir='rtl'><meta charset='utf-8'>"
               "<meta name='viewport' content='width=device-width, initial-scale=1'>"
               "<body style='font-family:sans-serif;background:#f5f7fa;color:#202124;display:grid;"
               "place-items:center;min-height:90vh;text-align:center;padding:20px'>"
               "<main><h2>اتصال برقرار نشد</h2><p>اتصال اینترنت یا دسترسی به وب‌سایت را بررسی کنید.</p>"
               "<p style='color:#777'>%s</p><p id='ew2a-error-reason'>__ERROR_REASON__</p><a href='ew2a://retry' style='display:inline-block;"
               "padding:12px 22px;background:%s;color:white;text-decoration:none;border-radius:8px'>تلاش مجدد</a>"
               "</main></body></html>" % (title, g("color_primary", "#00695C")))
    a("package %s;" % package)
    a("import android.app.Activity; import android.app.AlertDialog; import android.app.AlarmManager; import android.app.PendingIntent;")
    a("import android.app.Notification; import android.app.NotificationChannel; import android.app.NotificationManager;")
    a("import android.content.BroadcastReceiver; import android.content.Context; import android.content.Intent; import android.content.SharedPreferences;")
    a("import android.content.pm.PackageManager; import android.graphics.Color; import android.net.Uri; import android.os.Build; import android.os.Bundle; import android.os.Handler; import android.os.SystemClock;")
    a("import android.view.KeyEvent; import android.view.MotionEvent; import android.view.View; import android.view.ViewGroup; import android.view.WindowManager; import android.view.Menu; import android.view.MenuItem; import android.view.Gravity;")
    a("import android.webkit.GeolocationPermissions; import android.webkit.WebChromeClient; import android.webkit.WebResourceError; import android.webkit.WebResourceRequest; import android.webkit.WebSettings; import android.webkit.WebView; import android.webkit.WebViewClient;")
    a("import android.widget.FrameLayout; import android.widget.ImageView; import android.widget.LinearLayout; import android.widget.ProgressBar; import android.widget.TextView; import android.widget.Toast; import android.widget.SeekBar; import android.widget.RadioGroup; import android.widget.RadioButton; import android.widget.ScrollView;")
    a("import android.webkit.ValueCallback; import android.content.ActivityNotFoundException; import android.Manifest;")
    a("import java.util.Locale;")
    a("public class MainActivity extends Activity {")
    a("  private static final int MENU_SETTINGS=9001, MENU_ABOUT=9002, MENU_SUPPORT=9003, REQ_GEO=7001, REQ_FILE=7002;")
    a("  private static final String PREFS=\"ew2a_settings\", CHANNEL_ID=\"ew2a_notifications\";")
    a("  private WebView webView; private FrameLayout root; private ProgressBar progress; private final Handler handler=new Handler();")
    a("  private boolean showingError=false; private ValueCallback<Uri[]> fileCallback; private String pendingGeoOrigin; private GeolocationPermissions.Callback pendingGeoCallback;")
    a('  private final String homeUrl="%s";' % jstr(home))
    a('  private final String errorHtml="%s";' % jstr(err))
    a('  private final String appTitle="%s";' % jstr(title))
    a('  private final String aboutText="%s";' % jstr(g("about_text", "این برنامه با ایزی وب ساخته شده است.")))
    a('  private final String supportUrl="%s";' % support_url)
    a("  private int dp(float v){ return (int)(v*getResources().getDisplayMetrics().density+0.5f); }")
    a("  private void scaleNativeText(View view,float factor){ if(view instanceof TextView){ TextView tv=(TextView)view; tv.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,tv.getTextSize()*factor); } if(view instanceof ViewGroup){ ViewGroup group=(ViewGroup)view; for(int i=0;i<group.getChildCount();i++) scaleNativeText(group.getChildAt(i),factor); } }")
    a("  private void applyNativeFontScale(int percent){ View decor=getWindow().getDecorView(); scaleNativeText(decor,Math.max(0.8f,Math.min(1.6f,percent/100.0f))); }")
    a("  private boolean isDarkMode(){ String mode=getSharedPreferences(PREFS,MODE_PRIVATE).getString(\"theme\",\"%s\"); if(\"dark\".equals(mode)) return true; if(\"light\".equals(mode)) return false; return (getResources().getConfiguration().uiMode & 0x30)==0x20; }" % jstr(g("app_theme","system")))
    a("  @Override protected void onCreate(Bundle state){")
    a("    setTheme(isDarkMode() ? (%s ? R.style.AppThemeDark : R.style.AppThemeDarkNoActionBar) : (%s ? R.style.AppThemeLight : R.style.AppThemeLightNoActionBar));" % ("true" if g("show_toolbar") else "false", "true" if g("show_toolbar") else "false"))
    a("    super.onCreate(state);")
    if g("no_screenshot"):
        a("    getWindow().setFlags(WindowManager.LayoutParams.FLAG_SECURE,WindowManager.LayoutParams.FLAG_SECURE);")
    if g("fullscreen"):
        a("    getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION);")
    a("    root=new FrameLayout(this); webView=new WebView(this); root.addView(webView,new FrameLayout.LayoutParams(-1,-1));")
    a("    progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal); progress.setMax(100); progress.setVisibility(View.GONE);")
    a("    FrameLayout.LayoutParams pp=new FrameLayout.LayoutParams(-1,dp(3),Gravity.TOP); root.addView(progress,pp);")
    a("    LinearLayout splash=new LinearLayout(this); splash.setOrientation(LinearLayout.VERTICAL); splash.setGravity(Gravity.CENTER); splash.setPadding(dp(20),dp(20),dp(20),dp(20)); splash.setBackgroundColor(Color.parseColor(\"%s\"));" % g("color_primary", "#00695C"))
    a("    ImageView splashImage=new ImageView(this); splashImage.setImageResource(%s); splashImage.setScaleType(ImageView.ScaleType.FIT_CENTER); splashImage.setAdjustViewBounds(true); splash.addView(splashImage,new LinearLayout.LayoutParams(dp(180),dp(180)));" % ("R.drawable.splash" if g("splash_image") else "R.drawable.icon"))
    a("    TextView splashTitle=new TextView(this); splashTitle.setText(appTitle); splashTitle.setTextSize(24); splashTitle.setTextColor(Color.WHITE); splashTitle.setGravity(Gravity.CENTER); splash.addView(splashTitle);")
    a("    TextView splashCaption=new TextView(this); splashCaption.setText(\"%s\"); splashCaption.setTextSize(13); splashCaption.setTextColor(Color.WHITE); splashCaption.setGravity(Gravity.CENTER); splash.addView(splashCaption);" % jstr(g("splash_text", "ساخته‌شده با ایزی وب")))
    a("    root.addView(splash,new FrameLayout.LayoutParams(-1,-1)); setContentView(root);")
    if g("show_toolbar"):
        a('    if(getActionBar()!=null) getActionBar().setTitle("%s");' % jstr(g("toolbar_title") or title))
    a("    SharedPreferences prefs=getSharedPreferences(PREFS,MODE_PRIVATE); final int font=Math.max(80,Math.min(160,prefs.getInt(\"font_percent\",%d)));" % safe_int(g("web_font_percent",100),100,80,160))
    a("    applyNativeFontScale(font); WebSettings ws=webView.getSettings(); ws.setTextZoom(font);")
    a("    ws.setJavaScriptEnabled(%s); ws.setDomStorageEnabled(true);" % ("true" if g("javascript", True) else "false"))
    a("    ws.setSupportZoom(%s); ws.setBuiltInZoomControls(%s); ws.setDisplayZoomControls(%s);" % ("true" if g("zoom") else "false", "true" if (g("zoom") or g("zoom_buttons")) else "false", "true" if g("zoom_buttons") else "false"))
    a("    ws.setSaveFormData(%s); ws.setGeolocationEnabled(%s);" % ("true" if g("save_form") else "false", "true" if g("gps") else "false"))
    a("    ws.setAllowFileAccess(%s); ws.setAllowContentAccess(true); ws.setAllowFileAccessFromFileURLs(false);" % ("true" if (g("file_access") or g("web_type")=="local") else "false"))
    a("    ws.setAllowUniversalAccessFromFileURLs(%s); ws.setJavaScriptCanOpenWindowsAutomatically(false); ws.setSupportMultipleWindows(false);" % ("true" if (g("cross_origin") and g("web_type")=="local") else "false"))
    a("    ws.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);")
    a("    try{ if(Build.VERSION.SDK_INT>=26) ws.setSafeBrowsingEnabled(true); }catch(Exception ignored){}")
    cache={"nocache":"WebSettings.LOAD_NO_CACHE","default":"WebSettings.LOAD_DEFAULT","high":"WebSettings.LOAD_CACHE_ELSE_NETWORK"}.get(g("cache"),"WebSettings.LOAD_DEFAULT")
    a("    ws.setCacheMode(%s);" % cache)
    if g("desktop_mode"):
        a("    ws.setUseWideViewPort(true); ws.setLoadWithOverviewMode(true);")
    if g("hide_webview_ua") or g("desktop_mode"):
        a('    String ua=ws.getUserAgentString().replace("Version/4.0","");')
    else:
        a('    String ua=ws.getUserAgentString();')
    if g("hide_android_ua") or g("desktop_mode"):
        a('    ua=ua.replaceAll("\\\\(Linux;[^)]*\\\\)","(Windows NT 10.0; Win64; x64)").replace("Mobile ","");')
    a("    ws.setUserAgentString(ua);")
    if not g("scrollbars"):
        a("    webView.setVerticalScrollBarEnabled(false); webView.setHorizontalScrollBarEnabled(false);")
    if not g("text_selection"):
        a("    webView.setOnLongClickListener(v->true);")
    a("    webView.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);")
    if g("pull_refresh"):
        a("    webView.setOnTouchListener(new View.OnTouchListener(){ float downY=0; public boolean onTouch(View v,MotionEvent e){ if(e.getAction()==MotionEvent.ACTION_DOWN) downY=e.getY(); if(e.getAction()==MotionEvent.ACTION_UP && !webView.canScrollVertically(-1) && e.getY()-downY>dp(90)){ webView.reload(); Toast.makeText(MainActivity.this,\"در حال تازه‌سازی...\",Toast.LENGTH_SHORT).show(); } return false; }});")
    a("    webView.setWebViewClient(new WebViewClient(){")
    a("      @Override public boolean onRenderProcessGone(WebView view,android.webkit.RenderProcessGoneDetail detail){ if(view==webView){ if(root!=null) root.removeView(view); webView=null; view.destroy(); if(!isFinishing()){ Toast.makeText(MainActivity.this,\"موتور نمایش وب متوقف شد؛ برنامه در حال بازیابی است.\",Toast.LENGTH_LONG).show(); recreate(); } return true; } return true; }")
    a("      @Override public void onPageStarted(WebView v,String url,android.graphics.Bitmap icon){ super.onPageStarted(v,url,icon); if(!showingError){ progress.setVisibility(View.VISIBLE); progress.setProgress(0); } }")
    a("      @Override public void onPageFinished(WebView v,String url){ super.onPageFinished(v,url); if(!showingError) progress.setVisibility(View.GONE); }")
    a("      @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){ return routeUrl(r.getUrl().toString()); }")
    a("      @SuppressWarnings(\"deprecation\") @Override public boolean shouldOverrideUrlLoading(WebView v,String url){ return routeUrl(url); }")
    a("      @Override public void onReceivedError(WebView v,WebResourceRequest r,WebResourceError e){ if(Build.VERSION.SDK_INT>=23 && r.isForMainFrame()) showErrorPage(e==null?\"Network error\":String.valueOf(e.getDescription())); }")
    a("      @SuppressWarnings(\"deprecation\") @Override public void onReceivedError(WebView v,int code,String desc,String failing){ if(Build.VERSION.SDK_INT<23 && failing!=null && failing.equals(v.getUrl())) showErrorPage(desc); }")
    a("      @Override public void onReceivedHttpError(WebView v,WebResourceRequest r,android.webkit.WebResourceResponse response){ if(Build.VERSION.SDK_INT>=23 && r.isForMainFrame() && response.getStatusCode()>=400) showErrorPage(\"HTTP \"+response.getStatusCode()); }")
    a("    });")
    a("    webView.setWebChromeClient(new WebChromeClient(){")
    a("      @Override public void onProgressChanged(WebView v,int value){ if(!showingError){ progress.setProgress(value); progress.setVisibility(value>=100?View.GONE:View.VISIBLE); } }")
    if g("live_title"):
        a("      @Override public void onReceivedTitle(WebView v,String t){ if(t!=null && t.trim().length()>0) setTitle(t); }")
    if g("gps"):
        a("      @Override public void onGeolocationPermissionsShowPrompt(String origin,GeolocationPermissions.Callback cb){ grantGeo(origin,cb); }")
    a("      @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> cb,FileChooserParams params){ if(fileCallback!=null) fileCallback.onReceiveValue(null); fileCallback=cb; try{ Intent i=params.createIntent(); startActivityForResult(i,REQ_FILE); return true; }catch(ActivityNotFoundException e){ fileCallback=null; return false; } }")
    if g("popup_blocker"):
        a("      @Override public boolean onCreateWindow(WebView v,boolean d,boolean u,android.os.Message m){ return false; }")
    a("    });")
    if g("gps"):
        a("    if(Build.VERSION.SDK_INT>=23 && checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)!=PackageManager.PERMISSION_GRANTED && checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)!=PackageManager.PERMISSION_GRANTED) requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},REQ_GEO);")
    if g("push"):
        a("    createNotificationChannel(); requestNotificationPermission(); scheduleNotifications(this);")
    a("    webView.loadUrl(homeUrl);")
    a("    handler.postDelayed(()->{ if(splash.getParent()!=null) splash.setVisibility(View.GONE); },%dL);" % safe_int(g("splash_duration"),2000,0,30000))
    a("  }")
    a("  private boolean routeUrl(String raw){")
    a("    if(raw==null) return false; if(raw.startsWith(\"ew2a://retry\")){ retryHome(); return true; }")
    if g("https_only"):
        a("    if(raw.startsWith(\"http://\")){ raw=\"https://\"+raw.substring(7); }")
    a("    Uri u=Uri.parse(raw); String scheme=u.getScheme()==null?\"\":u.getScheme().toLowerCase(Locale.US);")
    a("    if(!scheme.equals(\"http\") && !scheme.equals(\"https\") && !scheme.equals(\"file\") && !scheme.equals(\"about\") && !scheme.equals(\"javascript\")){ try{ startActivity(new Intent(Intent.ACTION_VIEW,u)); }catch(Exception ignored){} return true; }")
    if not g("allow_external"):
        a("    Uri h=Uri.parse(homeUrl); String host=u.getHost(), base=h.getHost(); boolean internal=host==null || base==null || host.equalsIgnoreCase(base) || host.toLowerCase(Locale.US).endsWith(\".\"+base.toLowerCase(Locale.US)); if(!internal && (scheme.equals(\"http\")||scheme.equals(\"https\"))){ try{ startActivity(new Intent(Intent.ACTION_VIEW,u)); }catch(Exception ignored){} return true; }")
    a("    return false;")
    a("  }")
    a("  private void showErrorPage(String reason){ if(showingError || isFinishing() || webView==null) return; showingError=true; progress.setVisibility(View.GONE); String safe=reason==null?\"\":reason.replace(\"&\",\"&amp;\").replace(\"<\",\"&lt;\").replace(\">\",\"&gt;\"); String html=errorHtml.replace(\"__ERROR_REASON__\",safe); webView.loadDataWithBaseURL(homeUrl,html,\"text/html\",\"UTF-8\",null); }")
    a("  private void retryHome(){ showingError=false; webView.stopLoading(); webView.loadUrl(homeUrl); }")
    a("  private void grantGeo(String origin,GeolocationPermissions.Callback cb){ if(Build.VERSION.SDK_INT<23){ cb.invoke(origin,true,false); return; } boolean fine=checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)==PackageManager.PERMISSION_GRANTED; boolean coarse=checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED; if(fine||coarse){ cb.invoke(origin,true,false); }else{ pendingGeoOrigin=origin; pendingGeoCallback=cb; requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},REQ_GEO); } }")
    a("  @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){ super.onRequestPermissionsResult(code,permissions,results); if(code==REQ_GEO && pendingGeoCallback!=null){ boolean ok=false; for(int r:results) if(r==PackageManager.PERMISSION_GRANTED) ok=true; pendingGeoCallback.invoke(pendingGeoOrigin,ok,false); pendingGeoCallback=null; pendingGeoOrigin=null; } }")
    a("  @Override protected void onActivityResult(int requestCode,int resultCode,Intent data){ super.onActivityResult(requestCode,resultCode,data); if(requestCode==REQ_FILE && fileCallback!=null){ Uri[] result=WebChromeClient.FileChooserParams.parseResult(resultCode,data); fileCallback.onReceiveValue(result); fileCallback=null; } }")
    a("  private void createNotificationChannel(){ if(Build.VERSION.SDK_INT>=26){ NotificationManager nm=(NotificationManager)getSystemService(NOTIFICATION_SERVICE); nm.createNotificationChannel(new NotificationChannel(CHANNEL_ID,\"اعلان‌های برنامه\",NotificationManager.IMPORTANCE_DEFAULT)); } }")
    a("  private void requestNotificationPermission(){ if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED) requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},7003); }")
    if g("push"):
        a("  static void scheduleNotifications(Context c){ long interval=%dL; AlarmManager am=(AlarmManager)c.getSystemService(ALARM_SERVICE); Intent i=new Intent(c,NotifyReceiver.class); i.setAction(c.getPackageName()+\".LOCAL_NOTIFICATION\"); int flags=PendingIntent.FLAG_UPDATE_CURRENT; if(Build.VERSION.SDK_INT>=23) flags|=PendingIntent.FLAG_IMMUTABLE; PendingIntent pi=PendingIntent.getBroadcast(c,4312,i,flags); am.setInexactRepeating(AlarmManager.ELAPSED_REALTIME_WAKEUP,SystemClock.elapsedRealtime()+interval,interval,pi); }" % (safe_int(g("push_interval"),60,15,10080)*60000))
    a("  private void showSettings(){ final SharedPreferences pref=getSharedPreferences(PREFS,MODE_PRIVATE); final String[] theme={pref.getString(\"theme\",\"%s\")}; final int[] font={Math.max(80,Math.min(160,pref.getInt(\"font_percent\",%d)))}; LinearLayout box=new LinearLayout(this); box.setPadding(dp(20),dp(12),dp(20),dp(4)); box.setOrientation(LinearLayout.VERTICAL); TextView label=new TextView(this); label.setText(\"پوسته برنامه\"); box.addView(label); RadioGroup rg=new RadioGroup(this); rg.setOrientation(RadioGroup.VERTICAL); String[] names={\"همگام با سیستم\",\"روشن\",\"تیره\"}; String[] values={\"system\",\"light\",\"dark\"}; for(int x=0;x<3;x++){ RadioButton rb=new RadioButton(this); rb.setText(names[x]); rb.setId(x+1); rg.addView(rb); if(values[x].equals(theme[0])) rg.check(x+1); } rg.setOnCheckedChangeListener((g,id)->{ if(id>0&&id<4) theme[0]=values[id-1]; }); box.addView(rg); TextView fl=new TextView(this); fl.setText(\"اندازه نوشته‌ها: \"+font[0]+\"%%\"); box.addView(fl); SeekBar seek=new SeekBar(this); seek.setMax(80); seek.setProgress(Math.max(0,Math.min(80,font[0]-80))); seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){ public void onStartTrackingTouch(SeekBar s){} public void onStopTrackingTouch(SeekBar s){} public void onProgressChanged(SeekBar s,int v,boolean u){ font[0]=80+v; fl.setText(\"اندازه نوشته‌ها: \"+font[0]+\"%%\"); }}); box.addView(seek); scaleNativeText(box,font[0]/100.0f); new AlertDialog.Builder(this).setTitle(\"تنظیمات نمایش\").setView(box).setNegativeButton(\"انصراف\",null).setPositiveButton(\"ذخیره\",(d,w)->{ pref.edit().putString(\"theme\",theme[0]).putInt(\"font_percent\",font[0]).apply(); if(webView!=null) webView.getSettings().setTextZoom(font[0]); recreate(); }).show(); }" % (jstr(g("app_theme","system")),safe_int(g("web_font_percent"),100,80,160)))
    a("  @Override public boolean onCreateOptionsMenu(Menu menu){")
    items = g("menu_items") or DEFAULT_MENU
    for i, it in enumerate(items,1):
        a('    menu.add(0,%d,0,"%s");' % (i,jstr(it.get("t",""))))
    a('    menu.add(0,MENU_SETTINGS,100,"تنظیمات نمایش"); menu.add(0,MENU_ABOUT,101,"درباره برنامه"); menu.add(0,MENU_SUPPORT,102,"پشتیبانی"); return true;')
    a("  }")
    a("  @Override public boolean onOptionsItemSelected(MenuItem item){ int id=item.getItemId();")
    a("    if(id==MENU_SETTINGS){ showSettings(); return true; } if(id==MENU_ABOUT){ new AlertDialog.Builder(this).setTitle(appTitle).setMessage(aboutText).setPositiveButton(\"باشه\",null).show(); return true; } if(id==MENU_SUPPORT){ try{ startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(supportUrl))); }catch(Exception e){ Toast.makeText(this,\"مرورگر در دسترس نیست\",Toast.LENGTH_SHORT).show(); } return true; }")
    for i,it in enumerate(items,1):
        a("    if(id==%d){" % i)
        act=it.get("a",""); v=str(it.get("v", ""))
        if act=="home": a("      retryHome(); return true;")
        elif act=="reload": a("      webView.reload(); return true;")
        elif act=="share":
            a('      Intent sh=new Intent(Intent.ACTION_SEND); sh.setType("text/plain"); sh.putExtra(Intent.EXTRA_TEXT,"%s"); startActivity(Intent.createChooser(sh,"%s")); return true;' % (jstr(g("share_text","")),jstr(it.get("t","اشتراک‌گذاری"))))
        elif act=="exit":
            if g("confirm_exit"):
                a('      new AlertDialog.Builder(this).setMessage("%s").setPositiveButton(android.R.string.yes,(d,w)->finish()).setNegativeButton(android.R.string.no,null).show(); return true;' % jstr(g("exit_text","آیا از خروج مطمئن هستید؟")))
            else: a("      finish(); return true;")
        elif act=="url": a('      webView.loadUrl("%s"); return true;' % jstr(v))
        else: a('      new AlertDialog.Builder(this).setMessage("%s").setPositiveButton(android.R.string.ok,null).show(); return true;' % jstr(v))
        a("    }")
    a("    return super.onOptionsItemSelected(item); }")
    a("  @Override public boolean onKeyDown(int keyCode,KeyEvent event){ if(keyCode==KeyEvent.KEYCODE_BACK){ if(webView!=null && webView.canGoBack()){ webView.goBack(); return true; }")
    if g("confirm_exit"):
        a('    new AlertDialog.Builder(this).setMessage("%s").setPositiveButton(android.R.string.yes,(d,w)->finish()).setNegativeButton(android.R.string.no,null).show(); return true;' % jstr(g("exit_text","آیا از خروج مطمئن هستید؟")))
    else:
        a("    finish(); return true;")
    a("  } return super.onKeyDown(keyCode,event); }")
    a("  @Override protected void onPause(){ if(webView!=null) webView.onPause(); super.onPause(); }")
    a("  @Override protected void onResume(){ super.onResume(); if(webView!=null) webView.onResume(); }")
    a("  @Override protected void onDestroy(){ handler.removeCallbacksAndMessages(null); if(webView!=null){ webView.stopLoading(); webView.setWebChromeClient(null); webView.setWebViewClient(null); webView.removeAllViews(); webView.destroy(); webView=null; } super.onDestroy(); }")
    a("}")
    if g("push"):
        a("class NotifyReceiver extends BroadcastReceiver {")
        a("  @Override public void onReceive(Context context,Intent intent){ if(Build.VERSION.SDK_INT>=33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED) return; NotificationManager nm=(NotificationManager)context.getSystemService(Context.NOTIFICATION_SERVICE); if(Build.VERSION.SDK_INT>=26) nm.createNotificationChannel(new NotificationChannel(\"ew2a_notifications\",\"اعلان‌های برنامه\",NotificationManager.IMPORTANCE_DEFAULT)); Intent open=new Intent(context,MainActivity.class); open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TOP); int flags=PendingIntent.FLAG_UPDATE_CURRENT; if(Build.VERSION.SDK_INT>=23) flags|=PendingIntent.FLAG_IMMUTABLE; PendingIntent pi=PendingIntent.getActivity(context,4313,open,flags); Notification.Builder b=Build.VERSION.SDK_INT>=26?new Notification.Builder(context,\"ew2a_notifications\"):new Notification.Builder(context); b.setContentTitle(\"%s\").setContentText(\"%s\").setSmallIcon(R.drawable.icon).setContentIntent(pi).setAutoCancel(true).setPriority(Notification.PRIORITY_DEFAULT); nm.notify(4314,b.build()); }" % (jstr(g("push_title","ایزی وب")),jstr(g("push_message","سلام!"))))
        a("}")
        a("class BootReceiver extends BroadcastReceiver { @Override public void onReceive(Context context,Intent intent){ if(Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) MainActivity.scheduleNotifications(context); } }")
    return "\n".join(L)

class Builder:
    def __init__(self, cfg, log):
        self.cfg = copy.deepcopy(cfg)
        self.log = log

    def tools(self):
        ah = self.cfg.get("android_home") or detect_android_home()
        if not ah or not Path(ah).is_dir():
            raise RuntimeError("مسیر معتبر Android SDK تنظیم نشده؛ از تب «پیش‌نیازها» مسیر SDK را انتخاب و اسکن کنید.")
        ahp = Path(ah)
        btd = self.cfg.get("build_tools")
        if not btd:
            _, _, btd = scan_prereqs(self.cfg)
        if btd and Path(str(btd)).is_absolute():
            bt = Path(btd)
        else:
            bt = ahp / "build-tools" / str(btd or "")
        if not bt.is_dir():
            raise RuntimeError("پوشه build-tools پیدا نشد: %s" % bt)
        for tool in ("aapt2.exe", "zipalign.exe"):
            if not (bt / tool).exists():
                raise RuntimeError("ابزار %s در مسیر %s موجود نیست." % (tool, bt))
        if not ((bt / "apksigner.bat").exists() or (bt / "apksigner").exists() or (bt / "apksigner.exe").exists()):
            raise RuntimeError("apksigner در build-tools پیدا نشد.")
        if not ((bt / "d8.bat").exists() or (bt / "d8").exists() or (bt / "lib" / "d8.jar").exists()):
            raise RuntimeError("d8 در build-tools پیدا نشد.")
        pl = self.cfg.get("platform") or ""
        if not pl:
            plats = list((ahp / "platforms").glob("android-*")) if (ahp / "platforms").is_dir() else []
            plats.sort(key=lambda p: [int(x) for x in re.findall(r"\d+", p.name)] or [0], reverse=True)
            pl = plats[0].name if plats else ""
        jar = ahp / "platforms" / pl / "android.jar"
        if not jar.exists():
            raise RuntimeError("android.jar پیدا نشد: %s" % jar)
        javac = self.cfg.get("javac_path") or detect_jdk_tool("javac")
        ktool = self.cfg.get("keytool_path") or detect_jdk_tool("keytool")
        java = java_tool("java") or detect_jdk_tool("java")
        if not javac:
            raise RuntimeError("javac پیدا نشد؛ JDK 17 یا نسخه سازگار نصب و مسیر javac را تنظیم کنید.")
        if not ktool:
            raise RuntimeError("keytool پیدا نشد؛ نصب کامل JDK لازم است.")
        return bt, jar, javac, ktool, java

    def ensure_keystore(self, ktool):
        ks = str(self.cfg.get("keystore_path") or "").strip()
        alias = str(self.cfg.get("ks_alias") or "").strip()
        sp = str(self.cfg.get("ks_pass") or "")
        kp = str(self.cfg.get("kp_pass") or sp)
        if ks:
            if not Path(ks).is_file():
                raise RuntimeError("فایل Keystore انتخاب‌شده وجود ندارد: %s" % ks)
            if not alias or not sp:
                raise RuntimeError("برای Keystore انتخاب‌شده باید Alias و رمز Keystore را وارد کنید.")
            return ks, alias, sp, kp or sp
        # Debug key is intentionally used only when no release keystore is selected.
        ks = str(Path.home() / ".easy_web2android" / "debug.keystore")
        Path(ks).parent.mkdir(parents=True, exist_ok=True)
        if not Path(ks).exists():
            self.log("ساخت کلید Debug محلی؛ برای انتشار عمومی، Keystore اختصاصی Release بسازید.")
            rc, out = run_cmd([ktool, "-genkeypair", "-keystore", ks, "-keyalg", "RSA",
                               "-keysize", "2048", "-validity", "10000", "-alias", "debug",
                               "-storepass", "android", "-keypass", "android",
                               "-dname", "CN=Android Debug,O=EasyWeb2Android,C=US"])
            if rc != 0:
                raise RuntimeError("ساخت debug keystore ناموفق بود:\n" + out)
        return ks, "debug", "android", "android"

    def _write_src(self, ws, res, cfg):
        (ws / "AndroidManifest.xml").write_text(gen_manifest(cfg), "utf-8")
        strings, colors, styles = gen_res(cfg)
        (res / "values/strings.xml").write_text(strings, "utf-8")
        (res / "values/colors.xml").write_text(colors, "utf-8")
        (res / "values/styles.xml").write_text(styles, "utf-8")
        icon = str(cfg.get("icon_path") or "")
        if icon and Path(icon).is_file():
            shutil.copy2(icon, res / "drawable/icon.png")
        else:
            (res / "drawable/icon.png").write_bytes(make_png(192, hex2rgb(cfg.get("color_primary", "#00695C")),
                                                               hex2rgb(cfg.get("color_accent", "#4DD0E1"))))
        splash = str(cfg.get("splash_image") or "")
        if splash and Path(splash).is_file():
            shutil.copy2(splash, res / "drawable/splash.png")
        srcdir = ws / "src"
        pkgp = srcdir.joinpath(*str(cfg["package"]).split("."))
        pkgp.mkdir(parents=True, exist_ok=True)
        (pkgp / "MainActivity.java").write_text(gen_java(cfg), "utf-8")
        return srcdir

    def _copy_local_assets(self, cfg, destination):
        if cfg.get("web_type") != "local":
            return
        source = Path(str(cfg.get("local_path") or ""))
        if not source.is_dir():
            raise RuntimeError("پوشه HTML محلی انتخاب نشده یا وجود ندارد.")
        if not ((source / "index.html").is_file() or (source / "index.htm").is_file()):
            raise RuntimeError("پوشه HTML محلی باید فایل index.html یا index.htm داشته باشد.")
        source = source.resolve()
        for item in source.rglob("*"):
            if item.is_symlink():
                raise RuntimeError("پوشه HTML محلی نباید شامل Symlink باشد: %s" % item)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, destination, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".git", ".idea", ".vscode", "node_modules", "__pycache__", "*.pyc", ".DS_Store"))

    def _compile(self, ws, bt, jar, javac, srcdir):
        self.log("کامپایل منابع Android با aapt2...")
        rc, out = run_cmd([bt / "aapt2.exe", "compile", "--dir", str(ws / "res"), "-o", str(ws / "compiled.zip")])
        if rc != 0:
            raise RuntimeError("aapt2 compile ناموفق بود:\n" + out)
        rc, out = run_cmd([bt / "aapt2.exe", "link", "-o", str(ws / "base.apk"), "-I", str(jar),
                           "--manifest", str(ws / "AndroidManifest.xml"), "--java", str(ws / "gen"),
                           "--auto-add-overlay", str(ws / "compiled.zip")])
        if rc != 0:
            raise RuntimeError("aapt2 link ناموفق بود:\n" + out)
        javafiles = [str(p) for p in (ws / "gen").rglob("*.java")] + [str(p) for p in srcdir.rglob("*.java")]
        if not javafiles:
            raise RuntimeError("فایل Java برای کامپایل تولید نشده است.")
        cmd = [javac, "-encoding", "UTF-8", "--release", "11", "-classpath", str(jar), "-d", str(ws / "classes")] + javafiles
        rc, out = run_cmd(cmd)
        if rc != 0:
            # A few older javac builds do not accept --release with their Android stubs.
            cmd = [javac, "-encoding", "UTF-8", "-classpath", str(jar), "-d", str(ws / "classes")] + javafiles
            rc, out = run_cmd(cmd)
        if rc != 0:
            raise RuntimeError("کامپایل Java ناموفق بود:\n" + out)
        with zipfile.ZipFile(ws / "classes.jar", "w", zipfile.ZIP_DEFLATED) as archive:
            for item in (ws / "classes").rglob("*.class"):
                archive.write(item, item.relative_to(ws / "classes").as_posix())
        d8 = bt / ("d8.bat" if (bt / "d8.bat").exists() else "d8")
        rc, out = run_cmd([d8, "--release", "--min-api", "21", "--output", str(ws / "dex"), str(ws / "classes.jar")])
        if rc != 0:
            raise RuntimeError("تولید DEX با d8 ناموفق بود:\n" + out)
        if not (ws / "dex/classes.dex").is_file():
            raise RuntimeError("خروجی classes.dex توسط d8 ساخته نشد.")

    def _validate_config(self, cfg):
        if not re.match(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$", str(cfg.get("package", ""))):
            raise RuntimeError("نام پکیج معتبر نیست؛ نمونه: ir.sajjadef.myapp")
        if cfg.get("web_type") == "url":
            parsed = urlparse(str(cfg.get("url") or ""))
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise RuntimeError("URL معتبر وارد کنید؛ آدرس باید با http:// یا https:// شروع شود.")
        if not str(cfg.get("output_dir") or "").strip():
            raise RuntimeError("پوشه خروجی مشخص نشده است.")
        if not re.match(r"^[A-Za-z0-9._-]+$", str(cfg.get("version_name", "1.0"))):
            raise RuntimeError("نام نسخه فقط می‌تواند شامل حروف انگلیسی، عدد، نقطه، خط تیره و زیرخط باشد.")
        cfg["version_code"] = safe_int(cfg.get("version_code"), 1, 1, 2100000000)
        cfg["target_sdk"] = safe_int(cfg.get("target_sdk"), 36, 28, 36)
        for key in ("color_primary", "color_dark", "color_accent"):
            if not re.match(r"^#[0-9a-fA-F]{6}$", str(cfg.get(key, ""))):
                raise RuntimeError("رنگ %s باید به صورت #RRGGBB باشد." % key)
        for key, label in (("icon_path", "آیکون"), ("splash_image", "اسپلش")):
            image_path = str(cfg.get(key) or "").strip()
            if image_path:
                file = Path(image_path)
                if not file.is_file():
                    raise RuntimeError("فایل %s انتخاب‌شده پیدا نشد." % label)
                try:
                    with file.open("rb") as stream:
                        if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                            raise RuntimeError("فایل %s باید PNG معتبر باشد." % label)
                except OSError as exc:
                    raise RuntimeError("خواندن فایل %s ناموفق بود: %s" % (label, exc))

    def _output_path(self, ext):
        cfg = self.cfg
        folder = Path(cfg["output_dir"]).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        version = re.sub(r"[^A-Za-z0-9._-]", "_", str(cfg["version_name"]))
        return folder / (str(cfg["package"]) + "_v" + version + ext)

    def build_apk(self):
        started = time.monotonic()
        cfg = self.cfg
        self._validate_config(cfg)
        bt, jar, javac, ktool, java = self.tools()
        ws = Path(tempfile.mkdtemp(prefix="ew2a_build_"))
        self.log("فضای کاری موقت: " + str(ws))
        for name in ("gen", "classes", "dex"):
            (ws / name).mkdir(parents=True, exist_ok=True)
        res = ws / "res"
        (res / "values").mkdir(parents=True)
        (res / "drawable").mkdir()
        srcdir = self._write_src(ws, res, cfg)
        if cfg.get("web_type") == "local":
            self.log("کپی ایمن منابع HTML محلی...")
            self._copy_local_assets(cfg, ws / "assets" / "www")
        self._compile(ws, bt, jar, javac, srcdir)
        self.log("مونتاژ APK و افزودن منابع وب...")
        unsigned = ws / "unsigned.apk"
        shutil.copy2(ws / "base.apk", unsigned)
        with zipfile.ZipFile(unsigned, "a", zipfile.ZIP_DEFLATED) as archive:
            archive.write(ws / "dex/classes.dex", "classes.dex")
            assets = ws / "assets"
            if assets.is_dir():
                for item in assets.rglob("*"):
                    if item.is_file():
                        archive.write(item, "assets/" + item.relative_to(assets).as_posix())
        aligned = ws / "aligned.apk"
        rc, out = run_cmd([bt / "zipalign.exe", "-f", "4", str(unsigned), str(aligned)])
        if rc != 0:
            raise RuntimeError("zipalign ناموفق بود:\n" + out)
        ks, alias, sp, kp = self.ensure_keystore(ktool)
        final = self._output_path(".apk")
        apksigner = next((bt / x for x in ("apksigner.bat", "apksigner.exe", "apksigner") if (bt / x).exists()), None)
        if not apksigner:
            raise RuntimeError("apksigner پیدا نشد.")
        self.log("امضای APK با Keystore انتخاب‌شده...")
        rc, out = run_cmd([apksigner, "sign", "--ks", ks, "--ks-key-alias", alias,
                           "--ks-pass", "pass:" + sp, "--key-pass", "pass:" + kp,
                           "--v1-signing-enabled", "true", "--v2-signing-enabled", "true",
                           "--v3-signing-enabled", "true", "--out", str(final), str(aligned)])
        if rc != 0:
            raise RuntimeError("امضای APK ناموفق بود:\n" + out)
        rc, verify_out = run_cmd([apksigner, "verify", "--verbose", str(final)])
        if rc != 0:
            raise RuntimeError("APK ساخته شد اما اعتبارسنجی امضا ناموفق بود:\n" + verify_out)
        with zipfile.ZipFile(final, "r") as archive:
            bad = archive.testzip()
            if bad:
                raise RuntimeError("ساختار APK خراب است؛ ورودی نامعتبر: " + bad)
        self.log("✔ APK با موفقیت ساخته و امضا/اعتبارسنجی شد (%.1f ثانیه)." % (time.monotonic() - started))
        self.log("خروجی: " + str(final))
        self.log("یادآوری: برای انتشار و به‌روزرسانی رسمی، از Keystore اختصاصی Release استفاده کنید؛ کلید Debug برای انتشار مناسب نیست.")
        shutil.rmtree(ws, ignore_errors=True)
        return final

    def build_aab(self):
        """Build a base module with Maven AAPT2, then bundletool + jarsigner."""
        cfg = self.cfg
        self._validate_config(cfg)
        bundletool = str(cfg.get("bundletool_path") or "")
        aapt2 = str(cfg.get("aapt2_path") or "")
        if not bundletool or not Path(bundletool).is_file():
            raise RuntimeError("برای AAB به bundletool.jar نیاز است؛ از تب پیش‌نیازها آن را دانلود/انتخاب کنید.")
        if not aapt2 or not Path(aapt2).is_file():
            raise RuntimeError("برای AAB باید AAPT2 مخصوص Maven را از تب پیش‌نیازها دانلود کنید. نسخه داخل build-tools برای bundletool مناسب نیست.")
        bt, jar, javac, ktool, java = self.tools()
        jarsigner = detect_jdk_tool("jarsigner")
        if not java or not jarsigner:
            raise RuntimeError("برای ساخت و امضای AAB، ابزارهای java و jarsigner از JDK لازم هستند.")
        ws = Path(tempfile.mkdtemp(prefix="ew2a_aab_"))
        self.log("فضای کاری AAB: " + str(ws))
        for name in ("gen", "classes", "dex", "compiled_resources"):
            (ws / name).mkdir(parents=True, exist_ok=True)
        res = ws / "res"
        (res / "values").mkdir(parents=True)
        (res / "drawable").mkdir()
        srcdir = self._write_src(ws, res, cfg)
        if cfg.get("web_type") == "local":
            self._copy_local_assets(cfg, ws / "assets" / "www")

        self.log("کامپایل منابع با AAPT2 نسخه Maven برای bundletool...")
        compiled_archive = ws / "compiled_resources.zip"
        compiled_dir = ws / "compiled_resources"
        compiled_dir.mkdir(parents=True, exist_ok=True)
        rc, out = run_cmd([aapt2, "compile", "--dir", str(res), "-o", str(compiled_archive)])
        if rc != 0:
            raise RuntimeError("Maven AAPT2 compile ناموفق بود:\n" + out)
        if not compiled_archive.is_file():
            raise RuntimeError("AAPT2 فایل آرشیو منابع کامپایل‌شده را تولید نکرد.")
        try:
            with zipfile.ZipFile(compiled_archive, "r") as compiled_zip:
                for member in compiled_zip.infolist():
                    if member.is_dir():
                        continue
                    target = (compiled_dir / member.filename).resolve()
                    if compiled_dir.resolve() not in target.parents:
                        raise RuntimeError("مسیر نامعتبر در آرشیو منابع کامپایل‌شده.")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(compiled_zip.read(member))
        except zipfile.BadZipFile as exc:
            raise RuntimeError("آرشیو منابع AAPT2 معتبر نیست: %s" % exc)
        flat_files = sorted(compiled_dir.rglob("*.flat"))
        if not flat_files:
            raise RuntimeError("AAPT2 هیچ فایل .flat تولید نکرد.")
        link_cmd = [aapt2, "link", "--proto-format", "-o", str(ws / "proto.apk"),
                    "-I", str(jar), "--manifest", str(ws / "AndroidManifest.xml"),
                    "--java", str(ws / "gen"), "--auto-add-overlay"]
        for flat in flat_files:
            link_cmd.extend(["-R", str(flat)])
        rc, out = run_cmd(link_cmd)
        if rc != 0:
            raise RuntimeError("Maven AAPT2 link --proto-format ناموفق بود:\n" + out)
        if not (ws / "proto.apk").is_file():
            raise RuntimeError("AAPT2 فایل proto.apk را تولید نکرد.")

        javafiles = [str(x) for x in (ws / "gen").rglob("*.java")] + [str(x) for x in srcdir.rglob("*.java")]
        rc, out = run_cmd([javac, "-encoding", "UTF-8", "--release", "11", "-classpath", str(jar), "-d", str(ws / "classes")] + javafiles)
        if rc != 0:
            rc, out = run_cmd([javac, "-encoding", "UTF-8", "-classpath", str(jar), "-d", str(ws / "classes")] + javafiles)
        if rc != 0:
            raise RuntimeError("کامپایل Java برای AAB ناموفق بود:\n" + out)
        with zipfile.ZipFile(ws / "classes.jar", "w", zipfile.ZIP_DEFLATED) as archive:
            for item in (ws / "classes").rglob("*.class"):
                archive.write(item, item.relative_to(ws / "classes").as_posix())
        d8 = bt / ("d8.bat" if (bt / "d8.bat").exists() else "d8")
        rc, out = run_cmd([d8, "--release", "--min-api", "21", "--output", str(ws / "dex"), str(ws / "classes.jar")])
        if rc != 0:
            raise RuntimeError("d8 برای AAB ناموفق بود:\n" + out)
        if not (ws / "dex/classes.dex").is_file():
            raise RuntimeError("d8 فایل classes.dex لازم برای AAB را تولید نکرد.")

        # AAB base module layout required by bundletool:
        # manifest/AndroidManifest.xml, dex/classes.dex, res/, assets/, resources.pb.
        module = ws / "base.zip"
        with zipfile.ZipFile(ws / "proto.apk", "r") as proto, zipfile.ZipFile(module, "w", zipfile.ZIP_DEFLATED) as archive:
            seen_manifest = False
            for name in proto.namelist():
                if name == "AndroidManifest.xml":
                    archive.writestr("manifest/AndroidManifest.xml", proto.read(name))
                    seen_manifest = True
                elif name == "resources.pb" or name.startswith(("res/", "assets/", "lib/", "root/")):
                    archive.writestr(name, proto.read(name))
            if not seen_manifest:
                raise RuntimeError("فایل AndroidManifest.xml در خروجی protobuf از AAPT2 پیدا نشد.")
            archive.write(ws / "dex/classes.dex", "dex/classes.dex")
            assets = ws / "assets"
            if assets.is_dir():
                for item in assets.rglob("*"):
                    if item.is_file():
                        archive.write(item, "assets/" + item.relative_to(assets).as_posix())
        with zipfile.ZipFile(module, "r") as archive:
            required = {"manifest/AndroidManifest.xml", "dex/classes.dex", "resources.pb"}
            missing = required.difference(archive.namelist())
            if missing:
                raise RuntimeError("ساختار base module ناقص است: " + ", ".join(sorted(missing)))

        ks, alias, store_password, key_password = self.ensure_keystore(ktool)
        unsigned = ws / "unsigned.aab"
        final = self._output_path(".aab")
        self.log("تولید Android App Bundle با bundletool...")
        rc, out = run_cmd([java, "-jar", bundletool, "build-bundle",
                           "--modules=" + str(module), "--output=" + str(unsigned)])
        if rc != 0:
            raise RuntimeError("ساخت AAB با bundletool ناموفق بود:\n" + out)
        # App Bundles are JAR-signed; apksigner is only for APK files.
        rc, out = run_cmd([jarsigner, "-keystore", ks, "-storepass", store_password,
                           "-keypass", key_password, "-digestalg", "SHA-256",
                           "-sigalg", "SHA256withRSA", "-signedjar", str(final), str(unsigned), alias])
        if rc != 0:
            raise RuntimeError("امضای AAB با jarsigner ناموفق بود:\n" + out)
        rc, out = run_cmd([jarsigner, "-verify", "-verbose", str(final)])
        if rc != 0:
            raise RuntimeError("اعتبارسنجی امضای AAB ناموفق بود:\n" + out)
        rc, out = run_cmd([java, "-jar", bundletool, "validate", "--bundle=" + str(final)])
        if rc != 0:
            raise RuntimeError("AAB ساخته شد اما bundletool آن را معتبر تشخیص نداد:\n" + out)
        with zipfile.ZipFile(final, "r") as archive:
            bad = archive.testzip()
            if bad:
                raise RuntimeError("ساختار AAB خراب است: " + bad)
        self.log("✔ AAB ساخته، با jarsigner امضا و توسط bundletool اعتبارسنجی شد: " + str(final))
        shutil.rmtree(ws, ignore_errors=True)
        return final

    def export_gradle(self):
        cfg = self.cfg
        self._validate_config(cfg)
        outdir = Path(cfg["output_dir"]) / (cfg["package"] + "_android_project")
        main = outdir / "app" / "src" / "main"
        package_dir = main / "java"
        for part in cfg["package"].split("."):
            package_dir = package_dir / part
        package_dir.mkdir(parents=True, exist_ok=True)
        (main / "res" / "values").mkdir(parents=True, exist_ok=True)
        (main / "res" / "drawable").mkdir(parents=True, exist_ok=True)
        (package_dir / "MainActivity.java").write_text(gen_java(cfg), "utf-8")
        (main / "AndroidManifest.xml").write_text(gen_manifest(cfg), "utf-8")
        strings, colors, styles = gen_res(cfg)
        (main / "res" / "values" / "strings.xml").write_text(strings, "utf-8")
        (main / "res" / "values" / "colors.xml").write_text(colors, "utf-8")
        (main / "res" / "values" / "styles.xml").write_text(styles, "utf-8")
        icon = cfg.get("icon_path")
        if icon and Path(icon).is_file():
            shutil.copy2(icon, main / "res" / "drawable" / "icon.png")
        else:
            (main / "res" / "drawable" / "icon.png").write_bytes(make_png(192, hex2rgb(cfg["color_primary"]), hex2rgb(cfg["color_accent"])))
        if cfg.get("splash_image") and Path(cfg["splash_image"]).is_file():
            shutil.copy2(cfg["splash_image"], main / "res" / "drawable" / "splash.png")
        if cfg.get("web_type") == "local":
            self._copy_local_assets(cfg, main / "assets" / "www")
        gradle_root = """pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS); repositories { google(); mavenCentral() } }
rootProject.name = "%s"
include ':app'
""" % str(cfg["app_title"]).replace('"', '\\"')
        (outdir / "settings.gradle").write_text(gradle_root, "utf-8")
        (outdir / "build.gradle").write_text("plugins { id 'com.android.application' version '9.5.2' apply false }\n", "utf-8")
        app_gradle = """plugins { id 'com.android.application' }

android {
    namespace '%s'
    compileSdk %s
    defaultConfig {
        applicationId '%s'
        minSdk 21
        targetSdk %s
        versionCode %s
        versionName '%s'
    }
}
""" % (cfg["package"], cfg["target_sdk"], cfg["package"], cfg["target_sdk"], cfg["version_code"], cfg["version_name"])
        (outdir / "app" / "build.gradle").write_text(app_gradle, "utf-8")
        (outdir / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx3072m -Dfile.encoding=UTF-8\nandroid.useAndroidX=true\nandroid.nonTransitiveRClass=true\n", "utf-8")
        wrapper_dir = outdir / "gradle" / "wrapper"
        wrapper_dir.mkdir(parents=True, exist_ok=True)
        (wrapper_dir / "gradle-wrapper.properties").write_text("distributionBase=GRADLE_USER_HOME\ndistributionPath=wrapper/dists\nzipStoreBase=GRADLE_USER_HOME\nzipStorePath=wrapper/dists\ndistributionUrl=https\\://services.gradle.org/distributions/gradle-9.6.0-bin.zip\n", "utf-8")
        readme = """پروژه Android Studio ساخته‌شده با Easy Web 2 Android App v%s

1. پروژه را در Android Studio باز کنید.
2. JDK 17 و Android SDK Platform 36 را نصب کنید.
3. برای انتشار، Keystore شخصی خود را در تنظیمات signing اضافه کنید.
4. اعلان محلی، پوسته روشن/تیره و تنظیم اندازه متن در کد MainActivity پیاده‌سازی شده‌اند.

محدودیت: FCM/Push از راه دور و AdMob بدون تنظیم حساب/کلیدهای سرویس و پیاده‌سازی مستقل فعال نمی‌شوند.
""" % APP_VER
        (outdir / "README_FA.txt").write_text(readme, "utf-8")
        self.log("✔ پروژه کامل Android Studio خروجی گرفته شد: " + str(outdir))
        return outdir

def gen_keystore(cfg, log):
    ktool = cfg.get("keytool_path") or detect_jdk_tool("keytool")
    if not ktool:
        return False, "keytool پیدا نشد؛ نصب JDK و تنظیم مسیر آن لازم است."
    password = str(cfg.get("ks_pass") or "")
    key_password = str(cfg.get("kp_pass") or password)
    if len(password) < 6 or len(key_password) < 6:
        return False, "رمز Keystore و Key باید حداقل ۶ کاراکتر داشته باشند."
    ks = str(cfg.get("keystore_path") or Path(cfg["output_dir"]) / (cfg["package"] + ".jks"))
    Path(ks).expanduser().parent.mkdir(parents=True, exist_ok=True)
    if Path(ks).exists():
        return False, "این مسیر از قبل وجود دارد؛ برای جلوگیری از بازنویسی تصادفی، فایل قبلی حذف نشد. مسیر جدید انتخاب کنید."
    cfg["keystore_path"] = ks
    alias = str(cfg.get("ks_alias") or "release")
    rc, out = run_cmd([ktool, "-genkeypair", "-v", "-keystore", ks, "-keyalg", "RSA",
                       "-keysize", "3072", "-validity", "10000", "-alias", alias,
                       "-storepass", password, "-keypass", key_password,
                       "-dname", "CN=%s, O=%s, C=IR" % (cfg["app_title"], AUTHOR)])
    return rc == 0, out

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("%s v%s — %s" % (APP_NAME, APP_VER, AUTHOR))
        try:
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
        except Exception:
            screen_w, screen_h = 1366, 900
        width = min(1280, max(760, screen_w - 50))
        height = min(900, max(580, screen_h - 90))
        self.geometry("%dx%d" % (width, height))
        self.minsize(min(760, width), min(560, height))
        self.cfg = load_cfg()
        self.vars = {}
        self.building = False
        self._ui_queue = queue.Queue()
        self._closing = False
        self.last_output_path = ""
        self.apply_desktop_theme()
        self._make_menu()

        # Root grid keeps output actions visible even on smaller displays.
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        output_bar = ttk.LabelFrame(self, text="خروجی گرفتن از برنامه اندروید")
        output_bar.grid(row=0, column=0, sticky="ew", padx=7, pady=(6, 3))
        output_bar.grid_columnconfigure(0, weight=1)
        actions = ttk.Frame(output_bar)
        actions.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        actions.grid_columnconfigure(0, weight=2, uniform="build_actions")
        actions.grid_columnconfigure(1, weight=1, uniform="build_actions")
        actions.grid_columnconfigure(2, weight=1, uniform="build_actions")
        self.btn_gradle = ttk.Button(actions, text="🎓 خروجی Android Studio / Gradle", command=lambda: self.run_build("gradle"))
        self.btn_gradle.grid(row=0, column=0, sticky="ew", padx=3, pady=2)
        self.btn_aab = ttk.Button(actions, text="📦 ساخت فایل AAB", command=lambda: self.run_build("aab"))
        self.btn_aab.grid(row=0, column=1, sticky="ew", padx=3, pady=2)
        self.btn_apk = ttk.Button(actions, text="🤖 ساخت فایل APK", command=lambda: self.run_build("apk"))
        self.btn_apk.grid(row=0, column=2, sticky="ew", padx=3, pady=2)
        ttk.Button(actions, text="📂 بازکردن پوشه خروجی", command=self.open_output_folder).grid(row=1, column=0, sticky="ew", padx=3, pady=2)
        ttk.Button(actions, text="📋 کپی مسیر آخرین خروجی", command=self.copy_output_path).grid(row=1, column=1, sticky="ew", padx=3, pady=2)
        ttk.Button(actions, text="⚙ بررسی پیش‌نیازها", command=lambda: self.nb.select(4) if hasattr(self, "nb") else None).grid(row=1, column=2, sticky="ew", padx=3, pady=2)

        self.build_status = tk.StringVar(value="آماده ساخت؛ نوع خروجی را انتخاب کنید.")
        status_row = ttk.Frame(output_bar)
        status_row.grid(row=1, column=0, sticky="ew", padx=7, pady=(0, 5))
        self.progress = ttk.Progressbar(status_row, mode="indeterminate", length=150)
        self.progress.pack(side="right", padx=(6, 8))
        ttk.Label(status_row, textvariable=self.build_status, anchor="e").pack(side="right", fill="x", expand=True)

        nb = ttk.Notebook(self)
        nb.grid(row=1, column=0, sticky="nsew", padx=6, pady=3)
        self.nb = nb
        self.tab_project(nb)
        self.tab_web_perm(nb)
        self.tab_look(nb)
        self.tab_sign(nb)
        self.tab_prereq(nb)
        self.tab_projects(nb)
        self.tab_about(nb)
        self.tab_support(nb)
        self.bind_all("<MouseWheel>", self._scroll_current_tab, add="+")
        self.bind_all("<Button-4>", self._scroll_current_tab, add="+")
        self.bind_all("<Button-5>", self._scroll_current_tab, add="+")

        log_frame = ttk.LabelFrame(self, text="گزارش ساخت و خطاها")
        log_frame.grid(row=2, column=0, sticky="ew", padx=7, pady=(3, 6))
        log_frame.grid_columnconfigure(0, weight=1)
        controls = ttk.Frame(log_frame)
        controls.grid(row=0, column=0, sticky="ew", padx=5, pady=4)
        ttk.Button(controls, text="📋 کپی گزارش کامل", command=self.copy_report).pack(side="right", padx=3)
        ttk.Button(controls, text="💾 ذخیره گزارش...", command=self.save_report).pack(side="right", padx=3)
        ttk.Button(controls, text="🧹 پاک‌کردن گزارش", command=self.clear_report).pack(side="right", padx=3)
        ttk.Button(controls, text="📄 بازکردن فایل لاگ", command=self.open_log_file).pack(side="right", padx=3)
        self.logtxt = scrolledtext.ScrolledText(log_frame, height=6, font=("Consolas", 9), wrap="word")
        self.logtxt.grid(row=1, column=0, sticky="ew", padx=5, pady=(0, 5))
        ttk.Label(log_frame, text="پاک‌کردن گزارش فقط متن پنجره را پاک می‌کند؛ فایل لاگ تشخیصی برای بررسی خطاها باقی می‌ماند.",
                  foreground="#777").grid(row=2, column=0, sticky="e", padx=7, pady=(0, 4))

        self.bind("<Control-s>", lambda e: self.save_project_as())
        self.bind("<Control-Shift-c>", lambda e: self.copy_report())
        for key in ("toolbar_title", "app_title", "splash_text"):
            try:
                self.sv(key).trace_add("write", lambda *args: self.preview())
            except Exception:
                pass
        try:
            self.bv("show_toolbar").trace_add("write", lambda *args: self.preview())
        except Exception:
            pass
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.preview()
        self.log("به %s v%s خوش آمدید | %s" % (APP_NAME, APP_VER, AUTHOR))
        self.log("برای APK روی «ساخت فایل APK» و برای بسته انتشار روی «ساخت فایل AAB» کلیک کنید.")
        self.log("SDK شناسایی‌شده: %s" % (self.cfg.get("android_home") or "ندارد"))
        self.after(120, self._drain_ui_queue)

    def apply_desktop_theme(self):
        mode = self.cfg.get("ui_theme", "system")
        dark = mode == "dark"
        if mode == "system":
            dark = False
            if os.name == "nt":
                try:
                    import winreg
                    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
                    dark = winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
                    winreg.CloseKey(key)
                except Exception:
                    pass
        bg = "#202124" if dark else "#f2f3f5"
        panel = "#292a2d" if dark else "#ffffff"
        fg = "#e8eaed" if dark else "#202124"
        muted = "#aeb4bc" if dark else "#5f6368"
        field = "#303134" if dark else "#ffffff"
        try:
            self.configure(bg=bg)
            style = ttk.Style(self)
            try:
                style.theme_use("clam")
            except tk.TclError:
                pass
            style.configure(".", background=bg, foreground=fg, font=("Tahoma", safe_int(self.cfg.get("ui_font_size"), 10, 8, 18)))
            style.configure("TFrame", background=bg)
            style.configure("TLabel", background=bg, foreground=fg)
            style.configure("TLabelframe", background=bg, foreground=fg)
            style.configure("TLabelframe.Label", background=bg, foreground=fg)
            style.configure("TButton", background=panel, foreground=fg, padding=(8, 5))
            style.map("TButton", background=[("active", "#3c4043" if dark else "#e8eaed")])
            style.configure("TEntry", fieldbackground=field, foreground=fg)
            style.configure("TCombobox", fieldbackground=field, foreground=fg)
            style.configure("TNotebook", background=bg, borderwidth=0)
            style.configure("TNotebook.Tab", background=panel, foreground=fg, padding=(10, 6))
            style.map("TNotebook.Tab", background=[("selected", "#3c4043" if dark else "#dfe5eb")])
            style.configure("TRadiobutton", background=bg, foreground=fg)
            style.configure("TCheckbutton", background=bg, foreground=fg)
            font_size = safe_int(self.cfg.get("ui_font_size"), 10, 8, 18)
            for font_name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
                try:
                    tkfont.nametofont(font_name).configure(family="Tahoma", size=font_size)
                except Exception:
                    pass
        except Exception:
            logging.exception("Could not apply desktop theme")

    def set_ui_theme(self, mode):
        self.cfg["ui_theme"] = mode
        self.apply_desktop_theme()
        save_cfg(self.cfg)

    def change_ui_font(self, delta):
        self.cfg["ui_font_size"] = safe_int(self.cfg.get("ui_font_size"), 10, 8, 18) + delta
        self.cfg["ui_font_size"] = safe_int(self.cfg["ui_font_size"], 10, 8, 18)
        self.apply_desktop_theme()
        save_cfg(self.cfg)

    def _drain_ui_queue(self):
        if self._closing:
            return
        try:
            while True:
                event, payload = self._ui_queue.get_nowait()
                if event == "log":
                    self.log(payload)
                elif event == "build_done":
                    self.building = False
                    for button in (getattr(self, "btn_apk", None), getattr(self, "btn_aab", None), getattr(self, "btn_gradle", None)):
                        if button:
                            button.state(["!disabled"])
                    try:
                        self.progress.stop()
                    except Exception:
                        pass
                    if payload:
                        self.last_output_path = str(payload)
                        self.build_status.set("خروجی با موفقیت ساخته شد: %s" % Path(str(payload)).name)
                        self.log("✔ عملیات با موفقیت پایان یافت: " + str(payload))
                        messagebox.showinfo("خروجی آماده شد", "خروجی با موفقیت ساخته شد:\n%s\n\nبرای مشاهده آن از دکمه «بازکردن پوشه خروجی» استفاده کنید." % payload)
                    else:
                        self.build_status.set("ساخت ناموفق بود؛ گزارش خطا را بررسی کنید.")
                        self.log("✘ عملیات ساخت با خطا پایان یافت؛ جزئیات را در گزارش بالا ببینید.")
                elif event == "call":
                    func, args = payload
                    func(*args)
        except queue.Empty:
            pass
        self.after(120, self._drain_ui_queue)

    def on_close(self):
        if self.building:
            if not messagebox.askyesno("خروج", "فرآیند ساخت در حال اجراست. با خروج، رابط برنامه بسته می‌شود؛ ادامه می‌دهید؟"):
                return
        self.collect()
        save_cfg(self.cfg)
        self._closing = True
        self.destroy()

    def _make_menu(self):
        menu = tk.Menu(self)
        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="پروژه جدید", command=self.new_project)
        file_menu.add_command(label="بازکردن پروژه", command=self.open_project)
        file_menu.add_command(label="ذخیره پروژه (Ctrl+S)", command=self.save_project_as)
        file_menu.add_separator()
        file_menu.add_command(label="خروج", command=self.on_close)
        menu.add_cascade(label="فایل", menu=file_menu)
        view_menu = tk.Menu(menu, tearoff=0)
        theme_menu = tk.Menu(view_menu, tearoff=0)
        theme_menu.add_command(label="سیستم", command=lambda: self.set_ui_theme("system"))
        theme_menu.add_command(label="روشن", command=lambda: self.set_ui_theme("light"))
        theme_menu.add_command(label="تیره", command=lambda: self.set_ui_theme("dark"))
        view_menu.add_cascade(label="تم برنامه سازنده", menu=theme_menu)
        view_menu.add_separator()
        view_menu.add_command(label="افزایش اندازه فونت", command=lambda: self.change_ui_font(1))
        view_menu.add_command(label="کاهش اندازه فونت", command=lambda: self.change_ui_font(-1))
        menu.add_cascade(label="نمایش", menu=view_menu)
        help_menu = tk.Menu(menu, tearoff=0)
        help_menu.add_command(label="درباره ما", command=lambda: self.nb.select(6))
        help_menu.add_command(label="حمایت از سازنده", command=lambda: self.nb.select(7))
        menu.add_cascade(label="راهنما", menu=help_menu)
        self.config(menu=menu)

    def sv(self, k): self.vars.setdefault(k, tk.StringVar(value=str(self.cfg.get(k, "")))); return self.vars[k]
    def bv(self, k): self.vars.setdefault(k, tk.BooleanVar(value=bool(self.cfg.get(k, False)))); return self.vars[k]

    def _make_scrollable_tab(self, notebook, title):
        """Create a notebook page with a vertical scrolling canvas and width-fitting content."""
        outer = ttk.Frame(notebook)
        outer.grid_rowconfigure(0, weight=1)
        outer.grid_columnconfigure(0, weight=1)
        canvas = tk.Canvas(outer, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        inner.bind("<Configure>", lambda _e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.bind("<Configure>", lambda e, c=canvas, w=window_id: c.itemconfigure(w, width=e.width))
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        notebook.add(outer, text=title)
        if not hasattr(self, "_tab_scroll_pages"):
            self._tab_scroll_pages = []
        self._tab_scroll_pages.append({"outer": outer, "inner": inner, "canvas": canvas})
        return inner

    def _tab_content(self, index):
        return self._tab_scroll_pages[index]["inner"]

    def _scroll_current_tab(self, event):
        try:
            index = self.nb.index(self.nb.select())
            canvas = self._tab_scroll_pages[index]["canvas"]
            x0, y0 = canvas.winfo_rootx(), canvas.winfo_rooty()
            if not (x0 <= event.x_root <= x0 + canvas.winfo_width() and y0 <= event.y_root <= y0 + canvas.winfo_height()):
                return
            delta = getattr(event, "delta", 0)
            if delta:
                units = int(-delta / 120)
                if units == 0:
                    units = -1 if delta > 0 else 1
                canvas.yview_scroll(units, "units")
            elif getattr(event, "num", None) in (4, 5):
                canvas.yview_scroll(-1 if event.num == 4 else 1, "units")
            return "break"
        except Exception:
            return

    def collect(self):
        cfg = self.cfg
        for key, var in list(self.vars.items()):
            try:
                value = var.get()
            except tk.TclError:
                continue
            if isinstance(var, tk.BooleanVar):
                cfg[key] = bool(value)
            elif key in ("version_code", "splash_duration", "push_interval", "web_font_percent", "ui_font_size", "target_sdk"):
                limits = {"version_code": (1, 2100000000), "splash_duration": (0, 30000),
                          "push_interval": (15, 10080), "web_font_percent": (80, 160), "ui_font_size": (8, 18), "target_sdk": (28, 36)}
                lo, hi = limits[key]
                cfg[key] = safe_int(value, DEFAULTS.get(key, 1), lo, hi)
            else:
                cfg[key] = value
        if hasattr(self, "pvars"):
            cfg["perms"] = {perm: bool(var.get()) for perm, var in self.pvars.items()}
        try:
            cfg["error_html"] = self.err_txt.get("1.0", "end-1c")
        except (AttributeError, tk.TclError):
            pass
        if hasattr(self, "menu_lb"):
            # Menu items are stored in cfg by the dedicated menu editor.
            cfg["menu_items"] = copy.deepcopy(cfg.get("menu_items") or DEFAULT_MENU)
        return cfg

    def on_extra(self, k):
        for p in SYNC.get(k, []):
            if hasattr(self, "pvars") and p in self.pvars:
                self.pvars[p].set(True)
                self.log("مجوز %s به‌صورت خودکار فعال شد." % p)

    def tab_project(self, nb):
        f = self._make_scrollable_tab(nb, " پروژه ")
        g1 = ttk.LabelFrame(f, text="متادیتای برنامه"); g1.pack(fill="x", padx=6, pady=4)
        r = 0
        ttk.Label(g1, text="نوع ورودی:").grid(row=r, column=0, sticky="e", padx=4)
        ttk.Radiobutton(g1, text="وب‌سایت (URL)", variable=self.sv("web_type"), value="url").grid(row=r, column=1)
        ttk.Radiobutton(g1, text="HTML محلی", variable=self.sv("web_type"), value="local").grid(row=r, column=2)
        r += 1
        ttk.Label(g1, text="آدرس URL:").grid(row=r, column=0, sticky="e")
        ttk.Entry(g1, textvariable=self.sv("url"), width=50).grid(row=r, column=1, columnspan=3)
        r += 1
        ttk.Label(g1, text="پوشه HTML:").grid(row=r, column=0, sticky="e")
        ttk.Entry(g1, textvariable=self.sv("local_path"), width=40).grid(row=r, column=1, columnspan=2)
        ttk.Button(g1, text="انتخاب...", command=self.pick_local).grid(row=r, column=3)
        r += 1
        for lab, key, w in [("عنوان برنامه (لانچر):", "app_title", 30), ("نام پکیج:", "package", 30),
                            ("نام نسخه:", "version_name", 10), ("کد نسخه:", "version_code", 8)]:
            ttk.Label(g1, text=lab).grid(row=r, column=0, sticky="e")
            ttk.Entry(g1, textvariable=self.sv(key), width=w).grid(row=r, column=1, columnspan=2, sticky="w")
            r += 1
        ttk.Label(g1, text="جهت صفحه:").grid(row=r, column=0, sticky="e")
        ttk.Radiobutton(g1, text="چرخش خودکار", variable=self.sv("orientation"), value="auto").grid(row=r, column=1)
        ttk.Radiobutton(g1, text="عمودی", variable=self.sv("orientation"), value="portrait").grid(row=r, column=2)
        ttk.Radiobutton(g1, text="افقی", variable=self.sv("orientation"), value="landscape").grid(row=r, column=3)
        r += 1
        ttk.Label(g1, text="پوشه خروجی:").grid(row=r, column=0, sticky="e")
        ttk.Entry(g1, textvariable=self.sv("output_dir"), width=40).grid(row=r, column=1, columnspan=2)
        ttk.Button(g1, text="انتخاب...", command=self.pick_out).grid(row=r, column=3)
        g2 = ttk.LabelFrame(f, text="متن‌ها و مرورگر و کش"); g2.pack(fill="x", padx=6, pady=4)
        r = 0
        for lab, key in [("متن درباره ما:", "about_text"), ("متن اشتراک‌گذاری:", "share_text"), ("متن خروج:", "exit_text")]:
            ttk.Label(g2, text=lab).grid(row=r, column=0, sticky="e")
            ttk.Entry(g2, textvariable=self.sv(key), width=38).grid(row=r, column=1, columnspan=3, sticky="ew")
            r += 1
        for i, (k, lab) in enumerate([("hide_webview_ua", "مخفی‌کردن WebView UA"),
                                      ("hide_android_ua", "مخفی‌کردن UA اندروید"),
                                      ("desktop_mode", "حالت دسکتاپ")]):
            ttk.Checkbutton(g2, text=lab, variable=self.bv(k)).grid(row=r + i, column=0, columnspan=4, sticky="w")
        r += 3
        ttk.Label(g2, text="حالت کش:").grid(row=r, column=0, sticky="e")
        ttk.Radiobutton(g2, text="بدون کش", variable=self.sv("cache"), value="nocache").grid(row=r + 1, column=0, columnspan=4, sticky="w")
        ttk.Radiobutton(g2, text="پیش‌فرض", variable=self.sv("cache"), value="default").grid(row=r + 2, column=0, columnspan=4, sticky="w")
        ttk.Radiobutton(g2, text="کش قوی", variable=self.sv("cache"), value="high").grid(row=r + 3, column=0, columnspan=4, sticky="w")
        g3 = ttk.LabelFrame(f, text="صفحه خطای اینترنت (Custom Error Page)"); g3.pack(fill="x", padx=6, pady=4)
        ttk.Radiobutton(g3, text="پیش‌فرض", variable=self.sv("error_page"), value="default").grid(row=0, column=0)
        ttk.Radiobutton(g3, text="سفارشی (HTML)", variable=self.sv("error_page"), value="custom").grid(row=0, column=1)
        self.err_txt = tk.Text(g3, height=4, font=("Consolas", 9))
        self.err_txt.grid(row=1, column=0, columnspan=2, sticky="ew", padx=4)
        if self.cfg.get("error_html"): self.err_txt.insert("1.0", self.cfg["error_html"])
        ttk.Label(g3, text="این HTML هنگام قطعی اینترنت/خطا نمایش داده می‌شود.", foreground="#666").grid(row=2, column=0, sticky="w")

    def tab_web_perm(self, nb):
        f = self._make_scrollable_tab(nb, " وب‌ویو و مجوزها ")
        lf = ttk.LabelFrame(f, text="قابلیت‌های وب‌ویو"); lf.pack(side="top", fill="x", expand=True, padx=4, pady=4)
        for i, (k, lab) in enumerate(EXTRAS):
            ttk.Checkbutton(lf, text=lab, variable=self.bv(k),
                            command=lambda kk=k: self.on_extra(kk)).grid(row=i // 2, column=i % 2, sticky="w", padx=8, pady=2)
        rf = ttk.LabelFrame(f, text="مجوزها (همگام‌سازی خودکار)"); rf.pack(side="top", fill="x", padx=4, pady=4)
        self.pvars = {}
        for i, p in enumerate(PERM_LIST):
            self.pvars[p] = tk.BooleanVar(value=self.cfg.get("perms", {}).get(p, False))
            ttk.Checkbutton(rf, text=p, variable=self.pvars[p]).grid(row=i, column=0, sticky="w", padx=8)
        ttk.Label(rf, text="⚙ با فعال‌کردن GPS یا نوتیفیکیشن،\nمجوز مربوطه خودکار اضافه می‌شود.",
                  foreground="#666", justify="right").grid(row=len(PERM_LIST), column=0, pady=4)
        pf = ttk.LabelFrame(f, text="پوش نوتیفیکیشن محلی (واقعی)"); pf.pack(side="top", fill="x", expand=True, padx=4, pady=4)
        ttk.Checkbutton(pf, text="فعال‌سازی نوتیفیکیشن زمان‌بندی‌شده", variable=self.bv("push"),
                        command=lambda: self.on_extra("push")).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(pf, text="عنوان:").grid(row=1, column=0, sticky="e")
        ttk.Entry(pf, textvariable=self.sv("push_title"), width=22).grid(row=1, column=1)
        ttk.Label(pf, text="متن:").grid(row=2, column=0, sticky="e")
        ttk.Entry(pf, textvariable=self.sv("push_message"), width=22).grid(row=2, column=1)
        ttk.Label(pf, text="هر (دقیقه، حداقل 15):").grid(row=3, column=0, sticky="e")
        ttk.Entry(pf, textvariable=self.sv("push_interval"), width=8).grid(row=3, column=1, sticky="w")
        ttk.Label(pf, text="نوتیفیکیشن محلی با AlarmManager است و بدون سرور کار می‌کند؛\nپوش سرویسی (FCM) فقط از طریق خروجی Gradle ممکن است.",
                  foreground="#a33", justify="right").grid(row=4, column=0, columnspan=2, pady=4)

    def tab_look(self, nb):
        f = self._make_scrollable_tab(nb, " ظاهر و اسپلش ")
        left = ttk.Frame(f); left.pack(side="top", fill="x", expand=True)
        right = ttk.LabelFrame(f, text="پیش‌نمایش زنده"); right.pack(side="top", fill="x", padx=6, pady=4)
        self.pv_canvas = tk.Canvas(right, width=260, height=430, bg="white", highlightthickness=1)
        self.pv_canvas.pack(padx=4, pady=4)
        ttk.Label(right, text="پیشنهاد: آیکون PNG 512×512 | اسپلش PNG 1080×1920 | فرمت: PNG",
                  foreground="#666").pack(pady=2)
        g = ttk.LabelFrame(left, text="آیکون و رنگ‌ها"); g.pack(fill="x", padx=6, pady=4)
        ttk.Button(g, text="انتخاب آیکون (PNG)...", command=self.pick_icon).grid(row=0, column=0, padx=6)
        self.icon_lbl = ttk.Label(g, text="آیکون پیش‌فرض"); self.icon_lbl.grid(row=0, column=1, padx=6)
        self.refresh_icon_preview()
        for i, (k, lab) in enumerate([("color_primary", "رنگ اصلی"), ("color_dark", "رنگ تیره"), ("color_accent", "رنگ تأکیدی")]):
            tk.Button(g, text=lab, bg=self.cfg.get(k, "#00695C"), width=10,
                      command=lambda kk=k: self.pick_color(kk)).grid(row=1, column=i, padx=6, pady=4)
        g3 = ttk.LabelFrame(left, text="تایتل‌بار"); g3.pack(fill="x", padx=6, pady=4)
        ttk.Checkbutton(g3, text="نمایش تایتل‌بار (خاموش/روشن)", variable=self.bv("show_toolbar")).grid(row=0, column=0, sticky="w")
        ttk.Label(g3, text="عنوان تایتل‌بار (خالی = عنوان برنامه):").grid(row=1, column=0, sticky="e")
        ttk.Entry(g3, textvariable=self.sv("toolbar_title"), width=30).grid(row=1, column=1, sticky="w")
        g4 = ttk.LabelFrame(left, text="منوی سه‌نقطه (⋮)"); g4.pack(fill="x", padx=6, pady=4)
        self.menu_lb = tk.Listbox(g4, height=4, width=36, font=("Tahoma", 9), exportselection=False)
        self.menu_lb.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4)
        self.mi_title = tk.StringVar(); self.mi_type = tk.StringVar(value="url"); self.mi_value = tk.StringVar()
        ttk.Label(g4, text="عنوان گزینه:").grid(row=1, column=0, sticky="e", padx=3)
        ttk.Entry(g4, textvariable=self.mi_title, width=32).grid(row=1, column=1, sticky="ew", padx=3)
        ttk.Label(g4, text="نوع گزینه:").grid(row=2, column=0, sticky="e", padx=3)
        ttk.Combobox(g4, textvariable=self.mi_type, values=list(ACT_FA.keys()), width=24, state="readonly").grid(row=2, column=1, sticky="ew", padx=3)
        ttk.Label(g4, text="لینک یا متن:").grid(row=3, column=0, sticky="e", padx=3)
        ttk.Entry(g4, textvariable=self.mi_value, width=32).grid(row=3, column=1, sticky="ew", padx=3)
        ttk.Button(g4, text="➕ افزودن گزینه", command=self.menu_add).grid(row=4, column=0, columnspan=2, sticky="ew", padx=3, pady=2)
        ttk.Button(g4, text="حذف مورد انتخابی", command=self.menu_del).grid(row=5, column=0, sticky="ew", padx=3, pady=2)
        ttk.Button(g4, text="بازنشانی پیش‌فرض", command=self.menu_reset).grid(row=5, column=1, sticky="ew", padx=3, pady=2)
        ttk.Label(g4, text="برای نوع «لینک/متن» مقدار لازم است.", foreground="#666").grid(row=6, column=0, columnspan=2, sticky="w", padx=4)
        g4.columnconfigure(1, weight=1)
        self.menu_refresh()
        g2 = ttk.LabelFrame(left, text="اسپلش"); g2.pack(fill="x", padx=6, pady=4)
        ttk.Label(g2, text="مدت (میلی‌ثانیه):").grid(row=0, column=0, sticky="e", padx=3)
        ttk.Entry(g2, textvariable=self.sv("splash_duration"), width=10).grid(row=0, column=1, sticky="w", padx=3)
        ttk.Label(g2, text="متن زیر عنوان:").grid(row=1, column=0, sticky="e", padx=3)
        ttk.Entry(g2, textvariable=self.sv("splash_text"), width=32).grid(row=1, column=1, sticky="ew", padx=3)
        ttk.Button(g2, text="تصویر اسپلش (PNG)...", command=self.pick_splash).grid(row=2, column=0, columnspan=2, sticky="ew", padx=3, pady=3)
        g2.columnconfigure(1, weight=1)

        g5 = ttk.LabelFrame(left, text="تنظیمات نمایش در اپ اندروید")
        g5.pack(fill="x", padx=6, pady=4)
        ttk.Label(g5, text="تم پیش‌فرض اپ:").grid(row=0, column=0, sticky="e", padx=6, pady=3)
        ttk.Radiobutton(g5, text="سیستم", variable=self.sv("app_theme"), value="system").grid(row=1, column=0, sticky="e", padx=8, pady=2)
        ttk.Radiobutton(g5, text="روشن", variable=self.sv("app_theme"), value="light").grid(row=2, column=0, sticky="e", padx=8, pady=2)
        ttk.Radiobutton(g5, text="تیره", variable=self.sv("app_theme"), value="dark").grid(row=3, column=0, sticky="e", padx=8, pady=2)
        ttk.Label(g5, text="اندازه متن اولیه (٪):").grid(row=4, column=0, sticky="e", padx=6, pady=3)
        ttk.Spinbox(g5, from_=80, to=160, increment=5, textvariable=self.sv("web_font_percent"), width=10).grid(row=4, column=1, sticky="w", padx=6)
        ttk.Label(g5, text="Target SDK:").grid(row=5, column=0, sticky="e", padx=6, pady=3)
        ttk.Combobox(g5, textvariable=self.sv("target_sdk"), values=[35, 36], width=10, state="readonly").grid(row=5, column=1, sticky="w", padx=6)
        ttk.Label(g5, text="برای انتشار Google Play در سال ۲۰۲۶، API 36 را انتخاب کنید.",
                  foreground="#777", wraplength=650, justify="right").grid(row=6, column=0, columnspan=4, sticky="ew", padx=6, pady=3)
        ttk.Label(g5, text="کاربر پس از نصب می‌تواند از منوی اپ، تم و اندازه متن را تغییر دهد.",
                  foreground="#777", wraplength=650, justify="right").grid(row=7, column=0, columnspan=4, sticky="ew", padx=6, pady=3)
        g5.columnconfigure(1, weight=1)

    def tab_sign(self, nb):
        f = self._make_scrollable_tab(nb, " امضا و کلید ")
        g = ttk.LabelFrame(f, text="Keystore"); g.pack(fill="x", padx=6, pady=4)
        r = 0
        for lab, k in [("مسیر فایل .jks:", "keystore_path"), ("نام Alias:", "ks_alias"),
                       ("رمز Keystore:", "ks_pass"), ("رمز Key:", "kp_pass")]:
            ttk.Label(g, text=lab).grid(row=r, column=0, sticky="e")
            ttk.Entry(g, textvariable=self.sv(k), width=40, show="*" if "رمز" in lab else "").grid(row=r, column=1)
            r += 1
        ttk.Button(g, text="🔑 تولید کلید جدید (keytool)", command=self.do_genkey).grid(row=r, column=0, pady=6)
        ttk.Button(g, text="انتخاب فایل...", command=self.pick_ks).grid(row=r, column=1, sticky="w")
        ttk.Label(f, text="⚠ کلید را در جای امن نگه دارید؛ آپدیت اپ فقط با همان کلید ممکن است.",
                  foreground="#a33").pack(padx=8, anchor="e")

    def tab_prereq(self, nb):
        f = self._make_scrollable_tab(nb, " پیش‌نیازها ")
        g = ttk.LabelFrame(f, text="مسیر ابزارها (فیلدهای javac/keytool اختیاری‌اند؛ خودکار تشخیص داده می‌شوند)"); g.pack(fill="x", padx=6, pady=4)
        ttk.Label(g, text="Android SDK:").grid(row=0, column=0, sticky="e")
        ttk.Entry(g, textvariable=self.sv("android_home"), width=40).grid(row=0, column=1)
        ttk.Button(g, text="...", command=self.pick_sdk).grid(row=0, column=2)
        ttk.Label(g, text="build-tools:").grid(row=1, column=0, sticky="e")
        self.bt_combo = ttk.Combobox(g, textvariable=self.sv("build_tools"), width=20); self.bt_combo.grid(row=1, column=1, sticky="w")
        ttk.Label(g, text="platform:").grid(row=2, column=0, sticky="e")
        self.pl_combo = ttk.Combobox(g, textvariable=self.sv("platform"), width=20); self.pl_combo.grid(row=2, column=1, sticky="w")
        ttk.Label(g, text="javac (اختیاری):").grid(row=3, column=0, sticky="e")
        ttk.Entry(g, textvariable=self.sv("javac_path"), width=40).grid(row=3, column=1)
        self.javac_hint = ttk.Label(g, text=""); self.javac_hint.grid(row=3, column=2, sticky="w")
        ttk.Label(g, text="keytool (اختیاری):").grid(row=4, column=0, sticky="e")
        ttk.Entry(g, textvariable=self.sv("keytool_path"), width=40).grid(row=4, column=1)
        self.keytool_hint = ttk.Label(g, text=""); self.keytool_hint.grid(row=4, column=2, sticky="w")
        ttk.Label(g, text="bundletool.jar:").grid(row=5, column=0, sticky="e")
        ttk.Entry(g, textvariable=self.sv("bundletool_path"), width=40).grid(row=5, column=1)
        ttk.Label(g, text="Maven AAPT2 (ویژه AAB):").grid(row=6, column=0, sticky="e")
        ttk.Entry(g, textvariable=self.sv("aapt2_path"), width=40).grid(row=6, column=1)
        ttk.Button(g, text="🔍 اسکن و ذخیره", command=self.do_scan).grid(row=7, column=0, pady=6)
        ttk.Button(g, text="⬇ دانلود bundletool", command=self.download_bundletool).grid(row=7, column=1, pady=6, sticky="w")
        ttk.Button(g, text="⬇ دانلود AAPT2 رسمی برای AAB", command=self.download_aapt2).grid(row=8, column=1, pady=4, sticky="w")
        self.pr_txt = scrolledtext.ScrolledText(f, height=12, font=("Consolas", 9))
        self.pr_txt.pack(fill="both", expand=True, padx=6, pady=4)
        self.pr_txt.tag_config("ok", foreground="#070")
        self.pr_txt.tag_config("bad", foreground="#b00")
        self.pr_txt.tag_config("opt", foreground="#b60")
        self.after(300, self.do_scan)

    def tab_projects(self, nb):
        f = self._make_scrollable_tab(nb, " پروژه‌ها ")
        g = ttk.LabelFrame(f, text="ذخیره/بارگذاری پروژه نیمه‌تمام (%s)" % PROJ_EXT); g.pack(fill="x", padx=6, pady=4)
        ttk.Button(g, text="💾 ذخیره پروژه", command=self.save_project_as).grid(row=0, column=0, padx=6, pady=6)
        ttk.Button(g, text="📂 بازکردن پروژه", command=self.open_project).grid(row=0, column=1)
        ttk.Button(g, text="🆕 پروژه جدید", command=self.new_project).grid(row=0, column=2)
        g2 = ttk.LabelFrame(f, text="پروژه‌های اخیر"); g2.pack(fill="both", expand=True, padx=6, pady=4)
        self.recent_lb = tk.Listbox(g2, font=("Tahoma", 9))
        self.recent_lb.pack(fill="both", expand=True, padx=4, pady=4)
        self.recent_lb.bind("<Double-1>", lambda e: self.open_recent())
        self.refresh_recent()

    def tab_about(self, nb):
        f = self._make_scrollable_tab(nb, " درباره ما ")
        t = scrolledtext.ScrolledText(f, font=("Tahoma", 10), wrap="word")
        t.pack(fill="both", expand=True, padx=6, pady=4)
        t.insert("end", "%s  نسخه %s\nساخته‌شده توسط: %s\n\n" % (APP_NAME, APP_VER, AUTHOR))
        t.insert("end", "تبدیل وب‌سایت/HTML به APK امضاشده با ابزارهای Android SDK (aapt2, javac, d8, zipalign, apksigner)\n"
                        "امکانات نسخه ۲.۵: نوار عنوان سه‌حالته و قابل شخصی‌سازی، منوی شناور قابل ویرایش، صفحه آفلاین سفارشی، دانلود و ویبره،\n"
                        "پشتیبانی از Android API 36، همگام‌سازی مجوزها، نوتیفیکیشن محلی و حمایت از سازنده.\n\n")
        t.insert("end", "══════════ آموزش تولید کلید امضا (Keystore) ══════════\n\n")
        t.insert("end",
"""۱) از تب «امضا و کلید» مسیر فایل .jks و رمزها را وارد و روی «تولید کلید جدید» بزنید؛ یا با خط فرمان:

keytool -genkeypair -v -keystore my-release-key.jks -keyalg RSA -keysize 2048 -validity 10000 -alias my-alias -storepass RAMZ -keypass RAMZ -dname "CN=MyApp, O=sajjadef.ir, C=IR"

۲) پارامترها: keystore مسیر فایل | alias نام مستعار | validity اعتبار به روز (۱۰۰۰۰ ≈ ۲۷ سال) | storepass/keypass رمزها

۳) نکات: کلید و رمزها را گم نکنید؛ آپدیت فقط با همان کلید. اگر کلیدی نگیرید، کلید debug خودکار ساخته می‌شود.
""")
        t.config(state="disabled")

    def tab_support(self, nb):
        f = ttk.Frame(nb)
        nb.add(f, text=" حمایت از سازنده ")
        panel = ttk.Frame(f)
        panel.pack(expand=True, fill="both", padx=24, pady=24)
        ttk.Label(panel, text="پشتیبانی و ارتباط با سازنده", font=("Tahoma", 15, "bold")).pack(pady=(48, 14))
        ttk.Label(panel, text="برای گزارش خطا، پیشنهاد قابلیت جدید یا دریافت راهنمایی فنی از صفحه پشتیبانی استفاده کنید.",
                  wraplength=760, justify="center").pack(pady=8)
        ttk.Label(panel, text="https://sajjadef.ir/support", foreground="#1683d8").pack(pady=8)
        ttk.Button(panel, text="باز کردن صفحه پشتیبانی", command=self.open_support).pack(pady=12)
        ttk.Label(panel, text="این برنامه به‌صورت تک‌فایل Python توزیع می‌شود.", foreground="#777").pack(pady=12)

    def open_support(self):
        import webbrowser
        webbrowser.open("https://sajjadef.ir/support")

    def pick_local(self):
        d = filedialog.askdirectory()
        if d: self.sv("local_path").set(d)
    def pick_out(self):
        d = filedialog.askdirectory()
        if d: self.sv("output_dir").set(d)
    def pick_sdk(self):
        d = filedialog.askdirectory()
        if d: self.sv("android_home").set(d); self.do_scan()
    def pick_ks(self):
        p = filedialog.askopenfilename(filetypes=[("Keystore", "*.jks *.keystore")])
        if p: self.sv("keystore_path").set(p)
    def pick_icon(self):
        p = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
        if p:
            self.sv("icon_path").set(p); self.refresh_icon_preview()
    def pick_splash(self):
        p = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
        if p: self.sv("splash_image").set(p)
    def pick_color(self, k):
        r, h = colorchooser.askcolor(self.cfg.get(k, "#00695C"))
        if h:
            self.sv(k).set(h); self.cfg[k] = h
            self.preview()
    def refresh_icon_preview(self):
        try:
            p = self.cfg.get("icon_path")
            if p and Path(p).exists():
                base = tk.PhotoImage(file=p)
            else:
                tmp = Path(tempfile.gettempdir()) / "ew2a_icon.png"
                tmp.write_bytes(make_png(96, hex2rgb(self.cfg.get("color_primary", "#00695C")),
                                         hex2rgb(self.cfg.get("color_accent", "#4DD0E1"))))
                base = tk.PhotoImage(file=str(tmp))
            self._img = base
            fct = max(1, base.width() // 80)
            self._pv_img = base.subsample(fct, fct)
            if hasattr(self, "icon_lbl"):
                self.icon_lbl.config(text=(Path(p).name if p and Path(p).exists() else "آیکون پیش‌فرض"))
            self.preview()
        except Exception:
            pass
    def preview(self):
        try:
            c = getattr(self, "pv_canvas", None)
            if not c: return
            c.delete("all")
            W, H = 260, 430
            prim = self.cfg.get("color_primary", "#00695C"); dark = self.cfg.get("color_dark", "#003230")
            c.create_rectangle(0, 0, W, H, fill="#fafafa", outline="#888")
            c.create_rectangle(0, 0, W, 18, fill=dark, outline=dark)
            top = 18
            if self.bv("show_toolbar").get():
                c.create_rectangle(0, 18, W, 56, fill=prim, outline=prim)
                tt = self.sv("toolbar_title").get() or self.sv("app_title").get()
                c.create_text(10, 37, text=tt, fill="white", anchor="w", font=("Tahoma", 11, "bold"))
                c.create_text(W - 12, 37, text="⋮", fill="white", anchor="e", font=("Tahoma", 16, "bold"))
                top = 56
            c.create_rectangle(0, top, W, H, fill=prim, outline=prim)
            img = getattr(self, "_pv_img", None)
            if img: c.create_image(W / 2, top + 110, image=img)
            c.create_text(W / 2, top + 210, text=self.sv("app_title").get(), fill="white", font=("Tahoma", 15, "bold"))
            c.create_text(W / 2, top + 235, text=self.sv("splash_text").get(), fill="white", font=("Tahoma", 9))
        except Exception:
            pass
    def menu_refresh(self):
        self.menu_lb.delete(0, "end")
        for it in (self.cfg.get("menu_items") or DEFAULT_MENU):
            self.menu_lb.insert("end", "%s  [%s]" % (it.get("t", ""), ACT_FA.get(it.get("a", ""), it.get("a", ""))))
    def menu_add(self):
        t = self.mi_title.get().strip()
        a = self.mi_type.get(); v = self.mi_value.get().strip()
        if not t: messagebox.showwarning("منو", "عنوان مورد را وارد کنید."); return
        if a in ("url", "text") and not v: messagebox.showwarning("منو", "برای لینک/متن، مقدار لازم است."); return
        items = copy.deepcopy(self.cfg.get("menu_items") or DEFAULT_MENU)
        items.append({"t": t, "a": a, "v": v})
        self.cfg["menu_items"] = items
        self.menu_refresh()
    def menu_del(self):
        sel = self.menu_lb.curselection()
        if not sel: return
        items = copy.deepcopy(self.cfg.get("menu_items") or DEFAULT_MENU)
        if items: items.pop(sel[0])
        self.cfg["menu_items"] = items
        self.menu_refresh()
    def menu_reset(self):
        self.cfg["menu_items"] = [dict(x) for x in DEFAULT_MENU]
        self.menu_refresh()

    def do_scan(self):
        self.collect()
        res, ah, bt = scan_prereqs(self.cfg)
        self.pr_txt.config(state="normal"); self.pr_txt.delete("1.0", "end")
        for name, ok, det in res:
            tag = "ok" if ok is True else ("opt" if ok == "opt" else "bad")
            pre = "[✔] " if ok is True else ("[~] " if ok == "opt" else "[✘] ")
            self.pr_txt.insert("end", pre + name + "  →  " + det + "\n", tag)
        self.pr_txt.config(state="disabled")
        jv = self.cfg.get("javac_path") or detect_jdk_tool("javac")
        kt = self.cfg.get("keytool_path") or detect_jdk_tool("keytool")
        self.javac_hint.config(text=("✔ خودکار: " + jv) if jv else "✘ پیدا نشد", foreground=("#070" if jv else "#b00"))
        self.keytool_hint.config(text=("✔ خودکار: " + kt) if kt else "✘ پیدا نشد", foreground=("#070" if kt else "#b00"))
        if ah:
            bts = [p.name for p in Path(ah, "build-tools").iterdir() if re.match(r"\d+(\.\d+)+", p.name)] if Path(ah, "build-tools").is_dir() else []
            pls = [p.name for p in Path(ah, "platforms").glob("android-*")] if Path(ah, "platforms").is_dir() else []
            self.bt_combo["values"] = bts; self.pl_combo["values"] = pls
            if not self.sv("build_tools").get() and bts: self.sv("build_tools").set(sorted(bts, key=lambda v: [int(x) for x in re.findall(r"\d+", v)])[-1])
            if not self.sv("platform").get() and pls: self.sv("platform").set(sorted(pls)[-1])
        save_cfg(self.cfg)

    def download_bundletool(self):
        import urllib.request
        dest = Path.home() / ".easy_web2android" / "bundletool.jar"
        url = "https://github.com/google/bundletool/releases/latest/download/bundletool.jar"
        self.log("در حال دانلود bundletool.jar از GitHub...")
        def work():
            temp = dest.with_suffix(".jar.download")
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                request = urllib.request.Request(url, headers={"User-Agent": "EasyWeb2AndroidApp/2"})
                with urllib.request.urlopen(request, timeout=120) as response, temp.open("wb") as output:
                    shutil.copyfileobj(response, output)
                if not zipfile.is_zipfile(temp):
                    raise RuntimeError("فایل دریافت‌شده JAR/ZIP معتبر نیست؛ دانلود ناقص یا صفحه خطا دریافت شده است.")
                os.replace(str(temp), str(dest))
                def done():
                    self.sv("bundletool_path").set(str(dest))
                    self.cfg["bundletool_path"] = str(dest)
                    save_cfg(self.cfg); self.log("✔ دانلود و اعتبارسنجی شد: " + str(dest)); self.do_scan()
                self.after(0, done)
            except Exception as exc:
                try: temp.unlink(missing_ok=True)
                except Exception: pass
                message = str(exc)
                self.after(0, lambda msg=message: self.log("✘ دانلود ناموفق: %s | لینک دستی: %s" % (msg, url)))
        threading.Thread(target=work, daemon=True).start()

    def download_aapt2(self):
        self.log("در حال دریافت نسخه پایدار AAPT2 از Google Maven...")
        def worker():
            import urllib.request
            import xml.etree.ElementTree as ET
            metadata_url = "https://dl.google.com/dl/android/maven2/com/android/tools/build/aapt2/maven-metadata.xml"
            try:
                request = urllib.request.Request(metadata_url, headers={"User-Agent": "EasyWeb2AndroidApp/2"})
                with urllib.request.urlopen(request, timeout=35) as response:
                    metadata = ET.fromstring(response.read())
                version = (metadata.findtext(".//release") or metadata.findtext(".//latest") or "").strip()
                if not version:
                    raise RuntimeError("نسخه release در Maven metadata پیدا نشد.")
                filename = "aapt2-%s-windows.jar" % version
                url = "https://dl.google.com/dl/android/maven2/com/android/tools/build/aapt2/%s/%s" % (version, filename)
                request = urllib.request.Request(url, headers={"User-Agent": "EasyWeb2AndroidApp/2"})
                with urllib.request.urlopen(request, timeout=90) as response:
                    payload = response.read()
                root = Path.home() / ".easy_web2android" / "aapt2" / version
                root.mkdir(parents=True, exist_ok=True)
                jar_path = root / filename
                jar_path.write_bytes(payload)
                with zipfile.ZipFile(jar_path, "r") as archive:
                    names = archive.namelist()
                    exe_names = [n for n in names if Path(n).name.lower() in ("aapt2.exe", "aapt2")]
                    if not exe_names:
                        raise RuntimeError("فایل اجرایی AAPT2 داخل بسته رسمی پیدا نشد.")
                    for member in names:
                        info = archive.getinfo(member)
                        if info.is_dir():
                            continue
                        target = (root / member).resolve()
                        if root.resolve() not in target.parents and target != root.resolve():
                            raise RuntimeError("مسیر غیرمجاز در آرشیو AAPT2 شناسایی شد.")
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.read(member))
                exe = next((root / n for n in exe_names if (root / n).is_file()), None)
                if exe is None:
                    exe = next((x for x in root.rglob("*") if x.is_file() and x.name.lower() in ("aapt2.exe", "aapt2")), None)
                if exe is None:
                    raise RuntimeError("استخراج فایل اجرایی AAPT2 ناموفق بود.")
                self._ui_queue.put(("call", (self._set_downloaded_aapt2, (str(exe), version))))
            except Exception as exc:
                self._ui_queue.put(("log", "✘ دریافت AAPT2 ناموفق بود: %s" % exc))
        threading.Thread(target=worker, name="ew2a-aapt2-download", daemon=True).start()

    def _set_downloaded_aapt2(self, path, version):
        self.sv("aapt2_path").set(path)
        self.cfg["aapt2_path"] = path
        save_cfg(self.cfg)
        self.log("✔ AAPT2 نسخه %s نصب شد: %s" % (version, path))
        self.do_scan()

    def do_genkey(self):
        self.collect()
        if not self.sv("ks_alias").get().strip():
            self.sv("ks_alias").set("release")
        if len(self.sv("ks_pass").get()) < 6:
            messagebox.showwarning("Keystore", "رمز Keystore باید حداقل ۶ کاراکتر باشد. از رمز اختصاصی و امن استفاده کنید.")
            return
        if not self.sv("kp_pass").get():
            self.sv("kp_pass").set(self.sv("ks_pass").get())
        if not self.sv("keystore_path").get():
            path = filedialog.asksaveasfilename(defaultextension=".jks", filetypes=[("Keystore", "*.jks")])
            if not path:
                return
            self.sv("keystore_path").set(path)
        self.collect()
        ok, output = gen_keystore(self.cfg, self.log)
        self.log(output)
        messagebox.showinfo("کلید امضا", "✔ کلید با موفقیت ساخته شد." if ok else "✘ خطا در ساخت کلید؛ گزارش را بررسی کنید.")
        save_cfg(self.cfg)

    def save_project_as(self):
        self.collect()
        path = filedialog.asksaveasfilename(defaultextension=PROJ_EXT,
            filetypes=[("Easy Web 2 Android Project", "*" + PROJ_EXT)])
        if not path:
            return
        path = str(Path(path).resolve())
        recent = list(self.cfg.get("recent", []))
        if path in recent:
            recent.remove(path)
        recent.insert(0, path)
        self.cfg["recent"] = recent[:8]
        data = copy.deepcopy(self.cfg)
        # Keep old project files readable, but do not persist sensitive signing passwords.
        data["ks_pass"] = ""
        data["kp_pass"] = ""
        temp = Path(path).with_suffix(Path(path).suffix + ".tmp")
        try:
            temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
            os.replace(str(temp), path)
        except Exception as exc:
            messagebox.showerror("ذخیره پروژه", "ذخیره پروژه ناموفق بود:\n" + str(exc))
            return
        save_cfg(self.cfg)
        self.refresh_recent()
        self.log("پروژه ذخیره شد: " + path)

    def _apply_config_to_ui(self):
        for key, var in self.vars.items():
            value = self.cfg.get(key, DEFAULTS.get(key, ""))
            try:
                var.set(value)
            except tk.TclError:
                pass
        if hasattr(self, "pvars"):
            for perm, var in self.pvars.items():
                var.set(bool(self.cfg.get("perms", {}).get(perm, False)))
        if hasattr(self, "err_txt"):
            self.err_txt.delete("1.0", "end")
            self.err_txt.insert("1.0", self.cfg.get("error_html", ""))
        if hasattr(self, "menu_lb"):
            self.menu_refresh()
        if hasattr(self, "recent_lb"):
            self.refresh_recent()
        self.apply_desktop_theme()
        self.preview()

    def open_project(self, path=None):
        selected = path or filedialog.askopenfilename(filetypes=[("Project", "*" + PROJ_EXT)])
        if not selected:
            return
        try:
            data = json.loads(Path(selected).read_text("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("ساختار فایل پروژه باید یک Object باشد.")
            self.cfg = deep_merge(DEFAULTS, data)
            selected = str(Path(selected).resolve())
            recent = list(self.cfg.get("recent", []))
            if selected in recent:
                recent.remove(selected)
            recent.insert(0, selected)
            self.cfg["recent"] = recent[:8]
            save_cfg(self.cfg)
            self._apply_config_to_ui()
            self.log("پروژه بارگذاری شد: " + selected)
        except Exception as exc:
            messagebox.showerror("خطا", "فایل پروژه نامعتبر یا غیرقابل خواندن است:\n" + str(exc))

    def open_recent(self):
        selection = self.recent_lb.curselection()
        if selection:
            self.open_project(self.recent_lb.get(selection[0]))

    def refresh_recent(self):
        self.recent_lb.delete(0, "end")
        for item in self.cfg.get("recent", []):
            if Path(item).is_file():
                self.recent_lb.insert("end", item)

    def new_project(self):
        if self.building:
            messagebox.showwarning("پروژه جدید", "تا پایان ساخت فعلی، پروژه جدید ایجاد نکنید.")
            return
        if not messagebox.askyesno("پروژه جدید", "تنظیمات فعلی با مقادیر پیش‌فرض جایگزین شود؟"):
            return
        recent = copy.deepcopy(self.cfg.get("recent", []))
        self.cfg = copy.deepcopy(DEFAULTS)
        self.cfg["recent"] = recent
        self._apply_config_to_ui()
        save_cfg(self.cfg)
        self.log("پروژه جدید ایجاد شد.")

    def log(self, msg):
        if not hasattr(self, "logtxt") or self._closing:
            return
        self.logtxt.insert("end", str(msg) + "\n")
        try:
            lines = int(self.logtxt.index("end-1c").split(".")[0])
            if lines > 2500:
                self.logtxt.delete("1.0", "%d.0" % (lines - 2000))
        except Exception:
            pass
        self.logtxt.see("end")

    def _collect_full_report(self):
        visible = self.logtxt.get("1.0", "end-1c") if hasattr(self, "logtxt") else ""
        try:
            log_path = Path.home() / ".easy_web2android" / "logs" / "easy_web2android_app.log"
            persistent = log_path.read_text("utf-8", errors="replace") if log_path.is_file() else ""
        except Exception as exc:
            persistent = "خواندن فایل لاگ ناموفق بود: %s" % exc
        sections = ["گزارش %s v%s" % (APP_NAME, APP_VER), "=" * 60,
                    "گزارش داخل برنامه:", visible]
        if persistent.strip():
            sections.extend(["", "گزارش تشخیصی ذخیره‌شده:", persistent])
        return "\n".join(sections).strip() + "\n"

    def copy_report(self):
        try:
            report = self._collect_full_report()
            self.clipboard_clear()
            self.clipboard_append(report)
            self.update_idletasks()
            self.build_status.set("گزارش کامل در کلیپ‌بورد کپی شد.")
            messagebox.showinfo("گزارش", "گزارش کامل در کلیپ‌بورد کپی شد.")
        except Exception as exc:
            messagebox.showerror("کپی گزارش", "کپی گزارش ناموفق بود:\n%s" % exc)

    def save_report(self):
        try:
            target = filedialog.asksaveasfilename(
                title="ذخیره گزارش ساخت", defaultextension=".txt",
                initialfile="easy_web2android_report.txt",
                filetypes=[("Text report", "*.txt"), ("All files", "*.*")])
            if not target:
                return
            Path(target).write_text(self._collect_full_report(), encoding="utf-8")
            self.build_status.set("گزارش ذخیره شد: %s" % Path(target).name)
            messagebox.showinfo("گزارش", "گزارش ذخیره شد:\n%s" % target)
        except Exception as exc:
            messagebox.showerror("ذخیره گزارش", "ذخیره گزارش ناموفق بود:\n%s" % exc)

    def clear_report(self):
        if not messagebox.askyesno("پاک‌کردن گزارش", "متن گزارش قابل مشاهده در پنجره پاک شود؟\nفایل لاگ تشخیصی روی دیسک برای بررسی خطاها باقی می‌ماند."):
            return
        self.logtxt.delete("1.0", "end")
        self.build_status.set("گزارش نمایشی پاک شد.")

    def open_log_file(self):
        path = Path.home() / ".easy_web2android" / "logs" / "easy_web2android_app.log"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch(exist_ok=True)
            if os.name == "nt":
                os.startfile(str(path))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as exc:
            messagebox.showerror("فایل لاگ", "بازکردن فایل لاگ ناموفق بود:\n%s\n\n%s" % (path, exc))

    def _open_path_in_file_manager(self, path):
        target = Path(path).expanduser()
        if os.name == "nt":
            os.startfile(str(target))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])

    def open_output_folder(self):
        try:
            self.collect()
            raw_folder = str(self.cfg.get("output_dir") or "").strip()
            if not raw_folder:
                raise RuntimeError("ابتدا پوشه خروجی را در تب «پروژه» مشخص کنید.")
            folder = Path(raw_folder).expanduser()
            folder.mkdir(parents=True, exist_ok=True)
            self._open_path_in_file_manager(folder)
        except Exception as exc:
            messagebox.showerror("پوشه خروجی", str(exc))

    def copy_output_path(self):
        path = str(getattr(self, "last_output_path", "") or "")
        if not path:
            messagebox.showinfo("مسیر خروجی", "هنوز خروجی‌ای در این نوبت ساخته نشده است.")
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(path)
            self.update_idletasks()
            self.build_status.set("مسیر آخرین خروجی کپی شد.")
        except Exception as exc:
            messagebox.showerror("کپی مسیر", str(exc))

    def run_build(self, kind):
        if self.building:
            return
        if kind not in ("apk", "aab", "gradle"):
            messagebox.showerror("ساخت", "نوع خروجی ناشناخته است: %s" % kind)
            return
        self.collect()
        try:
            snapshot = copy.deepcopy(self.cfg)
            save_cfg(self.cfg)
        except Exception as exc:
            messagebox.showerror("ساخت", "آماده‌سازی تنظیمات ناموفق بود:\n" + str(exc))
            return
        self.building = True
        for button in (self.btn_apk, self.btn_aab, self.btn_gradle):
            button.state(["disabled"])
        labels = {"apk": "ساخت فایل APK", "aab": "ساخت فایل AAB", "gradle": "خروجی پروژه Android Studio / Gradle"}
        self.build_status.set("در حال %s؛ لطفاً برنامه را نبندید..." % labels[kind])
        self.progress.start(12)
        self.log("━━━ شروع %s ━━━" % labels[kind])
        self.log("پوشه خروجی: %s" % snapshot.get("output_dir", ""))
        result = {"path": None}
        def worker():
            try:
                builder = Builder(snapshot, lambda message: self._ui_queue.put(("log", message)))
                if kind == "apk":
                    result["path"] = builder.build_apk()
                elif kind == "aab":
                    result["path"] = builder.build_aab()
                else:
                    result["path"] = builder.export_gradle()
            except Exception as exc:
                self._ui_queue.put(("log", "✘ خطا: " + str(exc)))
                logging.exception("Build failed")
            finally:
                self._ui_queue.put(("build_done", result["path"]))
        threading.Thread(target=worker, name="ew2a-build", daemon=True).start()

RUN_BAT = '@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\nwhere py >nul 2>nul\r\nif not errorlevel 1 (\r\n  py -3 easy_web2android_app_v2_6_0.py\r\n) else (\r\n  python easy_web2android_app_v2_6_0.py\r\n)\r\nif errorlevel 1 pause\r\n' 
README = """# ایزی وب تو اندروید اپ v%s

نسخه تک‌فایل Python برای Windows؛ فایل اصلی `easy_web2android_app_v2_6_0.py` است.

در نوار بالای برنامه دکمه‌های ساخت APK، ساخت AAB و خروجی پروژه Android Studio قرار دارند. پنل پایینی نیز امکان کپی، ذخیره، پاک‌کردن گزارش نمایشی و بازکردن فایل لاگ را فراهم می‌کند.

## اجرا
- Python 3.9 یا جدیدتر
- اجرا با `run.bat` یا دستور `python easy_web2android_app_v2_6_0.py`
- ساخت بسته قابل‌انتقال با دستور `python easy_web2android_app_v2_6_0.py --pack`

## ساخت APK
Android SDK Platform 36، Android Build-tools و JDK 17 یا سازگار لازم است. برای AAB علاوه بر این‌ها bundletool، Maven AAPT2 و Java لازم است.
برای انتشار رسمی از Keystore اختصاصی Release استفاده کنید؛ کلید Debug خودکار فقط برای آزمایش و نصب تستی است و برای انتشار عمومی مناسب نیست.

## قابلیت‌های مهم نسخه 2.6.0
- حفظ پروژه‌های قدیمی `.ew2a` و تنظیمات نسخه‌های قبل
- نوار عنوان سفارشی با حالت جدا، روی محتوا و شفاف؛ رنگ، ارتفاع، عنوان و دکمه‌های قابل تنظیم
- منوی شناور متصل به دکمه سه‌نقطه با ۸ گزینه پیش‌فرض قابل فعال‌سازی و مرتب‌سازی
- صفحه آفلاین داخلی یا HTML سفارشی، تلاش مجدد و جلوگیری از خطای کاذب منابع فرعی
- دانلود فایل با DownloadManager، مجوزهای متناسب با نسخه اندروید و ویبره واقعی
- بازگشت مرحله‌ای در WebView، تم روشن/تیره/سیستمی و اندازه متن
- تب «حمایت از سازنده»: https://sajjadef.ir/support
- دکمه‌های ثابت و همیشه‌قابل‌مشاهده برای ساخت APK، AAB و خروجی Android Studio / Gradle
- پنل گزارش با کپی گزارش کامل، ذخیره گزارش TXT، پاک‌کردن گزارش نمایشی و بازکردن فایل لاگ
- ثبت خطاهای برنامه در پوشه لاگ کاربر

## محدودیت‌ها
اعلان محلی جایگزین FCM نیست. تحویل اعلان در Android به مجوز کاربر، محدودیت‌های باتری و سیاست سیستم‌عامل وابسته است. فایل APK/AAB باید روی دستگاه واقعی و نسخه‌های هدف آزمایش شود.
""" % APP_VER

def pack_zip():
    here = Path(__file__).resolve()
    out = here.with_name("EasyWeb2AndroidApp_v%s.zip" % APP_VER)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(here, "easy_web2android_app_v2_6_0.py")
        z.writestr("run.bat", RUN_BAT)
        z.writestr("README_FA.md", README)
    print("✔ فایل ZIP آماده شد:", out)


# ============================================================================
# v2.5 runtime/build overrides
# ============================================================================

def _ew2a_offline_html(cfg):
    # Return the packaged offline page; a selected file takes precedence.
    custom_path = str(cfg.get("error_html_path") or "").strip()
    if custom_path:
        path = Path(custom_path).expanduser()
        if not path.is_file():
            raise RuntimeError("فایل صفحه آفلاین انتخاب‌شده وجود ندارد: %s" % path)
        html = path.read_text("utf-8", errors="replace")
    elif cfg.get("error_page") == "custom" and str(cfg.get("error_html") or "").strip():
        html = str(cfg.get("error_html"))
    else:
        title = xesc(str(cfg.get("app_title") or APP_NAME))
        color = str(cfg.get("color_primary") or "#00695C")
        html = ("<!doctype html><html lang='fa' dir='rtl'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>عدم اتصال به اینترنت</title></head>"
                "<body style='margin:0;min-height:100vh;display:grid;place-items:center;"
                "font-family:sans-serif;background:#f3f5f7;color:#202124;text-align:center;padding:24px;box-sizing:border-box'>"
                "<main style='max-width:520px;background:white;padding:28px;border-radius:18px;"
                "box-shadow:0 8px 30px #0001'><div style='font-size:42px'>⌁</div>"
                "<h2>اتصال اینترنت شما قطع می‌باشد</h2>"
                "<p>لطفاً اتصال اینترنت خود را بررسی کنید و سپس دوباره تلاش کنید.</p>"
                "<p style='color:#777;font-size:13px'>%s</p>"
                "<a href='ew2a://retry' style='display:inline-block;padding:12px 24px;"
                "border-radius:9px;background:%s;color:white;text-decoration:none'>تلاش مجدد</a>"
                "</main></body></html>" % (title, xesc(color)))
    if "ew2a://retry" not in html:
        html += ("<div style='text-align:center;padding:18px'>"
                 "<a href='ew2a://retry'>تلاش مجدد / Refresh</a></div>")
    html = html.replace("__TITLE__", xesc(str(cfg.get("app_title") or APP_NAME)))
    return html


def _ew2a_copy_offline_resources(cfg, assets_dir):
    # Copy local files referenced by custom offline HTML; never copy external URLs
    # or paths that escape the selected HTML file's directory.
    custom_path = str(cfg.get("error_html_path") or "").strip()
    if not custom_path:
        return 0
    from urllib.parse import unquote
    source = Path(custom_path).expanduser().resolve()
    root = source.parent
    assets_dir = Path(assets_dir).resolve()
    html = source.read_text("utf-8", errors="replace")

    def find_refs(content):
        refs = re.findall(r"(?:src|href)\s*=\s*[\x22\x27]([^\x22\x27]+)[\x22\x27]", content, flags=re.I)
        refs += re.findall(r"url\(\s*[\x22\x27]?([^\x22\x27)]+)[\x22\x27]?\s*\)", content, flags=re.I)
        refs += re.findall(r"@import\s+[\x22\x27]([^\x22\x27]+)[\x22\x27]", content, flags=re.I)
        return refs

    queue = [(ref, root) for ref in find_refs(html)]
    copied = set()
    total_bytes = 0
    while queue and len(copied) < 500:
        ref, base_dir = queue.pop(0)
        ref = str(ref).strip()
        if not ref or ref.startswith(("#", "//")) or re.match(r"^[a-z][a-z0-9+.-]*:", ref, re.I):
            continue
        local = unquote(ref.split("#", 1)[0].split("?", 1)[0]).replace("\\", "/").lstrip("/")
        if not local:
            continue
        candidate = (base_dir / local).resolve()
        try:
            relative = candidate.relative_to(root)
        except ValueError:
            continue
        if candidate in copied or not candidate.is_file():
            continue
        try:
            size = candidate.stat().st_size
            if size > 10 * 1024 * 1024 or total_bytes + size > 50 * 1024 * 1024:
                continue
            destination = assets_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(candidate, destination)
            copied.add(candidate)
            total_bytes += size
            if candidate.suffix.lower() == ".css":
                queue.extend((item, candidate.parent) for item in find_refs(candidate.read_text("utf-8", errors="replace")))
        except OSError:
            logging.exception("Could not copy offline resource: %s", candidate)
    return len(copied)


def _ew2a_menu_definitions(cfg):
    labels = {
        "home": "خانه", "reload": "بارگذاری مجدد", "display": "تنظیمات نمایش",
        "settings": "تنظیمات صفحه", "about": "درباره برنامه", "support": "حمایت از سازنده",
        "share": "اشتراک‌گذاری", "exit": "خروج"
    }
    actions = {k: k for k in labels}
    values = {k: "" for k in labels}
    visibility = cfg.get("menu_visibility") if isinstance(cfg.get("menu_visibility"), dict) else {}
    order = cfg.get("menu_order") if isinstance(cfg.get("menu_order"), list) else list(labels)
    ordered = []
    for key in order + list(labels):
        if key in labels and key not in ordered and visibility.get(key, True):
            ordered.append(key)
    custom = cfg.get("menu_items") or []
    legacy_defaults = {("خانه", "home", ""), ("اشتراک‌گذاری", "share", ""), ("خروج", "exit", "")}
    for index, item in enumerate(custom):
        if not isinstance(item, dict):
            continue
        title = str(item.get("t") or "گزینه سفارشی")
        action = str(item.get("a") or "text")
        value = str(item.get("v") or "")
        if (title, action, value) in legacy_defaults:
            continue
        ordered.append("custom_%d" % index)
        labels["custom_%d" % index] = title
        actions["custom_%d" % index] = action
        values["custom_%d" % index] = value
    return [(key, labels[key], actions[key], values[key]) for key in ordered]


def gen_manifest(cfg):
    package = str(cfg.get("package", "ir.sajjadef.easyweb"))
    if not re.match(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$", package):
        raise ValueError("نام پکیج معتبر نیست (مثل ir.sajjadef.myapp).")
    # Internet/network are core app requirements; legacy storage permission is
    # limited to Android 9 and below, where DownloadManager needs it.
    perms = dict(cfg.get("perms") or {})
    perms["INTERNET"] = True
    perms["ACCESS_NETWORK_STATE"] = True
    if cfg.get("gps"):
        perms["ACCESS_FINE_LOCATION"] = True
        perms["ACCESS_COARSE_LOCATION"] = True
    if cfg.get("push"):
        perms["POST_NOTIFICATIONS"] = True
        perms["RECEIVE_BOOT_COMPLETED"] = True
    if cfg.get("vibration_enabled", True):
        perms["VIBRATE"] = bool(perms.get("VIBRATE", False))
    allowed = set(PERM_LIST) | {"RECEIVE_BOOT_COMPLETED"}
    plist = []
    for name, enabled in perms.items():
        if not enabled or name not in allowed or name in ("READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"):
            continue
        plist.append('  <uses-permission android:name="android.permission.%s" />' % name)
    # Downloads through DownloadManager require no storage permission on Android
    # 10+, and the legacy WRITE permission is explicitly capped at API 28.
    if cfg.get("download_enabled", True):
        plist.append('  <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" android:maxSdkVersion="28" />')
    if perms.get("READ_EXTERNAL_STORAGE"):
        plist.append('  <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" android:maxSdkVersion="32" />')
    host = urlparse(str(cfg.get("url", ""))).hostname or ""
    deep = ""
    if cfg.get("deep_link") and cfg.get("web_type") == "url" and host:
        scheme = "https" if str(cfg.get("url", "")).startswith("https://") else "http"
        deep = ("<intent-filter><action android:name=\"android.intent.action.VIEW\" />"
                "<category android:name=\"android.intent.category.DEFAULT\" />"
                "<category android:name=\"android.intent.category.BROWSABLE\" />"
                "<data android:scheme=\"%s\" android:host=\"%s\" /></intent-filter>" % (xesc(scheme), xesc(host)))
    cleartext = ' android:usesCleartextTraffic="true"' if str(cfg.get("url", "")).startswith("http://") else ' android:usesCleartextTraffic="false"'
    receivers = ""
    if cfg.get("push"):
        receivers = '''
    <receiver android:name=".NotifyReceiver" android:enabled="true" android:exported="false" />
    <receiver android:name=".BootReceiver" android:enabled="true" android:exported="true">
      <intent-filter><action android:name="android.intent.action.BOOT_COMPLETED" /></intent-filter>
    </receiver>'''
    return '''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
  package="%s" android:versionCode="%s" android:versionName="%s">
  <uses-sdk android:minSdkVersion="21" android:targetSdkVersion="%s" />
%s
  <application android:label="@string/app_name" android:icon="@drawable/icon"
    android:allowBackup="false" android:supportsRtl="true" android:hardwareAccelerated="true"
    android:theme="@style/AppThemeLightNoActionBar"%s>
    <activity android:name=".MainActivity" android:exported="true"
      android:screenOrientation="%s"
      android:configChanges="orientation|screenSize|keyboardHidden"
      android:windowSoftInputMode="adjustResize">
      <intent-filter><action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" /></intent-filter>
      %s
    </activity>%s
  </application>
</manifest>''' % (package, safe_int(cfg.get("version_code"), 1, 1),
                 xesc(str(cfg.get("version_name", "1.0"))), safe_int(cfg.get("target_sdk"), 36, 28, 36),
                 "\n".join(plist), cleartext, ORIENT_MAP.get(cfg.get("orientation"), "unspecified"), deep, receivers)


def gen_res(cfg):
    strings = '<resources><string name="app_name">%s</string></resources>' % xesc(cfg.get("app_title", APP_NAME))
    colors = '''<resources>
  <color name="primary">%s</color><color name="primary_dark">%s</color>
  <color name="accent">%s</color>
  <color name="surface_light">#FFFFFFFF</color><color name="surface_dark">#FF202124</color>
</resources>''' % (cfg.get("color_primary", "#00695C"), cfg.get("color_dark", "#003230"), cfg.get("color_accent", "#4DD0E1"))
    styles = '''<resources>
  <style name="AppThemeLightNoActionBar" parent="android:Theme.Material.Light.NoActionBar">
    <item name="android:colorPrimary">@color/primary</item>
    <item name="android:colorPrimaryDark">@color/primary_dark</item>
    <item name="android:colorAccent">@color/accent</item>
    <item name="android:windowLightStatusBar">true</item>
    <item name="android:windowActionModeOverlay">true</item>
  </style>
  <style name="AppThemeDarkNoActionBar" parent="android:Theme.Material.NoActionBar">
    <item name="android:colorPrimary">@color/primary</item>
    <item name="android:colorPrimaryDark">@color/primary_dark</item>
    <item name="android:colorAccent">@color/accent</item>
    <item name="android:windowLightStatusBar">false</item>
    <item name="android:windowActionModeOverlay">true</item>
  </style>
  <style name="AppThemeLight" parent="android:Theme.Material.Light.NoActionBar">
    <item name="android:colorPrimary">@color/primary</item><item name="android:colorAccent">@color/accent</item>
  </style>
  <style name="AppThemeDark" parent="android:Theme.Material.NoActionBar">
    <item name="android:colorPrimary">@color/primary</item><item name="android:colorAccent">@color/accent</item>
  </style>
</resources>'''
    return strings, colors, styles


def gen_java(cfg):
    # Generate the embedded Android Activity with custom toolbar, menu, offline recovery and downloads.
    home = str(cfg.get("url") if cfg.get("web_type") == "url" else "file:///android_asset/www/index.html")
    title = str(cfg.get("app_title", APP_NAME))
    package = str(cfg.get("package", "ir.sajjadef.easyweb"))
    toolbar_mode = str(cfg.get("toolbar_mode", "separate"))
    if toolbar_mode not in ("separate", "overlay", "transparent"):
        toolbar_mode = "separate"
    toolbar_buttons = cfg.get("toolbar_buttons") if isinstance(cfg.get("toolbar_buttons"), list) else ["back", "home", "reload", "menu"]
    valid_buttons = {"back", "home", "reload", "menu"}
    toolbar_buttons = [x for x in toolbar_buttons if x in valid_buttons]
    menu_rows = _ew2a_menu_definitions(cfg)
    ids = [x[0] for x in menu_rows]
    menu_titles = [x[1] for x in menu_rows]
    menu_actions = [x[2] for x in menu_rows]
    menu_values = [x[3] for x in menu_rows]
    cache = {"nocache": "WebSettings.LOAD_NO_CACHE", "default": "WebSettings.LOAD_DEFAULT",
             "high": "WebSettings.LOAD_CACHE_ELSE_NETWORK"}.get(cfg.get("cache"), "WebSettings.LOAD_DEFAULT")
    def jarray(values):
        return "new String[]{" + ",".join('"%s"' % jstr(x) for x in values) + "}"
    buttons_java = []
    button_meta = {"back": ("‹", "بازگشت"), "home": ("⌂", "خانه"),
                   "reload": ("↻", "بارگذاری مجدد"), "menu": ("⋮", "منو")}
    for key in toolbar_buttons:
        symbol, desc = button_meta[key]
        buttons_java.append('addToolbarButton(bar, "%s", "%s", "%s");' % (key, jstr(symbol), jstr(desc)))
    err_path = bool(str(cfg.get("error_html_path") or "").strip()) or cfg.get("error_page") == "custom"
    live_title = bool(cfg.get("live_title"))
    gps = bool(cfg.get("gps"))
    push = bool(cfg.get("push"))
    no_screenshot = bool(cfg.get("no_screenshot"))
    fullscreen = bool(cfg.get("fullscreen"))
    pull_refresh = bool(cfg.get("pull_refresh"))
    popup_blocker = bool(cfg.get("popup_blocker"))
    javascript = bool(cfg.get("javascript", True))
    zoom = bool(cfg.get("zoom"))
    zoom_buttons = bool(cfg.get("zoom_buttons"))
    save_form = bool(cfg.get("save_form"))
    file_access = True  # required by the packaged offline asset
    cross_origin = bool(cfg.get("cross_origin")) and cfg.get("web_type") == "local"
    desktop_mode = bool(cfg.get("desktop_mode"))
    hide_scroll = not bool(cfg.get("scrollbars", True))
    disable_selection = not bool(cfg.get("text_selection", True))
    hide_toolbar = not bool(cfg.get("show_toolbar", True))
    toolbar_bg = str(cfg.get("toolbar_background", "#00695C"))
    toolbar_text = str(cfg.get("toolbar_text_color", "#FFFFFF"))
    toolbar_btn = str(cfg.get("toolbar_button_color", "#FFFFFF"))
    toolbar_height = safe_int(cfg.get("toolbar_height"), 56, 40, 88)
    title_size = safe_int(cfg.get("toolbar_title_size"), 18, 10, 32)
    btn_size = safe_int(cfg.get("toolbar_button_size"), 24, 12, 36)
    alpha = safe_int(cfg.get("toolbar_alpha"), 92, 0, 100)
    if toolbar_mode == "transparent":
        alpha = 0
    elif toolbar_mode == "overlay":
        alpha = max(20, alpha)
    if toolbar_mode == "separate":
        alpha = 100
    custom_title = str(cfg.get("toolbar_title") or title)
    default_font = safe_int(cfg.get("web_font_percent"), 100, 80, 160)
    custom_html = "true" if err_path else "false"

    lines = []
    a = lines.append
    a("package %s;" % package)
    a("import android.app.*; import android.content.*; import android.content.pm.PackageManager; import android.graphics.Color; import android.graphics.Typeface;")
    a("import android.net.Uri; import android.net.ConnectivityManager; import android.net.NetworkInfo; import android.os.*; import android.provider.Settings; import android.view.*;")
    a("import android.webkit.*; import android.widget.*; import android.text.TextUtils; import android.Manifest; import java.io.File; import java.util.Locale;")
    a("public class MainActivity extends Activity {")
    a("  private static final int REQ_GEO=7001, REQ_FILE=7002, REQ_DOWNLOAD=7004, REQ_NOTIFY=7003;")
    a('  private static final String PREFS="ew2a_settings", OFFLINE_URL="file:///android_asset/ew2a_offline.html";')
    a("  private WebView webView; private FrameLayout root; private LinearLayout toolbar; private LinearLayout contentColumn; private ProgressBar progress; private View splashView; private TextView titleView; private PopupWindow menuPopup; private View menuAnchor;")
    a("  private ValueCallback<Uri[]> fileCallback; private String pendingGeoOrigin; private GeolocationPermissions.Callback pendingGeoCallback; private String pendingDownloadUrl, pendingDownloadAgent, pendingDownloadDisposition, pendingDownloadMime; private String lastRequestedUrl; private boolean showingOffline=false, isLoadingOffline=false;")
    a('  private final String homeUrl="%s";' % jstr(home))
    a('  private final String appTitle="%s";' % jstr(title))
    a('  private final String toolbarTitle="%s";' % jstr(custom_title))
    a('  private final String aboutText="%s";' % jstr(cfg.get("about_text", "این برنامه با ایزی وب ساخته شده است.")))
    a('  private final String supportUrl="https://sajjadef.ir/support";')
    a('  private final String[] menuIds=%s;' % jarray(ids))
    a('  private final String[] menuTitles=%s;' % jarray(menu_titles))
    a('  private final String[] menuActions=%s;' % jarray(menu_actions))
    a('  private final String[] menuValues=%s;' % jarray(menu_values))
    a('  private final String toolbarMode="%s";' % toolbar_mode)
    a("  private final int toolbarHeight=%d, titleSize=%d, buttonSize=%d, toolbarAlpha=%d;" % (toolbar_height, title_size, btn_size, alpha))
    a('  private final String toolbarBackground="%s", toolbarTextColor="%s", toolbarButtonColor="%s";' % (jstr(toolbar_bg), jstr(toolbar_text), jstr(toolbar_btn)))
    a("  private int dp(float value){ return (int)(value*getResources().getDisplayMetrics().density+0.5f); }")
    a("  private int colorWithAlpha(String value,int percent){ int c=Color.parseColor(value); return Color.argb((int)(255f*percent/100f),Color.red(c),Color.green(c),Color.blue(c)); }")
    a('  private boolean isDarkMode(){ String mode=getSharedPreferences(PREFS,MODE_PRIVATE).getString("theme","%s"); if("dark".equals(mode)) return true; if("light".equals(mode)) return false; return (getResources().getConfiguration().uiMode & 0x30)==0x20; }' % jstr(cfg.get("app_theme", "system")))
    a("  @Override protected void onCreate(Bundle state){")
    a('    setTheme(isDarkMode()?R.style.AppThemeDarkNoActionBar:R.style.AppThemeLightNoActionBar); super.onCreate(state);')
    if no_screenshot:
        a("    getWindow().setFlags(WindowManager.LayoutParams.FLAG_SECURE,WindowManager.LayoutParams.FLAG_SECURE);")
    if fullscreen:
        a("    getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION);")
    a("    getWindow().setStatusBarColor(isDarkMode()?Color.rgb(20,20,20):Color.rgb(245,245,245));")
    a("    root=new FrameLayout(this); webView=new WebView(this); webView.setBackgroundColor(isDarkMode()?Color.rgb(32,33,36):Color.WHITE);")
    if not hide_toolbar and toolbar_mode == "separate":
        a("    contentColumn=new LinearLayout(this); contentColumn.setOrientation(LinearLayout.VERTICAL); root.addView(contentColumn,new FrameLayout.LayoutParams(-1,-1));")
        a("    toolbar=createToolbar(); contentColumn.addView(toolbar,new LinearLayout.LayoutParams(-1,dp(toolbarHeight))); contentColumn.addView(webView,new LinearLayout.LayoutParams(-1,0,1));")
    else:
        a("    root.addView(webView,new FrameLayout.LayoutParams(-1,-1));")
        if not hide_toolbar:
            a("    toolbar=createToolbar(); FrameLayout.LayoutParams tp=new FrameLayout.LayoutParams(-1,dp(toolbarHeight),Gravity.TOP); root.addView(toolbar,tp);")
    a("    progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal); progress.setMax(100); progress.setVisibility(View.GONE);")
    if not hide_toolbar and toolbar_mode == "separate":
        a("    FrameLayout.LayoutParams pp=new FrameLayout.LayoutParams(-1,dp(3),Gravity.TOP); pp.topMargin=dp(toolbarHeight); root.addView(progress,pp);")
    else:
        a("    FrameLayout.LayoutParams pp=new FrameLayout.LayoutParams(-1,dp(3),Gravity.TOP); pp.topMargin=%s; root.addView(progress,pp);" % ("dp(toolbarHeight)" if not hide_toolbar else "0"))
    a("    setContentView(root);")
    a("    SharedPreferences prefs=getSharedPreferences(PREFS,MODE_PRIVATE); int font=Math.max(80,Math.min(160,prefs.getInt(\"font_percent\",%d))); WebSettings ws=webView.getSettings(); ws.setTextZoom(font);" % default_font)
    a("    ws.setJavaScriptEnabled(%s); ws.setDomStorageEnabled(true); ws.setSupportZoom(%s); ws.setBuiltInZoomControls(%s); ws.setDisplayZoomControls(%s);" % (str(javascript).lower(), str(zoom or zoom_buttons).lower(), str(zoom or zoom_buttons).lower(), str(zoom_buttons).lower()))
    a("    ws.setSaveFormData(%s); ws.setGeolocationEnabled(%s); ws.setAllowFileAccess(true); ws.setAllowContentAccess(true); ws.setAllowFileAccessFromFileURLs(false); ws.setAllowUniversalAccessFromFileURLs(%s); ws.setJavaScriptCanOpenWindowsAutomatically(false); ws.setSupportMultipleWindows(false);" % (str(save_form).lower(), str(gps).lower(), str(cross_origin).lower()))
    a("    ws.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW); try{ if(Build.VERSION.SDK_INT>=26) ws.setSafeBrowsingEnabled(true); }catch(Exception ignored){} ws.setCacheMode(%s);" % cache)
    if desktop_mode:
        a("    ws.setUseWideViewPort(true); ws.setLoadWithOverviewMode(true);")
    if cfg.get("hide_webview_ua") or desktop_mode:
        a('    String ua=ws.getUserAgentString().replace("Version/4.0","");')
    else:
        a('    String ua=ws.getUserAgentString();')
    if cfg.get("hide_android_ua") or desktop_mode:
        a('    ua=ua.replaceAll("\\\\(Linux;[^)]*\\\\)","(Windows NT 10.0; Win64; x64)").replace("Mobile ","");')
    a("    ws.setUserAgentString(ua);")
    if hide_scroll:
        a("    webView.setVerticalScrollBarEnabled(false); webView.setHorizontalScrollBarEnabled(false);")
    if disable_selection:
        a("    webView.setOnLongClickListener(v->true);")
    a("    webView.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);")
    if pull_refresh:
        a("    webView.setOnTouchListener(new View.OnTouchListener(){float downY; public boolean onTouch(View v,MotionEvent e){if(e.getAction()==MotionEvent.ACTION_DOWN)downY=e.getY(); if(e.getAction()==MotionEvent.ACTION_UP && !webView.canScrollVertically(-1) && e.getY()-downY>dp(90)){if(showingOffline)retryHome();else webView.reload();} return false;}});")
    a("    webView.setWebViewClient(new WebViewClient(){")
    a("      @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return routeUrl(r.getUrl().toString());}")
    a("      @SuppressWarnings(\"deprecation\") @Override public boolean shouldOverrideUrlLoading(WebView v,String url){return routeUrl(url);}")
    a("      @Override public void onPageStarted(WebView v,String url,android.graphics.Bitmap icon){super.onPageStarted(v,url,icon); if(url!=null && url.startsWith(OFFLINE_URL)){showingOffline=true;isLoadingOffline=true;}else{isLoadingOffline=false;showingOffline=false;if(url!=null && !url.startsWith(\"about:\"))lastRequestedUrl=url;} progress.setVisibility(View.VISIBLE);progress.setProgress(0);}")
    a("      @Override public void onPageFinished(WebView v,String url){super.onPageFinished(v,url);progress.setVisibility(View.GONE); if(url!=null && url.startsWith(OFFLINE_URL)){showingOffline=true;isLoadingOffline=false;}}")
    a("      @Override public void onReceivedError(WebView v,WebResourceRequest r,WebResourceError e){if(Build.VERSION.SDK_INT>=23 && r!=null && r.isForMainFrame() && !isLoadingOffline){showOfflinePage(e==null?\"خطای اتصال\":String.valueOf(e.getDescription()));}}")
    a("      @SuppressWarnings(\"deprecation\") @Override public void onReceivedError(WebView v,int code,String desc,String failing){if(Build.VERSION.SDK_INT<23 && failing!=null && failing.equals(v.getUrl()) && !failing.startsWith(OFFLINE_URL) && !isLoadingOffline){showOfflinePage(desc);}}")
    a("      @Override public void onReceivedHttpError(WebView v,WebResourceRequest r,WebResourceResponse response){if(Build.VERSION.SDK_INT>=23 && r!=null && r.isForMainFrame() && response!=null && response.getStatusCode()>=400 && !isLoadingOffline){showOfflinePage(\"HTTP \"+response.getStatusCode());}}")
    a("      @Override public boolean onRenderProcessGone(WebView v,android.webkit.RenderProcessGoneDetail detail){try{if(v.getParent() instanceof ViewGroup)((ViewGroup)v.getParent()).removeView(v);v.destroy();}catch(Exception ignored){} if(!isFinishing()){Toast.makeText(MainActivity.this,\"موتور نمایش وب متوقف شد؛ صفحه در حال بازیابی است.\",Toast.LENGTH_LONG).show(); new Handler().postDelayed(()->{if(!isFinishing())recreate();},250);} return true;}")
    a("    });")
    a("    webView.setWebChromeClient(new WebChromeClient(){")
    a("      @Override public void onProgressChanged(WebView v,int value){progress.setProgress(value);progress.setVisibility(value>=100?View.GONE:View.VISIBLE);}")
    if live_title:
        a("      @Override public void onReceivedTitle(WebView v,String title){if(titleView!=null && title!=null && !title.trim().isEmpty())titleView.setText(title);}")
    if gps:
        a("      @Override public void onGeolocationPermissionsShowPrompt(String origin,GeolocationPermissions.Callback callback){grantGeo(origin,callback);}")
    a("      @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> cb,FileChooserParams params){if(fileCallback!=null)fileCallback.onReceiveValue(null);fileCallback=cb;try{Intent intent=params.createIntent();startActivityForResult(intent,REQ_FILE);return true;}catch(Exception ex){fileCallback=null;Toast.makeText(MainActivity.this,\"انتخاب‌گر فایل در دسترس نیست\",Toast.LENGTH_SHORT).show();return false;}}")
    if popup_blocker:
        a("      @Override public boolean onCreateWindow(WebView v,boolean dialog,boolean userGesture,android.os.Message resultMsg){return false;}")
    a("    });")
    if cfg.get("download_enabled", True):
        a("    webView.setDownloadListener((url,agent,disposition,mime,length)->startDownload(url,agent,disposition,mime));")
    a("    createNotificationChannel();")
    if push:
        a("    requestNotificationPermission(); scheduleNotifications(this);")
    if gps:
        a("    if(Build.VERSION.SDK_INT>=23 && checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)!=PackageManager.PERMISSION_GRANTED && checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)!=PackageManager.PERMISSION_GRANTED) requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},REQ_GEO);")
    a("    String startUrl=homeUrl; if(state!=null){try{if(webView.restoreState(state)==null)webView.loadUrl(startUrl);}catch(Exception ex){webView.loadUrl(startUrl);}}else webView.loadUrl(startUrl);")
    # Splash remains on top and is removed after configured duration.
    splash_ms = safe_int(cfg.get("splash_duration"), 2000, 0, 30000)
    if splash_ms > 0:
        a("    LinearLayout splash=new LinearLayout(this); splash.setOrientation(LinearLayout.VERTICAL); splash.setGravity(Gravity.CENTER); splash.setPadding(dp(20),dp(20),dp(20),dp(20)); splash.setBackgroundColor(Color.parseColor(\"%s\"));" % jstr(cfg.get("color_primary", "#00695C")))
        a("    ImageView splashImage=new ImageView(this); splashImage.setImageResource(%s); splashImage.setScaleType(ImageView.ScaleType.FIT_CENTER); splash.addView(splashImage,new LinearLayout.LayoutParams(dp(160),dp(160)));" % ("R.drawable.splash" if cfg.get("splash_image") else "R.drawable.icon"))
        a("    TextView splashTitle=new TextView(this); splashTitle.setText(appTitle); splashTitle.setTextSize(24); splashTitle.setTextColor(Color.WHITE); splashTitle.setGravity(Gravity.CENTER); splash.addView(splashTitle);")
        a('    TextView splashCaption=new TextView(this); splashCaption.setText("%s"); splashCaption.setTextSize(13); splashCaption.setTextColor(Color.WHITE); splashCaption.setGravity(Gravity.CENTER); splash.addView(splashCaption);' % jstr(cfg.get("splash_text", "ساخته‌شده با ایزی وب")))
        a("    splashView=splash; root.addView(splashView,new FrameLayout.LayoutParams(-1,-1)); new Handler().postDelayed(()->{if(splashView!=null){root.removeView(splashView);splashView=null;}},%dL);" % splash_ms)
    a("  }")
    # Toolbar helpers.
    a("  private LinearLayout createToolbar(){LinearLayout bar=new LinearLayout(this);bar.setOrientation(LinearLayout.HORIZONTAL);bar.setGravity(Gravity.CENTER_VERTICAL);bar.setPadding(dp(4),0,dp(4),0);bar.setBackgroundColor(colorWithAlpha(toolbarBackground,toolbarAlpha));")
    if bool(cfg.get("toolbar_title_visible", True)):
        a("    titleView=new TextView(this);titleView.setText(toolbarTitle);titleView.setTextColor(Color.parseColor(toolbarTextColor));titleView.setTextSize(titleSize);titleView.setSingleLine(true);titleView.setEllipsize(TextUtils.TruncateAt.END);titleView.setGravity(Gravity.CENTER_VERTICAL|Gravity.RIGHT);titleView.setTypeface(Typeface.DEFAULT,Typeface.BOLD);bar.addView(titleView,new LinearLayout.LayoutParams(0,-1,1));")
    for line in buttons_java:
        a("    " + line)
    a("    return bar;}")
    a("  private void addToolbarButton(LinearLayout bar,String action,String glyph,String description){TextView button=new TextView(this);button.setText(glyph);button.setContentDescription(description);button.setTextColor(Color.parseColor(toolbarButtonColor));button.setTextSize(buttonSize);button.setGravity(Gravity.CENTER);button.setMinWidth(dp(44));button.setLayoutParams(new LinearLayout.LayoutParams(dp(48),-1));button.setOnClickListener(v->{vibrate();if(\"back\".equals(action))goBackOne();else if(\"home\".equals(action))loadHome();else if(\"reload\".equals(action)){if(showingOffline)retryHome();else webView.reload();}else if(\"menu\".equals(action))showAnchoredMenu(v);});bar.addView(button);if(\"menu\".equals(action))menuAnchor=button;}")
    # Network error/offline navigation.
    a("  private void showOfflinePage(String reason){if(showingOffline||isLoadingOffline||isFinishing()||webView==null)return;String current=webView.getUrl();if(current!=null && !current.startsWith(OFFLINE_URL) && !current.startsWith(\"about:\"))lastRequestedUrl=current;showingOffline=true;isLoadingOffline=true;progress.setVisibility(View.GONE);try{webView.stopLoading();webView.loadUrl(OFFLINE_URL);}catch(Exception ex){isLoadingOffline=false;Toast.makeText(this,\"صفحه آفلاین قابل نمایش نیست\",Toast.LENGTH_LONG).show();}}")
    a("  private void retryHome(){if(webView==null)return;String target=(lastRequestedUrl==null||lastRequestedUrl.trim().isEmpty())?homeUrl:lastRequestedUrl;showingOffline=false;isLoadingOffline=false;webView.stopLoading();webView.loadUrl(target);}")
    a("  private void loadHome(){lastRequestedUrl=homeUrl;retryHome();}")
    a("  private boolean routeUrl(String value){if(value==null)return false;if(value.startsWith(\"ew2a://retry\")){retryHome();return true;}Uri uri=Uri.parse(value);String scheme=uri.getScheme()==null?\"\":uri.getScheme().toLowerCase(Locale.US);if(scheme.equals(\"http\")||scheme.equals(\"https\")){lastRequestedUrl=value;return false;}if(scheme.equals(\"file\")||scheme.equals(\"about\")||scheme.equals(\"javascript\"))return false;try{startActivity(new Intent(Intent.ACTION_VIEW,uri));}catch(Exception ex){Toast.makeText(this,\"برنامه‌ای برای بازکردن این پیوند پیدا نشد\",Toast.LENGTH_SHORT).show();}return true;}")
    # Floating menu anchored at the three-dot button, with 8 visible rows.
    a("  private void showAnchoredMenu(View anchor){if(menuIds.length==0)return;if(menuPopup!=null&&menuPopup.isShowing()){menuPopup.dismiss();return;}int bg=isDarkMode()?Color.rgb(42,43,46):Color.WHITE;int fg=isDarkMode()?Color.WHITE:Color.rgb(32,33,36);ScrollView scroll=new ScrollView(this);LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);list.setBackgroundColor(bg);scroll.addView(list);for(int i=0;i<menuIds.length;i++){final int index=i;TextView row=new TextView(this);row.setText(menuTitles[i]);row.setTextColor(fg);row.setTextSize(16);row.setGravity(Gravity.CENTER_VERTICAL|Gravity.RIGHT);row.setPadding(dp(18),0,dp(18),0);row.setMinHeight(dp(48));row.setBackgroundResource(android.R.drawable.list_selector_background);row.setOnClickListener(v->{if(menuPopup!=null)menuPopup.dismiss();vibrate();performMenuAction(menuIds[index],menuActions[index],menuValues[index]);});list.addView(row,new LinearLayout.LayoutParams(-1,dp(48)));}int height=Math.min(dp(384),dp(48)*menuIds.length);menuPopup=new PopupWindow(scroll,dp(248),height,true);menuPopup.setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(bg));menuPopup.setOutsideTouchable(true);menuPopup.setElevation(dp(8));menuPopup.showAsDropDown(anchor,0,0,Gravity.END);}")
    a("  private void performMenuAction(String id,String action,String value){try{if(\"home\".equals(action)){loadHome();}else if(\"reload\".equals(action)){if(showingOffline)retryHome();else webView.reload();}else if(\"display\".equals(action)||\"settings\".equals(action)){showSettings();}else if(\"about\".equals(action)){new AlertDialog.Builder(this).setTitle(appTitle).setMessage(aboutText).setPositiveButton(\"باشه\",null).show();}else if(\"support\".equals(action)){openSupport();}else if(\"share\".equals(action)){Intent share=new Intent(Intent.ACTION_SEND);share.setType(\"text/plain\");share.putExtra(Intent.EXTRA_TEXT,webView==null?homeUrl:webView.getUrl());startActivity(Intent.createChooser(share,\"اشتراک‌گذاری\"));}else if(\"exit\".equals(action)){confirmExit();}else if(\"url\".equals(action)){if(value!=null&&!value.trim().isEmpty())webView.loadUrl(value);}else if(\"text\".equals(action)){new AlertDialog.Builder(this).setMessage(value).setPositiveButton(android.R.string.ok,null).show();}}catch(Exception ex){Toast.makeText(this,\"اجرای گزینه منو ناموفق بود\",Toast.LENGTH_SHORT).show();android.util.Log.e(\"EW2A\",\"Menu action failed\",ex);}}")
    a("  private void openSupport(){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(supportUrl)));}catch(Exception ex){Toast.makeText(this,\"مرورگر در دسترس نیست\",Toast.LENGTH_SHORT).show();}}")
    # Display settings remain in an anchored dialog (not a bottom sheet).
    a("  private void showSettings(){SharedPreferences pref=getSharedPreferences(PREFS,MODE_PRIVATE);final String[] theme={pref.getString(\"theme\",\"%s\")};final int[] font={Math.max(80,Math.min(160,pref.getInt(\"font_percent\",%d)))};LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(20),dp(12),dp(20),dp(8));TextView label=new TextView(this);label.setText(\"پوسته برنامه\");box.addView(label);RadioGroup group=new RadioGroup(this);group.setOrientation(RadioGroup.VERTICAL);String[] names={\"همگام با سیستم\",\"روشن\",\"تیره\"};String[] values={\"system\",\"light\",\"dark\"};for(int i=0;i<3;i++){RadioButton rb=new RadioButton(this);rb.setText(names[i]);rb.setId(100+i);group.addView(rb);if(values[i].equals(theme[0]))group.check(100+i);}group.setOnCheckedChangeListener((g,id)->{if(id>=100&&id<103)theme[0]=values[id-100];});box.addView(group);TextView fontLabel=new TextView(this);fontLabel.setText(\"اندازه نوشته‌ها: \"+font[0]+\"٪\");box.addView(fontLabel);SeekBar seek=new SeekBar(this);seek.setMax(80);seek.setProgress(font[0]-80);seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}public void onProgressChanged(SeekBar s,int p,boolean user){font[0]=80+p;fontLabel.setText(\"اندازه نوشته‌ها: \"+font[0]+\"٪\");}});box.addView(seek);new AlertDialog.Builder(this).setTitle(\"تنظیمات نمایش\").setView(box).setNegativeButton(\"انصراف\",null).setPositiveButton(\"ذخیره\",(d,w)->{pref.edit().putString(\"theme\",theme[0]).putInt(\"font_percent\",font[0]).apply();recreate();}).show();}" % (jstr(cfg.get("app_theme", "system")), default_font))
    # DownloadManager and legacy permission handling.
    a("  private void startDownload(String url,String agent,String disposition,String mime){if(url==null||url.trim().isEmpty())return;if(Build.VERSION.SDK_INT>=23 && Build.VERSION.SDK_INT<=28 && checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE)!=PackageManager.PERMISSION_GRANTED){pendingDownloadUrl=url;pendingDownloadAgent=agent;pendingDownloadDisposition=disposition;pendingDownloadMime=mime;requestPermissions(new String[]{Manifest.permission.WRITE_EXTERNAL_STORAGE},REQ_DOWNLOAD);return;}enqueueDownload(url,agent,disposition,mime);}")
    a("  private void enqueueDownload(String url,String agent,String disposition,String mime){try{DownloadManager manager=(DownloadManager)getSystemService(DOWNLOAD_SERVICE);DownloadManager.Request request=new DownloadManager.Request(Uri.parse(url));String cookie=CookieManager.getInstance().getCookie(url);if(cookie!=null)request.addRequestHeader(\"Cookie\",cookie);if(agent!=null&&!agent.isEmpty())request.addRequestHeader(\"User-Agent\",agent);String filename=URLUtil.guessFileName(url,disposition,mime);filename=filename.replaceAll(\"[\\\\\\\\/:*?\\\"<>|]\",\"_\");request.setTitle(filename);request.setDescription(\"در حال دانلود فایل...\");request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);request.setAllowedNetworkTypes(DownloadManager.Request.NETWORK_WIFI|DownloadManager.Request.NETWORK_MOBILE);request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS,filename);manager.enqueue(request);Toast.makeText(this,\"دانلود به پوشه Downloads اضافه شد\",Toast.LENGTH_LONG).show();}catch(Exception ex){android.util.Log.e(\"EW2A\",\"Download failed\",ex);Toast.makeText(this,\"شروع دانلود ناموفق بود: \"+ex.getMessage(),Toast.LENGTH_LONG).show();}}")
    a("  private void vibrate(){if(!%s)return;try{Vibrator v=(Vibrator)getSystemService(VIBRATOR_SERVICE);if(v!=null&&v.hasVibrator()){if(Build.VERSION.SDK_INT>=26)v.vibrate(VibrationEffect.createOneShot(24,VibrationEffect.DEFAULT_AMPLITUDE));else v.vibrate(24);}}catch(Exception ex){android.util.Log.w(\"EW2A\",\"Vibration unavailable\",ex);}}" % ("true" if bool(cfg.get("vibration_enabled", True)) and bool((cfg.get("perms") or {}).get("VIBRATE", False)) else "false"))
    a("  private void goBackOne(){if(webView==null){confirmExit();return;}if(showingOffline){retryHome();return;}if(webView.canGoBack()){webView.goBack();return;}String current=webView.getUrl();if(current!=null&&!current.equals(homeUrl)&&!current.startsWith(OFFLINE_URL)){loadHome();return;}confirmExit();}")
    a("  private void confirmExit(){if(%s)new AlertDialog.Builder(this).setMessage(\"%s\").setPositiveButton(android.R.string.yes,(d,w)->finish()).setNegativeButton(android.R.string.no,null).show();else finish();}" % ("true" if cfg.get("confirm_exit", True) else "false", jstr(cfg.get("exit_text", "آیا از خروج مطمئن هستید؟"))))
    a("  @Override public void onBackPressed(){goBackOne();}")
    a("  private void grantGeo(String origin,GeolocationPermissions.Callback callback){if(Build.VERSION.SDK_INT<23){callback.invoke(origin,true,false);return;}boolean fine=checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)==PackageManager.PERMISSION_GRANTED;boolean coarse=checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED;if(fine||coarse)callback.invoke(origin,true,false);else{pendingGeoOrigin=origin;pendingGeoCallback=callback;requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},REQ_GEO);}}")
    a("  @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){super.onRequestPermissionsResult(code,permissions,results);if(code==REQ_GEO&&pendingGeoCallback!=null){boolean ok=false;for(int r:results)if(r==PackageManager.PERMISSION_GRANTED)ok=true;pendingGeoCallback.invoke(pendingGeoOrigin,ok,false);pendingGeoCallback=null;pendingGeoOrigin=null;}else if(code==REQ_DOWNLOAD){if(results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED){enqueueDownload(pendingDownloadUrl,pendingDownloadAgent,pendingDownloadDisposition,pendingDownloadMime);}else Toast.makeText(this,\"مجوز ذخیره‌سازی داده نشد؛ دانلود انجام نشد.\",Toast.LENGTH_LONG).show();pendingDownloadUrl=null;}}")
    a("  @Override protected void onActivityResult(int requestCode,int resultCode,Intent data){super.onActivityResult(requestCode,resultCode,data);if(requestCode==REQ_FILE&&fileCallback!=null){Uri[] result=WebChromeClient.FileChooserParams.parseResult(resultCode,data);fileCallback.onReceiveValue(result);fileCallback=null;}}")
    a("  private void createNotificationChannel(){if(Build.VERSION.SDK_INT>=26){NotificationManager manager=(NotificationManager)getSystemService(NOTIFICATION_SERVICE);manager.createNotificationChannel(new NotificationChannel(\"ew2a_notifications\",\"اعلان‌های برنامه\",NotificationManager.IMPORTANCE_DEFAULT));}}")
    a("  private void requestNotificationPermission(){if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},REQ_NOTIFY);}")
    if push:
        a("  static void scheduleNotifications(Context c){long interval=%dL;AlarmManager am=(AlarmManager)c.getSystemService(ALARM_SERVICE);Intent i=new Intent(c,NotifyReceiver.class);i.setAction(c.getPackageName()+\".LOCAL_NOTIFICATION\");int flags=PendingIntent.FLAG_UPDATE_CURRENT;if(Build.VERSION.SDK_INT>=23)flags|=PendingIntent.FLAG_IMMUTABLE;PendingIntent pi=PendingIntent.getBroadcast(c,4312,i,flags);am.setInexactRepeating(AlarmManager.ELAPSED_REALTIME_WAKEUP,SystemClock.elapsedRealtime()+interval,interval,pi);}" % (safe_int(cfg.get("push_interval"),60,15,10080)*60000))
    a("  @Override protected void onSaveInstanceState(Bundle state){super.onSaveInstanceState(state);if(webView!=null)webView.saveState(state);}")
    a("  @Override protected void onPause(){if(webView!=null)webView.onPause();super.onPause();}")
    a("  @Override protected void onResume(){super.onResume();if(webView!=null)webView.onResume();}")
    a("  @Override protected void onDestroy(){if(menuPopup!=null&&menuPopup.isShowing())menuPopup.dismiss();if(webView!=null){try{webView.stopLoading();webView.setDownloadListener(null);webView.setWebChromeClient(null);webView.setWebViewClient(null);webView.removeAllViews();webView.destroy();}catch(Exception ignored){}webView=null;}super.onDestroy();}")
    a("}")
    if push:
        a("class NotifyReceiver extends BroadcastReceiver {@Override public void onReceive(Context context,Intent intent){if(Build.VERSION.SDK_INT>=33&&context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)return;NotificationManager nm=(NotificationManager)context.getSystemService(Context.NOTIFICATION_SERVICE);if(Build.VERSION.SDK_INT>=26)nm.createNotificationChannel(new NotificationChannel(\"ew2a_notifications\",\"اعلان‌های برنامه\",NotificationManager.IMPORTANCE_DEFAULT));Intent open=new Intent(context,MainActivity.class);open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TOP);int flags=PendingIntent.FLAG_UPDATE_CURRENT;if(Build.VERSION.SDK_INT>=23)flags|=PendingIntent.FLAG_IMMUTABLE;PendingIntent pi=PendingIntent.getActivity(context,4313,open,flags);Notification.Builder b=Build.VERSION.SDK_INT>=26?new Notification.Builder(context,\"ew2a_notifications\"):new Notification.Builder(context);b.setContentTitle(\"%s\").setContentText(\"%s\").setSmallIcon(R.drawable.icon).setContentIntent(pi).setAutoCancel(true);nm.notify(4314,b.build());}}" % (jstr(cfg.get("push_title", "ایزی وب")), jstr(cfg.get("push_message", "سلام!"))))
        a("class BootReceiver extends BroadcastReceiver {@Override public void onReceive(Context context,Intent intent){if(Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction()))MainActivity.scheduleNotifications(context);}}")
    return "\n".join(lines)


# Add the offline asset to APK/AAB workspaces and Android Studio export.
_old_builder_write_src_v25 = Builder._write_src
def _builder_write_src_v25(self, ws, res, cfg):
    srcdir = _old_builder_write_src_v25(self, ws, res, cfg)
    assets = Path(ws) / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "ew2a_offline.html").write_text(_ew2a_offline_html(cfg), "utf-8")
    copied = _ew2a_copy_offline_resources(cfg, assets)
    if copied:
        self.log("منابع محلی صفحه آفلاین کپی شد: %d فایل" % copied)
    return srcdir
Builder._write_src = _builder_write_src_v25

_old_builder_export_gradle_v25 = Builder.export_gradle
def _builder_export_gradle_v25(self):
    outdir = _old_builder_export_gradle_v25(self)
    assets = Path(outdir) / "app" / "src" / "main" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "ew2a_offline.html").write_text(_ew2a_offline_html(self.cfg), "utf-8")
    _ew2a_copy_offline_resources(self.cfg, assets)
    return outdir
Builder.export_gradle = _builder_export_gradle_v25

_old_builder_validate_v25 = Builder._validate_config
def _builder_validate_v25(self, cfg):
    _old_builder_validate_v25(self, cfg)
    if cfg.get("error_html_path"):
        path = Path(str(cfg["error_html_path"])).expanduser()
        if not path.is_file():
            raise RuntimeError("فایل HTML صفحه آفلاین پیدا نشد: %s" % path)
        if path.stat().st_size > 5 * 1024 * 1024:
            raise RuntimeError("فایل صفحه آفلاین باید کمتر از ۵ مگابایت باشد.")
    for key in ("toolbar_background", "toolbar_text_color", "toolbar_button_color"):
        if not re.match(r"^#[0-9a-fA-F]{6}$", str(cfg.get(key, ""))):
            raise RuntimeError("رنگ %s باید به‌صورت #RRGGBB باشد." % key)
Builder._validate_config = _builder_validate_v25

# UI helpers: preserve the existing tabs and append focused v2.5 controls.
_old_tab_project_v25 = App.tab_project
def _tab_project_v25(self, nb):
    _old_tab_project_v25(self, nb)
    page = self._tab_content(0)
    group = ttk.LabelFrame(page, text="فایل HTML جایگزین برای قطعی اینترنت")
    group.pack(fill="x", padx=6, pady=4)
    ttk.Label(group, text="فایل صفحه آفلاین:").grid(row=0, column=0, padx=4, pady=4, sticky="e")
    ttk.Entry(group, textvariable=self.sv("error_html_path"), width=62).grid(row=0, column=1, padx=4, pady=4, sticky="ew")
    ttk.Button(group, text="انتخاب فایل HTML...", command=self.pick_error_html).grid(row=0, column=2, padx=4, pady=4)
    ttk.Button(group, text="پاک‌کردن مسیر", command=lambda: self.sv("error_html_path").set("")).grid(row=0, column=3, padx=4, pady=4)
    ttk.Label(group, text="فایل HTML و منابع محلی ارجاع‌شده مانند CSS و تصویرها در assets برنامه قرار می‌گیرند. صفحه در خطاهای اصلی اتصال نمایش داده می‌شود و لینک ew2a://retry برای تلاش مجدد به آن افزوده می‌شود.", foreground="#666", wraplength=930, justify="right").grid(row=1, column=0, columnspan=4, padx=4, sticky="w")
    group.columnconfigure(1, weight=1)
App.tab_project = _tab_project_v25

_old_tab_look_v25 = App.tab_look
def _tab_look_v25(self, nb):
    _old_tab_look_v25(self, nb)
    page = self._tab_content(2)
    children = page.winfo_children()
    left = children[0] if children else page
    if hasattr(self, "menu_lb"):
        self.menu_lb.configure(height=8)
    g = ttk.LabelFrame(left, text="تنظیمات پیشرفته نوار عنوان و دکمه‌ها")
    g.pack(fill="x", padx=6, pady=4)
    mode = ttk.Frame(g); mode.pack(fill="x", padx=4, pady=2)
    ttk.Label(mode, text="حالت نوار:").pack(side="right", padx=4)
    for text, value in [("جدا از محتوای وب", "separate"), ("روی محتوای وب", "overlay"), ("شفاف روی محتوا", "transparent")]:
        ttk.Radiobutton(mode, text=text, variable=self.sv("toolbar_mode"), value=value).pack(side="right", padx=4)
    props = ttk.Frame(g); props.pack(fill="x", padx=4, pady=2)
    for col, (label, key, low, high) in enumerate([
        ("ارتفاع", "toolbar_height", 40, 88), ("اندازه عنوان", "toolbar_title_size", 10, 32),
        ("اندازه دکمه", "toolbar_button_size", 12, 36), ("شفافیت ٪", "toolbar_alpha", 0, 100)]):
        cell = ttk.Frame(props); cell.grid(row=col // 2, column=col % 2, padx=4, pady=2, sticky="ew")
        ttk.Label(cell, text=label).pack(side="right")
        ttk.Spinbox(cell, from_=low, to=high, textvariable=self.sv(key), width=5).pack(side="right", padx=3)
    colorrow = ttk.Frame(g); colorrow.pack(fill="x", padx=4, pady=3)
    for label, key in [("پس‌زمینه نوار", "toolbar_background"), ("رنگ متن عنوان", "toolbar_text_color"), ("رنگ دکمه‌ها", "toolbar_button_color")]:
        ttk.Button(colorrow, text=label, command=lambda k=key: self.pick_toolbar_color(k)).pack(side="right", padx=4)
    ttk.Checkbutton(g, text="نمایش عنوان متنی نوار", variable=self.bv("toolbar_title_visible")).pack(anchor="e", padx=6)
    # Toolbar control visibility and order.
    toolbar_box = ttk.LabelFrame(g, text="دکمه‌های نوار (قابل انتخاب و مرتب‌سازی)")
    toolbar_box.pack(fill="x", padx=4, pady=3)
    self.toolbar_button_vars = {}
    current_value = self.cfg.get("toolbar_buttons")
    current_buttons = list(current_value) if isinstance(current_value, list) else ["back", "home", "reload", "menu"]
    for key, label in [("back", "بازگشت"), ("home", "خانه"), ("reload", "بارگذاری مجدد"), ("menu", "منوی سه‌نقطه")]:
        var = tk.BooleanVar(value=key in current_buttons); self.toolbar_button_vars[key] = var
        ttk.Checkbutton(toolbar_box, text=label, variable=var, command=self.refresh_toolbar_order).pack(side="right", padx=5)
    self.toolbar_order_lb = tk.Listbox(toolbar_box, height=3, exportselection=False)
    self.toolbar_order_lb.pack(side="right", fill="x", expand=True, padx=5)
    movebar = ttk.Frame(toolbar_box); movebar.pack(side="right")
    ttk.Button(movebar, text="▲", width=3, command=lambda: self.move_order_item(self.toolbar_order_lb, -1)).pack(pady=1)
    ttk.Button(movebar, text="▼", width=3, command=lambda: self.move_order_item(self.toolbar_order_lb, 1)).pack(pady=1)
    self._fill_order_list(self.toolbar_order_lb, current_buttons, {"back":"بازگشت", "home":"خانه", "reload":"بارگذاری مجدد", "menu":"منوی سه‌نقطه"})
    # All core overflow entries are independently configurable and reorderable.
    menu_box = ttk.LabelFrame(g, text="منوی شناور سه‌نقطه (۸ گزینه پیش‌فرض، هرکدام قابل حذف/فعال‌سازی)")
    menu_box.pack(fill="x", padx=4, pady=3)
    self.menu_visibility_vars = {}
    visible = self.cfg.get("menu_visibility") if isinstance(self.cfg.get("menu_visibility"), dict) else {}
    menu_labels = [("home", "خانه"), ("reload", "بارگذاری مجدد"), ("display", "تنظیمات نمایش"), ("settings", "تنظیمات صفحه"),
                   ("about", "درباره برنامه"), ("support", "حمایت از سازنده"), ("share", "اشتراک‌گذاری"), ("exit", "خروج")]
    for index, (key, label) in enumerate(menu_labels):
        var = tk.BooleanVar(value=bool(visible.get(key, True))); self.menu_visibility_vars[key] = var
        ttk.Checkbutton(menu_box, text=label, variable=var, command=self.refresh_menu_order).grid(row=index//2, column=index%2, sticky="w", padx=5, pady=2)
    menu_order_value = self.cfg.get("menu_order")
    menu_order = list(menu_order_value) if isinstance(menu_order_value, list) else [item[0] for item in menu_labels]
    self.menu_order_lb = tk.Listbox(menu_box, height=8, exportselection=False)
    self.menu_order_lb.grid(row=4, column=0, columnspan=3, sticky="ew", padx=4, pady=3)
    menu_move = ttk.Frame(menu_box); menu_move.grid(row=4, column=3, sticky="ns")
    ttk.Button(menu_move, text="▲", width=3, command=lambda: self.move_order_item(self.menu_order_lb, -1)).pack(pady=2)
    ttk.Button(menu_move, text="▼", width=3, command=lambda: self.move_order_item(self.menu_order_lb, 1)).pack(pady=2)
    self._fill_order_list(self.menu_order_lb, menu_order, dict(menu_labels))
    ttk.Label(menu_box, text="برای تغییر ترتیب، مورد را در فهرست انتخاب و از فلش‌ها استفاده کنید.", foreground="#666").grid(row=5, column=0, columnspan=4, sticky="w", padx=5)
    for col in range(2): menu_box.columnconfigure(col, weight=1)
App.tab_look = _tab_look_v25

_old_tab_web_perm_v25 = App.tab_web_perm
def _tab_web_perm_v25(self, nb):
    _old_tab_web_perm_v25(self, nb)
    page = self._tab_content(1)
    ttk.Label(page, text="دانلود فایل‌های HTTP/HTTPS با DownloadManager انجام می‌شود؛ در Android 10 به بعد مجوز عمومی حافظه لازم نیست. در Android 9 و پایین‌تر مجوز WRITE_EXTERNAL_STORAGE فقط هنگام دانلود درخواست می‌شود. مجوز VIBRATE نیز برای لرزش واقعی دکمه‌ها اضافه شده است. برای انتخاب فایل از File Picker استفاده می‌شود و مجوز گسترده حافظه درخواست نمی‌شود.", foreground="#666", wraplength=1050, justify="right").pack(fill="x", padx=8, pady=4)
App.tab_web_perm = _tab_web_perm_v25


def _app_pick_error_html(self):
    path = filedialog.askopenfilename(title="انتخاب HTML صفحه آفلاین", filetypes=[("HTML", "*.html *.htm"), ("All files", "*.*")])
    if path:
        self.sv("error_html_path").set(path)
        self.sv("error_page").set("custom")
        self.log("فایل صفحه آفلاین انتخاب شد: " + path)


def _app_pick_toolbar_color(self, key):
    initial = self.sv(key).get() or "#00695C"
    color = colorchooser.askcolor(color=initial, title="انتخاب رنگ")
    if color and color[1]:
        self.sv(key).set(color[1])


def _app_fill_order_list(self, listbox, order, labels):
    listbox.delete(0, "end")
    for key in order:
        if key in labels and key not in [listbox.get(i).split("  |  ", 1)[0] for i in range(listbox.size())]:
            listbox.insert("end", key + "  |  " + labels[key])


def _app_move_order_item(self, listbox, direction):
    selected = listbox.curselection()
    if not selected:
        return
    i = selected[0]; j = i + direction
    if j < 0 or j >= listbox.size():
        return
    value_i = listbox.get(i); value_j = listbox.get(j)
    listbox.delete(j); listbox.insert(j, value_i)
    listbox.delete(i); listbox.insert(i, value_j)
    listbox.selection_clear(0, "end"); listbox.selection_set(j); listbox.activate(j)


def _app_refresh_toolbar_order(self):
    if not hasattr(self, "toolbar_order_lb"):
        return
    labels = {"back":"بازگشت", "home":"خانه", "reload":"بارگذاری مجدد", "menu":"منوی سه‌نقطه"}
    selected = [k for k in ("back", "home", "reload", "menu") if self.toolbar_button_vars[k].get()]
    current = [self.toolbar_order_lb.get(i).split("  |  ", 1)[0] for i in range(self.toolbar_order_lb.size())]
    order = [k for k in current if k in selected] + [k for k in selected if k not in current]
    self._fill_order_list(self.toolbar_order_lb, order, labels)


def _app_refresh_menu_order(self):
    if not hasattr(self, "menu_order_lb"):
        return
    labels = {"home":"خانه", "reload":"بارگذاری مجدد", "display":"تنظیمات نمایش", "settings":"تنظیمات صفحه",
              "about":"درباره برنامه", "support":"حمایت از سازنده", "share":"اشتراک‌گذاری", "exit":"خروج"}
    selected = [k for k in labels if self.menu_visibility_vars[k].get()]
    current = [self.menu_order_lb.get(i).split("  |  ", 1)[0] for i in range(self.menu_order_lb.size())]
    order = [k for k in current if k in selected] + [k for k in selected if k not in current]
    self._fill_order_list(self.menu_order_lb, order, labels)


def _app_collect_v25(self):
    custom_items = copy.deepcopy(self.cfg.get("menu_items") or [])
    result = _old_collect_v25(self)
    result["menu_items"] = custom_items
    if hasattr(self, "toolbar_button_vars"):
        order = [self.toolbar_order_lb.get(i).split("  |  ", 1)[0] for i in range(self.toolbar_order_lb.size())]
        result["toolbar_buttons"] = [key for key in order if key in self.toolbar_button_vars and self.toolbar_button_vars[key].get()]
    if hasattr(self, "menu_visibility_vars"):
        result["menu_visibility"] = {key: bool(var.get()) for key, var in self.menu_visibility_vars.items()}
        result["menu_order"] = [self.menu_order_lb.get(i).split("  |  ", 1)[0] for i in range(self.menu_order_lb.size())]
    result["download_enabled"] = True
    return result

_old_collect_v25 = App.collect
App.collect = _app_collect_v25

_old_apply_ui_v25 = App._apply_config_to_ui
def _app_apply_ui_v25(self):
    _old_apply_ui_v25(self)
    if hasattr(self, "toolbar_button_vars"):
        buttons = list(self.cfg.get("toolbar_buttons") or [])
        for key, var in self.toolbar_button_vars.items(): var.set(key in buttons)
        self._fill_order_list(self.toolbar_order_lb, buttons, {"back":"بازگشت", "home":"خانه", "reload":"بارگذاری مجدد", "menu":"منوی سه‌نقطه"})
    if hasattr(self, "menu_visibility_vars"):
        values = self.cfg.get("menu_visibility") or {}
        for key, var in self.menu_visibility_vars.items(): var.set(bool(values.get(key, True)))
        menu_order = self.cfg.get("menu_order")
        if not isinstance(menu_order, list): menu_order = list(self.menu_visibility_vars)
        self._fill_order_list(self.menu_order_lb, menu_order,
                              {"home":"خانه", "reload":"بارگذاری مجدد", "display":"تنظیمات نمایش", "settings":"تنظیمات صفحه", "about":"درباره برنامه", "support":"حمایت از سازنده", "share":"اشتراک‌گذاری", "exit":"خروج"})
App._apply_config_to_ui = _app_apply_ui_v25

def _app_menu_refresh_v25(self):
    self.menu_lb.delete(0, "end")
    for item in (self.cfg.get("menu_items") or []):
        self.menu_lb.insert("end", "%s  [%s]" % (item.get("t", ""), ACT_FA.get(item.get("a", ""), item.get("a", ""))))


def _app_menu_add_v25(self):
    title = self.mi_title.get().strip(); action = self.mi_type.get(); value = self.mi_value.get().strip()
    if not title:
        messagebox.showwarning("منو", "عنوان مورد را وارد کنید."); return
    if action in ("url", "text") and not value:
        messagebox.showwarning("منو", "برای لینک/متن، مقدار لازم است."); return
    items = copy.deepcopy(self.cfg.get("menu_items") or [])
    items.append({"t": title, "a": action, "v": value})
    self.cfg["menu_items"] = items; self.menu_refresh()


def _app_menu_del_v25(self):
    selected = self.menu_lb.curselection()
    if not selected: return
    items = copy.deepcopy(self.cfg.get("menu_items") or [])
    if 0 <= selected[0] < len(items): items.pop(selected[0])
    self.cfg["menu_items"] = items; self.menu_refresh()


def _app_menu_reset_v25(self):
    self.cfg["menu_items"] = []; self.menu_refresh()

App.menu_refresh = _app_menu_refresh_v25
App.menu_add = _app_menu_add_v25
App.menu_del = _app_menu_del_v25
App.menu_reset = _app_menu_reset_v25
App.pick_error_html = _app_pick_error_html
App.pick_toolbar_color = _app_pick_toolbar_color
App._fill_order_list = _app_fill_order_list
App.move_order_item = _app_move_order_item
App.refresh_toolbar_order = _app_refresh_toolbar_order
App.refresh_menu_order = _app_refresh_menu_order

# Replace the former support tab with the requested creator-support tab.
def _tab_support_v25(self, nb):
    frame = self._make_scrollable_tab(nb, " حمایت از سازنده ")
    panel = ttk.Frame(frame); panel.pack(expand=True, fill="both", padx=24, pady=24)
    ttk.Label(panel, text="حمایت از سازنده", font=("Tahoma", 16, "bold")).pack(pady=(48, 14))
    ttk.Label(panel, text="اگر این ابزار برای شما مفید بوده است، با حمایت از توسعه و نگهداری آن به ادامه بهبود، رفع خطاها و افزودن قابلیت‌های جدید کمک کنید.", wraplength=820, justify="center").pack(pady=8)
    ttk.Label(panel, text="صفحه حمایت و ارتباط با سازنده: https://sajjadef.ir/support", foreground="#1683d8").pack(pady=8)
    ttk.Button(panel, text="رفتن به صفحه حمایت از سازنده", command=self.open_support).pack(pady=12)
    ttk.Label(panel, text="حمایت شما به توسعه نسخه‌های بعدی این برنامه کمک می‌کند.", foreground="#777").pack(pady=12)
App.tab_support = _tab_support_v25

_old_open_support_v25 = App.open_support
def _app_open_support_v25(self):
    import webbrowser
    try:
        webbrowser.open("https://sajjadef.ir/support")
    except Exception as exc:
        messagebox.showerror("حمایت از سازنده", str(exc))
App.open_support = _app_open_support_v25

# Migrate pre-v2.5 settings/projects: haptics become enabled by default,
# while explicit v2.5 permission choices remain respected.
_old_load_cfg_v25 = load_cfg
def _load_cfg_v25():
    cfg = _old_load_cfg_v25()
    try:
        raw = json.loads(CFG_PATH.read_text("utf-8")) if CFG_PATH.is_file() else {}
        if isinstance(raw, dict) and "toolbar_mode" not in raw:
            cfg.setdefault("perms", {})["VIBRATE"] = True
            cfg["vibration_enabled"] = True
    except Exception:
        logging.exception("v2.5 settings migration failed")
    return cfg
load_cfg = _load_cfg_v25

_old_open_project_v25 = App.open_project
def _open_project_v25(self, path=None):
    selected = path or filedialog.askopenfilename(filetypes=[("Project", "*" + PROJ_EXT)])
    if not selected:
        return
    try:
        raw = json.loads(Path(selected).read_text("utf-8"))
        if not isinstance(raw, dict):
            return _old_open_project_v25(self, selected)
    except Exception:
        return _old_open_project_v25(self, selected)
    legacy = "toolbar_mode" not in raw
    _old_open_project_v25(self, selected)
    if legacy:
        self.cfg.setdefault("perms", {})["VIBRATE"] = True
        self.cfg["vibration_enabled"] = True
        if hasattr(self, "pvars") and "VIBRATE" in self.pvars:
            self.pvars["VIBRATE"].set(True)
        save_cfg(self.cfg)
        self.log("تنظیمات قدیمی به نسخه 2.5 ارتقا یافت؛ مجوز ویبره فعال شد.")
App.open_project = _open_project_v25

_old_app_log_v25 = App.log
def _app_log_v25(self, msg):
    try: logging.info("%s", str(msg))
    except Exception: pass
    return _old_app_log_v25(self, msg)
App.log = _app_log_v25

# Persist application exceptions even if they escape Tk's callback dispatcher.
def _ew2a_report_callback_exception(exc, val, tb):
    logging.error("Tk callback exception", exc_info=(exc, val, tb))
    try:
        messagebox.showerror("خطای برنامه", "%s: %s\nجزئیات در فایل easy_web2android_app.log ثبت شد." % (getattr(exc, "__name__", str(exc)), val))
    except Exception:
        pass
App.report_callback_exception = staticmethod(_ew2a_report_callback_exception)

# ============================================================================
# v2.6.0 layout, menu-order and startup-safety refinements
# ============================================================================

# Each menu row receives its own up/down controls. The hidden listbox remains
# the canonical serialized order so old project files stay backward compatible.
def _menu_order_labels_v26():
    return {"home":"خانه", "reload":"بارگذاری مجدد", "display":"تنظیمات نمایش",
            "settings":"تنظیمات صفحه", "about":"درباره برنامه", "support":"حمایت از سازنده",
            "share":"اشتراک‌گذاری", "exit":"خروج"}


def _app_render_menu_rows_v26(self):
    frame = getattr(self, "menu_order_rows", None)
    if frame is None or not frame.winfo_exists():
        return
    for child in frame.winfo_children():
        child.destroy()
    labels = _menu_order_labels_v26()
    order = list(getattr(self, "menu_order_state", list(labels)))
    for index, key in enumerate(order):
        if key not in labels:
            continue
        row = ttk.Frame(frame)
        row.grid(row=index, column=0, sticky="ew", padx=2, pady=1)
        row.grid_columnconfigure(0, weight=1)
        check = ttk.Checkbutton(row, text=labels[key], variable=self.menu_visibility_vars[key],
                                command=self.refresh_menu_order)
        check.grid(row=0, column=0, sticky="e", padx=4)
        ttk.Button(row, text="▲", width=3,
                   command=lambda k=key: self.move_menu_key(k, -1)).grid(row=0, column=1, padx=1)
        ttk.Button(row, text="▼", width=3,
                   command=lambda k=key: self.move_menu_key(k, 1)).grid(row=0, column=2, padx=1)
    frame.columnconfigure(0, weight=1)


def _app_move_menu_key_v26(self, key, direction):
    order = list(getattr(self, "menu_order_state", list(_menu_order_labels_v26())))
    if key not in order:
        return
    old = order.index(key)
    new = old + direction
    if new < 0 or new >= len(order):
        return
    order[old], order[new] = order[new], order[old]
    self.menu_order_state = order
    labels = _menu_order_labels_v26()
    self._fill_order_list(self.menu_order_lb, order, labels)
    self.render_menu_rows_v26()


def _app_refresh_menu_order_v26(self):
    labels = _menu_order_labels_v26()
    if not hasattr(self, "menu_order_lb"):
        return
    order = list(getattr(self, "menu_order_state", list(labels)))
    order = [key for key in order if key in labels]
    order += [key for key in labels if key not in order]
    self.menu_order_state = order
    self._fill_order_list(self.menu_order_lb, order, labels)


_old_tab_look_v26 = App.tab_look
def _tab_look_v26(self, nb):
    _old_tab_look_v26(self, nb)
    page = self._tab_content(2)
    advanced = next((w for w in self._tab_content(2).winfo_children()[0].winfo_children()
                     if isinstance(w, ttk.LabelFrame) and "تنظیمات پیشرفته" in w.cget("text")), None)
    if advanced is None:
        return
    menu_box = next((w for w in advanced.winfo_children()
                     if isinstance(w, ttk.LabelFrame) and "منوی شناور" in w.cget("text")), None)
    if menu_box is None:
        return
    self.menu_order_state = [self.menu_order_lb.get(i).split("  |  ", 1)[0]
                             for i in range(self.menu_order_lb.size())]
    if not self.menu_order_state:
        self.menu_order_state = list(_menu_order_labels_v26())
    # Remove duplicated legacy checkbox/list controls; keep the Listbox hidden
    # for storage interoperability and use one row per action with adjacent arrows.
    for child in list(menu_box.winfo_children()):
        if isinstance(child, ttk.Checkbutton):
            child.destroy()
    self.menu_order_lb.grid_remove()
    for child in list(menu_box.winfo_children()):
        if isinstance(child, ttk.Frame):
            child.grid_remove()
        elif isinstance(child, ttk.Label) and "برای تغییر ترتیب" in child.cget("text"):
            child.destroy()
    self.menu_order_rows = ttk.Frame(menu_box)
    self.menu_order_rows.grid(row=0, column=0, columnspan=4, sticky="ew", padx=4, pady=4)
    self.render_menu_rows_v26()
    hint = ttk.Label(menu_box, text="هر گزینه را فعال/غیرفعال کنید؛ فلش‌های کنار همان گزینه جایگاهش را تغییر می‌دهند.",
                     foreground="#666", wraplength=900, justify="right")
    hint.grid(row=1, column=0, columnspan=4, sticky="ew", padx=5, pady=3)
    custom_box = self.menu_lb.master
    ttk.Button(custom_box, text="▲ انتقال مورد سفارشی به بالا",
               command=lambda: self.move_custom_menu_item(-1)).grid(row=3, column=0, sticky="ew", padx=3, pady=3)
    ttk.Button(custom_box, text="▼ انتقال مورد سفارشی به پایین",
               command=lambda: self.move_custom_menu_item(1)).grid(row=3, column=1, sticky="ew", padx=3, pady=3)
    for col in range(4):
        menu_box.columnconfigure(col, weight=1)

App.tab_look = _tab_look_v26
App.render_menu_rows_v26 = _app_render_menu_rows_v26
App.move_menu_key = _app_move_menu_key_v26
App.refresh_menu_order = _app_refresh_menu_order_v26


def _app_move_custom_menu_item_v26(self, direction):
    selected = self.menu_lb.curselection()
    items = copy.deepcopy(self.cfg.get("menu_items") or [])
    if not selected or not items:
        return
    index = selected[0]
    target = index + direction
    if target < 0 or target >= len(items):
        return
    items[index], items[target] = items[target], items[index]
    self.cfg["menu_items"] = items
    self.menu_refresh()
    self.menu_lb.selection_set(target)
    self.menu_lb.activate(target)

App.move_custom_menu_item = _app_move_custom_menu_item_v26

# Keep the row-based order UI in sync after opening a legacy or saved project.
_old_apply_config_v26 = App._apply_config_to_ui
def _app_apply_config_v26(self):
    _old_apply_config_v26(self)
    if hasattr(self, "menu_order_lb"):
        self.menu_order_state = [self.menu_order_lb.get(i).split("  |  ", 1)[0]
                                 for i in range(self.menu_order_lb.size())]
        if hasattr(self, "menu_order_rows"):
            self.render_menu_rows_v26()
App._apply_config_to_ui = _app_apply_config_v26


# ============================================================================
# v2.6.1 reliability fixes: WebView back-stack, exact offline HTML,
# and a single editable/reorderable overflow-menu model.
# ============================================================================

MENU_ACTION_LABELS_V261 = {
    "home": "خانه", "reload": "بارگذاری مجدد", "display": "تنظیمات نمایش",
    "settings": "تنظیمات صفحه", "about": "درباره برنامه", "support": "حمایت از سازنده",
    "share": "اشتراک‌گذاری", "exit": "خروج", "url": "لینک سفارشی", "text": "نمایش متن"
}
MENU_BUILTINS_V261 = [
    ("home", "خانه", "home"),
    ("reload", "بارگذاری مجدد", "reload"),
    ("display", "تنظیمات نمایش", "display"),
    ("settings", "تنظیمات صفحه", "settings"),
    ("about", "درباره برنامه", "about"),
    ("support", "حمایت از سازنده", "support"),
    ("share", "اشتراک‌گذاری", "share"),
    ("exit", "خروج", "exit"),
]


def _ew2a_normalize_menu_entries_v261(cfg):
    """Return one canonical ordered list for built-in and custom menu entries."""
    raw = cfg.get("menu_entries")
    normalized = []
    seen_ids = set()
    if isinstance(raw, list):
        source = raw
    else:
        source = []
        visibility = cfg.get("menu_visibility") if isinstance(cfg.get("menu_visibility"), dict) else {}
        order = cfg.get("menu_order") if isinstance(cfg.get("menu_order"), list) else []
        lookup = {key: (title, action) for key, title, action in MENU_BUILTINS_V261}
        ordered_keys = []
        for key in order + [item[0] for item in MENU_BUILTINS_V261]:
            if key in lookup and key not in ordered_keys:
                ordered_keys.append(key)
        for key in ordered_keys:
            title, action = lookup[key]
            source.append({"id": "builtin_" + key, "kind": "builtin", "t": title,
                           "a": action, "v": "", "enabled": bool(visibility.get(key, True))})
        old_custom = cfg.get("menu_items") if isinstance(cfg.get("menu_items"), list) else []
        old_default_signatures = {("خانه", "home", ""), ("اشتراک‌گذاری", "share", ""), ("خروج", "exit", "")}
        custom_index = 0
        for item in old_custom:
            if not isinstance(item, dict):
                continue
            title = str(item.get("t") or "گزینه سفارشی")
            action = str(item.get("a") or "text")
            value = str(item.get("v") or "")
            if (title, action, value) in old_default_signatures:
                continue
            custom_index += 1
            source.append({"id": "custom_legacy_%d" % custom_index, "kind": "custom",
                           "t": title, "a": action, "v": value, "enabled": True})

    valid_actions = set(MENU_ACTION_LABELS_V261)
    for index, item in enumerate(source):
        if not isinstance(item, dict):
            continue
        title = str(item.get("t") or item.get("title") or "گزینه بدون عنوان").strip()[:120]
        action = str(item.get("a") or item.get("action") or "text").strip()
        if action not in valid_actions:
            action = "text"
        value = str(item.get("v") or item.get("value") or "")[:4096]
        entry_id = str(item.get("id") or ("menu_%d" % index)).strip()
        if not entry_id or entry_id in seen_ids:
            entry_id = "menu_%d_%d" % (index, len(seen_ids))
        seen_ids.add(entry_id)
        kind = "builtin" if str(item.get("kind", "")).lower() == "builtin" or entry_id.startswith("builtin_") else "custom"
        normalized.append({
            "id": entry_id,
            "kind": kind,
            "t": title or "گزینه بدون عنوان",
            "a": action,
            "v": value,
            "enabled": bool(item.get("enabled", True)),
        })
    return normalized


def _ew2a_menu_definitions_v261(cfg):
    """Generate exactly the visible menu entries in the user's chosen order."""
    rows = []
    for item in _ew2a_normalize_menu_entries_v261(cfg):
        if not item["enabled"]:
            continue
        rows.append((item["id"], item["t"], item["a"], item["v"]))
    return rows


def _ew2a_offline_html_v261(cfg):
    """Use the selected HTML exactly as supplied; only the built-in fallback has retry UI."""
    custom_path = str(cfg.get("error_html_path") or "").strip()
    if custom_path:
        path = Path(custom_path).expanduser()
        if not path.is_file():
            raise RuntimeError("فایل صفحه آفلاین انتخاب‌شده وجود ندارد: %s" % path)
        try:
            return path.read_text("utf-8-sig", errors="replace")
        except OSError as exc:
            raise RuntimeError("خواندن فایل صفحه آفلاین ناموفق بود: %s" % exc)

    if cfg.get("error_page") == "custom" and str(cfg.get("error_html") or "").strip():
        # Inline custom HTML is also rendered without auto-injected controls.
        return str(cfg.get("error_html"))

    title = xesc(str(cfg.get("app_title") or APP_NAME))
    color = str(cfg.get("color_primary") or "#00695C")
    if not re.match(r"^#[0-9a-fA-F]{6}$", color):
        color = "#00695C"
    return ("<!doctype html><html lang='fa' dir='rtl'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>عدم اتصال به اینترنت</title></head>"
            "<body style='margin:0;min-height:100vh;display:grid;place-items:center;"
            "font-family:sans-serif;background:#f3f5f7;color:#202124;text-align:center;padding:24px;box-sizing:border-box'>"
            "<main style='max-width:520px;background:white;padding:28px;border-radius:18px;"
            "box-shadow:0 8px 30px #0001'><div style='font-size:42px'>⌁</div>"
            "<h2>اتصال اینترنت شما قطع می‌باشد</h2>"
            "<p>لطفاً اتصال اینترنت خود را بررسی کنید و سپس دوباره تلاش کنید.</p>"
            "<p style='color:#777;font-size:13px'>%s</p>"
            "<a href='ew2a://retry' style='display:inline-block;padding:12px 24px;"
            "border-radius:9px;background:%s;color:white;text-decoration:none'>تلاش مجدد</a>"
            "</main></body></html>" % (title, xesc(color)))


# Use the corrected implementations in every build type (APK, AAB and Gradle).
_ew2a_menu_definitions = _ew2a_menu_definitions_v261
_ew2a_offline_html = _ew2a_offline_html_v261


# Correct navigation: consult WebView's history before considering any fallback.
_old_gen_java_v261 = gen_java
def _gen_java_v261(cfg):
    generated = _old_gen_java_v261(cfg)
    old_back = ('  private void goBackOne(){if(webView==null){confirmExit();return;}if(showingOffline){retryHome();return;}if(webView.canGoBack()){webView.goBack();return;}String current=webView.getUrl();if(current!=null&&!current.equals(homeUrl)&&!current.startsWith(OFFLINE_URL)){loadHome();return;}confirmExit();}')
    new_back = ('  private void goBackOne(){'
                'if(menuPopup!=null&&menuPopup.isShowing()){menuPopup.dismiss();return;}'
                'if(webView==null)return;'
                'if(webView.canGoBack()){webView.goBack();return;}'
                'if(showingOffline){Toast.makeText(this,"صفحه قبلی در تاریخچه وجود ندارد؛ صفحه آفلاین باز می‌ماند.",Toast.LENGTH_SHORT).show();return;}'
                'String current=webView.getUrl();'
                'if(current!=null&&!current.equals(homeUrl)&&!current.startsWith(OFFLINE_URL)){webView.loadUrl(homeUrl);return;}'
                'Toast.makeText(this,"صفحه قبلی وجود ندارد؛ برای خروج از گزینه خروج در منو استفاده کنید.",Toast.LENGTH_SHORT).show();}')
    count = generated.count(old_back)
    if count != 1:
        raise RuntimeError("الگوی تابع بازگشت در کد Java پیدا نشد یا تکراری است؛ ساخت متوقف شد.")
    generated = generated.replace(old_back, new_back, 1)
    return generated

gen_java = _gen_java_v261


# --------------------- Unified menu editor UI ------------------------------
def _menu_entry_display_v261(item):
    status = "✓" if item.get("enabled", True) else "○"
    action = MENU_ACTION_LABELS_V261.get(item.get("a", ""), item.get("a", ""))
    extra = (" — " + str(item.get("v", ""))) if item.get("v") else ""
    return "%s  %s  |  %s%s" % (status, item.get("t", ""), action, extra)


def _app_menu_entries_render_v261(self, select_index=None):
    lb = getattr(self, "menu_entries_list", None)
    if lb is None or not lb.winfo_exists():
        return
    lb.delete(0, "end")
    entries = getattr(self, "menu_entries_state", [])
    for item in entries:
        lb.insert("end", _menu_entry_display_v261(item))
    if entries:
        index = max(0, min(len(entries) - 1, 0 if select_index is None else int(select_index)))
        lb.selection_clear(0, "end")
        lb.selection_set(index)
        lb.activate(index)
        lb.see(index)
        self.menu_entries_select_v261()
    else:
        self.mi_title.set("")
        self.mi_value.set("")
        self.mi_type.set("url")
        self.menu_entry_enabled_v261.set(False)


def _app_menu_entries_select_v261(self, _event=None):
    lb = getattr(self, "menu_entries_list", None)
    if lb is None:
        return
    selection = lb.curselection()
    if not selection:
        return
    index = selection[0]
    entries = getattr(self, "menu_entries_state", [])
    if not 0 <= index < len(entries):
        return
    item = entries[index]
    self.mi_title.set(item.get("t", ""))
    self.mi_type.set(item.get("a", "text"))
    self.mi_value.set(item.get("v", ""))
    self.menu_entry_enabled_v261.set(bool(item.get("enabled", True)))


def _app_menu_entries_add_v261(self):
    title = self.mi_title.get().strip()
    action = self.mi_type.get().strip()
    value = self.mi_value.get().strip()
    if not title:
        messagebox.showwarning("منوی شناور", "عنوان گزینه را وارد کنید.")
        return
    if action not in MENU_ACTION_LABELS_V261:
        messagebox.showwarning("منوی شناور", "نوع گزینه معتبر نیست.")
        return
    if action == "url" and not re.match(r"^https?://", value, re.I):
        messagebox.showwarning("منوی شناور", "آدرس لینک باید با http:// یا https:// شروع شود.")
        return
    if action == "text" and not value:
        messagebox.showwarning("منوی شناور", "برای گزینه متنی، متن را وارد کنید.")
        return
    import uuid
    entries = list(self.menu_entries_state)
    entries.append({"id": "custom_" + uuid.uuid4().hex[:10], "kind": "custom",
                    "t": title, "a": action, "v": value,
                    "enabled": bool(self.menu_entry_enabled_v261.get())})
    self.menu_entries_state = entries
    self.cfg["menu_entries"] = copy.deepcopy(entries)
    self.menu_entries_render_v261(len(entries) - 1)
    self.log("گزینه جدید به منوی شناور اضافه شد: " + title)


def _app_menu_entries_update_v261(self):
    lb = getattr(self, "menu_entries_list", None)
    selection = lb.curselection() if lb is not None else ()
    if not selection:
        messagebox.showwarning("منوی شناور", "ابتدا یک گزینه را از فهرست انتخاب کنید.")
        return
    index = selection[0]
    title = self.mi_title.get().strip()
    action = self.mi_type.get().strip()
    value = self.mi_value.get().strip()
    if not title:
        messagebox.showwarning("منوی شناور", "عنوان گزینه نمی‌تواند خالی باشد.")
        return
    if action not in MENU_ACTION_LABELS_V261:
        messagebox.showwarning("منوی شناور", "نوع گزینه معتبر نیست.")
        return
    if action == "url" and not re.match(r"^https?://", value, re.I):
        messagebox.showwarning("منوی شناور", "آدرس لینک باید با http:// یا https:// شروع شود.")
        return
    if action == "text" and not value:
        messagebox.showwarning("منوی شناور", "برای گزینه متنی، متن را وارد کنید.")
        return
    entries = copy.deepcopy(self.menu_entries_state)
    previous = entries[index]
    entries[index] = {"id": previous["id"], "kind": previous.get("kind", "custom"),
                      "t": title, "a": action, "v": value,
                      "enabled": bool(self.menu_entry_enabled_v261.get())}
    self.menu_entries_state = entries
    self.cfg["menu_entries"] = copy.deepcopy(entries)
    self.menu_entries_render_v261(index)
    self.log("گزینه منو ویرایش شد: " + title)


def _app_menu_entries_delete_v261(self):
    lb = getattr(self, "menu_entries_list", None)
    selection = lb.curselection() if lb is not None else ()
    if not selection:
        return
    index = selection[0]
    entries = copy.deepcopy(self.menu_entries_state)
    removed = entries.pop(index)
    self.menu_entries_state = entries
    self.cfg["menu_entries"] = copy.deepcopy(entries)
    self.menu_entries_render_v261(min(index, len(entries) - 1) if entries else None)
    self.log("گزینه از منوی شناور حذف شد: " + removed.get("t", ""))


def _app_menu_entries_move_v261(self, direction):
    lb = getattr(self, "menu_entries_list", None)
    selection = lb.curselection() if lb is not None else ()
    if not selection:
        return
    index = selection[0]
    target = index + int(direction)
    entries = copy.deepcopy(self.menu_entries_state)
    if target < 0 or target >= len(entries):
        return
    entries[index], entries[target] = entries[target], entries[index]
    self.menu_entries_state = entries
    self.cfg["menu_entries"] = copy.deepcopy(entries)
    self.menu_entries_render_v261(target)


def _app_menu_entries_reset_v261(self):
    entries = [{"id": "builtin_" + key, "kind": "builtin", "t": title,
                "a": action, "v": "", "enabled": True}
               for key, title, action in MENU_BUILTINS_V261]
    self.menu_entries_state = entries
    self.cfg["menu_entries"] = copy.deepcopy(entries)
    self.menu_entries_render_v261(0)
    self.log("منوی شناور به ۸ گزینه پیش‌فرض بازنشانی شد.")


_old_tab_look_v261 = App.tab_look
def _tab_look_v261(self, nb):
    _old_tab_look_v261(self, nb)

    # Hide the two former editors. Keep their widgets alive because older
    # project migration/apply routines still reference their Tk variables.
    try:
        if hasattr(self, "menu_lb") and self.menu_lb.winfo_exists():
            self.menu_lb.master.pack_forget()
    except Exception:
        logging.exception("Could not hide legacy custom menu editor")

    page = self._tab_content(2)
    def walk(widget):
        yield widget
        for child in widget.winfo_children():
            yield from walk(child)
    advanced = next((w for w in walk(page)
                     if isinstance(w, ttk.LabelFrame) and "تنظیمات پیشرفته نوار عنوان" in w.cget("text")), None)
    if advanced is None:
        raise RuntimeError("بخش تنظیمات پیشرفته نوار عنوان در رابط پیدا نشد.")
    for child in list(advanced.winfo_children()):
        if isinstance(child, ttk.LabelFrame) and "منوی شناور سه‌نقطه" in child.cget("text"):
            child.grid_remove()

    editor = ttk.LabelFrame(advanced, text="مدیریت یکپارچه منوی سه‌نقطه — گزینه‌های پیش‌فرض و لینک‌های سفارشی")
    editor.pack(fill="x", padx=4, pady=5)
    ttk.Label(editor, text="تمام گزینه‌ها در یک فهرست قرار دارند؛ گزینه‌های پیش‌فرض و لینک‌ها را می‌توانید ویرایش، حذف، فعال/غیرفعال و مرتب کنید.",
              foreground="#666", wraplength=900, justify="right").pack(fill="x", padx=6, pady=(5, 3))

    list_frame = ttk.Frame(editor)
    list_frame.pack(fill="x", padx=5, pady=3)
    self.menu_entries_list = tk.Listbox(list_frame, height=9, exportselection=False, activestyle="dotbox")
    self.menu_entries_list.pack(side="right", fill="x", expand=True)
    list_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.menu_entries_list.yview)
    list_scroll.pack(side="left", fill="y")
    self.menu_entries_list.configure(yscrollcommand=list_scroll.set)
    self.menu_entries_list.bind("<<ListboxSelect>>", self.menu_entries_select_v261)
    self.menu_entries_list.bind("<Double-Button-1>", self.menu_entries_select_v261)

    fields = ttk.Frame(editor)
    fields.pack(fill="x", padx=5, pady=3)
    fields.columnconfigure(1, weight=1)
    ttk.Label(fields, text="عنوان دکمه:").grid(row=0, column=0, sticky="e", padx=4, pady=3)
    ttk.Entry(fields, textvariable=self.mi_title).grid(row=0, column=1, sticky="ew", padx=4, pady=3)
    ttk.Label(fields, text="عملکرد:").grid(row=1, column=0, sticky="e", padx=4, pady=3)
    action_values = list(MENU_ACTION_LABELS_V261.keys())
    ttk.Combobox(fields, textvariable=self.mi_type, values=action_values, state="readonly", width=22).grid(row=1, column=1, sticky="ew", padx=4, pady=3)
    ttk.Label(fields, text="آدرس لینک یا متن:").grid(row=2, column=0, sticky="e", padx=4, pady=3)
    ttk.Entry(fields, textvariable=self.mi_value).grid(row=2, column=1, sticky="ew", padx=4, pady=3)
    self.menu_entry_enabled_v261 = tk.BooleanVar(value=True)
    ttk.Checkbutton(fields, text="نمایش این گزینه در منوی اندروید", variable=self.menu_entry_enabled_v261).grid(row=3, column=1, sticky="e", padx=4, pady=3)

    buttons = ttk.Frame(editor)
    buttons.pack(fill="x", padx=5, pady=4)
    for label, command in [
        ("➕ افزودن گزینه", self.menu_entries_add_v261),
        ("💾 ذخیره ویرایش", self.menu_entries_update_v261),
        ("🗑 حذف گزینه", self.menu_entries_delete_v261),
        ("▲ بالاتر", lambda: self.menu_entries_move_v261(-1)),
        ("▼ پایین‌تر", lambda: self.menu_entries_move_v261(1)),
        ("بازنشانی ۸ گزینه", self.menu_entries_reset_v261),
    ]:
        ttk.Button(buttons, text=label, command=command).pack(side="right", padx=2, pady=2)

    self.menu_entries_state = _ew2a_normalize_menu_entries_v261(self.cfg)
    self.menu_entries_render_v261(0 if self.menu_entries_state else None)

App.tab_look = _tab_look_v261
App.menu_entries_render_v261 = _app_menu_entries_render_v261
App.menu_entries_select_v261 = _app_menu_entries_select_v261
App.menu_entries_add_v261 = _app_menu_entries_add_v261
App.menu_entries_update_v261 = _app_menu_entries_update_v261
App.menu_entries_delete_v261 = _app_menu_entries_delete_v261
App.menu_entries_move_v261 = _app_menu_entries_move_v261
App.menu_entries_reset_v261 = _app_menu_entries_reset_v261


# Collect and persist the new unified menu while maintaining legacy fields for
# older project readers where that representation is still possible.
_old_collect_v261 = App.collect
def _app_collect_v261(self):
    cfg = _old_collect_v261(self)
    if hasattr(self, "menu_entries_state"):
        entries = _ew2a_normalize_menu_entries_v261({"menu_entries": self.menu_entries_state})
        cfg["menu_entries"] = copy.deepcopy(entries)
        builtin_keys = {key for key, _title, _action in MENU_BUILTINS_V261}
        cfg["menu_visibility"] = {}
        cfg["menu_order"] = []
        cfg["menu_items"] = []
        original_specs = {"builtin_" + key: (title, action) for key, title, action in MENU_BUILTINS_V261}
        for item in entries:
            key = item["id"][8:] if item["id"].startswith("builtin_") else ""
            if key in builtin_keys:
                cfg["menu_order"].append(key)
                cfg["menu_visibility"][key] = bool(item["enabled"])
                if (item["t"], item["a"]) != original_specs.get(item["id"]):
                    cfg["menu_items"].append({"t": item["t"], "a": item["a"], "v": item["v"]})
            else:
                cfg["menu_items"].append({"t": item["t"], "a": item["a"], "v": item["v"]})
    return cfg
App.collect = _app_collect_v261


_old_apply_config_v261 = App._apply_config_to_ui
def _app_apply_config_v261(self):
    _old_apply_config_v261(self)
    if hasattr(self, "menu_entries_list"):
        self.menu_entries_state = _ew2a_normalize_menu_entries_v261(self.cfg)
        self.menu_entries_render_v261(0 if self.menu_entries_state else None)
App._apply_config_to_ui = _app_apply_config_v261


# Correct the explanatory label in the project tab: the chosen page is never
# modified by appending a retry link. The built-in fallback owns its own link.
_old_tab_project_v261 = App.tab_project
def _tab_project_v261(self, nb):
    _old_tab_project_v261(self, nb)
    page = self._tab_content(0)
    for widget in page.winfo_children():
        if isinstance(widget, ttk.LabelFrame) and "فایل HTML جایگزین" in widget.cget("text"):
            for child in widget.winfo_children():
                if isinstance(child, ttk.Label) and "ew2a://retry" in child.cget("text"):
                    child.configure(text="اگر فایل HTML انتخاب کنید، دقیقاً همان صفحه بدون افزودن لینک یا متن اضافی در زمان خطای اتصال نمایش داده می‌شود. اگر فایلی انتخاب نکنید، صفحه پیش‌فرض همراه دکمه تلاش مجدد نمایش داده می‌شود. منابع محلی مثل CSS و تصویرها نیز در خروجی کپی می‌شوند.")
                    child.configure(wraplength=930)
App.tab_project = _tab_project_v261


# Update app version and make the packaged launcher refer to the actual script.
RUN_BAT = ('@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\n'
           'where py >nul 2>nul\r\nif not errorlevel 1 (\r\n'
           '  py -3 easy_web2android_app_v2_6_1.py\r\n) else (\r\n'
           '  python easy_web2android_app_v2_6_1.py\r\n)\r\nif errorlevel 1 pause\r\n')
README = README.replace("2.6.0", "2.6.1")
README = README.replace("easy_web2android_app_v2_6_0.py", "easy_web2android_app_v2_6_1.py")
README += """

## اصلاحات نسخه 2.6.1
- اصلاح بازگشت: ابتدا تاریخچه واقعی WebView بررسی می‌شود؛ صفحه آفلاین به‌اشتباه به خانه/تلاش مجدد هدایت نمی‌کند و Back در ریشه برنامه آن را ناخواسته نمی‌بندد.
- فایل HTML سفارشی صفحه آفلاین دقیقاً همان‌طور که انتخاب شده نمایش داده می‌شود؛ هیچ لینک «تلاش مجدد / Refresh» به آن اضافه نمی‌شود.
- اگر صفحه HTML سفارشی انتخاب نشده باشد، صفحه پیش‌فرض آفلاین با پیام قطع اینترنت و دکمه تلاش مجدد نمایش داده می‌شود.
- ۸ گزینه پیش‌فرض و لینک‌ها/متن‌های سفارشی در یک فهرست واحد ادغام شده‌اند؛ همه گزینه‌ها قابل ویرایش، حذف، فعال/غیرفعال و جابه‌جایی هستند.
"""


def pack_zip():
    here = Path(__file__).resolve()
    out = here.with_name("EasyWeb2AndroidApp_v%s.zip" % APP_VER)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(here, "easy_web2android_app_v2_6_1.py")
        z.writestr("run.bat", RUN_BAT)
        z.writestr("README_FA.md", README)
    print("✔ فایل ZIP آماده شد:", out)

if __name__ == "__main__":
    if "--pack" in sys.argv:
        pack_zip()
    else:
        try:
            app = App(); app.mainloop()
        except Exception as e:
            import traceback; traceback.print_exc()
            try: messagebox.showerror("خطا", str(e))
            except Exception: pass