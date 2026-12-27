#!/bin/sh
# Construit dist/SyPhotosTV-<version>.apk avec les seuls outils du SDK Android, sans Gradle.   sh android/construire.sh 1.0 1
# CLE : fichier de clé, MP : fichier de son mot de passe. Ils ne vont jamais dans le dépôt. Une mise à jour ne s'installe que signée par la même clé.
# Pour un essai chez toi : keytool -genkeypair -keystore ma-cle.jks -storetype PKCS12 -alias tv -keyalg RSA -keysize 3072 -validity 10950
set -e; cd "$(dirname "$0")"; V=${1:-1.0}; N=${2:-1}; P=io.github.demreims.syphotos.tv
SDK=${ANDROID_HOME:-$HOME/Library/Android/sdk}; BT=$(ls -d "$SDK"/build-tools/* | sort -V | tail -1); AJ=$(ls -d "$SDK"/platforms/android-* | sort -V | tail -1)/android.jar
[ -z "$JAVA_HOME" ] && [ -d /opt/homebrew/opt/openjdk@17 ] && export JAVA_HOME=/opt/homebrew/opt/openjdk@17; [ -z "$JAVA_HOME" ] || export PATH="$JAVA_HOME/bin:$PATH"
[ -f "$CLE" ] && [ -f "$MP" ] || { echo "Indique CLE (fichier de clé) et MP (fichier du mot de passe)."; exit 1; }
B=$(mktemp -d); trap 'rm -rf "$B"' EXIT; mkdir -p "$B/g" "$B/c" "$B/d" ../dist
"$BT/aapt2" compile --dir res -o "$B/r.zip"; "$BT/aapt2" link -o "$B/a.apk" -I "$AJ" --manifest AndroidManifest.xml --java "$B/g" --min-sdk-version 24 --target-sdk-version 34 --version-code "$N" --version-name "$V" "$B/r.zip"
javac -encoding UTF-8 -nowarn -Xlint:-options -source 8 -target 8 -classpath "$AJ" -d "$B/c" $(find src "$B/g" -name "*.java")
"$BT/d8" --release --min-api 24 --lib "$AJ" --output "$B/d" $(find "$B/c" -name "*.class"); (cd "$B/d" && zip -q "$B/a.apk" classes.dex); "$BT/zipalign" -f 4 "$B/a.apk" "$B/z.apk"
"$BT/apksigner" sign --ks "$CLE" --ks-pass "file:$MP" --out "../dist/SyPhotosTV-$V.apk" "$B/z.apk"; "$BT/apksigner" verify "../dist/SyPhotosTV-$V.apk"; rm -f ../dist/*.idsig; ls -l "../dist/SyPhotosTV-$V.apk"
