"""Regroupe les visages et les animaux qui se ressemblent. Les réponses données dans l'app (noms, réunions, refus) l'emportent toujours."""
import collections as C
import base as B

# Seuils de ressemblance : (minimum pour rattacher à une personne, écart avec la deuxième), puis lien moyen pour créer un groupe.
SEUILS = dict(insightface=(dict(strict=(.58, .12), normal=(.5, .08), large=(.5, .05)), .45),
              yunet=(dict(strict=(.6, .12), normal=(.5, .08), large=(.45, .05)), .48))   # valeurs prudentes, à affiner avec des retours d'utilisateurs
MINI = 3   # un groupe se montre à partir de trois visages


def racine(mg):
    def r(i):
        vu = set()
        while i in mg and i not in vu:
            vu.add(i)
            i = mg[i]
        return i
    return r


def agglo(M, n, ph, lab, seuil):
    """Lien moyen. M = sommes d'empreintes, ph = photos de chaque groupe. Jamais deux noms différents, ni deux groupes souvent sur la même photo."""
    import numpy as np
    k = len(M)
    if k < 2:
        return [[i] for i in range(k)]
    V = M / n[:, None]
    W = V @ V.T
    np.fill_diagonal(W, -9)
    vif, mem, lab = np.ones(k, bool), {i: [i] for i in range(k)}, list(lab)
    if any(lab):
        rg = {x: j for j, x in enumerate(sorted(set(lab) - {''}), 1)}
        l = np.array([rg.get(x, 0) for x in lab])
        W[(l[:, None] != l[None]) & (l[:, None] != 0) & (l[None] != 0)] = -9
    best = W.argmax(1)
    val = W[np.arange(k), best]
    while True:
        a = int(val.argmax())
        b = int(best[a])
        if val[a] < seuil:
            return list(mem.values())
        if len(ph[a] & ph[b]) > .05 * min(len(ph[a]), len(ph[b])) or (lab[a] and lab[b] and lab[a] != lab[b]):
            W[a, b] = W[b, a] = -9
            for x in (a, b):
                best[x] = W[x].argmax()
                val[x] = W[x, best[x]]
            continue
        old = (W[a] <= -8) | (W[b] <= -8)
        M[a] += M[b]
        n[a] += n[b]
        V[a] = M[a] / n[a]
        ph[a] = ph[a] | ph[b]
        lab[a] = lab[a] or lab[b]
        mem[a] += mem.pop(b)
        vif[b] = False
        r = V @ V[a]
        r[old | ~vif] = -9
        r[a] = -9
        W[a] = r
        W[:, a] = r
        W[b] = -9
        W[:, b] = -9
        val[b] = -9
        z = vif & ((best == a) | (best == b))
        z[a] = True
        for x in np.nonzero(z)[0]:
            best[x] = W[x].argmax()
            val[x] = W[x, best[x]]
        up = vif & (r > val)
        best[up] = a
        val[up] = r[up]


def par_tranches(E, ph, seuil, T=1500):
    """Regroupement en deux temps, pour rester léger en mémoire sur un NAS."""
    import numpy as np
    G = []
    for a in range(0, len(E), T):
        e = E[a:a + T]
        G += [[a + j for j in m] for m in agglo(e.copy(), np.ones(len(e), np.float32), [{p} for p in ph[a:a + T]], [''] * len(e), seuil)]
    if len(E) <= T:
        return G
    G.sort(key=len, reverse=True)
    H, R = G[:3000], G[3000:]
    return [[i for j in m for i in H[j]] for m in agglo(np.stack([E[g].sum(0) for g in H]), np.array([len(g) for g in H], np.float32), [{ph[i] for i in g} for g in H], [''] * len(H), seuil)] + R


