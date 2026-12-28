#!/bin/sh
# Construit dist/SyPhotos-<version>.spk : paquet DSM 7.2, sans droits particuliers.   sh paquet/construire.sh 0.6.0-0010
set -e
cd "$(dirname "$0")/.."
V=${1:-0.6.0-0010}
B=$(mktemp -d)
trap 'rm -rf "$B"' EXIT
export COPYFILE_DISABLE=1
mkdir -p "$B/p/ui/images" "$B/p/moteur" "$B/s/scripts" "$B/s/conf" dist
cp web/index.html web/app.js web/plus.js web/ajout.js web/pages.js web/assistant.js web/liens.js web/vif.js web/radar.js web/coffre.js web/app.css web/sw.js web/tv.html web/tv.js web/tv.css web/villes.bin web/manifest.json web/ordi.py "$B/p/ui/"
sed -E "s#(src=\"(app|plus|ajout|pages|assistant|liens|vif|radar|coffre)\.js|href=\"app\.css)\"#\1?v=$V\"#g" web/index.html > "$B/p/ui/index.html"
[ "$(grep -o "?v=$V" "$B/p/ui/index.html" | wc -l | tr -d ' ')" = 10 ]
sed -E "s#(src=\"tv\.js|href=\"tv\.css)\"#\1?v=$V\"#g" web/tv.html > "$B/p/ui/tv.html"
[ "$(grep -o "?v=$V" "$B/p/ui/tv.html" | wc -l | tr -d ' ')" = 2 ]
# Ne jamais nommer un fichier « style.css » dans ui/ : DSM le charge sur son propre bureau et ses menus deviennent illisibles.
[ ! -e "$B/p/ui/style.css" ]
cp icones/icon_*.png icones/app_*.png "$B/p/ui/images/"
cp icones/icon_64.png "$B/s/PACKAGE_ICON.PNG"
cp icones/icon_256.png "$B/s/PACKAGE_ICON_256.PNG"
cp moteur/*.py moteur/mots.npy "$B/p/moteur/"
echo "$V" > "$B/p/moteur/VERSION"
cp LICENSE LICENCES-TIERCES.md "$B/p/"
cp LICENSE "$B/s/LICENSE"
cat > "$B/p/ui/config" <<'J'
{".url":{"SYNO.SDS.SyPhotos":{"type":"url","title":"SyPhotos","desc":"Photothèque familiale","texts":"texts","icon":"images/icon_{0}.png","url":"/SyPhotos/","urlTarget":"_syphotos","allUsers":true}}}
J
# Textes des notifications : DSM refuse tout texte qui n'est pas déclaré par le paquet.
mkdir -p "$B/p/ui/texts/enu" "$B/p/ui/texts/fre"
cat > "$B/p/ui/texts/fre/strings" <<'T'
[alerte]
titre="SyPhotos"
materiel="Un disque ou la place libre du NAS demande ton attention. Ouvre SyPhotos, Réglages, État du NAS."
tel="Un téléphone n’envoie plus ses photos. Ouvre SyPhotos, Réglages, État du NAS."
tache="Une tâche de SyPhotos est arrêtée ou attend ta réponse. Ouvre SyPhotos, Réglages, État du NAS."
T
cat > "$B/p/ui/texts/enu/strings" <<'T'
[alerte]
titre="SyPhotos"
materiel="A drive or the free space of the NAS needs your attention. Open SyPhotos, Réglages, État du NAS."
tel="A phone no longer uploads its photos. Open SyPhotos, Réglages, État du NAS."
tache="A SyPhotos task stopped or needs your answer. Open SyPhotos, Réglages, État du NAS."
T
# Adresse https://<nas>/SyPhotos/ : mécanisme officiel « web-config » de DSM 7.2
mkdir -p "$B/p/etc"
cat > "$B/p/etc/dsm.SyPhotos.conf" <<'N'
location = /SyPhotos {
    absolute_redirect off;
    return 301 /SyPhotos/;
}
location ^~ /SyPhotos/ {
    alias /var/packages/SyPhotos/target/ui/;
    index index.html;
    add_header Cache-Control "no-cache";
    add_header X-Frame-Options "SAMEORIGIN";
    add_header X-Content-Type-Options "nosniff";
}
N
W='[{"type":"dsm","relpath":"etc/dsm.SyPhotos.conf"}]'
echo "{\"web-config\":{\"nginx-static-config\":{\"enable\":$W,\"disable\":$W}}}" > "$B/s/conf/resource"
echo '{"defaults":{"run-as":"package"}}' > "$B/s/conf/privilege"
for f in preinst postinst preuninst postuninst preupgrade postupgrade start-stop-status; do printf '#!/bin/sh\nexit 0\n' > "$B/s/scripts/$f"; done
# Partage par lien : petit serveur isolé, sous le compte du paquet. Il n'écoute que si l'option est activée dans l'app.
mkdir -p "$B/p/partage"
cp partage/serveur.py partage/page.html partage/page.js partage/page.css "$B/p/partage/"
cp partage/service.sh "$B/s/scripts/start-stop-status"
for f in postinst postupgrade; do printf '#!/bin/sh\nsh /var/packages/SyPhotos/scripts/start-stop-status start\nexit 0\n' > "$B/s/scripts/$f"; done
for f in preupgrade preuninst; do printf '#!/bin/sh\nsh /var/packages/SyPhotos/scripts/start-stop-status stop\nexit 0\n' > "$B/s/scripts/$f"; done
chmod 755 "$B"/s/scripts/*
chmod -R u=rwX,go=rX "$B/p"
tar --format ustar --uid 0 --gid 0 -czf "$B/s/package.tgz" -C "$B/p" ui etc moteur partage LICENSE LICENCES-TIERCES.md
MD5=$(md5 -q "$B/s/package.tgz" 2>/dev/null || md5sum "$B/s/package.tgz" | cut -d' ' -f1)
cat > "$B/s/INFO" <<I
package="SyPhotos"
version="$V"
os_min_ver="7.2-64570"
arch="noarch"
displayname="SyPhotos"
description="Photo library for the whole family: people, places, objects, albums, duplicates. Everything stays on your NAS."
description_fre="Photothèque familiale : personnes, lieux, objets, albums, doublons. Tout reste sur ton NAS."
maintainer="SyPhotos contributors"
thirdparty="yes"
startable="no"
ctl_stop="no"
silent_upgrade="yes"
instuninst_restart_services="nginx.service"
dsmuidir="ui"
dsmappname="SYNO.SDS.SyPhotos"
checksum="$MD5"
I
tar --format ustar --uid 0 --gid 0 -cf "dist/SyPhotos-$V.spk" -C "$B/s" INFO package.tgz PACKAGE_ICON.PNG PACKAGE_ICON_256.PNG LICENSE conf scripts
ls -l "dist/SyPhotos-$V.spk"
