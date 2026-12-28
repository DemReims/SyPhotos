"""Fait l'inventaire de la photothèque, sur place : rien n'est copié, renommé ni modifié. Écrit index.json, tags.json et lieux.json."""
import collections, math, os, time
import base as B, lecture

PHOTO = {'reviews', 'cache', 'dates', 'tags', 'favs', 'trash', 'priv', 'avis'}   # rubriques de corrections.json rangées par photo


def racines(cf):
    """[(clé du dossier, préfixe affiché)] à parcourir."""
    R = [(d, '' if d == '/photo' else '~' + d[1:].replace('/', ' ') + '/') for d in cf['dossiers']]
    if cf['perso']:
        R.append((f"/homes/{cf['proprietaire']}/Photos", f"~{cf['proprietaire']}/"))
    return R


def parcourt(cf):
    """{clé: (chemin affiché, taille, date, chemin réel)}. S'arrête si un dossier a disparu : un partage démonté ne doit pas vider la photothèque."""
    L = {}
    for d, pre in racines(cf):
        try:
            r = B.reel(d)
            os.listdir(r)
        except OSError as e:
            if d.startswith('/homes/'):
                continue   # pas d'espace personnel : normal
            raise SystemExit(f'Dossier introuvable ou sans droit de lecture : {d} ({type(e).__name__})')
        for x, ds, fs in os.walk(r):
            k0 = d + x[len(r):]
            ds[:] = [y for y in ds if y[0] not in '@#.' and k0 + '/' + y not in cf['ignores'] and not (k0 == d and d.startswith('/homes/') and (y == 'A trier' or y == 'MobileBackup' and cf['comptes']))]
            for f in fs:
                if f[0] == '.' or B.ext(f) not in B.IMG | B.VID:
                    continue
                try:
                    s = os.stat(x + '/' + f)
                    f.encode('utf8')
                except (OSError, UnicodeEncodeError):
                    continue
                if s.st_size and time.time() - s.st_mtime > (0 if B.RACINE else 60):   # envoi peut-être en cours
                    k = k0 + '/' + f
                    L.setdefault(k, (pre + k[len(d) + 1:], s.st_size, s.st_mtime_ns, x + '/' + f))
    return L


def suit(L, J, journaux):
    """Un fichier déplacé ou renommé dans DSM garde ses noms, ses tags et ses réponses. Reconnu à sa taille et à sa date exactes, sans ambiguïté."""
    corbeille = set(B.corrections().get('trash') or {}) | set(B.lit('ia/privees.json', {}))
    partis = collections.defaultdict(list)
    for k, (g, _) in J.d.items():
        if k not in L and k not in corbeille:
            partis[g].append(k)
    neufs = collections.defaultdict(list)
    for k, x in L.items():
        if k not in J.d:
            neufs['%d-%d' % x[1:3]].append(k)
    M = {}
    for g, a in partis.items():
        b = neufs.get(g, [])
        if len(a) == len(b) == 1:
            M[a[0]] = b[0]
        else:
            for k in a:
                z = [y for y in b if os.path.basename(y) == os.path.basename(k)]
                if len(z) == 1 and sum(os.path.basename(y) == os.path.basename(k) for y in a) == 1:
                    M[k] = z[0]
    if M:
        applique(M, J, journaux)
        B.dit(len(M), 'fichiers déplacés ou renommés, réponses conservées')
    return M


def applique(M, J, journaux):
    """M = {ancienne clé: nouvelle clé} : tout ce qui est connu d'une photo suit son nouveau nom."""
    for j in [J, *journaux]:
        for a, b in M.items():
            j.renomme(a, b)
        j.flush()
    im = B.lit('ia/importes.json', {})
    if im:
        for x in im.values():
            x[2] = M.get(x[2], x[2])
        B.ecrit('ia/importes.json', im)
    de = B.lit('ia/deposants.json', {})
    if set(de) & set(M):
        B.ecrit('ia/deposants.json', {M.get(k, k): u for k, u in de.items()})
    ins = B.lit('ia/inscrits.json', {})
    if set(ins) & set(M):   # originaux gardés avant l'écriture des tags
        B.ecrit('ia/inscrits.json', {M.get(k, k): v for k, v in ins.items()})
    B.modifie(lambda co: suit_reponses(co, M))


def suit_reponses(co, M):
    ch = 0
    for r in PHOTO:
        d = co.get(r)
        if isinstance(d, dict):
            for a, b in M.items():
                if a in d:
                    d.setdefault(b, d[a])
                    del d[a]
                    ch = 1
    for c in (co.get('covers') or {}).values():
        if isinstance(c, dict) and c.get('k') in M:
            c['k'] = M[c['k']]
            ch = 1
    for a in [*(co.get('albums') or {}).values(), *(co.get('liens') or {}).values()]:
        p = a.get('p') if isinstance(a, dict) else None
        if p and set(p) & set(M):
            a['p'] = {M.get(k, k): v for k, v in p.items()}
            ch = 1
    if co.get('objno'):
        n = {M.get(k.rpartition('|')[0], k.rpartition('|')[0]) + '|' + k.rpartition('|')[2]: v for k, v in co['objno'].items()}
        ch |= n != co['objno']
        co['objno'] = n
    return bool(ch)