def references(F, own, X, nb=8):
    """Quelques empreintes par personne : la moyenne de chaque période, pour suivre un visage qui change."""
    import numpy as np
    P = C.defaultdict(list)
    for j, f in enumerate(F):
        if own[j]:
            P[own[j]].append((f['d'], j))
    ids, col, V = sorted(P), [], []
    for c, i in enumerate(ids):
        L = [j for _, j in sorted(P[i])]
        for t in np.array_split(np.array(L), min(nb, max(1, len(L) // 4))):
            v = X[t].mean(0)
            V.append(v / max(1e-6, float(np.linalg.norm(v))))
            col.append(c)
    return ids, np.array(col, int), np.stack(V) if V else None


def rattache(F, own, X, seuil, non):
    """Rattache les visages libres : ressemblance nette, écart suffisant avec la deuxième, une personne une seule fois par photo."""
    import numpy as np
    ids, col, V = references(F, own, X)
    if V is None:
        return 0
    T, D = seuil
    pris = C.defaultdict(set)
    for j, f in enumerate(F):
        if own[j]:
            pris[f['k']].add(own[j])
    libres = [j for j, f in enumerate(F) if not own[j] and not f['fige']]
    P = []
    for a in range(0, len(libres), 2000):
        J = libres[a:a + 2000]
        S = X[J] @ V.T
        for j, s in zip(J, S):
            m = np.full(len(ids), -1., np.float32)
            np.maximum.at(m, col, s)
            o = np.argsort(-m)[:2]
            if m[o[0]] >= T and (len(o) < 2 or m[o[0]] - m[o[1]] >= D) and not non(ids[o[0]], F[j]):
                P.append((float(m[o[0]]), j, ids[o[0]]))
    n = 0
    for _, j, i in sorted(P, reverse=True):
        if i not in pris[F[j]['k']]:
            own[j] = i
            pris[F[j]['k']].add(i)
            n += 1
    return n


def naissances(co, r):
    N = {r(k): b['d'] for k, b in (co.get('births') or {}).items() if isinstance(b, dict) and not b.get('d', '0000').startswith('0000')}
    return lambda i, f: i in N and not f['d'].startswith('0000') and f['d'][:10 if f['ok'] else 4] < N[i][:10 if f['ok'] else 4]


def main(A, moteur, r, relance=False):
    """Écrit people.json et tag-visages.json. ia/personnes.json garde l'appartenance calculée de chaque visage."""
    import numpy as np
    co = B.corrections()
    root = racine(co.get('merges') or {})
    non = naissances(co, root)
    ix = {i[4]: i for i in B.lit('index.json')['items']}
    dt, fx = co.get('dates') or {}, co.get('faces') or {}
    nom = 'visages-' + moteur
    F = []
    for k, (g, v) in A.J['visages'].d.items():
        if v and k in ix and g.split('|')[1].startswith(moteur):
            d = dt.get(k)
            for f, b, n, net, l in v:
                F.append(dict(f=f, k=k, b=b, n=n, net=net, l=l, d=str(d) if d else ix[k][1], ok=len(str(d)) == 10 if d else ix[k][2], fige=fx.get(f) == '-' or f in (co.get('unknown') or {})))
    old = B.lit('ia/personnes.json', {})
    was = old.get('f', {}) if old.get('m') == moteur else {}
    X = A.vec(nom, 512 if moteur == 'insightface' else 128).lit([f['l'] for f in F])
    # l'app garde les attributions à la main dans « faces » : elles servent de référence ici, sans être recopiées
    own = [root(fx[f['f']]) if fx.get(f['f'], '-') != '-' else '' if f['fige'] else root(was[f['f']]) if was.get(f['f']) else '' for f in F]
    seuils, lien = SEUILS[moteur]
    n1 = rattache(F, own, X, seuils.get(r['iaSeuil'], seuils['normal']), non)
    libres = [j for j, f in enumerate(F) if not own[j] and not f['fige'] and f['n'] >= .6]
    neufs = 0
    if len(libres) >= MINI and (relance or len(libres) - old.get('libres', 0) >= max(10, len(libres) // 20) or not was):
        ex = {root(i) for i in was.values()} | set(co.get('names') or {})
        for g in par_tranches(X[libres], [F[j]['k'] for j in libres], lien):
            g = [libres[j] for j in g]
            if len({F[j]['k'] for j in g}) < MINI:
                continue
            c = X[g].mean(0)
            i = F[max(g, key=lambda j: float(X[j] @ c))]['f']
            if i in ex:
                continue
            for j in g:
                own[j] = i
            neufs += 1
        rattache(F, own, X, seuils.get(r['iaSeuil'], seuils['normal']), non)
    f2 = {f['f']: o for f, o in zip(F, own) if o and f['f'] not in fx}
    B.ecrit('ia/personnes.json', dict(m=moteur, f=f2, libres=sum(not o for o in own)))
    faces, best, comptes = C.defaultdict(list), {}, C.Counter()
    for f, o in zip(F, own):
        i = f2.get(f['f'], '')
        faces[f['k']].append([f['f'], i, *f['b']])
        if o:
            comptes[o] += 1
    P = [dict(id=i, cover='', years=[], photos=[]) for i, _ in comptes.most_common()]
    B.ecrit('people.json', dict(people=P, faces=faces, hints=rapproche(F, own, X, lien, co), scanned=sum(k in ix for k in A.J['visages'].d)))
    propositions(F, own, X, co, root, non, ix)
    B.dit(len(F), 'visages,', len(P), 'personnes,', n1, 'rattachés,', neufs, 'nouveaux groupes')
    return n1


def rapproche(F, own, X, lien, co):
    """« Est-ce la même personne ? » : groupes proches, sans certitude."""
    import numpy as np
    ids, col, V = references(F, own, X, 1)
    if V is None or len(ids) < 2:
        return []
    ph = C.defaultdict(set)
    for f, o in zip(F, own):
        ph[o].add(f['k'])
    ids, V = ids[:4000], V[:4000]
    S = np.triu(V @ V.T, 1)
    L = []
    for a, b in zip(*np.nonzero(S >= lien - .12)):
        x, y = ids[a], ids[b]
        if len(ph[x] & ph[y]) <= .05 * min(len(ph[x]), len(ph[y])) and ','.join(sorted((x, y))) not in (co.get('rejects') or {}):
            L.append(dict(a=x, b=y, s=round(float(S[a, b]), 3)))
    return sorted(L, key=lambda x: -x['s'])[:300]


def propositions(F, own, X, co, root, non, ix):
    """Croise les tags et la ressemblance : le tag dit qui est là, le visage dit lequel. L'utilisateur valide dans l'app."""
    import numpy as np, re, unicodedata
    norm = lambda s: ' '.join(''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c)).split())
    nm = {}
    for i, v in (co.get('names') or {}).items():
        if v and v != 'Sans nom':
            nm.setdefault(root(i), v)
    tg = B.lit('tags.json', dict(t=[], f={}))
    M, no = co.get('tags') or {}, co.get('tagno') or {}
    par = C.defaultdict(list)
    for i, v in nm.items():
        par[norm(v)].append(i)
        par[re.split(r'[\s-]', norm(v))[0]].append(i)
    ids, col, V = references(F, own, X)
    P = C.defaultdict(list)
    if V is not None and nm:
        at = {i: n for n, i in enumerate(ids)}
        G = C.defaultdict(list)
        for j, f in enumerate(F):
            G[f['k']].append(j)
        for k, J in G.items():
            t = M[k] if k in M else [tg['t'][x] for x in tg['f'].get(k, [])]
            c = {q[0] for x in t for q in [list(dict.fromkeys(par.get(norm(x), [])))] if len(q) == 1} - {own[j] for j in J}
            c = {i for i in c if i in at and not non(i, F[J[0]])}
            libre = [j for j in J if not own[j] and not F[j]['fige']]
            Q = []
            for j in libre if c else ():
                m = np.full(len(ids), -1., np.float32)
                np.maximum.at(m, col, V @ X[j])
                i = max(c, key=lambda i: m[at[i]])
                if m[at[i]] >= (.26 if len(c) == len(libre) == 1 else .36) and f"v|{F[j]['f']}|{i}" not in no:
                    Q.append((float(m[at[i]]), i, F[j]['f']))
            pris = set()
            for s, i, f in sorted(Q, reverse=True):
                if i not in pris:
                    pris.add(i)
                    P[i].append([f, k, round(s * 100), int(s >= .5)])
    B.ecrit('tag-visages.json', dict(p={i: sorted(v, key=lambda x: -x[2]) for i, v in P.items()}, g={}))


def animaux(A):
    """animaux.json : chaque espèce à part. Les groupes nommés dans l'app sont conservés."""
    import numpy as np
    co = B.corrections()
    root, of = racine(co.get('petmerge') or {}), co.get('petof') or {}
    ix = {i[4] for i in B.lit('index.json')['items']}
    F = [dict(f=a[0], k=k, e=a[1], b=a[2], n=a[3], l=a[4]) for k, (_, v) in A.J['animaux'].d.items() if v and k in ix for a in v]
    was = B.lit('ia/animaux-groupes.json', {})
    X = A.vec('animaux', 768).lit([f['l'] for f in F])
    lab = ['' if of.get(f['f']) == '-' else root(of.get(f['f']) or was.get(f['f']) or '') for f in F]
    G = []
    for e in sorted({f['e'] for f in F}):
        I = [j for j, f in enumerate(F) if f['e'] == e and of.get(f['f']) != '-']
        c = C.defaultdict(list)
        for j in I:
            if lab[j]:
                c[lab[j]].append(j)
        ids = sorted(c)
        if ids:
            V = np.stack([X[c[i]].mean(0) / max(1e-6, np.linalg.norm(X[c[i]].mean(0))) for i in ids])
            for j in I:
                if not lab[j]:
                    s = V @ X[j]
                    o = np.argsort(-s)[:2]
                    if s[o[0]] >= .6 and (len(o) < 2 or s[o[0]] - s[o[1]] >= .04):
                        lab[j] = ids[o[0]]
        L = [j for j in I if not lab[j]]
        for g in par_tranches(X[L], [F[j]['k'] for j in L], .55) if len(L) >= MINI else []:
            if len(g) >= MINI:
                g = [L[j] for j in g]
                m = X[g].mean(0)
                i = F[max(g, key=lambda j: float(X[j] @ m) * F[j]['n'])]['f']
                for j in g:
                    lab[j] = i
    B.ecrit('ia/animaux-groupes.json', {f['f']: l for f, l in zip(F, lab) if l and f['f'] not in of})
    out, esp, n, port = C.defaultdict(list), {}, C.Counter(l for l in lab if l), {}
    for f, l in zip(F, lab):
        out[f['k']].append([f['f'], l, f['e'], *f['b']])
        if l:
            esp.setdefault(l, f['e'])
            if l not in port or f['n'] > port[l]['n']:
                port[l] = f
    B.ecrit('animaux.json', dict(g=[[i, esp[i], portrait(port[i])] for i, _ in n.most_common()], f=out))
    B.dit(len(F), 'animaux,', len(n), 'groupes')


def portrait(f):
    """Petite image du plus bel exemplaire, gardée dans ia/portraits."""
    import base64, cv2, os, apercus
    d = B.data() + '/ia/portraits'
    p = f"{d}/{f['f']}.jpg"
    if not os.path.exists(p):
        try:
            q = B.reel(f['k'])
            L = [apercus.ouvre(q)] if B.est_image(q) else apercus.film(q)
        except OSError:
            L = []
        L = [i for i in L if i is not None]
        if not L:
            return ''
        im = L[len(L) // 2]
        h, w = im.shape[:2]
        x0, y0, x1, y1 = (int(z) for z in (f['b'][0] * w, f['b'][1] * h, f['b'][2] * w, f['b'][3] * h))
        c = im[y0:max(y1, y0 + 2), x0:max(x1, x0 + 2)]
        m = os.umask(0o077)
        os.makedirs(d, exist_ok=True)
        k = 160 / min(c.shape[:2])
        c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        cv2.imwrite(p, c[(c.shape[0] - 160) // 2:(c.shape[0] - 160) // 2 + 160, (c.shape[1] - 160) // 2:(c.shape[1] - 160) // 2 + 160])
        os.umask(m)
    return 'data:image/jpeg;base64,' + base64.b64encode(open(p, 'rb').read()).decode()
