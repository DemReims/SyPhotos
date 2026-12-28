"""Accès de la famille. Fermé pour tous au départ : un compte ne voit quelque chose qu'après le choix du propriétaire, puis son feu vert.
   Chaque compte ouvert reçoit dans homes/<compte>/SyPhotos une copie filtrée des données. N'y figurent jamais les photos à vérifier ou privées, la corbeille, ni l'espace personnel du propriétaire."""
import json, os, re, shutil, subprocess, time
import base as B, fichiers, inventaire
from personnes import racine

CLES = ('merges', 'sex', 'births', 'pets', 'petmerge', 'petkind', 'places', 'tagren', 'links')
FICHIERS = ('index.json', 'people.json', 'corrections.json', 'tags.json', 'lieux.json', 'animaux.json', 'objets.json', 'teintes.bin')


def comptes(cf):
    try:
        d = B.partage('homes')
        return sorted(u for u in os.listdir(d) if u[0] not in '@#.' and u != cf['proprietaire'] and os.path.isdir(d + '/' + u))
    except OSError:
        return []


def album(co, u):
    return {k for a in (co.get('albums') or {}).values() if isinstance(a, dict) and u in (a.get('u') or []) for k in (a.get('p') or {})}


def regle(co, u):
    """(mode, personne) ou None. Une valeur incomprise ferme l'accès."""
    v = (co.get('partage') or {}).get(u)
    if isinstance(v, dict) and (v.get('m') == 'tout' or v.get('m') == 'lui' and v.get('p')):
        return v['m'], v.get('p')
    return ('album', None) if not v and album(co, u) else None


def cachees(co, u, ix):
    """Photos que le propriétaire a choisi de cacher à ce compte : cache[photo] = [comptes]. Jamais ses propres photos."""
    return {k for k, L in (co.get('cache') or {}).items() if isinstance(L, list) and u in L} - {i[4] for i in ix if len(i) > 5 and u in i[5]}


def interdites(co, cf):
    """Photos qu'aucun proche ne doit voir. Pour la famille, le filtre est toujours au niveau le plus prudent ; le juge personnel n'y compte que si le propriétaire le demande (jugeFamille)."""
    rv, jf = co.get('reviews') or {}, B.reglages(co)['jugeFamille'] == 1
    return {i[0] for i in B.lit('private.json', dict(items=[]))['items'] if rv.get(i[0]) != 'ok' and not (jf and i[8:] == [0])} | {k for k, v in rv.items() if v != 'ok'} | set(co.get('trash') or {}) | set(B.lit('ia/privees.json', {})) | set(B.lit('ia/famille-privees.json', {}))


def visibles(co, cf, u, mode, qui):
    ix = B.lit('index.json')['items']
    mal = interdites(co, cf) | cachees(co, u, ix)
    pr = f"/homes/{cf['proprietaire']}/"
    st = {B.tronc(k) for k in mal if B.est_image(k)}
    I = [i for i in ix if i[4] not in mal and not i[4].startswith(pr) and (B.est_image(i[4]) or B.tronc(i[4]) not in st)]   # le clip d'une Live Photo suit sa photo
    if mode != 'tout':
        ok = album(co, u)
        if mode == 'lui':
            root, fx = racine(co.get('merges') or {}), co.get('faces') or {}
            ok |= {k for k, L in B.lit('people.json', dict(faces={}))['faces'].items() if any(root(fx.get(f[0], f[1]) or '') == root(qui) for f in L)} | {i[4] for i in I if len(i) > 5 and u in i[5]}
        st = {B.tronc(k) for k in ok if B.est_image(k)}
        I = [i for i in I if i[4] in ok or not B.est_image(i[4]) and B.tronc(i[4]) in st]
    return I


