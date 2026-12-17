package com.kisisel.anaekran;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import android.media.tv.TvContract;
import android.media.tv.TvInputInfo;
import android.media.tv.TvInputManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.SystemClock;
import android.provider.Settings;
import android.util.Base64;
import android.view.KeyEvent;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.net.ssl.HttpsURLConnection;

/**
 * Ana ekran: arayüz, uygulamanın içindeki HTML dosyalarıdır (assets/web).
 *
 * Güvenlik:
 *  - WebView yalnızca uygulamanın kendi dosyalarını yükler; başka her istek engellenir
 *    (sayfanın kendisi hiçbir koşulda ağa çıkamaz).
 *  - Tek ağ bağlantısı hava durumudur: kullanıcı bir şehir seçtiyse, Java tarafı yalnızca
 *    api.open-meteo.com adresine o şehrin koordinatlarını gönderir. Adres kodda sabittir;
 *    sayfa başka bir adres veremez, yalnızca sayı (sıcaklık, durum kodu) geri alır.
 *  - Sayfadan çağrılabilen köprü yalnızca TV'de kurulu, açılabilir uygulamaları,
 *    TV kaynaklarını, sistem ayarlarını ve ekran koruyucu önizlemesini açabilir.
 */
public class MainActivity extends Activity {

    private static final String HOST = "appassets.androidplatform.net";
    private static final String START_URL = "https://" + HOST + "/index.html";
    private static final int PICK_IMAGE = 1;

    private static final Set<String> ALLOWED_APPS = new HashSet<>(Arrays.asList(
            "com.google.android.youtube.tv",
            "com.turkcell.ott",
            "com.amazon.amazonvideo.livingroom",
            "com.ssportplus.dice",
            "com.apple.atve.androidtv.appletv",
            "com.google.android.youtube.tvmusic",
            "com.netflix.ninja"));

    private static final String WEATHER_HOST = "api.open-meteo.com";
    private static final String LIVE_TV_APP = "com.tcl.tv";
    private static final String MEDIA_APP = "com.tcl.ui_mediaCenter";

    private WebView web;
    private ValueCallback<Uri[]> pendingFiles;
    private final ExecutorService net = Executors.newSingleThreadExecutor();
    private volatile String lastWeather;     // "sıcaklık,kod,gündüz"
    private volatile String lastWeatherKey;
    private volatile long lastWeatherAt;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        WebView.setWebContentsDebuggingEnabled(false);

