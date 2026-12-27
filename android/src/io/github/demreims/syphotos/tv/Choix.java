package io.github.demreims.syphotos.tv;
import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.webkit.CookieManager;
import android.webkit.WebStorage;
import android.widget.*;
/** Premier lancement : l'adresse du NAS. Rien n'est écrit d'avance dans l'application, et changer de NAS efface l'identification gardée pour l'ancien. */
final class Choix extends LinearLayout {
  interface Suite { void va(); }
  private static SharedPreferences p(Context c) { return c.getSharedPreferences("nas", Context.MODE_PRIVATE); }
  static String lit(Context c) { return p(c).getString("adresse", null); }

  private static void garde(Context c, String a) {
    if (a.equals(lit(c))) return;
    Coffre.oublie(c); CookieManager.getInstance().removeAllCookies(null); CookieManager.getInstance().flush(); WebStorage.getInstance().deleteAllData();
    p(c).edit().putString("adresse", a).apply();
  }

  private final EditText champ; private final TextView mot;
  Choix(final Activity c, String avant, final Suite suite) {
    super(c); setOrientation(VERTICAL); setGravity(Gravity.CENTER); setBackgroundColor(0xff0b0b0d);
    addView(texte("L\u2019adresse de ton NAS", 34, 0xfff4f2f0)); addView(texte("Celle que tu tapes pour ouvrir DSM. Par exemple 192.168.1.10 \u00e0 la maison, ou https://photos.exemple.fr.", 18, 0xffc9c4c2));
    mot = texte("", 18, 0xffffb3a7); mot.setVisibility(GONE); addView(mot);   // au-dessus du champ : le clavier cache le bas de l'écran
    champ = new EditText(c); champ.setSingleLine(true); champ.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI); champ.setImeOptions(EditorInfo.IME_ACTION_DONE | EditorInfo.IME_FLAG_NO_FULLSCREEN); champ.setHint("Adresse du NAS"); champ.setHintTextColor(0xff8d8886); champ.setTextColor(Color.WHITE); champ.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22); champ.setPadding(d(24), 0, d(24), 0); champ.setBackground(fond(0xff2b2930)); addView(champ, taille());
    if (avant != null) champ.setText(avant.replace(Adresse.PAGE, ""));
    final Button b = new Button(c); b.setText("Continuer"); b.setAllCaps(false); b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22); b.setTextColor(0xff2a0d07); b.setBackground(fond(0xffff7a66)); b.setStateListAnimator(null); addView(b, taille());
    final Runnable go = new Runnable() { public void run() {
      try { garde(c, Adresse.complete(champ.getText().toString())); ((InputMethodManager) c.getSystemService(Context.INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(getWindowToken(), 0); suite.va(); }
      catch (Adresse.Refus e) { mot.setText(e.getMessage()); mot.setVisibility(VISIBLE); champ.requestFocus(); }
    } };
    b.setOnClickListener(new OnClickListener() { public void onClick(View v) { go.run(); } });
    champ.setOnEditorActionListener(new TextView.OnEditorActionListener() { public boolean onEditorAction(TextView v, int a, KeyEvent e) { if (a != EditorInfo.IME_ACTION_DONE && e == null) return false; if (e == null || e.getAction() == KeyEvent.ACTION_DOWN) go.run(); return true; } });
    champ.requestFocus();
  }
  private int d(int x) { return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, x, getResources().getDisplayMetrics())); }
  private LayoutParams taille() { LayoutParams l = new LayoutParams(d(520), d(60)); l.topMargin = d(16); return l; }
  private TextView texte(String t, int s, int c) { TextView v = new TextView(getContext()); v.setText(t); v.setTextSize(TypedValue.COMPLEX_UNIT_SP, s); v.setTextColor(c); v.setGravity(Gravity.CENTER); v.setMaxWidth(d(620)); v.setPadding(0, d(8), 0, 0); return v; }
  private StateListDrawable fond(int c) { StateListDrawable s = new StateListDrawable(); s.addState(new int[]{android.R.attr.state_focused}, forme(c, Color.WHITE)); s.addState(new int[]{}, forme(c, c)); return s; }
  private GradientDrawable forme(int c, int bord) { GradientDrawable g = new GradientDrawable(); g.setColor(c); g.setCornerRadius(d(30)); g.setStroke(d(3), bord); return g; }
}
