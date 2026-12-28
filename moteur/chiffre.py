"""Chiffre les copies d'un partage par lien. Lancé par liens.py avec le Python de DSM (/usr/bin/python3), qui fournit « cryptography ».
   Entrée : {"k": clé de 32 octets en base64, "f": [[source, destination, nom]]}. Sortie : une ligne « ok » par fichier.
   Fichier chiffré : sel (16 octets), puis des blocs AES-256-GCM de 1 Mio. Clé propre à chaque fichier (HKDF : clé du partage, sel, nom), donc aucun couple clé et compteur ne resert.
   Le compteur porte le rang du bloc et la marque du dernier : un bloc déplacé, retiré ou coupé est refusé à l'ouverture."""
import base64, json, os, struct, sys
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

BLOC = 1 << 20


def derive(k, sel, nom):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=sel, info=b'syphotos-partage|' + nom.encode()).derive(k)


def chiffre(k, src, dst, nom):
    sel = os.urandom(16)
    a, t = AESGCM(derive(k, sel, nom)), dst + '.tmp'
    with open(src, 'rb') as f, open(t, 'wb') as g:
        g.write(sel)
        n, b = 0, f.read(BLOC)
        while True:
            s = f.read(BLOC)
            g.write(a.encrypt(struct.pack('>QI', n, 0 if s else 1), b, nom.encode()))
            n, b = n + 1, s
            if not s:
                break
    os.chmod(t, 0o644)
    os.replace(t, dst)


if __name__ == '__main__':
    d = json.load(sys.stdin)
    k = base64.b64decode(d['k'])
    if len(k) != 32:
        sys.exit('clé incorrecte')
    for s, t, n in d['f']:
        chiffre(k, s, t, n)
        print('ok', flush=True)