def filtre(co, cf, u, mode, qui):
    I = visibles(co, cf, u, mode, qui)
    ok = {i[4] for i in I}
    garde = lambda d: {k: v for k, v in (d or {}).items() if k in ok}
    pe, root = B.lit('people.json', dict(people=[], faces={}, scanned=0)), racine(co.get('merges') or {})
    F = garde(pe['faces'])
    fid = {f[0] for L in F.values() for f in L}
    fx = {k: v for k, v in (co.get('faces') or {}).items() if k in fid}
    vifs = {root(x) for x in {f[1] for L in F.values() for f in L} | set(fx.values()) if x and x != '-'}
    c = {k: co[k] for k in CLES if k in co}
    for k in ('sex', 'births'):   # rien sur les personnes absentes de ce que ce compte voit
        c[k] = {a: b for a, b in (c.get(k) or {}).items() if root(a) in vifs}
    c['links'] = {a: b for a, b in (c.get('links') or {}).items() if all(root(x) in vifs for x in a.split('|'))}
    c['merges'] = {a: b for a, b in (c.get('merges') or {}).items() if root(a) in vifs}
    P = B.lit('ia/famille-privees.json', {})
    c.update(names={k: v for k, v in (co.get('names') or {}).items() if root(k) in vifs}, faces=fx, covers={k: v for k, v in (co.get('covers') or {}).items() if v.get('k') in ok},
             tags=garde(co.get('tags')), dates=garde(co.get('dates')), objno={k: v for k, v in (co.get('objno') or {}).items() if k.rpartition('|')[0] in ok},
             petof=co.get('petof') or {}, petno=co.get('petno') or {},
             albums={i: dict(n=str(a.get('n') or ''), t=a.get('t', 0), p=garde(a.get('p')), **({'par': a['par']} if a.get('par') else {})) for i, a in (co.get('albums') or {}).items() if isinstance(a, dict) and u in (a.get('u') or [])},
             miens={k: 1 for k, v in (co.get('nompar') or {}).items() if v[0] == u}, ou={k: e['ou'] for k, e in P.items() if e['u'] == u})
    c['membres'] = membres(co, cf, u)
    import prives
    z = prives.pretables(co, cf, u)
    if z:
        c['pretables'] = z   # photos privées : à qui il peut en montrer
    if mode != 'album':
        c['ajout'] = 1   # ses dépôts sont rangés dans la photothèque : l'app lui propose « + »
    if qui:
        c['self'] = {u: qui}
    if mode == 'tout':
        c['tout'] = 1
        c['mienv'] = {k: 1 for k, e in B.lit('ia/famille-visages.json', {}).items() if e['u'] == u and k in fid}
    out = {'index.json': dict(root='/photo/', total=len(I), items=I, invite=1, depots=[k for k in B.lit('index.json').get('depots', []) if k.startswith(f'/homes/{u}/')]), 'people.json': dict(people=[p for p in pe['people'] if root(p['id']) in vifs], hints=[], scanned=pe.get('scanned', 0), faces=F), 'corrections.json': c}
    t = B.lit('tags.json')
    if t:
        f = garde(t['f'])
        vu = {x for L in f.values() for x in L}
        out['tags.json'] = dict(t=[n if i in vu else '' for i, n in enumerate(t['t'])], f=f)
        c['tagren'] = {k: v for k, v in (c.get('tagren') or {}).items() if k in out['tags.json']['t']}
    l = B.lit('lieux.json')
    if l:
        f = garde(l['f'])
        vu = sorted(set(f.values()))
        at = {x: i for i, x in enumerate(vu)}
        out['lieux.json'] = dict(v=[l['v'][x] for x in vu], f={k: at[x] for k, x in f.items()})
        c['places'] = {k: v for k, v in (c.get('places') or {}).items() if k in {str(l['v'][x][0]) for x in vu}}
    a = B.lit('animaux.json')
    if a:
        f = garde(a['f'])
        vu = {x[1] for L in f.values() for x in L}
        out['animaux.json'] = dict(g=[g for g in a['g'] if g[0] in vu], f=f)
    o = B.lit('objets.json')
    if o:
        out['objets.json'] = {**o, 'f': garde(o['f'])}
    return out, ok


