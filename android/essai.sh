#!/bin/sh
# Vérifie la lecture des adresses sans téléviseur ni émulateur : sh android/essai.sh
set -e; cd "$(dirname "$0")"; [ -z "$JAVA_HOME" ] && [ -d /opt/homebrew/opt/openjdk@17 ] && export JAVA_HOME=/opt/homebrew/opt/openjdk@17; [ -z "$JAVA_HOME" ] || export PATH="$JAVA_HOME/bin:$PATH"
B=$(mktemp -d); trap 'rm -rf "$B"' EXIT
mkdir -p "$B/io/github/demreims/syphotos/tv"; cat > "$B/io/github/demreims/syphotos/tv/Essai.java" <<'J'
package io.github.demreims.syphotos.tv;
class Essai {
  static int ko = 0, ok = 0;
  static void t(String a, String voulu) { String r; try { r = Adresse.complete(a); } catch (Adresse.Refus e) { r = null; } String v = voulu == null ? null : voulu + Adresse.PAGE; if (v == null ? r == null : v.equals(r)) ok++; else { ko++; System.out.println("ECHEC " + a + " : " + r); } }
  public static void main(String[] x) {
    t("192.168.1.10", "http://192.168.1.10:5000"); t("192.168.1.10:5001", "https://192.168.1.10:5001"); t("192.168.1.10:5000", "http://192.168.1.10:5000"); t(" NAS.local ", "http://nas.local:5000"); t("diskstation", "http://diskstation:5000");
    t("photos.exemple.fr", "https://photos.exemple.fr"); t("https://photos.exemple.fr/SyPhotos/tv.html#x", "https://photos.exemple.fr"); t("https://photos.exemple.fr:443/", "https://photos.exemple.fr"); t("photos.exemple.fr:5001", "https://photos.exemple.fr:5001"); t("http://10.0.2.2:8765", "http://10.0.2.2:8765");
    t("http://photos.exemple.fr", null); t("photos.exemple.fr:5000", null); t("http://8.8.8.8", null); t("http://192.168.1.10.exemple.fr", null); t("http://172.32.0.1", null); t("http://3232235786", null); t("http://192.168.1.999", null);
    t("https://moi:secret@exemple.fr", null); t("https://nas.local@exemple.fr", null); t("javascript://nas", null); t("file://nas/etc", null); t("", null); t("a b\"<script>", null); t("https://x.quickconnect.to", null); t("nas:0", null); t("nas:99999", null);
    System.out.println(ok + " r\u00e9ussis, " + ko + " en \u00e9chec"); if (ko > 0) System.exit(1);
  }
}
J
javac -encoding UTF-8 -d "$B/c" src/io/github/demreims/syphotos/tv/Adresse.java "$B/io/github/demreims/syphotos/tv/Essai.java"; java -cp "$B/c" io.github.demreims.syphotos.tv.Essai
