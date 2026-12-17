package com.kisisel.anaekran;

import android.app.Activity;
import android.os.Bundle;
import android.view.KeyEvent;

/** Ekran koruyucu önizlemesi: herhangi bir tuşla kapanır. */
public class SlaytActivity extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        setContentView(new Slayt(this));
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        if (e.getAction() == KeyEvent.ACTION_UP) finish();
        return true;
    }
}
