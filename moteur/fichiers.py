"""Seul module qui agit sur les photos de l'utilisateur. Chaque action est coupée au départ et s'active dans les réglages :
   importTel (copier les photos des téléphones), videPerso (retirer du dossier du téléphone ce qui est copié et vérifié),
   rangePrive (sortir les photos privées du dossier commun), inscrAuto (écrire tags et dates dans les JPEG, original gardé)."""
import collections as C, filecmp, hashlib, os, re, shutil, struct, time
import base as B, lecture

PRIV, ORIG = 'Photos privées', 'Originaux'
DEPOT = 'A trier'   # déposé à la main dans Photos/A trier : attend une réponse dans l'app


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def sans_apercu(p):
    """Retire l'aperçu DSM d'un fichier qui vient de partir : il ne doit rien laisser voir."""
    shutil.rmtree(f'{os.path.dirname(p)}/@eaDir/{os.path.basename(p)}', ignore_errors=True)


def entier(q):
    """Le fichier est-il arrivé en entier ? True ou False d'après sa structure ; None si le format ne permet pas de le dire."""
    e = B.ext(q)
    try:
        n = os.path.getsize(q)
        with open(q, 'rb') as f:
            if e in ('.jpg', '.jpeg'):
                f.seek(max(0, n - 2))
                return True if f.read(2) == b'\xff\xd9' else None   # certains appareils ajoutent des données après la fin
            if e not in ('.mov', '.mp4', '.m4v', '.heic', '.heif'):
                return None
            o, T = 0, set()
            while o < n:   # blocs successifs : le dernier doit finir exactement avec le fichier
                f.seek(o)
                h = f.read(16)
                if len(h) < 8:
                    return False
                z, t = struct.unpack('>I4s', h[:8])
                if z == 1:
                    if len(h) < 16:
                        return False
                    z = struct.unpack('>Q', h[8:])[0]
                if z < 8:
                    return None
                T.add(t)
                o += z
            return o == n and bool(T & {b'moov', b'meta'})
    except OSError:
        return False


def mures(X):
    """{fichier: heure d'arrivée} -> ceux qu'on peut copier : une minute après leur arrivée s'ils sont entiers et si rien n'arrive plus dans leur dossier, sinon cinq minutes.
    La photo et le clip d'une Live Photo partent ensemble : séparés, ils n'auraient plus le même nom."""
    t, der, G = time.time(), {}, C.defaultdict(list)
    for q, a in X.items():
        d = os.path.dirname(q)
        der[d] = max(der.get(d, 0), a)
        G[B.tronc(q)].append(q)

    def ok(q):
        a = t - X[q]
        return a > 300 or a > 60 and t - der[os.path.dirname(q)] > 20 and entier(q) is True
    return {q for g in G.values() if all(map(ok, g)) for q in g}


def arrivees(cf, r, co, age=None):
    """Fichiers à copier dans la photothèque : envois des téléphones, et dépôts manuels dont la réponse est « Pour tous ».
    {clé: (chemin, taille, date, chemin réel)}. age : secondes depuis le dernier changement, pour ne pas prendre un envoi en cours."""
    im, L, tel = B.lit('ia/importes.json', {}), {}, {}
    rv = co.get('reviews') or {}
    for u in dict.fromkeys([cf['proprietaire'], *cf['comptes'], *(co.get('partage') or {})]):
        if '/' in u or u[0] == '.':
            continue
        for sous, actif in (('MobileBackup', r['importTel'] and u in cf['comptes']), (DEPOT, 1)):
            d = f'/homes/{u}/Photos/{sous}'
            try:
                x0 = B.reel(d)
            except FileNotFoundError:
                continue
            if not actif or not os.path.isdir(x0):
                continue
            for x, ds, fs in os.walk(x0):
                ds[:] = [y for y in ds if y[0] not in '@#.']
                for f in fs:
                    k = d + x[len(x0):] + '/' + f
                    if f[0] == '.' or B.ext(f) not in B.IMG | B.VID or rv.get(k) == 'private' or sous == DEPOT and rv.get(k) != 'ok':
                        continue
                    try:
                        s = os.stat(x + '/' + f)
                        k.encode('utf8')
                    except (OSError, UnicodeEncodeError):
                        continue
                    a = max(s.st_mtime, s.st_ctime)
                    if not s.st_size or k in im and im[k][0] == B.sig(s):
                        continue
                    if age is None and sous != DEPOT and not B.RACINE:
                        tel[x + '/' + f] = a
                    elif time.time() - a <= (age if age is not None else 0 if B.RACINE else 20):
                        continue
                    L[k] = (k.split('/', 4)[4], s.st_size, s.st_mtime_ns, x + '/' + f)
    pr = mures(tel)
    return {k: x for k, x in L.items() if x[3] not in tel or x[3] in pr}


