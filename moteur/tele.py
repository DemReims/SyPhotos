"""Liste compacte pour la télévision et les cadres (tv.html) : tv.json, dans le dossier SyPhotos du compte connecté sur l'écran. Rien tant que l'option « tele » est coupée.
   Un écran du salon est vu par tout le monde : jamais de photo privée, à vérifier, à la corbeille, cachée à un proche, ni d'espace personnel. Une photo pas encore contrôlée attend.
   p = [[chemin, date, marques, version légère, proportion]] du plus récent au plus ancien ; marques : 1 vidéo, 2 date incertaine, 4 capture d'écran, 8 personne masquée (exclue des souvenirs). Les deux dernières valeurs : vidéos seulement. Tout le reste désigne les photos par leur rang."""
import os, re, shutil
import base as B, famille, films
from personnes import racine

FICHIERS = ('tv.json', 'ecrans.json')
CAPTURE = re.compile(r'(captures?( d.écran)?|screenshots?)$', re.I)
DATE = re.compile(r'(\d{4}([-_. ]?\d\d){0,2}|\d{1,2})(?=$|\D)[-_. ]*')


def evenement(p):
    """Nom de l'album, comme dans l'app : celui du dossier, sans la date écrite devant."""
    d = p.split('/')[:-1]
    if any(CAPTURE.match(t) for t in d):
        return ''
    return ' · '.join([x for x in (DATE.sub('', t, 1).strip() if DATE.match(t) else t.strip() for t in d) if x][-2:])