        web = new WebView(this);
        web.setBackgroundColor(0xFF0B0D12);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);            // seçilen arka planı hatırlamak için
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setGeolocationEnabled(false);
        s.setSupportMultipleWindows(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setMediaPlaybackRequiresUserGesture(true);

        web.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, false);
        web.setWebViewClient(new LocalOnlyClient());
        web.setWebChromeClient(new ImagePickerClient());
        web.addJavascriptInterface(new Bridge(), "TVBridge");

        setContentView(web);
        web.requestFocus();
        web.loadUrl(START_URL);
    }

    @Override
    protected void onDestroy() {
        net.shutdownNow();
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }

    // Geri tuşu: açık bir pencere varsa sayfa kapatır. Ana ekran biz isek bir şey yapmaz
    // (gidilecek "önceki ekran" yok); değilsek önceki ekrana dönülür.
    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        if (e.getKeyCode() == KeyEvent.KEYCODE_BACK) {
            if (e.getAction() == KeyEvent.ACTION_UP) {
                web.evaluateJavascript("window.tvBack ? window.tvBack() : false", handled -> {
                    if (!"true".equals(handled) && !isDefaultHome()) {
                        moveTaskToBack(true);
                    }
                });
            }
            return true;
        }
        return super.dispatchKeyEvent(e);
    }

    // Ana ekrandayken Home tuşuna basılınca açık pencereler kapanır.
    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (web != null && intent != null && intent.hasCategory(Intent.CATEGORY_HOME)) {
            web.evaluateJavascript("window.tvHome && window.tvHome()", null);
        }
    }

    private boolean isDefaultHome() {
        ResolveInfo home = getPackageManager().resolveActivity(
                new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME), PackageManager.MATCH_DEFAULT_ONLY);
        return home != null && home.activityInfo != null && getPackageName().equals(home.activityInfo.packageName);
    }

    // ---------- Yalnızca yerel dosyalar ----------

    private class LocalOnlyClient extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
            Uri url = req.getUrl();
            if (!"https".equals(url.getScheme()) || !HOST.equals(url.getHost())) {
                return reply(403, "text/plain", null);
            }
            String path = url.getPath();
            if (path == null || path.isEmpty() || path.equals("/")) {
                path = "/index.html";
            }
            if (path.contains("..") || path.contains("\\")) {
                return reply(403, "text/plain", null);
            }
            try {
                return reply(200, mimeOf(path), getAssets().open("web" + path));
            } catch (IOException notFound) {
                return reply(404, "text/plain", null);
            }
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            return true; // sayfa hiçbir yere yönlendirilemez
        }
    }

    private static WebResourceResponse reply(int status, String mime, InputStream body) {
        Map<String, String> headers = new HashMap<>();
        headers.put("X-Content-Type-Options", "nosniff");
        // Görseller önbellekte kalsın (her çizimde yeniden okunmasın); sayfa ve kod her açılışta taze gelsin.
        headers.put("Cache-Control", status == 200 && mime.startsWith("image/") ? "max-age=604800" : "no-cache");
        String reason = status == 200 ? "OK" : status == 404 ? "Not Found" : "Forbidden";
        String encoding = mime.startsWith("text/") || mime.endsWith("javascript") || mime.endsWith("+xml") ? "utf-8" : null;
        InputStream data = body != null ? body : new ByteArrayInputStream(new byte[0]);
        return new WebResourceResponse(mime, encoding, status, reason, headers, data);
    }

    private static String mimeOf(String path) {
        String p = path.toLowerCase(Locale.ROOT);
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".js")) return "text/javascript";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".jpg") || p.endsWith(".jpeg")) return "image/jpeg";
        if (p.endsWith(".webp")) return "image/webp";
        return "application/octet-stream";
    }

    // ---------- "Kendi görselim" için sistem görsel seçicisi ----------

    private class ImagePickerClient extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
            if (pendingFiles != null) {
                pendingFiles.onReceiveValue(null);
            }
            pendingFiles = callback;
            Intent pick = new Intent(Intent.ACTION_GET_CONTENT);
            pick.addCategory(Intent.CATEGORY_OPENABLE);
            pick.setType("image/*");
            try {
                startActivityForResult(pick, PICK_IMAGE);
                return true;
            } catch (ActivityNotFoundException e) {
                pendingFiles = null;
                Toast.makeText(MainActivity.this, "Bu TV'de dosya seçici bulunamadı", Toast.LENGTH_LONG).show();
                return false;
            }
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == PICK_IMAGE && pendingFiles != null) {
            pendingFiles.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
            pendingFiles = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    // ---------- Sayfanın çağırabildiği köprü ----------

    private class Bridge {
        /** TV'de kurulu ve açılabilen bir uygulamayı başlatır. */
        @JavascriptInterface
        public boolean launchApp(String pkg) {
            if (pkg == null || pkg.equals(getPackageName())) return false;
            return (ALLOWED_APPS.contains(pkg) || launchableApps().containsKey(pkg)) && startPackage(pkg);
        }

        /** Açılabilir uygulamalar: [{"pkg": "...", "label": "..."}] */
        @JavascriptInterface
        public String listApps() {
            JSONArray out = new JSONArray();
            try {
                for (Map.Entry<String, String> e : launchableApps().entrySet()) {
                    out.put(new JSONObject().put("pkg", e.getKey()).put("label", e.getValue()));
                }
            } catch (Exception ignored) {
                // kısmi liste yeterli
            }
            return out.toString();
        }

        /** Uygulamanın TV afişi (yoksa simgesi): {"banner": true, "src": "data:image/png;base64,..."} */
        @JavascriptInterface
        public String appImage(String pkg) {
            try {
                if (pkg == null || !launchableApps().containsKey(pkg)) return "{}";
                PackageManager pm = getPackageManager();
                ApplicationInfo ai = pm.getApplicationInfo(pkg, 0);
                Drawable banner = pm.getApplicationBanner(ai);
                if (banner == null) {
                    Intent li = pm.getLeanbackLaunchIntentForPackage(pkg);
                    if (li != null) banner = pm.getActivityBanner(li);
                }
                JSONObject o = new JSONObject();
                if (banner != null) {
                    o.put("banner", true).put("src", toDataUrl(banner, 320, 180));
                } else {
                    o.put("banner", false).put("src", toDataUrl(pm.getApplicationIcon(ai), 128, 128));
                }
                return o.toString();
            } catch (Exception e) {
                return "{}";
            }
        }

        @JavascriptInterface
        public boolean openInput(String id) {
            if ("tv".equals(id)) return startPackage(LIVE_TV_APP);
            if ("usb".equals(id)) return startPackage(MEDIA_APP);
            if (id != null && id.matches("hdmi[1-4]")) return openHdmi(id.charAt(4) - '0');
            return false;
        }

        /** HDMI girişleri ve (HDMI-CEC ile bildirildiyse) bağlı cihazın adı: [{"device": "PlayStation 5"}, ...] */
        @JavascriptInterface
        public String listInputs() {
            JSONArray out = new JSONArray();
            try {
                TvInputManager m = (TvInputManager) getSystemService(TV_INPUT_SERVICE);
                List<TvInputInfo> all = m == null ? Collections.emptyList() : m.getTvInputList();
                for (TvInputInfo port : hdmiPorts()) {
                    out.put(new JSONObject().put("device", deviceName(port, all)));
                }
            } catch (Exception ignored) {
                // liste boş kalırsa sayfa varsayılan 3 HDMI gösterir
            }
            return out.toString();
        }

        @JavascriptInterface
        public boolean openSettings(String target) {
            return start(new Intent(Settings.ACTION_SETTINGS));
        }

        /** Ekran koruyucu ayarları; yalnızca bilinen değerler saklanır. */
        @JavascriptInterface
        public void setScreensaver(String json) {
            try {
                JSONObject o = new JSONObject(json);
                JSONArray f = o.getJSONArray("files");
                StringBuilder files = new StringBuilder();
                for (int i = 0; i < f.length() && i < 60; i++) {
                    String n = f.getString(i);
                    if (!n.matches("[a-z0-9-]{1,40}")) continue;
                    if (files.length() > 0) files.append(',');
                    files.append(n);
                }
                getSharedPreferences(Slayt.PREFS, MODE_PRIVATE).edit()
                        .putString("files", files.toString())
                        .putInt("step", Math.max(10, Math.min(600, o.optInt("step", 30))))
                        .putString("motion", oneOf(o.optString("motion"), "yakin", "kayma", "sabit"))
                        .putString("clock", oneOf(o.optString("clock"), "kose", "orta", "yok"))
                        .putInt("dim", Math.max(0, Math.min(80, o.optInt("dim", 0))))
                        .apply();
            } catch (Exception ignored) {
                // hatalı ayar yok sayılır, öncekiler geçerli kalır
            }
        }

        /** "Kendi görselim": ekran koruyucu da kullanabilsin diye uygulamanın özel klasörüne yazılır. */
        @JavascriptInterface
        public boolean setCustomImage(String dataUrl) {
            String prefix = "data:image/jpeg;base64,";
            if (dataUrl == null || !dataUrl.startsWith(prefix) || dataUrl.length() > 6_000_000) return false;
            try {
                byte[] jpg = Base64.decode(dataUrl.substring(prefix.length()), Base64.DEFAULT);
                if (jpg.length < 4 || (jpg[0] & 0xFF) != 0xFF || (jpg[1] & 0xFF) != 0xD8) return false;
                File tmp = new File(getFilesDir(), Slayt.CUSTOM_FILE + ".tmp");
                try (FileOutputStream out = new FileOutputStream(tmp)) {
                    out.write(jpg);
                }
                return tmp.renameTo(new File(getFilesDir(), Slayt.CUSTOM_FILE));
            } catch (Exception e) {
                return false;
            }
        }

        @JavascriptInterface
        public boolean hasCustomImage() {
            return new File(getFilesDir(), Slayt.CUSTOM_FILE).isFile();
        }

        @JavascriptInterface
        public boolean previewScreensaver() {
            return start(new Intent(MainActivity.this, SlaytActivity.class));
        }

        /**
         * Hava durumunu arka planda alır; sonuç window.onWeather([sıcaklık, kod, gündüz, token]) ile gelir.
         * Aynı şehir için 10 dakika içinde tekrar istek yapılmaz.
         */
        @JavascriptInterface
        public void weather(double lat, double lon, int token) {
            if (!(lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180) || token < 0 || token > 1000) return;
            String key = String.format(Locale.ROOT, "%.2f,%.2f", lat, lon);
            long now = SystemClock.elapsedRealtime();
            String cached = lastWeather;
            if (cached != null && key.equals(lastWeatherKey) && now - lastWeatherAt < 10 * 60_000L) {
                deliverWeather(cached, token);
                return;
            }
            net.execute(() -> {
                String r = fetchWeather(lat, lon);
                if (r != null) {
                    lastWeather = r;
                    lastWeatherKey = key;
                    lastWeatherAt = SystemClock.elapsedRealtime();
                }
                deliverWeather(r, token);
            });
        }
    }

    private static String oneOf(String v, String... allowed) {
        for (String a : allowed) if (a.equals(v)) return v;
        return allowed[0];
    }

    /** Ana ekrandan açılabilen uygulamalar (paket adı -> görünen ad), bu uygulama hariç. */
    private Map<String, String> launchableApps() {
        PackageManager pm = getPackageManager();
        Map<String, String> out = new LinkedHashMap<>();
        for (String category : new String[] {Intent.CATEGORY_LEANBACK_LAUNCHER, Intent.CATEGORY_LAUNCHER}) {
            Intent query = new Intent(Intent.ACTION_MAIN).addCategory(category);
            for (ResolveInfo ri : pm.queryIntentActivities(query, 0)) {
                String pkg = ri.activityInfo.packageName;
                if (pkg.equals(getPackageName()) || out.containsKey(pkg)) continue;
                out.put(pkg, String.valueOf(ri.loadLabel(pm)));
            }
        }
        return out;
    }

    private static String toDataUrl(Drawable d, int w, int h) {
        Bitmap bm = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        d.setBounds(0, 0, w, h);
        d.draw(new Canvas(bm));
        ByteArrayOutputStream png = new ByteArrayOutputStream();
        bm.compress(Bitmap.CompressFormat.PNG, 100, png);
        bm.recycle();
        return "data:image/png;base64," + Base64.encodeToString(png.toByteArray(), Base64.NO_WRAP);
    }

    // ---------- Hava durumu (yalnızca api.open-meteo.com) ----------

    private String fetchWeather(double lat, double lon) {
        HttpsURLConnection c = null;
        try {
            String path = String.format(Locale.ROOT,
                    "/v1/forecast?latitude=%.2f&longitude=%.2f&current=temperature_2m,weather_code,is_day&timezone=auto",
                    lat, lon);
            c = (HttpsURLConnection) new URL("https", WEATHER_HOST, path).openConnection();
            c.setConnectTimeout(8000);
            c.setReadTimeout(8000);
            c.setInstanceFollowRedirects(false);
            c.setUseCaches(false);
            c.setRequestProperty("User-Agent", "AnaEkran");
            if (c.getResponseCode() != 200) return null;

            ByteArrayOutputStream body = new ByteArrayOutputStream();
            try (InputStream in = c.getInputStream()) {
                byte[] buf = new byte[4096];
                int n;
                while ((n = in.read(buf)) > 0) {
                    body.write(buf, 0, n);
                    if (body.size() > 64 * 1024) return null;
                }
            }
            JSONObject cur = new JSONObject(new String(body.toByteArray(), StandardCharsets.UTF_8)).getJSONObject("current");
            double temp = cur.getDouble("temperature_2m");
            int code = cur.getInt("weather_code");
            int day = cur.optInt("is_day", 1) == 0 ? 0 : 1;
            if (Double.isNaN(temp) || code < 0 || code > 99) return null;
            return String.format(Locale.ROOT, "%d,%d,%d", Math.round(temp), code, day);
        } catch (Exception e) {
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private void deliverWeather(String result, int token) {
        // Sayfaya yalnızca bizim ürettiğimiz sayılar gider.
        String arg = result == null ? "null" : "[" + result + "," + token + "]";
        runOnUiThread(() -> {
            if (web != null) web.evaluateJavascript("window.onWeather && window.onWeather(" + arg + ")", null);
        });
    }

    private boolean startPackage(String pkg) {
        PackageManager pm = getPackageManager();
        Intent launch = pm.getLeanbackLaunchIntentForPackage(pkg);
        if (launch == null) {
            launch = pm.getLaunchIntentForPackage(pkg);
        }
        return launch != null && start(launch);
    }

    private static final Pattern HDMI_NUMBER = Pattern.compile("HDMI(\\d)");

    /** Fiziksel HDMI girişleri, numara sırasıyla (HDMI 1, HDMI 2, ...). */
    private List<TvInputInfo> hdmiPorts() {
        TvInputManager inputs = (TvInputManager) getSystemService(TV_INPUT_SERVICE);
        if (inputs == null) return Collections.emptyList();

        List<TvInputInfo> ports = new ArrayList<>();
        for (TvInputInfo info : inputs.getTvInputList()) {
            if (info.getType() == TvInputInfo.TYPE_HDMI && info.getParentId() == null) {
                ports.add(info);
            }
        }
        Collections.sort(ports, Comparator.comparing(TvInputInfo::getId));

        // Adında "HDMI n" geçen giriş n. sıraya; numarası okunamayanlar boş kalan yerlere.
        TvInputInfo[] byNumber = new TvInputInfo[ports.size()];
        List<TvInputInfo> rest = new ArrayList<>();
        for (TvInputInfo port : ports) {
            int n = labelNumber(port);
            if (n >= 1 && n <= byNumber.length && byNumber[n - 1] == null) byNumber[n - 1] = port;
            else rest.add(port);
        }
        for (int i = 0, r = 0; i < byNumber.length; i++) {
            if (byNumber[i] == null) byNumber[i] = rest.get(r++);
        }
        return Arrays.asList(byNumber);
    }

    private int labelNumber(TvInputInfo port) {
        CharSequence label = port.loadLabel(this);
        if (label == null) return -1;
        Matcher m = HDMI_NUMBER.matcher(label.toString().replace(" ", "").toUpperCase(Locale.ROOT));
        return m.find() ? m.group(1).charAt(0) - '0' : -1;
    }

    /** Kullanıcının TV ayarlarında verdiği ad ya da HDMI-CEC ile gelen cihaz adı; yoksa "". */
    private String deviceName(TvInputInfo port, List<TvInputInfo> all) {
        CharSequence custom = port.loadCustomLabel(this);
        if (custom != null && custom.length() > 0) return custom.toString();
        for (TvInputInfo child : all) {
            if (port.getId().equals(child.getParentId())) {
                CharSequence label = child.loadLabel(this);
                if (label != null && label.length() > 0) return label.toString();
            }
        }
        return "";
    }

    private boolean openHdmi(int number) {
        List<TvInputInfo> ports = hdmiPorts();
        if (number < 1 || number > ports.size()) return false;
        return start(new Intent(Intent.ACTION_VIEW,
                TvContract.buildChannelUriForPassthroughInput(ports.get(number - 1).getId())));
    }

    private boolean start(Intent intent) {
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        runOnUiThread(() -> {
            try {
                startActivity(intent);
            } catch (ActivityNotFoundException | SecurityException e) {
                Toast.makeText(this, "Açılamadı", Toast.LENGTH_SHORT).show();
            }
        });
        return true;
    }
}
