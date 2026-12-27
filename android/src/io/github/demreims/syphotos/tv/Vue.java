package io.github.demreims.syphotos.tv;
import android.content.Context;
import android.graphics.SurfaceTexture;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.Surface;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.TextureView;
import android.view.View;
import android.webkit.*;
import android.widget.FrameLayout;
import android.widget.TextView;
import java.util.Collections;
/** L'interface vient du NAS choisi au premier lancement (tv.html) ; ici : la page web, la lecture des vidéos par le lecteur de la télé, et l'identification gardée chiffrée. */
final class Vue extends FrameLayout {
  final WebView web; private Film film; private final Uri maison; private final String adresse, suite; private final Handler fil = new Handler(Looper.getMainLooper()); private boolean fini; private boolean enPanne; volatile boolean saisie; private final Runnable changer;
  Vue(Context c, String adresse, String suite, Runnable changer) {
    super(c); this.suite = suite; this.adresse = adresse; this.changer = changer; maison = Uri.parse(adresse); web = new WebView(c); setBackgroundColor(0xff000000); web.setBackgroundColor(0xff0b0b0d); addView(web, new LayoutParams(-1, -1));
    WebSettings s = web.getSettings(); s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true); s.setMediaPlaybackRequiresUserGesture(false); s.setUseWideViewPort(true); s.setLoadWithOverviewMode(true); s.setTextZoom(100); s.setAllowFileAccess(false); s.setAllowContentAccess(false); s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
    CookieManager.getInstance().setAcceptCookie(true); web.setFocusable(true); if (android.os.Build.VERSION.SDK_INT >= 26) { web.setDefaultFocusHighlightEnabled(false); setDefaultFocusHighlightEnabled(false); } web.requestFocus();
    web.addJavascriptInterface(new Pont(), "SyPhotosTV");
    web.setWebViewClient(new WebViewClient() {
      @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return !chezNous(r.getUrl()); }   // jamais un autre site : le pont vers l'appareil n'est ouvert qu'au NAS
      @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) { String z = r.getUrl().getScheme(); return "data".equals(z) || "blob".equals(z) || chezNous(r.getUrl()) ? null : new WebResourceResponse("text/plain", "utf-8", 403, "Interdit", Collections.<String, String>emptyMap(), new java.io.ByteArrayInputStream(new byte[0])); }
      @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) { if (r.isForMainFrame()) panne(); }
      @Override public void onReceivedHttpError(WebView v, WebResourceRequest r, WebResourceResponse e) { if (r.isForMainFrame()) panne(); }
      @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) { android.os.Process.killProcess(android.os.Process.myPid()); return true; }
    });
    ouvre();
  }
  private boolean chezNous(Uri u) { return maison.getScheme().equals(u.getScheme()) && maison.getEncodedAuthority().equals(u.getEncodedAuthority()); }
  private void ouvre() { enPanne = false; if (!fini) web.loadUrl(adresse + suite); }
  private void panne() {
    enPanne = true;     web.stopLoading(); web.loadDataWithBaseURL(null, "<body style='margin:0;height:100vh;display:grid;place-content:center;text-align:center;background:#0b0b0d;color:#f4f2f0;font:4vh sans-serif'><h1 style='font-size:6vh;margin:0'>Le NAS ne r\u00e9pond pas</h1><p style='color:#aaa5a3'>Il est peut-\u00eatre \u00e9teint pour la nuit. Nouvel essai toutes les 20 secondes.</p>" + (changer == null ? "" : "<p style='color:#aaa5a3'>Adresse : " + maison.getScheme() + "://" + maison.getEncodedAuthority() + "<br>Appuie sur OK pour la changer.</p>"), "text/html", "utf-8", null);
    fil.removeCallbacksAndMessages(null); fil.postDelayed(new Runnable() { public void run() { ouvre(); } }, 20000);
  }
  void js(String x) { if (!fini) web.evaluateJavascript(x, null); }
  /** Touche OK devant « Le NAS ne répond pas » : corriger l'adresse. */
  boolean corrige() { if (!enPanne || changer == null) return false; changer.run(); return true; }
  boolean filmEnCours() { return film != null; }
  void arrete() { if (film != null) { Film f = film; film = null; f.ferme(); removeView(f); web.requestFocus(); } }
  void pause() { if (film != null) film.pause(); }
  void avance(int ms) { if (film != null) film.avance(ms); }
  void ferme() { fini = true; fil.removeCallbacksAndMessages(null); arrete(); removeView(web); web.destroy(); }
  private void joue(String url, float forme, boolean tourne) { arrete(); Uri u = Uri.parse(url); if (chezNous(u)) addView(film = new Film(u, forme, tourne), new LayoutParams(-1, -1)); }
  /** Une vidéo, sur fond noir : l'image est posée au centre avec ses proportions exactes, données par le NAS (à défaut, celles que le lecteur annonce). */
  final class Film extends FrameLayout {
    private final Uri u; private final View image; private final TextView mot; private float forme; private MediaPlayer m; private Surface sf; private boolean pret, repris; private int ou;
    private final Runnable attente = new Runnable() { public void run() { mot.setVisibility(VISIBLE); } };
    Film(Uri u, float forme, boolean tourne) {
      super(Vue.this.getContext()); this.u = u; this.forme = forme; setBackgroundColor(0xff000000); setFocusable(false);
      if (tourne) {   // image à redresser : une surface ordinaire ne tourne pas sur toutes les télés, celle-ci si
        TextureView t = new TextureView(getContext()); image = t; t.setSurfaceTextureListener(new TextureView.SurfaceTextureListener() {
          public void onSurfaceTextureAvailable(SurfaceTexture s, int w, int h) { sf = new Surface(s); lance(); }
          public void onSurfaceTextureSizeChanged(SurfaceTexture s, int w, int h) { }
          public boolean onSurfaceTextureDestroyed(SurfaceTexture s) { lache(); return true; }
          public void onSurfaceTextureUpdated(SurfaceTexture s) { } });
      } else {
        SurfaceView t = new SurfaceView(getContext()); image = t; t.getHolder().addCallback(new SurfaceHolder.Callback() {
          public void surfaceCreated(SurfaceHolder h) { sf = h.getSurface(); lance(); }
          public void surfaceChanged(SurfaceHolder h, int f, int w, int l) { }
          public void surfaceDestroyed(SurfaceHolder h) { lache(); } });
      }
      addView(image, new LayoutParams(-1, -1, Gravity.CENTER)); mot = new TextView(getContext()); mot.setText("Chargement\u2026"); mot.setTextColor(0xfff4f2f0); mot.setTextSize(22); mot.setShadowLayer(8, 0, 0, 0xff000000); mot.setVisibility(GONE);
      addView(mot, new LayoutParams(-2, -2, Gravity.CENTER)); fil.postDelayed(attente, 700);
    }
    @Override protected void onMeasure(int a, int b) {
      int W = MeasureSpec.getSize(a), H = MeasureSpec.getSize(b); LayoutParams p = (LayoutParams) image.getLayoutParams();
      if (forme > 0.05f && W > 0 && H > 0) { boolean large = forme * H > W; p.width = large ? W : Math.max(2, Math.round(H * forme)); p.height = large ? Math.max(2, Math.round(W / forme)) : H; }
      super.onMeasure(a, b);
    }
    private void vu() { fil.removeCallbacks(attente); mot.setVisibility(GONE); }
    private void lance() {
      if (film != this || m != null) return; final MediaPlayer x = m = new MediaPlayer(); pret = false;
      try {
        String k = CookieManager.getInstance().getCookie(u.toString()); x.setDataSource(getContext(), u, k == null ? null : Collections.singletonMap("Cookie", k)); x.setSurface(sf); x.setScreenOnWhilePlaying(false);
        x.setAudioAttributes(new android.media.AudioAttributes.Builder().setUsage(android.media.AudioAttributes.USAGE_MEDIA).setContentType(android.media.AudioAttributes.CONTENT_TYPE_MOVIE).build());
        x.setOnVideoSizeChangedListener(new MediaPlayer.OnVideoSizeChangedListener() { public void onVideoSizeChanged(MediaPlayer q, int w, int h) { if (m == x && forme <= 0.05f && w > 0 && h > 0) { forme = (float) w / h; image.requestLayout(); } } });
        x.setOnPreparedListener(new MediaPlayer.OnPreparedListener() { public void onPrepared(MediaPlayer q) { if (m != x) return; pret = true; if (ou > 0) x.seekTo(ou); x.start(); } });
        x.setOnInfoListener(new MediaPlayer.OnInfoListener() { public boolean onInfo(MediaPlayer q, int a, int b) {
          if (m != x) return true;
          if (a == MediaPlayer.MEDIA_INFO_BUFFERING_START) fil.postDelayed(attente, 300); else if (a == MediaPlayer.MEDIA_INFO_BUFFERING_END || a == MediaPlayer.MEDIA_INFO_VIDEO_RENDERING_START) vu(); return true; } });
        x.setOnCompletionListener(new MediaPlayer.OnCompletionListener() { public void onCompletion(MediaPlayer q) { if (m == x) fin(0); } });
        x.setOnErrorListener(new MediaPlayer.OnErrorListener() { public boolean onError(MediaPlayer q, int a, int b) { if (m == x) rate(); return true; } });
        x.prepareAsync();
      } catch (Exception e) { rate(); }
    }
    private void rate() {   // coupure du réseau en pleine lecture : une reprise au même endroit, puis on abandonne
      if (!pret || repris) { fin(1); return; }
      repris = true; try { ou = Math.max(ou, m.getCurrentPosition()); } catch (IllegalStateException e) { } libere(); fil.postDelayed(attente, 300); lance();
    }
    private void fin(int erreur) { if (film == this) { arrete(); js("finVideo(" + erreur + ")"); } }
    private void libere() { MediaPlayer x = m; m = null; pret = false; if (x != null) x.release(); }
    private void lache() { if (m != null && pret) try { ou = m.getCurrentPosition(); } catch (IllegalStateException e) { } libere(); }
    void pause() { if (pret) if (m.isPlaying()) m.pause(); else m.start(); }
    void avance(int ms) { if (pret) m.seekTo(Math.max(0, m.getCurrentPosition() + ms)); }
    void ferme() { fil.removeCallbacks(attente); libere(); }
  }
  final class Pont {
    @JavascriptInterface public void video(final String url) { post(new Runnable() { public void run() { joue(url, 0, false); } }); }
    @JavascriptInterface public void film(final String url, final float forme, final boolean tourne) { post(new Runnable() { public void run() { joue(url, forme, tourne); } }); }
    @JavascriptInterface public void arreteVideo() { post(new Runnable() { public void run() { arrete(); } }); }
    @JavascriptInterface public void pauseVideo() { post(new Runnable() { public void run() { pause(); } }); }
    @JavascriptInterface public void garde(String compte, String passe) { Coffre.garde(getContext(), compte, passe); }
    @JavascriptInterface public String identifiants() { return Coffre.lit(getContext()); }
    @JavascriptInterface public void oublie() { Coffre.oublie(getContext()); }
    @JavascriptInterface public void saisie(boolean oui) { saisie = oui; }   // écran de connexion : la touche OK ouvre le clavier
    @JavascriptInterface public void adresse() { if (changer != null) post(changer); }
    @JavascriptInterface public boolean veille() { return "#veille".equals(suite); }
  }
}