def importe(L, photo, retenue):
    """Copie les arrivées dans /photo/année/année-mois, sans jamais écraser. retenue(clé) : à vérifier d'abord. Renvoie le nombre de fichiers copiés."""
    im, de = B.lit('ia/importes.json', {}), B.lit('ia/deposants.json', {})
    try:
        base = B.reel('/photo')
    except FileNotFoundError:
        return 0
    G, tailles, n, MD = C.defaultdict(list), C.defaultdict(list), 0, {}
    for k, x in photo.items():
        tailles[x[1]].append((k, x[3]))
    for k, x in L.items():
        G[B.tronc(k)].append((k, x))
    connus = {v[1]: v[2] for v in im.values()}

    def somme(p):
        if p not in MD:
            MD[p] = md5(p)
        return MD[p]
    for g in G.values():
        if any(retenue(k) for k, _ in g):   # une Live Photo et son clip attendent ensemble
            continue
        reste = []
        for k, x in g:
            h = somme(x[3])
            jum = next((c for c, p in tailles[x[1]] if os.path.isfile(p) and somme(p) == h), None) or (connus.get(h) if k in im else None)
            if jum:   # déjà dans la photothèque, ou renvoyée à l'identique par le téléphone
                im[k] = [B.sig(os.stat(x[3])), h, jum]
            else:
                reste.append((k, x, h))
        if not reste:
            continue
        k, x, _ = min(reste, key=lambda z: not B.est_image(z[0]))
        s = os.stat(x[3])
        d, _ = lecture.date(x[0], s.st_mtime_ns, lecture.fiche(x[3], s))
        d = 'Sans date' if d.startswith('0000') else d[:4] if d[5:7] == '00' else f'{d[:4]}/{d[:7]}'
        os.makedirs(f'{base}/{d}', exist_ok=True)
        c = 1
        nom = lambda z: (lambda b, e: b + (f' ({c})' if c > 1 else '') + e)(*os.path.splitext(os.path.basename(z)))
        while any(os.path.lexists(f'{base}/{d}/{nom(z[0])}') for z in reste):
            c += 1
        for k, x, h in reste:
            q = f'{base}/{d}/{nom(k)}'
            B.clone(x[3], q)
            if md5(q) != h:
                os.unlink(q)
                raise OSError('copie différente de l’original')
            im[k] = [B.sig(os.stat(x[3])), h, f'/photo/{d}/{nom(k)}']
            connus[h] = im[k][2]
            de[connus[h]] = k.split('/')[2]   # seulement ce qui vient d'être copié : une photo déjà là ne change pas de propriétaire
            n += 1
        if n % 50 < len(reste):
            B.ecrit('ia/deposants.json', de)
            B.ecrit('ia/importes.json', im)
    B.ecrit('ia/deposants.json', de)
    B.ecrit('ia/importes.json', im)
    if n:
        B.dit(n, 'fichiers copiés dans la photothèque')
    return n


def vide():
    """Retire du dossier du téléphone les fichiers dont la copie est relue et identique, octet par octet."""
    n = 0
    for k, (g, h, dest) in B.lit('ia/importes.json', {}).items():
        try:
            p, q = B.reel(k), B.reel(dest)
            if not os.path.isfile(p) or B.sig(os.stat(p)) != g or not os.path.isfile(q) or os.path.samefile(p, q) or time.time() - os.stat(q).st_ctime < (0 if B.RACINE else 600) or not filecmp.cmp(p, q, False):
                continue
            os.unlink(p)
            sans_apercu(p)
            n += 1
        except OSError:
            continue
    if n:
        B.dit(n, 'fichiers retirés des dossiers des téléphones, copie vérifiée')
    return n


