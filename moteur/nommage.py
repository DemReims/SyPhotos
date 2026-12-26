"""Noms des fichiers. Coupé au départ : sans format choisi, aucun nom ne change.
   Avec un format, seules les photos copiées depuis les téléphones sont renommées ; toute la photothèque seulement si l'utilisateur le demande.
   Le nom d'origine est toujours gardé : tout peut être remis comme avant. Rien n'est renommé dans les espaces personnels, l'envoi des téléphones en dépend."""
import os, re
import base as B, inventaire

ELEMENTS = ('annee', 'mois', 'jour', 'heure', 'minute', 'seconde', 'lieu', 'pays', 'evenement', 'compte', 'original')
DATE = ELEMENTS[:6]


def valide(f):
    """Un format sert s'il contient au moins un élément connu, et rien d'interdit dans un nom de fichier."""
    if not isinstance(f, str) or not 0 < len(f) <= 200:
        return False
    e = re.findall(r'\{(\w+)\}', f)
    return bool(e) and all(x in ELEMENTS for x in e) and not re.search(r'[{}/\\:*?"<>|\x00-\x1f]', re.sub(r'\{\w+\}', '', f))


def evenement(p):
    """Nom du dossier sans la date écrite devant, comme dans l'app."""
    N = [re.sub(r'^(\d{4}([-_. ]?\d\d){0,2}|\d{1,2})(?=$|[^\d])[-_. ]*', '', t).strip() for t in p.split('/')[:-1] if t[0] != '~']
    return next((x for x in reversed(N) if x), '')


def nom(f, v):
    """Remplit le format. Un élément absent disparaît avec le séparateur qui le précède."""
    s = ''
    for texte, e in re.findall(r'([^{}]*)(?:\{(\w+)\})?', f):
        x = re.sub(r'[/\\:*?"<>|\x00-\x1f]', '-', str(v.get(e) or '')) if e else ''
        s += texte + x if x or not e else ('' if s else texte.strip(' -_.'))
    s = s.strip(' -_.')
    while len(s.encode('utf8')) > 120:   # les dossiers chiffrés de DSM n'acceptent que 143 octets
        s = s[:-1]
    return s.strip(' -_.')


def valeurs(i, orig, co, lieux):
    d = (co.get('dates') or {}).get(i[4])
    d, ok = (d + 'T' + i[1][11:], 1) if isinstance(d, str) and len(d) == 10 else (i[1], i[2] and not d)
    l = lieux['v'][lieux['f'][i[4]]] if i[4] in lieux['f'] else None
    v = dict(zip(DATE, re.split(r'[-T:]', d[:19]))) if ok else {}
    return dict(v, lieu=l and l[1], pays=l and l[3], evenement=evenement(i[0]), compte=(i[5][0] if len(i) > 5 else ''), original=orig)


def renomme(P, journaux, J):
    """P = [(ancienne clé, nouvelle clé, nom d'origine ou None)]. Le journal est écrit avant : une coupure ne perd aucun nom d'origine."""
    for a, b, o in P:
        if o:
            J[b] = o
    B.ecrit('ia/renommes.json', J)
    M = {}
    for a, b, o in P:
        try:
            p, q = B.reel(a), B.reel(b)
            if not os.path.isfile(p) or os.path.lexists(q):
                raise FileExistsError
            os.rename(p, q)
            M[a] = b
        except OSError:
            J.pop(b, None)
            continue
        if o:
            J.pop(a, None)
        else:
            del J[a]
        x, y = (f'{os.path.dirname(z)}/@eaDir/{os.path.basename(z)}' for z in (p, q))   # l'aperçu de DSM suit
        try:
            if os.path.isdir(x) and not os.path.lexists(y):
                os.rename(x, y)
        except OSError:
            pass
    if M:
        F = B.Journal('fiches')
        inventaire.applique(M, F, journaux)
    B.ecrit('ia/renommes.json', J)
    return len(M)


def libre(k, base, exts, pris):
    """Nom disponible pour tout le groupe (une Live Photo et son clip gardent le même)."""
    d, n = os.path.dirname(k), 1
    while True:
        b = f'{d}/{base}' + (f' ({n})' if n > 1 else '')
        if all((b + e).lower() not in pris and not os.path.lexists(B.reel(b + e)) for e in exts):
            pris.update((b + e).lower() for e in exts)
            return b
        n += 1


def passe(cf, r, co, journaux, limite=5000):
    """Renomme ce qui doit l'être. Chaque fichier n'est renommé qu'une fois par format."""
    f, J = r.get('nomFormat') or '', B.lit('ia/renommes.json', {})
    if not valide(f) or 'lieu' in f and cf['analyse'] and not os.path.exists(B.data() + '/ia/villes.tsv'):
        return 0
    de, fait = B.lit('ia/deposants.json', {}), B.lit('ia/renommes-format.json', {})
    if fait.get('f') != f:
        fait = dict(f=f, k=[])
    vus, G = set(fait['k']), {}
    for i in B.lit('index.json')['items']:
        if not i[4].startswith('/homes/') and (r.get('nomTout') or i[4] in de):
            G.setdefault(B.tronc(i[4]), []).append(i)
    lieux, pris, P = B.lit('lieux.json') or dict(v=[], f={}), set(), []
    besoin = any('{' + x + '}' in f for x in DATE)
    for g in G.values():
        if len(P) >= limite:
            break
        g.sort(key=lambda i: not B.est_image(i[4]))
        if all(i[4] in vus for i in g):
            continue
        k = g[0][4]
        orig = os.path.splitext(J.get(k) or os.path.basename(k))[0]
        v = valeurs(g[0], orig, co, lieux)
        if besoin and not v.get('annee'):   # sans date sûre, le nom d'origine est la meilleure information
            continue
        b = nom(f, v)
        if not b or b == os.path.splitext(os.path.basename(k))[0]:
            vus.update(i[4] for i in g)
            continue
        E = [os.path.splitext(i[4])[1] for i in g]
        if len(set(e.lower() for e in E)) < len(E):   # a.jpg et A.JPG ensemble : trop ambigu
            continue
        b = libre(k, b, E, pris)
        for i, e in zip(g, E):
            P.append((i[4], b + e, J.get(i[4]) or os.path.basename(i[4])))
            vus.add(b + e)
    n = renomme(P, journaux, J) if P else 0
    k = sorted(vus)
    if k != fait['k']:
        B.ecrit('ia/renommes-format.json', dict(f=f, k=k))
    if n:
        B.dit(n, 'fichiers renommés')
    return n


def remet(journaux):
    """Chaque fichier renommé reprend son nom d'origine."""
    J, pris, P = B.lit('ia/renommes.json', {}), set(), []
    for k, o in J.items():
        b, e = os.path.splitext(o)
        P.append((k, libre(k, b, [e], pris) + e, None))
    n = renomme([x for x in P if os.path.exists(B.reel(x[0]))], journaux, J) if P else 0
    B.ecrit('ia/renommes-format.json', {})
    B.dit(n, 'noms d’origine remis')
    return n