def controle(out, co, cf, u, mode, qui):
    """Relit ce qui serait montré, sans se fier à filtre(). Une seule anomalie garde l'accès fermé."""
    mal, c = interdites(co, cf) | cachees(co, u, B.lit('index.json')['items']), out['corrections.json']
    vus = {i[4] for i in out['index.json']['items']}
    Z = [f'{len(vus & mal)} photos interdites'] if vus & mal else []
    if any(k.startswith(f"/homes/{cf['proprietaire']}/") for k in vus):
        Z.append('espace personnel du propriétaire')
    for n, v in out.items():
        k = set((v.get('faces') if n == 'people.json' else v.get('f') if n not in ('index.json', 'corrections.json') else None) or {})
        if k - vus:
            Z.append(f'{n} : {len(k - vus)} photos en trop')
    if (set(c['tags']) | set(c['dates']) | {k for a in c['albums'].values() for k in a['p']}) - vus:
        Z.append('réponses sur des photos cachées')
    x = {'cache', 'reviews', 'trash', 'partage', 'settings', 'rejects', 'dups', 'tagno', 'favs', 'nompar', 'prete', 'liens'} & set(c)
    if x:
        Z.append('réponses privées : ' + ', '.join(sorted(x)))
    return Z


def membres(co, cf, u):
    """À qui ce compte peut partager : le propriétaire et les comptes qu'il a lui-même ouverts."""
    return [cf['proprietaire']] + [x for x in comptes(cf) if x != u and regle(co, x)]


def albums(cf):
    """Albums partagés par un proche (« albums » de son moi.json), recopiés sous « compte:album » dans les réponses communes.
    Seulement des photos qu'il voit lui-même, vers des comptes déjà ouverts. Retirés ici dès qu'il les retire chez lui."""
    co, neuf = B.corrections(), {}
    for u in comptes(cf):
        if not (regle(co, u) and ouvrable(co, cf)):
            continue
        try:
            ask = B.lit('moi.json', {}, B.home(u) + '/SyPhotos').get('albums') or {}
            vus = {i[4] for i in B.lit('index.json', dict(items=[]), f'{B.data()}/partage/{u}')['items']}
        except (OSError, ValueError, AttributeError):   # illisible pour l'instant : ses albums restent comme ils sont
            neuf.update({k: a for k, a in (co.get('albums') or {}).items() if isinstance(a, dict) and a.get('par') == u})
            continue
        M = set(membres(co, cf, u))
        for i, a in list(ask.items() if isinstance(ask, dict) else [])[:500]:
            if not isinstance(a, dict) or not str(i).isalnum() or not isinstance(a.get('p'), dict) or not isinstance(a.get('u'), list):
                continue
            n = ' '.join(str(a.get('n') or '').split())[:60]
            p = {k: 1 for k in list(a['p'])[:20000] if k in vus}
            v = sorted({x for x in a['u'] if isinstance(x, str)} & M)
            if n and p and v:
                neuf[f'{u}:{i}'] = dict(n=n, t=a['t'] if isinstance(a.get('t'), int) else 0, p=p, u=v, par=u)
    de = lambda z: {k: a for k, a in (z.get('albums') or {}).items() if isinstance(a, dict) and a.get('par')}
    if de(co) != neuf:
        def reporte(z):
            z['albums'] = {**{k: a for k, a in (z.get('albums') or {}).items() if k not in de(z)}, **neuf}
        B.modifie(reporte)


