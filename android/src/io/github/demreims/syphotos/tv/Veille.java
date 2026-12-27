package io.github.demreims.syphotos.tv;
import android.service.dreams.DreamService;
/** Écran de veille : la diffusion en cours, sinon les souvenirs du jour, sinon des photos au hasard. */
public final class Veille extends DreamService {
  private Vue vue;
  @Override public void onAttachedToWindow() { super.onAttachedToWindow(); setInteractive(false); setFullscreen(true); String a = Choix.lit(this); if (a != null) { setContentView(vue = new Vue(this, a, "#veille", null)); return; }
    android.widget.TextView t = new android.widget.TextView(this); t.setText("Ouvre SyPhotos une fois pour choisir ton NAS."); t.setTextSize(24); t.setTextColor(0xffaaa5a3); t.setBackgroundColor(0xff000000); t.setGravity(android.view.Gravity.CENTER); setContentView(t); }
  @Override public void onDetachedFromWindow() { super.onDetachedFromWindow(); if (vue != null) vue.ferme(); vue = null; }
}
