"""Relie le faux NAS de l'app au vrai moteur des liens, pour essai-liens.mjs : lit les réponses de l'app, fabrique les photos demandées, prépare les liens, rend l'état. Aucune donnée réelle.
   python3 tests/pont-liens.py <port du faux NAS> <dossier de travail>"""
import json, os, sys, urllib.request as U

ICI, PORT, R = os.path.dirname(os.path.abspath(__file__)), sys.argv[1], sys.argv[2]
os.environ.update(SYPHOTOS_RACINE=R, SYPHOTOS_COMPTE='camille', SYPHOTOS_SANS_BTRFS='1', SYPHOTOS_LIENS=R + '/pub')
sys.path.insert(0, ICI + '/../moteur')
import cv2, numpy as np
import base as B, liens as K

B.outil, K.repond, K.PY = lambda: True, lambda: '', R + '/python'
vrai = K.ouvre
K.ouvre = lambda cf, oui: K.ecrit(K.PUB + '/actif.json', dict(p=['/chemin/absent'])) if oui else vrai(cf, oui)   # ce compte peut lire les photos fabriquées : sans cela, le serveur refuserait d'écouter
if not os.path.exists(K.PY):
    for d in ('/photo', '/homes/camille/SyPhotos/ia', '/pub'):
        os.makedirs(R + d, exist_ok=True)
    open(K.PY, 'w').write('#!/bin/sh\nshift\nexec /usr/bin/python3 "$@"\n')
    os.chmod(K.PY, 0o755)
    B.ecrit('config.json', dict(v=1, proprietaire='camille', dossiers=['/photo'], comptes=[]))
co = json.load(U.urlopen(f'http://127.0.0.1:{PORT}/webapi/entry.cgi?api=SYNO.FileStation.Download&path=/home/SyPhotos/corrections.json'))
ix = []
for n, k in enumerate(sorted({k for l in co.get('liens', {}).values() for k in l.get('p', {})})):
    os.makedirs(os.path.dirname(R + k), exist_ok=True)
    y, x = np.mgrid[0:1000, 0:(1500 if n % 3 else 750)]
    im = np.dstack([(y // 5 + n * 40) % 255, (x // 9 + 60) % 255, (x + y) // 12 % 255]).astype(np.uint8)
    os.path.exists(R + k) or cv2.imwrite(R + k, im)
    ix.append([k[7:], '2020-01-02T10:00:00', 1, 9, k])
B.ecrit('index.json', dict(root='/photo/', items=ix, total=len(ix)))
B.ecrit('corrections.json', co)
K.main()
e = B.lit(K.ETAT) or {}
U.urlopen(U.Request(f'http://127.0.0.1:{PORT}/__pose?f=ia/liens-etat.json', json.dumps(e).encode())).read()
print(json.dumps(dict(liens=co.get('liens', {}), etat=e)))