def prives(L, co, actif):
    """Range les photos privées dans SyPhotos/Photos privées, hors du dossier commun, et remet celles qui ne le sont plus. Renvoie {clé: fiche}."""
    P, rv, D = B.lit('ia/privees.json', {}), co.get('reviews') or {}, B.data()
    ix = {i[4]: i for i in B.lit('index.json', {}).get('items', [])}
    ch = 0
    for k, e in list(P.items()):
        if rv.get(e.get('de', k)) == 'private':
            continue
        a, b = f"{D}/{PRIV}/{e['f']}", B.reel(k)
        if os.path.isfile(a) and not os.path.lexists(b):
            B.deplace(a, b)
        if not os.path.isfile(a):
            del P[k]
            ch = 1
    if actif:
        par = C.defaultdict(list)
        for k in L:
            par[B.tronc(k)].append(k)
        for k0 in [k for k, v in rv.items() if v == 'private' and k in L]:
            for k in par[B.tronc(k0)]:   # le clip d'une Live Photo suit sa photo
                if k in P or k not in ix or (k != k0 and rv.get(k) == 'ok'):
                    continue
                m = os.umask(0o077)
                try:
                    os.makedirs(D + '/' + PRIV, exist_ok=True)
                    f = os.path.dirname(L[k][0])
                    os.makedirs(f'{D}/{PRIV}/{f}', exist_ok=True)
                    f = (f + '/' if f else '') + B.libre(f'{D}/{PRIV}/{f}', os.path.basename(k))
                    P[k] = dict(p=L[k][0], d=ix[k][1], ok=ix[k][2], s=ix[k][3], f=f, ou=f'/home/SyPhotos/{PRIV}/{f}', de=k0)
                    B.ecrit('ia/privees.json', P)   # la trace d'abord, le déplacement ensuite
                    B.deplace(L[k][3], f'{D}/{PRIV}/{f}')
                    sans_apercu(L[k][3])
                    del L[k]
                    ch = 1
                finally:
                    os.umask(m)
    if ch:
        B.ecrit('ia/privees.json', P)
    return P, ch


# --- Tags et dates écrits dans les JPEG (XMP). Python pur ; l'image n'est jamais recompressée.
XMP = b'http://ns.adobe.com/xap/1.0/\0'


def blocs(b):
    """[(marqueur, début, fin)] jusqu'au début de l'image."""
    if b[:2] != b'\xff\xd8':
        raise ValueError('pas un JPEG')
    i, L = 2, []
    while b[i] == 0xff and b[i + 1] != 0xda:
        n = 2 + int.from_bytes(b[i + 2:i + 4], 'big')
        L.append((b[i + 1], i, i + n))
        i += n
    if b[i] != 0xff:
        raise ValueError('JPEG inhabituel')
    return L, i


def xmp(b, tags, date):
    """Nouveau contenu du fichier. Toutes les autres informations déjà présentes sont conservées telles quelles."""
    from xml.sax.saxutils import escape
    import xml.etree.ElementTree as E
    L, _ = blocs(b)
    X = next(((a, z) for m, a, z in L if m == 0xe1 and b[a + 4:a + 4 + len(XMP)] == XMP), None)
    x = b[X[0] + 4 + len(XMP):X[1]].decode('utf8') if X else '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>\n<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"></rdf:RDF></x:xmpmeta>\n<?xpacket end="w"?>'
    if '</rdf:RDF>' not in x:
        x = re.sub(r'<rdf:RDF([^>]*)/>', r'<rdf:RDF\1></rdf:RDF>', x)
    neuf = ''
    if tags is not None:
        x = re.sub(r'<dc:subject>.*?</dc:subject>|<dc:subject\s*/>', '', x, flags=re.S)
        if tags:
            neuf += '<dc:subject><rdf:Bag>' + ''.join('<rdf:li>' + escape(t) + '</rdf:li>' for t in tags) + '</rdf:Bag></dc:subject>'
    if date:
        x = re.sub(r'<photoshop:DateCreated>.*?</photoshop:DateCreated>|\s+photoshop:DateCreated="[^"]*"', '', x, flags=re.S)
        neuf += '<photoshop:DateCreated>' + date + '</photoshop:DateCreated>'
    if neuf:
        i = x.rindex('</rdf:RDF>')
        x = x[:i] + '<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/">' + neuf + '</rdf:Description>' + x[i:]
    E.fromstring(re.sub(r'<\?xpacket.*?\?>', '', x, flags=re.S).strip('\0 \n\r\t\ufeff'))   # refuse d'écrire un bloc mal formé
    s = XMP + x.encode('utf8')
    if len(s) > 65533:
        raise ValueError('trop d’informations pour un seul bloc')
    s = b'\xff\xe1' + (len(s) + 2).to_bytes(2, 'big') + s
    if X:
        return b[:X[0]] + s + b[X[1]:]
    i = 2
    for m, a, z in L:   # après JFIF et EXIF
        if m == 0xe0 or m == 0xe1:
            i = z
        else:
            break
    return b[:i] + s + b[i:]