class Villes:
    """Ville la plus proche, sans connexion : ia/villes.tsv (GeoNames), une grande ville l'emporte un peu sur un hameau voisin."""

    def __init__(s, f):
        s.g, s.c = {}, {}
        for l in open(f, encoding='utf8'):
            i, n, r, c, a, b, h = l.rstrip('\n').split('\t')
            a, b = float(a), float(b)
            s.g.setdefault((int(a // .5), int(b // .5)), []).append((a, b, min(6, float(h) ** .5 / 150), (int(i), n, r, c, a, b)))

    def pres(s, a, b):
        k = (round(a, 3), round(b, 3))
        if k not in s.c:
            q = math.cos(math.radians(a))
            w = min(12, int(1 / max(q, .1)) + 1)
            m = None
            for y in (-1, 0, 1):
                for x in range(-w, w + 1):
                    for u, v, z, p in s.g.get((int(a // .5) + y, (int(b // .5) + x + 360) % 720 - 360), ()):
                        d = math.hypot((u - a) * 111.2, ((v - b + 180) % 360 - 180) * 111.2 * q)
                        if d < 50 and (not m or d - z < m[0]):
                            m = (d - z, p)
            s.c[k] = m and m[1]
        return s.c[k]


def lieux(J, L):
    f = B.data() + '/ia/villes.tsv'
    if not os.path.exists(f):
        return
    W, at, v, r = Villes(f), {}, [], {}
    for k in L:
        x = J.v(k)
        c = x and x[2] is not None and W.pres(x[2], x[3])
        if c:
            if c[0] not in at:
                at[c[0]] = len(v)
                v.append(c)
            r[k] = at[c[0]]
    B.ecrit('lieux.json', dict(v=v, f=r))


def ranges():
    """Dépôts manuels déjà copiés dans la photothèque : l'app n'a plus à les montrer en attente."""
    return sorted([k for k in B.lit('ia/importes.json', {}) if '/Photos/A trier/' in k][-2000:])


def recents(vieux, items, depots=(), dossier=None):
    """Derniers changements, dans un petit fichier que l'app ouverte relit souvent : elle ajoute ou retire ces photos sans tout recharger."""
    try:
        r = B.lit('recents.json', None, dossier) or dict(n=int(time.time()), l=[])
    except ValueError:
        r = dict(n=int(time.time()), l=[])
    a, b = {i[4]: i for i in vieux}, {i[4] for i in items}
    plus, moins = [i for i in items if a.get(i[4]) != i], sorted(set(a) - b)
    r['depots'] = list(depots)
    if plus or moins:
        r['n'] += 1
        r['l'].append(dict(n=r['n'], gros=1) if len(plus) + len(moins) > 400 else dict(n=r['n'], p=plus, m=moins))
        while len(r['l']) > 30 or sum(len(x.get('p') or []) for x in r['l']) > 1200:
            r['l'].pop(0)
    for x in r['l']:   # une photo retirée depuis ne doit plus y figurer
        if 'p' in x:
            x['p'] = [i for i in x['p'] if i[4] in b]
    B.ecrit('recents.json', r, dossier)


def main(cf, journaux=()):
    """Renvoie {clé: (chemin affiché, taille, date du fichier, chemin réel)} de tout ce qui est dans la photothèque."""
    t = time.time()
    L = parcourt(cf)
    vieux = B.lit('index.json', {}).get('items', [])
    if len(vieux) > 50 and len(L) < len(vieux) / 2:   # demande une deuxième lecture avant d'y croire
        n = B.lit('ia/chute.json', 0)
        if n != len(L):
            B.ecrit('ia/chute.json', len(L))
            raise SystemExit(f'{len(vieux) - len(L)} photos ont disparu d’un coup : liste gardée, nouvelle vérification au prochain passage')
    J = B.Journal('fiches')
    suit(L, J, journaux)
    n = 0
    for k, x in L.items():
        g = '%d-%d' % x[1:3]
        if not J.a(k, g):
            J.met(k, g, lecture.fiche(x[3], os.stat(x[3])))
            n += 1
            if n % 2000 == 0:
                J.flush()
                B.dit(n, 'fichiers lus')
    J.flush()
    de = B.lit('ia/deposants.json', {})   # photo copiée par SyPhotos : de quel compte elle vient
    items, tags, T = [], {}, {}
    for k, x in L.items():
        d, ok = lecture.date(x[0], x[2], J.v(k))
        items.append([x[0], d, ok, x[1], k] + ([[de[k]]] if k in de else []))
        if J.v(k)[4]:
            tags[k] = [T.setdefault(m, len(T)) for m in J.v(k)[4]]
    items.sort(key=lambda i: (i[1], i[0]), reverse=True)
    ix = dict(root='/photo/', total=len(items), items=items, depots=ranges())
    if ix != B.lit('index.json'):
        B.ecrit('index.json', ix)
        recents(vieux, items, ix['depots'])
    tg = dict(t=list(T), f=tags)
    if tg != B.lit('tags.json'):
        B.ecrit('tags.json', tg)
    lieu = B.data() + '/lieux.json'
    if n or not os.path.exists(lieu) or os.path.getmtime(lieu) < os.path.getmtime(B.data() + '/index.json'):
        lieux(J, L)
    if n:
        B.dit(len(L), 'photos et vidéos,', n, 'nouvelles, %.0f s' % (time.time() - t))
    return L
