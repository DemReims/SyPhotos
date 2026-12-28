#!/bin/sh
# Garde en route le petit serveur des partages par lien, sous le compte du paquet. Il n'écoute que si l'option est activée dans l'app.
D=/var/packages/SyPhotos/var
P=$D/serveur.pid
S=/var/packages/SyPhotos/target/partage/serveur.py
vit() { [ -f "$P" ] && grep -q serveur.py "/proc/$(cat "$P")/cmdline" 2>/dev/null && kill -0 "$(cat "$P")" 2>/dev/null; }
case "$1" in
start)
  vit && exit 0
  [ -f "$S" ] || exit 0
  setsid sh -c 'echo $$ > "$1"; trap "kill \$k 2>/dev/null; exit 0" TERM INT; while :; do /usr/bin/python3 -I -B "$2" >"$3" 2>&1 & k=$!; wait $k; sleep 10; done' sh "$P" "$S" "$D/serveur.log" </dev/null >/dev/null 2>&1 &
  ;;
stop) vit && kill "$(cat "$P")" ;;
esac
exit 0