def demandes(cf, co):
    """Ce qu'un proche a fait dans l'app (moi.json) : ses propres photos seulement pour la corbeille, « privée » et les dates. Renvoie True si quelque chose a bougé."""
    ix, D, ch = {i[4]: i for i in B.lit('index.json')['items']}, B.data(), 0
    P = B.lit('ia/famille-privees.json', {})
    par = {}
    for k in ix:
        par.setdefault(B.tronc(k), []).append(k)
    for u in comptes(cf):
        if not (regle(co, u) and ouvrable(co, cf)):
            continue
        try:
            m = B.lit('moi.json', {}, B.home(u) + '/SyPhotos')
            vus = B.lit('index.json', dict(items=[]), D + '/partage/' + u)['items']
            pe = B.lit('people.json', dict(people=[], faces={}), D + '/partage/' + u)
        except (OSError, ValueError):
            continue
        if not isinstance(m, dict):
            continue
        r = lambda n: {k: v for k, v in list((m.get(n) or {}).items())[:20000] if isinstance(k, str)} if isinstance(m.get(n), dict) else {}
        a_lui = {i[4] for i in vus if len(i) > 5 and i[5] == [u]}
        # Corbeille : le fichier va dans celle de l'app, il revient si la demande est retirée
        ask, tr = r('trash'), co.get('trash') or {}
        for k in [k for k in ask if k in a_lui and k in ix and k not in tr]:
            for c in par[B.tronc(k)] if B.est_image(k) else [k]:
                i = ix[c]
                f = f"Corbeille/{time.strftime('%Y%m%dT%H%M%S')}/{i[0]}"
                e = dict(t=int(time.time() * 1000), p=i[0], f='/home/SyPhotos/' + f, d=i[1], ok=i[2], s=i[3], par=u, **({'of': k} if c != k else {}))
                B.modifie(lambda z: z.setdefault('trash', {}).update({c: e}))
                B.deplace(B.reel(c), D + '/' + f)
                ch = 1
        for k, e in list(tr.items()):
            if e.get('par') == u and not e.get('gone') and k not in ask and e.get('of') not in ask:
                a, b = D + '/' + e['f'].split('/SyPhotos/', 1)[-1], B.reel(k)
                if '..' not in e['f'].split('/') and os.path.isfile(a) and not os.path.lexists(b):
                    B.deplace(a, b)
                    B.modifie(lambda z: z.get('trash', {}).pop(k, None) and None)
                    ch = 1
        # Privées : la photo quitte le dossier commun et rejoint le dossier personnel de son propriétaire
        ask = {k for k, v in r('priv').items() if v}
        for k in [k for k in ask if k in a_lui and k in ix and k not in P]:
            for c in par[B.tronc(k)] if B.est_image(k) else [k]:
                i = ix[c]
                d = f'{B.home(u)}/SyPhotos/{fichiers.PRIV}'
                f = f'{B.fnv(c):08x}{B.ext(c)}'
                if not os.path.isfile(B.reel(c)) or os.path.lexists(f'{d}/{f}'):
                    continue
                P[c] = dict(u=u, p=i[0], d=i[1], ok=i[2], s=i[3], f=f, ou=f'/home/SyPhotos/{fichiers.PRIV}/{f}', de=k)
                B.ecrit('ia/famille-privees.json', P)
                B.deplace(B.reel(c), f'{d}/{f}')
                fichiers.sans_apercu(B.reel(c))
                ch = 1
        for c, e in list(P.items()):
            if e['u'] == u and e['de'] not in ask and 'priv' in m:
                a, b = f"{B.home(u)}/SyPhotos/{fichiers.PRIV}/{e['f']}", B.reel(c)
                if os.path.isfile(a) and not os.path.lexists(b):
                    B.deplace(a, b)
                if not os.path.isfile(a):
                    del P[c]
                    B.ecrit('ia/famille-privees.json', P)
                    ch = 1
        # Dates de ses photos ; noms et visages encore libres. Les réponses du propriétaire ne changent jamais.
        J, V = B.lit('ia/famille-dates.json', {}), B.lit('ia/famille-visages.json', {})
        dt = {k: v for k, v in r('dates').items() if k in a_lui and (J.get(k) or {}).get('t') != v and (v == 0 or isinstance(v, str) and re.fullmatch(r'(18[5-9]\d|19\d\d|20\d\d)(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?', v))}
        nom = lambda v: ' '.join(v.split()) if isinstance(v, str) and 0 < len(v.strip()) <= 60 and v.isprintable() else ''
        gens, libres = {p['id'] for p in pe['people']}, {f[0] for L in pe['faces'].values() for f in L if not f[1]}
        tout = regle(co, u)[0] == 'tout'

        def reporte(z):
            n = 0
            for k, v in dt.items():
                z.setdefault('dates', {}).update({k: v}) if v else z.get('dates', {}).pop(k, None)
                J[k] = dict(u=u, t=v)
                n = 1
            for k, v in r('avis').items():   # son dépôt « A trier » : lui seul le voyait, il choisit de le partager
                if v == 'ok' and k.startswith(f'/homes/{u}/Photos/{fichiers.DEPOT}/') and '..' not in k.split('/') and (z.get('reviews') or {}).get(k) != 'ok':
                    z.setdefault('reviews', {})[k] = 'ok'
                    n = 1
            na, np_, rt = z.setdefault('names', {}), z.setdefault('nompar', {}), racine(z.get('merges') or {})
            ns = r('names')
            for i, v in ns.items():
                if i in gens and rt(i) == i and nom(v) and (not na.get(i) or np_.get(i) == [u, na[i]]) and na.get(i) != nom(v):
                    na[i] = nom(v)
                    np_[i] = [u, nom(v)]
                    n = 1
            fx = z.setdefault('faces', {})
            for f, i in r('faces').items() if tout else ():
                if f in libres and isinstance(i, str) and fx.get(f) != i and (f not in fx or (V.get(f) or {}).get('u') == u and V[f]['t'] == fx[f]):
                    if i not in gens and i not in na:
                        if not re.fullmatch('n' + re.escape(f) + '[0-9a-z]{1,12}', i) or not nom(ns.get(i)):
                            continue
                        na[i] = nom(ns[i])
                        np_[i] = [u, na[i]]
                    fx[f] = i
                    V[f] = dict(u=u, t=i)
                    n = 1
            return bool(n)
        avant = json.dumps([J, V])
        B.modifie(reporte)
        if json.dumps([J, V]) != avant:
            B.ecrit('ia/famille-dates.json', J)
            B.ecrit('ia/famille-visages.json', V)
    return bool(ch)