def compact(out, favs, masques, film=lambda k: []):
    """out : données déjà filtrées pour ce compte. film(clé) : [version légère ou '', proportion]. Renvoie (liste, clés des photos dans l'ordre)."""
    ix, c, L = out['index.json'], out['corrections.json'], []
    I = [i for i in ix['items'] if not i[4].startswith('/homes/')]
    images, dates = {B.tronc(i[4]) for i in I if B.est_image(i[4])}, c.get('dates') or {}
    chemin = lambda i: i[0] if ix.get('clone') else i[4][7:] if i[4].startswith('/photo/') else i[4]   # un chemin qui commence par / est complet
    for i in I:
        if not B.est_image(i[4]) and B.tronc(i[4]) in images:
            continue   # clip d'une Live Photo : la photo suffit
        v, d, ok = dates.get(i[4]), i[1], i[2]
        if v:
            ok, d = len(v) == 10, v + (i[1][10:] if ok else 'T12:00') if len(v) == 10 else v + ('-01' if len(v) == 7 else '-00-01')
        L.append((d[:16], i, ok))
    L.sort(key=lambda x: (x[0], x[1][0]), reverse=True)
    cles = [i[4] for _, i, _ in L]
    at = {k: n for n, k in enumerate(cles)}
    root, noms = racine(c.get('merges') or {}), {}
    for k, v in (c.get('names') or {}).items():
        if root(k) == k or root(k) not in noms:
            noms[root(k)] = v
    # Personnes : photos, et portrait (celui choisi, sinon un visage)
    pe, fx, qui, boite = out.get('people.json') or dict(people=[], faces={}), c.get('faces') or {}, {}, {}
    masques = {root(k) for k in masques}
    for k, F in pe['faces'].items():
        for f in F if k in at else ():
            o = root(fx.get(f[0], f[1]) or '')
            if o and o != '-' and noms.get(o):
                qui.setdefault(o, set()).add(at[k])
                if B.est_image(k):
                    boite.setdefault(o, [at[k], *[round(z, 3) for z in f[2:6]]])
    couv = {root(p['id']): p['cover'] for p in reversed(pe['people']) if str(p.get('cover') or '').startswith('data:image/')}
    for k, v in (c.get('covers') or {}).items():
        if v.get('k') in at and v.get('b'):
            boite[root(k)] = [at[v['k']], *[round(z, 3) for z in v['b']]]
            couv.pop(root(k), None)
    caches = set().union(*(qui.get(o, set()) for o in masques)) if masques else set()
    marques = lambda n, i, ok: (0 if B.est_image(i[4]) else 1) | (0 if ok else 2) | (4 if any(CAPTURE.match(t) for t in i[0].split('/')[:-1]) else 0) | (8 if n in caches else 0)
    r = dict(v=1, root=ix.get('root', '/photo/') if ix.get('clone') else '/photo/', p=[[chemin(i), d, marques(n, i, ok)] + ([] if B.est_image(i[4]) else film(i[4])) for n, (d, i, ok) in enumerate(L)])
    tri = lambda G: sorted(([n, sorted(s), *x] for n, s, *x in G if n and s), key=lambda g: -len(g[1]))
    r['gens'] = tri((noms[o], s, couv.get(o) or boite.get(o)) for o, s in qui.items() if o not in masques)
    alb, G = {}, {}
    for n, (_, i, _) in enumerate(L):
        e = evenement(i[0])
        if e:
            alb.setdefault((i[0].rpartition('/')[0], e), []).append(n)
    r['alb'] = sorted(([e, s] for (_, e), s in alb.items()), key=lambda g: g[1][0])
    r['mes'] = [[str(a.get('n') or 'Album'), s] for a in sorted((a for a in (c.get('albums') or {}).values() if isinstance(a, dict)), key=lambda a: -(a.get('t') or 0)) for s in [sorted(at[k] for k in a.get('p') or {} if k in at)] if s]
    l, places = out.get('lieux.json') or dict(v=[], f={}), c.get('places') or {}
    for k, x in l['f'].items():
        if k in at:
            G.setdefault(x, []).append(at[k])
    r['lieux'] = tri((places.get(str(l['v'][x][0])) or l['v'][x][1], s, l['v'][x][2]) for x, s in G.items())
    a, G = out.get('animaux.json') or dict(f={}), {}
    de, non, betes = c.get('petof') or {}, c.get('petno') or {}, racine(c.get('petmerge') or {})
    for k, F in a['f'].items():
        for f in F if k in at else ():
            o = betes(de.get(f[0]) or f[1] or '')
            if o and o != '-' and not non.get(o):
                G.setdefault(o, set()).add(at[k])
    r['betes'] = tri(((c.get('pets') or {}).get(o), s) for o, s in G.items())
    o, G, non = out.get('objets.json') or dict(t=[], f={}), {}, c.get('objno') or {}
    for k, F in o['f'].items():
        for x in F if k in at else ():
            t = o['t'][x]
            if t and not non.get(f'{k}|{t}'):
                G.setdefault(t[0].upper() + t[1:], set()).add(at[k])
    r['objets'] = tri(G.items())
    t, G, ren, miens, prenoms = out.get('tags.json') or dict(t=[], f={}), {}, c.get('tagren') or {}, c.get('tags') or {}, {str(v).lower() for v in noms.values()}
    for k in {*t['f'], *miens} & set(at):
        for x in set(miens[k] if k in miens else [ren.get(t['t'][x], t['t'][x]) for x in t['f'][k]]):
            if x and x != '-' and x.lower() not in prenoms:
                G.setdefault(x, set()).add(at[k])
    r['tags'] = tri(G.items())
    r['fav'] = sorted(at[k] for k in favs if k in at)
    r['maj'] = B.maintenant()
    return r, cles


def enleve(h, legeres=True):
    """legeres : retire aussi les vidéos allégées (longues à refaire chez le propriétaire)."""
    if legeres:
        shutil.rmtree(h + '/films-tv', ignore_errors=True)
    for n in FICHIERS:
        if os.path.exists(f'{h}/{n}'):
            os.unlink(f'{h}/{n}')


def copie(h, noms, e):
    """Donne à un compte les vidéos allégées qu'il a le droit de voir. Seulement sans prendre de place (Btrfs) : sinon, il lit les originaux."""
    films.garde(h, noms)
    for f in sorted(noms):
        a, b = f'{B.data()}/films-tv/{f}.mp4', f'{h}/films-tv/{f}.mp4'
        if e.get('sansClone') or not os.path.exists(a) or os.path.exists(b) and os.path.getsize(b) == os.path.getsize(a):
            continue
        if os.path.exists(b):
            os.unlink(b)
        os.makedirs(h + '/films-tv', exist_ok=True)
        if not B.clone(a, b) and not os.environ.get('SYPHOTOS_SANS_BTRFS'):
            os.unlink(b)
            e['sansClone'] = 1


def date(p):
    try:
        return os.stat(p).st_mtime_ns
    except OSError:
        return 0


