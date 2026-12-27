package io.github.demreims.syphotos.tv;
import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowManager;
import android.webkit.ValueCallback;
public final class Ecran extends Activity {
  private Vue vue;
  @Override protected void onCreate(Bundle b) { super.onCreate(b); getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); ouvre(mot(getIntent())); }
  private void ouvre(String suite) { String a = Choix.lit(this); if (a == null) change(); else { setContentView(vue = new Vue(this, a, suite, new Runnable() { public void run() { change(); } })); plein(); } }
  /** Écran de l'adresse du NAS : au premier lancement, puis sur demande. */
  private void change() { if (vue != null) vue.ferme(); vue = null; setContentView(new Choix(this, Choix.lit(this), new Choix.Suite() { public void va() { ouvre(""); } })); plein(); }
  /** syphotos://souvenirs, diaporama, favoris, direct ou photos : lancement par Home Assistant ou une autre domotique. Tout autre mot est ignoré. */
  private static String mot(Intent i) { Uri u = i == null ? null : i.getData(); String h = u == null ? null : u.getHost(); return h != null && java.util.Arrays.asList("photos", "souvenirs", "diaporama", "favoris", "direct").contains(h) ? "#" + h : ""; }
  @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); setIntent(i); String m = mot(i); if (m.length() > 0 && vue != null) { vue.arrete(); vue.js("window.ouvreTV&&ouvreTV('" + m.substring(1) + "')"); } }
  private void plein() { getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION); }
  @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) plein(); }
  @Override protected void onPause() { super.onPause(); if (vue != null) { vue.arrete(); vue.web.onPause(); } }
  @Override protected void onResume() { super.onResume(); if (vue != null) vue.web.onResume(); }
  @Override protected void onDestroy() { if (vue != null) vue.ferme(); super.onDestroy(); }
  @Override public boolean dispatchKeyEvent(KeyEvent e) {
    if (vue == null) return super.dispatchKeyEvent(e);
    int k = e.getKeyCode(); boolean bas = e.getAction() == KeyEvent.ACTION_DOWN;
    if (k == KeyEvent.KEYCODE_BACK) {
      if (!bas && !e.isCanceled()) vue.web.evaluateJavascript("window.retourTV?retourTV():false", new ValueCallback<String>() { public void onReceiveValue(String r) { if (!"true".equals(r)) finish(); } });
      return true;
    }
    if (k == KeyEvent.KEYCODE_DPAD_CENTER || k == KeyEvent.KEYCODE_ENTER || k == KeyEvent.KEYCODE_BUTTON_A) { if (bas && e.getRepeatCount() == 0 && vue.corrige()) return true; }
    String t = null;
    switch (k) {
      case KeyEvent.KEYCODE_DPAD_CENTER: case KeyEvent.KEYCODE_BUTTON_A: t = "ok"; break;
      case KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE: case KeyEvent.KEYCODE_MEDIA_PLAY: case KeyEvent.KEYCODE_MEDIA_PAUSE: t = "lire"; break;
      case KeyEvent.KEYCODE_MEDIA_FAST_FORWARD: case KeyEvent.KEYCODE_MEDIA_NEXT: case KeyEvent.KEYCODE_CHANNEL_UP: t = "av"; break;
      case KeyEvent.KEYCODE_MEDIA_REWIND: case KeyEvent.KEYCODE_MEDIA_PREVIOUS: case KeyEvent.KEYCODE_CHANNEL_DOWN: t = "ar"; break;
    }
    if (vue.filmEnCours() && ("av".equals(t) || "ar".equals(t))) { if (bas) vue.avance("av".equals(t) ? 10000 : -10000); return true; }
    if (vue.saisie) return super.dispatchKeyEvent(e);
    if (t != null) { if (bas) vue.js("window.toucheTV&&toucheTV('" + t + "'," + (e.getRepeatCount() > 0) + ")"); return true; }
    return super.dispatchKeyEvent(e);
  }
}
