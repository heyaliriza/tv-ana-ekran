package com.kisisel.anaekran;

import android.service.dreams.DreamService;

/** Sistem ekran koruyucusu: TV boşta kalınca arka planlar ve saat gösterilir. */
public class EkranKoruyucu extends DreamService {
    @Override
    public void onAttachedToWindow() {
        super.onAttachedToWindow();
        setInteractive(false);   // herhangi bir tuş ekran koruyucuyu kapatır
        setFullscreen(true);
        setScreenBright(true);
        setContentView(new Slayt(this));
    }
}