def main(cf):
    co, D = B.corrections(), B.data()
    r, H = B.reglages(co), {u: f'{B.home(u)}/SyPhotos' for u in famille.comptes(cf)}
    if r['tele'] != 1:
        for h in (D, *H.values()):
            enleve(h)
        for n in ('tele-etat', 'films-tv', 'films-tv-etat'):
            if os.path.exists(f'{D}/ia/{n}.json'):
                os.unlink(f'{D}/ia/{n}.json')
        return
    F = B.lit('ia/films-tv.json', {})
    if r['teleFilms'] != 1:   # option coupée : les copies sont effacées, les proportions restent
        for h in (D, *H.values()):
            shutil.rmtree(h + '/films-tv', ignore_errors=True)
        if any(e[4] == 'ok' for e in F.values()):
            F = {f: [*e[:4], 'a', 0] if e[4] == 'ok' else e for f, e in F.items()}
            B.ecrit('ia/films-tv.json', F)
    et, ix = B.lit('ia/tele-etat.json', {}), B.lit('index.json')
    if not ix:
        return
    interdit = famille.interdites(co, cf) | {k for k, v in (co.get('cache') or {}).items() if v}
    pret, neuf = famille.pret(cf, r), {}
    commun = [date(__file__), pret] + [date(f'{D}/{n}') for n in ('corrections.json', 'private.json', 'ia/privees.json', 'ia/famille-privees.json', 'ia/films-tv.json')]
    for u, h in ((cf['proprietaire'], D), *H.items()):
        if not os.path.exists(h + '/index.json'):   # compte fermé
            enleve(h)
            continue
        try:
            sg = commun + [date(f'{h}/{n}') for n in (*famille.FICHIERS, 'moi.json')]
            if (et.get(u) or {}).get('sig') == sg and os.path.exists(h + '/tv.json'):
                neuf[u] = et[u]
                continue
            if u == cf['proprietaire']:
                out, _ = famille.filtre(co, cf, '', 'tout', None)
                out['corrections.json']['albums'] = co.get('albums') or {}
                moi = co
            else:
                out = {n: d for n in famille.FICHIERS if n.endswith('.json') for d in [B.lit(n, None, h)] if isinstance(d, dict)}
                out.setdefault('corrections.json', {})
                moi = B.lit('moi.json', {}, h)
            moi = moi if isinstance(moi, dict) else {}
            noms = lambda n: [k for k, v in (moi.get(n) or {}).items() if v] if isinstance(moi.get(n), dict) else []
            I = [i for i in out['index.json']['items'] if i[4] not in interdit]
            st = {B.tronc(k) for k in interdit if B.est_image(k)}
            I = [i for i in I if B.est_image(i[4]) or B.tronc(i[4]) not in st]
            if not pret:   # contrôle en cours : seulement ce qui était déjà montré
                vus = {x[0] for x in (B.lit('tv.json', None, h) or dict(p=[]))['p']}
                clone = out['index.json'].get('clone')
                I = [i for i in I if (i[0] if clone else i[4][7:] if i[4].startswith('/photo/') else i[4]) in vus]
                if not I:
                    enleve(h, h != D)
                    continue
            out['index.json']['items'] = I
            e = {k: v for k, v in (et.get(u) or {}).items() if k == 'sansClone'}
            vus = {films.nom(i[4]) for i in I if not B.est_image(i[4]) and not i[4].startswith('/homes/')}
            films.garde(h, vus) if h == D else copie(h, vus, e)

            def film(k):
                f = films.nom(k)
                x = F.get(f)
                return [f'films-tv/{f}' if x[4] == 'ok' and os.path.exists(f'{h}/films-tv/{f}.mp4') else '', x[2]] if x and x[0] == k else []
            liste, cles = compact(out, noms('favs'), noms('masq'), film)
            if set(cles) & interdit or any(k.startswith('/homes/') for k in cles):   # relecture : au moindre doute, aucune liste
                enleve(h, h != D)
                B.dit('télévision : liste non écrite, photo interdite')
                continue
            B.ecrit('tv.json', liste, h)
            neuf[u] = dict(e, sig=sg, visibles=len(cles), maj=B.maintenant())
        except (OSError, ValueError) as e:   # un compte illisible n'empêche pas les autres
            enleve(h, h != D)
            B.dit('télévision :', type(e).__name__)
    if neuf != et:
        B.ecrit('ia/tele-etat.json', neuf)