def pret(cf, r):
    """Vrai quand le contrôle des photos intimes est terminé, ou que le propriétaire l'a coupé."""
    return not cf['analyse'] or r['iaIntime'] == 'non' or B.lit('ia/etat.json', {}).get('intimeFini') == 1


def ouvrable(co, cf):
    r = B.reglages(co)
    return pret(cf, r) and r['partageOk'] == 1


def copies(h, I):
    """Les photos visibles, clonées dans le dossier du compte : sur Btrfs, aucune place prise et aucun droit à donner sur « photo ». False si le volume ne sait pas cloner."""
    base, veut, a = h + '/Photos', {i[0]: i for i in I}, set()
    for x, ds, fs in os.walk(base):
        ds[:] = [d for d in ds if d != '@eaDir']
        for f in fs:
            p = x + '/' + f
            n = os.path.relpath(p, base)
            s = os.stat(p)
            try:
                o = os.stat(B.reel(veut[n][4])) if n in veut else None
            except OSError:
                o = None
            if o and (o.st_size, o.st_mtime_ns) == (s.st_size, s.st_mtime_ns):
                a.add(n)
            else:
                os.unlink(p)
                fichiers.sans_apercu(p)
    for n in veut:
        if n not in a:
            q = base + '/' + n
            os.makedirs(os.path.dirname(q), exist_ok=True)
            try:
                if not B.clone(B.reel(veut[n][4]), q) and not os.environ.get('SYPHOTOS_SANS_BTRFS'):
                    os.unlink(q)
                    return False
            except FileNotFoundError:
                continue
    return True


