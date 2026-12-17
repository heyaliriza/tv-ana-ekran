package com.kisisel.anaekran;

import android.animation.ObjectAnimator;
import android.animation.PropertyValuesHolder;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.animation.LinearInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Ekran koruyucu görünümü. Ayarlar ana ekrandan gelir (SharedPreferences "ekran_koruyucu"):
 *   files  : gösterilecek duvar kağıtları (virgülle; "custom" = kendi görselim; boş = yalnızca saat)
 *   step   : her görselin süresi (saniye)
 *   motion : yakin (yavaş yakınlaşma) | kayma (yatay kayma) | sabit
 *   clock  : kose (sol altta) | orta (ortada büyük, iz bırakmasın diye yavaşça yer değiştirir) | yok
 *   dim    : karartma yüzdesi (0–80)
 * Ağ ya da dış dosya erişimi yoktur; görseller uygulamanın içinden ya da özel klasöründen okunur.
 */
public class Slayt extends FrameLayout {

    public static final String PREFS = "ekran_koruyucu";
    public static final String CUSTOM_FILE = "kendi.jpg";
    private static final String DIR = "web/arka-planlar";
    private static final long FADE_MS = 2_000;
    private static final Locale TR = Locale.forLanguageTag("tr-TR");

    private final ImageView[] layers = new ImageView[2];
    private final TextView clock;
    private final TextView date;
    private final LinearLayout clockBox;
    private final List<String> sources = new ArrayList<>();
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final ExecutorService decoder = Executors.newSingleThreadExecutor();
    private final SimpleDateFormat clockFmt = new SimpleDateFormat("HH:mm", TR);
    private final SimpleDateFormat dateFmt = new SimpleDateFormat("d MMMM EEEE", TR);
    private final Random random = new Random();
    private final long stepMs;
    private final String motion;
    private final String clockMode;
    private int front = 0;
    private int next = 0;
    private int shown = 0;
    private boolean forward = true;

    private final Runnable advance = new Runnable() {
        @Override
        public void run() {
            showNext();
            handler.postDelayed(this, stepMs);
        }
    };

    private final Runnable tick = new Runnable() {
        private String last = "";

        @Override
        public void run() {
            Date now = new Date();
            String time = clockFmt.format(now);
            if (!time.equals(last)) {
                clock.setText(time);
                date.setText(dateFmt.format(now));
                if ("orta".equals(clockMode) && !last.isEmpty()) driftClock();
                last = time;
            }
            handler.postDelayed(this, 5_000);
        }
    };

    public Slayt(Context ctx) {
        super(ctx);
        setBackgroundColor(0xFF000000);
        SharedPreferences p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        stepMs = Math.max(10, Math.min(600, p.getInt("step", 30))) * 1000L;
        motion = p.getString("motion", "yakin");
        clockMode = p.getString("clock", "kose");
        int dim = Math.max(0, Math.min(80, p.getInt("dim", 0)));

        for (int i = 0; i < layers.length; i++) {
            ImageView v = new ImageView(ctx);
            v.setScaleType(ImageView.ScaleType.CENTER_CROP);
            v.setAlpha(0f);
            layers[i] = v;
            addView(v, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        }

        if ("kose".equals(clockMode)) {
            View scrim = new View(ctx);
            scrim.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                    new int[] {0x00000000, 0x00000000, 0x8C000000}));
            addView(scrim, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        }
        if (dim > 0) {
            View shade = new View(ctx);
            shade.setBackgroundColor(Math.round(dim * 2.55f) << 24);
            addView(shade, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        }

        boolean center = "orta".equals(clockMode);
        clockBox = new LinearLayout(ctx);
        clockBox.setOrientation(LinearLayout.VERTICAL);
        clockBox.setGravity(center ? Gravity.CENTER_HORIZONTAL : Gravity.START);
        clock = text(ctx, center ? 110 : 60, "sans-serif-light");
        date = text(ctx, center ? 24 : 17, "sans-serif");
        clockBox.addView(clock);
        clockBox.addView(date);
        LayoutParams lp = new LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT,
                center ? Gravity.CENTER : Gravity.BOTTOM | Gravity.START);
        if (!center) {
            lp.leftMargin = dp(48);
            lp.bottomMargin = dp(36);
        }
        addView(clockBox, lp);
        if ("yok".equals(clockMode)) clockBox.setVisibility(GONE);

        loadSources(ctx, p.getString("files", null));
    }