def sauf_xmp(b):
    L, i = blocs(b)
    return [b[a:z] for m, a, z in L if not (m == 0xe1 and b[a + 4:a + 4 + len(XMP)] == XMP)], b[i:]


def inscrit(L, co, limite=300):
    """Écrit les tags et les dates changés dans l'app. L'original exact est gardé dans SyPhotos/Originaux : tout peut être remis comme avant."""
    J, D, n, refus = B.lit('ia/inscrits.json', {}), B.data(), 0, 0
    for k in sorted(set(co.get('tags') or {}) | set(co.get('dates') or {})):
        x = L.get(k)
        if not x or B.ext(k) not in ('.jpg', '.jpeg') or n >= limite:
            continue
        t, d = (co.get('tags') or {}).get(k), (co.get('dates') or {}).get(k)
        t = [str(y) for y in t] if isinstance(t, list) else None
        d = d if isinstance(d, str) and re.fullmatch(r'\d{4}(-\d\d(-\d\d)?)?', d) else None
        g = hashlib.sha1(repr((t, d)).encode()).hexdigest()[:12]
        if (J.get(k) or {}).get('g') == g or t is None and not d:
            continue
        p, h = x[3], hashlib.sha1(k.encode()).hexdigest()
        o, tmp = f'{D}/{ORIG}/{h[:2]}/{h}.jpg', p + '.syphotos-partiel'
        try:
            s = os.stat(p)
            b = open(p, 'rb').read()
            c = xmp(b, t, d)
            if sauf_xmp(b) != sauf_xmp(c) or t is not None and set(lecture.mots(c[:lecture.TETE])) != set(y.strip() for y in t if y.strip()):
                raise ValueError('contrôle après écriture')
            if not os.path.exists(o):
                m = os.umask(0o077)
                os.makedirs(os.path.dirname(o), exist_ok=True)
                B.clone(p, o)
                os.umask(m)
            with open(tmp, 'xb') as f:
                f.write(c)
                f.flush()
                os.fsync(f.fileno())
            shutil.copymode(p, tmp)
            os.utime(tmp, ns=(s.st_atime_ns, s.st_mtime_ns))
            if B.sig(os.stat(p)) != B.sig(s):
                raise ValueError('modifié entre-temps')
            os.replace(tmp, p)
            droits(p)
            J[k] = dict(g=g, o=f'{h[:2]}/{h}.jpg')
            n += 1
        except (OSError, ValueError, IndexError, SyntaxError) as e:   # SyntaxError : XML illisible
            J[k] = {**J.get(k, {}), 'g': g, 'non': str(e)[:80] or type(e).__name__}
            refus += 1
        finally:
            if os.path.lexists(tmp):
                os.unlink(tmp)
    if n or refus:
        B.ecrit('ia/inscrits.json', J)
        B.dit('tags et dates :', n, 'fichiers écrits,', refus, 'laissés intacts')
    return n, refus


def remet():
    """« Tout remettre comme avant » : chaque fichier inscrit reprend son original exact."""
    J, D, n = B.lit('ia/inscrits.json', {}), B.data(), 0
    for k, e in list(J.items()):
        if e.get('o'):
            try:
                p, o = B.reel(k), f"{D}/{ORIG}/{e['o']}"
                if os.path.isfile(p) and os.path.isfile(o):
                    t = p + '.syphotos-retour'
                    B.clone(o, t)
                    shutil.copymode(p, t)
                    os.replace(t, p)
                    droits(p)
                    os.unlink(o)
                    n += 1
            except OSError:
                continue
        del J[k]
    B.ecrit('ia/inscrits.json', J)
    B.dit(n, 'fichiers remis comme avant')
    return n


def droits(p):
    """Le fichier réécrit reprend les droits de son dossier."""
    import subprocess
    if os.path.exists('/usr/syno/bin/synoacltool'):
        subprocess.run(['/usr/syno/bin/synoacltool', '-enforce-inherit', p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