def donne(d, out, ok):
    """Écrit la copie filtrée ; la liste des photos en dernier, puis ce qui a changé depuis la dernière fois."""
    try:
        vieux = B.lit('index.json', dict(items=[]), d)['items']
    except ValueError:
        vieux = []
    for n in sorted(out, key=lambda x: x == 'index.json'):
        B.ecrit(n, out[n], d)
    inventaire.recents(vieux, out['index.json']['items'], out['index.json']['depots'], d)
    try:
        b = open(B.data() + '/teintes.bin', 'rb').read()
    except FileNotFoundError:
        return
    h = {B.fnv(k) for k in ok}
    open(d + '/teintes.bin', 'wb').write(b''.join(b[i:i + 13] for i in range(0, len(b) // 13 * 13, 13) if int.from_bytes(b[i:i + 4], 'little') in h))


def ferme(h):
    for n in (*FICHIERS, 'recents.json', 'tv.json', 'ecrans.json'):
        if os.path.exists(f'{h}/{n}'):
            os.unlink(f'{h}/{n}')
    shutil.rmtree(h + '/films-tv', ignore_errors=True)
    shutil.rmtree(h + '/Photos', ignore_errors=True)   # des copies : les originaux ne sont pas touchés


def main(cf):
    albums(cf)
    co = B.corrections()
    r, et = B.reglages(co), B.lit('ia/partage-etat.json', {})
    C, D = comptes(cf), B.data()
    sg = [[n, os.stat(f'{D}/{n}').st_mtime_ns] for n in (*FICHIERS, 'private.json', 'ia/privees.json', 'ia/famille-privees.json') if os.path.exists(f'{D}/{n}')]
    et.update(comptes=C, pret=pret(cf, r), feu=r['partageOk'] == 1)
    for u in C:
        g, e = regle(co, u), et.get(u, {})
        h = B.home(u) + '/SyPhotos'
        ouvert = bool(g) and ouvrable(co, cf)
        if not g and not e.get('ouvert') and not e.get('demande') or e.get('sig') == sg and e.get('regle') == (list(g) if g else None) and e.get('voulu') == ouvert:
            continue
        souci, ok = [], set()
        try:
            if g:
                out, ok = filtre(co, cf, u, *g)
                souci = controle(out, co, cf, u, *g)
                donne(f'{D}/partage/{u}', out, ok)
            if souci or not ouvert:
                if os.path.isdir(h):
                    ferme(h)
            else:
                if not os.path.isdir(h):
                    os.makedirs(h, 0o700)
                    if os.path.exists('/usr/syno/bin/synoacltool'):
                        for x in (cf['proprietaire'], u):   # le propriétaire d'abord, sinon il perd l'accès
                            subprocess.run(['/usr/syno/bin/synoacltool', '-add', h, f'user:{x}:allow:rwxpdDaARWcCo:fd--'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if copies(h, out['index.json']['items']):
                    out['index.json'].update(root='/home/SyPhotos/Photos/', clone=1)
                elif g[0] == 'tout':   # pas de Btrfs : le compte lit « photo » avec ses propres droits DSM
                    shutil.rmtree(h + '/Photos', ignore_errors=True)
                    e['droit'] = 1
                else:
                    souci = ['ce volume n’est pas en Btrfs : un accès limité à certaines photos n’est pas possible']
                    ferme(h)
                if not souci:
                    donne(h, out, ok)
                    if not os.path.exists(h + '/moi.json'):
                        B.ecrit('moi.json', {}, h)
        except OSError as x:
            souci = [f'dossier du compte inaccessible ({type(x).__name__})']
        et[u] = {**e, 'sig': sg, 'regle': list(g) if g else None, 'voulu': ouvert, 'ouvert': ouvert and not souci, 'demande': bool(g), 'souci': souci, 'visibles': len(ok), 'maj': B.maintenant()}
        B.dit('accès de la famille : un compte', 'ouvert' if et[u]['ouvert'] else 'fermé', souci or '')
    B.ecrit('ia/partage-etat.json', et)