    // Ayar hiç yapılmadıysa tüm duvar kağıtları; listedekiler ancak gerçekten varsa eklenir.
    private void loadSources(Context ctx, String wanted) {
        List<String> assets = new ArrayList<>();
        try {
            String[] names = ctx.getAssets().list(DIR);
            if (names != null) {
                for (String n : names) {
                    if (n.endsWith(".jpg")) assets.add(n.substring(0, n.length() - 4));
                }
            }
        } catch (IOException ignored) {
            // görsel yoksa yalnızca saat görünür
        }
        if (wanted == null) {
            sources.addAll(assets);
        } else if (!wanted.isEmpty()) {
            for (String n : Arrays.asList(wanted.split(","))) {
                if ("custom".equals(n)) {
                    if (new File(ctx.getFilesDir(), CUSTOM_FILE).isFile()) sources.add(n);
                } else if (assets.contains(n)) {
                    sources.add(n);
                }
            }
        }
        Collections.shuffle(sources);
    }

    private TextView text(Context ctx, int sp, String family) {
        TextView t = new TextView(ctx);
        t.setTextColor(0xFFFFFFFF);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        t.setTypeface(Typeface.create(family, Typeface.NORMAL));
        t.setShadowLayer(14, 0, 2, 0x80000000);
        return t;
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        handler.post(tick);
        if (!sources.isEmpty()) handler.post(advance);
    }

    @Override
    protected void onDetachedFromWindow() {
        handler.removeCallbacksAndMessages(null);
        decoder.shutdownNow();
        super.onDetachedFromWindow();
    }

    // Ortadaki saat ekranda iz bırakmasın: dakikada bir yavaşça yer değiştirir.
    private void driftClock() {
        float range = dp(70);
        clockBox.animate()
                .translationX((random.nextFloat() * 2 - 1) * range * 2)
                .translationY((random.nextFloat() * 2 - 1) * range)
                .setDuration(3_000)
                .start();
    }

    private void showNext() {
        // Tek görsel varsa yeniden yüklemeye gerek yok: yalnızca hareket sürer.
        if (sources.size() == 1 && shown > 0) {
            animateMotion(layers[front], false);
            return;
        }
        String src = sources.get(next);
        next = (next + 1) % sources.size();
        decoder.execute(() -> {
            Bitmap bm = decode(src);
            if (bm != null) handler.post(() -> reveal(bm));
        });
    }

    private void reveal(Bitmap bm) {
        if (!isAttachedToWindow()) return;
        ImageView in = layers[1 - front];
        ImageView out = layers[front];
        in.setImageBitmap(bm);
        ObjectAnimator.ofFloat(in, View.ALPHA, 0f, 1f).setDuration(FADE_MS).start();
        ObjectAnimator.ofFloat(out, View.ALPHA, out.getAlpha(), 0f).setDuration(FADE_MS).start();
        animateMotion(in, true);
        front = 1 - front;
        shown++;
    }

    private void animateMotion(ImageView v, boolean fresh) {
        long ms = stepMs + FADE_MS;
        if ("yakin".equals(motion)) {
            // Yeni görsel: 1 → 1,08. Tek görselde sırayla yakınlaşıp uzaklaşır.
            float from = fresh ? 1f : v.getScaleX();
            float to = fresh ? 1.08f : (from > 1.04f ? 1f : 1.08f);
            run(v, ms, PropertyValuesHolder.ofFloat(View.SCALE_X, from, to),
                    PropertyValuesHolder.ofFloat(View.SCALE_Y, from, to));
        } else if ("kayma".equals(motion)) {
            float d = getWidth() * 0.05f;
            forward = fresh ? random.nextBoolean() : !forward;
            float from = fresh ? (forward ? -d : d) : v.getTranslationX();
            float to = forward ? d : -d;
            v.setScaleX(1.12f);
            v.setScaleY(1.12f);
            run(v, ms, PropertyValuesHolder.ofFloat(View.TRANSLATION_X, from, to));
        } else {
            v.setScaleX(1f);
            v.setScaleY(1f);
            v.setTranslationX(0f);
        }
    }

    private static void run(View v, long ms, PropertyValuesHolder... values) {
        ObjectAnimator a = ObjectAnimator.ofPropertyValuesHolder(v, values);
        a.setDuration(ms);
        a.setInterpolator(new LinearInterpolator());
        a.start();
    }

    private Bitmap decode(String src) {
        if ("custom".equals(src)) {
            return BitmapFactory.decodeFile(new File(getContext().getFilesDir(), CUSTOM_FILE).getPath());
        }
        try (InputStream in = getContext().getAssets().open(DIR + "/" + src + ".jpg")) {
            return BitmapFactory.decodeStream(in);
        } catch (IOException e) {
            return null;
        }
    }
}
