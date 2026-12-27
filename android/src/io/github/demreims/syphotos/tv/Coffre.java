package io.github.demreims.syphotos.tv;
import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
/** Compte et mot de passe gardés seulement si la case est cochée, chiffrés par une clé qui ne quitte pas l'appareil. */
final class Coffre {
  private static final String CLE = "syphotos";
  private static SharedPreferences p(Context c) { return c.getSharedPreferences("coffre", Context.MODE_PRIVATE); }
  private static SecretKey cle() throws Exception {
    KeyStore k = KeyStore.getInstance("AndroidKeyStore"); k.load(null); SecretKey s = (SecretKey) k.getKey(CLE, null); if (s != null) return s;
    KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore"); g.init(new KeyGenParameterSpec.Builder(CLE, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT).setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build()); return g.generateKey();
  }
  static void garde(Context c, String compte, String passe) {
    try { Cipher x = Cipher.getInstance("AES/GCM/NoPadding"); x.init(Cipher.ENCRYPT_MODE, cle()); String j = new org.json.JSONObject().put("c", compte).put("m", passe).toString(); p(c).edit().putString("i", Base64.encodeToString(x.getIV(), Base64.NO_WRAP)).putString("d", Base64.encodeToString(x.doFinal(j.getBytes("UTF-8")), Base64.NO_WRAP)).apply(); } catch (Exception e) { oublie(c); }
  }
  static String lit(Context c) {
    try { String i = p(c).getString("i", null), d = p(c).getString("d", null); if (i == null || d == null) return null; Cipher x = Cipher.getInstance("AES/GCM/NoPadding"); x.init(Cipher.DECRYPT_MODE, cle(), new GCMParameterSpec(128, Base64.decode(i, 0))); return new String(x.doFinal(Base64.decode(d, 0)), "UTF-8"); } catch (Exception e) { return null; }
  }
  static void oublie(Context c) { p(c).edit().clear().apply(); }
}
