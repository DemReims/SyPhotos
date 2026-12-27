package io.github.demreims.syphotos.tv;
import java.net.URI;
import java.util.Locale;
/** L'adresse tapée à la télécommande, complétée et vérifiée. Aucune dépendance à Android : se vérifie avec android/essai.sh. */
final class Adresse {
  static final String PAGE = "/SyPhotos/tv.html";
  static final class Refus extends Exception { Refus(String m) { super(m); } }

  /** « 192.168.1.10 », « nas.local:5001 » ou « https://photos.exemple.fr » deviennent l'adresse complète de la page. */
  static String complete(String t) throws Refus {
    t = t == null ? "" : t.trim().replaceAll("\\s+", "");
    if (t.isEmpty()) throw new Refus("Tape l\u2019adresse de ton NAS.");
    boolean dit = t.contains("://"); URI u;
    try { u = new URI(dit ? t : "x://" + t); } catch (Exception e) { throw new Refus("Cette adresse n\u2019est pas valable."); }
    String h = u.getHost(); int p = u.getPort();
    if (h == null || u.getRawUserInfo() != null || p > 65535 || p == 0) throw new Refus("Cette adresse n\u2019est pas valable.");
    h = h.toLowerCase(Locale.ROOT); if (!h.matches("[a-z0-9]([a-z0-9.-]*[a-z0-9])?")) throw new Refus("Cette adresse n\u2019est pas valable.");
    if (h.equals("quickconnect.to") || h.endsWith(".quickconnect.to")) throw new Refus("QuickConnect ne convient pas : utilise l\u2019adresse du NAS sur ton r\u00e9seau, ou ton nom de domaine.");
    String s = u.getScheme().toLowerCase(Locale.ROOT); boolean chez = maison(h);
    if (!dit) { s = p == 5000 || p < 0 && chez ? "http" : "https"; if (p < 0 && chez) p = 5000; }
    if (!s.equals("http") && !s.equals("https")) throw new Refus("L\u2019adresse commence par https:// ou http://.");
    if (s.equals("http") && !chez) throw new Refus("Hors de la maison, l\u2019adresse doit commencer par https://. Sinon ton mot de passe circulerait en clair.");
    if (s.equals("http") && p == 80 || s.equals("https") && p == 443) p = -1;
    return s + "://" + h + (p < 0 ? "" : ":" + p) + PAGE;
  }

  /** Vrai pour une adresse du réseau de la maison : les seules où une connexion non chiffrée est acceptée. */
  static boolean maison(String h) {
    if (h.matches("\\d{1,3}(\\.\\d{1,3}){3}")) {
      String[] x = h.split("\\."); int[] n = new int[4]; for (int i = 0; i < 4; i++) { n[i] = Integer.parseInt(x[i]); if (n[i] > 255) return false; }
      return n[0] == 10 || n[0] == 127 || n[0] == 192 && n[1] == 168 || n[0] == 172 && n[1] >= 16 && n[1] <= 31 || n[0] == 169 && n[1] == 254;
    }
    return h.indexOf('.') < 0 && !h.matches("\\d+|0x[0-9a-f]+") || h.endsWith(".local") || h.endsWith(".lan") || h.endsWith(".home.arpa");
  }
}
