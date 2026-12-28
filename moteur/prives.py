"""Photos privées partagées une à une (pretPriv, coupé au départ), par leur propriétaire, avec une personne qui voit déjà toute la photothèque.
   Demandes : « prete » {photo: [comptes]}, dans corrections.json pour le propriétaire du NAS, dans moi.json pour un proche. Rien d'autre ne partage une photo privée.
   Le destinataire reçoit une copie (sans prendre de place sur Btrfs) dans SyPhotos/Partagé avec moi, et la liste prives-recus.json. Il n'obtient aucun droit sur le dossier d'origine.
   Partage arrêté, photo remise en commun ou à la corbeille, accès fermé : la copie est retirée. Ces photos n'entrent jamais dans index.json, ni sur la télévision."""
import os
import base as B, famille, fichiers

DOS, SUIVI = 'Partagé avec moi', 'ia/prives-partages.json'


def actif(co):
    return B.reglages(co)['pretPriv'] == 1


def ouverts(co, cf):
    """Comptes qui voient déjà toute la photothèque, accès réellement ouvert."""
    return [u for u in famille.comptes(cf) if (famille.regle(co, u) or ('',))[0] == 'tout'] if actif(co) and famille.ouvrable(co, cf) else []


def pretables(co, cf, u):
    """À qui ce compte peut partager ses photos privées."""
    U = ouverts(co, cf)
    return [cf['proprietaire']] + [x for x in U if x != u] if u in U else []


def de_qui(k, cf, de):
    """Compte à qui appartient une photo."""
    return k.split('/')[2] if k.startswith('/homes/') else de.get(k) or cf['proprietaire']


def nom(k):
    return k[7:] if k.startswith('/photo/') else k[1:]


def voulu(co, cf):
    """({destinataire: {chemin de la copie: [fiche, fichier d'origine]}}, comptes dont les réponses sont illisibles pour l'instant)"""
    moi, U = cf['proprietaire'], ouverts(co, cf)
    W, bad = {u: {} for u in [moi] + U}, set()
    if not actif(co):
        return W, bad
    de, tr, rv = B.lit('ia/deposants.json', {}), co.get('trash') or {}, co.get('reviews') or {}

    def met(k, L, par, d, ok, s, a):
        o = de_qui(k, cf, de)
        for u in L if isinstance(L, list) else ():
            if isinstance(u, str) and u in W and u != par and o in (par, u):   # chacun ne partage que ses photos, ou montre à quelqu'un la sienne
                q = f'{par}/{nom(k)}'
                if '..' not in q.split('/') and os.path.isfile(a) and not os.path.islink(a):
                    W[u][q] = [[k, nom(k), d, ok, s, par, q], a]
    P = B.lit('ia/privees.json', {})
    I = {i[0]: i for i in B.lit('private.json', dict(items=[]))['items']}
    ix = {i[4]: i for i in B.lit('index.json', dict(items=[]))['items']} if co.get('prete') else {}
    for k, L in (co.get('prete') or {}).items():
        if rv.get(k) != 'private' or k in tr:
            continue
        try:
            a = f"{B.data()}/{fichiers.PRIV}/{P[k]['f']}" if k in P else B.reel(k)
        except FileNotFoundError:
            continue
        i = I.get(k)
        if i:
            met(k, L, moi, i[4], i[5], i[6], a)
        elif k in ix:   # gardée privée sans avoir été signalée
            met(k, L, moi, *ix[k][1:4], a)
    J = B.lit('ia/famille-privees.json', {})
    for v in U:
        h = B.home(v) + '/SyPhotos'
        try:
            m = B.lit('moi.json', {}, h)
        except (OSError, ValueError):
            bad.add(v)
            continue
        ask, pr = (m.get('prete'), m.get('priv')) if isinstance(m, dict) else (None, None)
        if not isinstance(ask, dict) or not isinstance(pr, dict):
            continue
        for k, L in list(ask.items())[:20000]:
            e = J.get(k)
            if e and e['u'] == v and pr.get(k) and k not in tr:
                met(k, L, v, e['d'], e['ok'], e['s'], f"{h}/{fichiers.PRIV}/{e['f']}")
    return W, bad


def main(cf):
    co = B.corrections()
    S = B.lit(SUIVI, {})
    if not S and not actif(co):
        return
    W, bad = voulu(co, cf)
    plus = moins = 0
    for u in [cf['proprietaire']] + famille.comptes(cf):
        w, vieux = W.get(u, {}), S.get(u, {})
        if u in W:
            for q, e in vieux.items():   # réponse en cours d'écriture chez celui qui partage : rien ne change pour ses photos
                if e[5] in bad:
                    w.setdefault(q, [e, None])
        if not w and not vieux:
            continue
        h = B.home(u) + '/SyPhotos'
        base = f'{h}/{DOS}'
        if os.path.islink(h) or os.path.islink(base) or not os.path.isdir(h):
            continue
        for q in [q for q in vieux if q not in w]:   # seulement ce que ce programme a posé
            p = f'{base}/{q}'
            if os.path.lexists(p):
                os.unlink(p)
                moins += 1
            fichiers.sans_apercu(p)
        S[u] = {**{q: e for q, e in vieux.items() if q in w}, **{q: x[0] for q, x in w.items()}}
        B.ecrit(SUIVI, S)   # la trace d'abord : aucune copie ne peut être oubliée
        L = []
        for q, (e, a) in w.items():
            p = f'{base}/{q}'
            if a:
                s = os.stat(a)
                if os.path.lexists(p) and (os.path.getsize(p), os.stat(p).st_mtime_ns) != (s.st_size, s.st_mtime_ns):
                    os.unlink(p)
                if not os.path.lexists(p):
                    os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
                    B.clone(a, p)
                    plus += 1
            if os.path.isfile(p):
                L.append(e)
        x = dict(l=sorted(L, key=lambda e: e[2], reverse=True))
        try:
            pareil = B.lit('prives-recus.json', None, h) == x
        except ValueError:
            pareil = False
        if L and not pareil:
            B.ecrit('prives-recus.json', x, h)
        elif not L and os.path.exists(h + '/prives-recus.json'):
            os.unlink(h + '/prives-recus.json')
        if not S[u]:
            del S[u]
            B.ecrit(SUIVI, S)
        for d, _, _ in os.walk(base, topdown=False):   # dossiers vides
            if os.path.basename(d) != '@eaDir' and set(os.listdir(d)) <= {'@eaDir'}:
                try:
                    os.rmdir(d)
                except OSError:
                    pass
    if plus or moins:
        B.dit(f'photos privées partagées : {plus} posées, {moins} retirées')
