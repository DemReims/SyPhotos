"""Partage par lien, pour quelqu'un sans compte sur le NAS. Rien ne sort tant que le propriétaire n'a pas activé « lienPub » et créé un lien (« liens » de corrections.json).
   Pour chaque lien actif : des copies refaites (sans lieu, date ni appareil), chiffrées, posées dans PUB/<identifiant>, seul dossier que lit le petit serveur isolé (partage/serveur.py).
   Jamais dans un lien : photo privée, à vérifier, cachée à un proche, à la corbeille, ni d'un espace personnel. Une photo qui le devient quitte le lien aussitôt.
   Fin de la durée, arrêt ou réglage coupé : tout le dossier du lien est effacé. ia/liens-suivi.json : ce qui est posé ; ia/liens-etat.json : ce que lit l'app."""
import base64, fcntl, hashlib, json, os, re, shutil, stat, struct, subprocess as S, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
import apercus, famille, films

PUB = os.environ.get('SYPHOTOS_LIENS') or os.path.realpath('/var/packages/SyPhotos/var') + '/liens'
PORT = int(os.environ.get('SYPHOTOS_PORT') or 28791)
PY = '/usr/bin/python3'
ID = re.compile(r'[A-Za-z0-9_-]{22}')
JOURS, MAXP, MAXV, LONG, LIBRE = 90, 1000, 300 << 20, 300, 5e9   # durée d'un lien, éléments, taille et secondes d'une vidéo à convertir, place toujours laissée
SUIVI, ETAT = 'ia/liens-suivi.json', 'ia/liens-etat.json'


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def actifs(co, t=None):
    """{identifiant: demande} des liens à servir. Tout ce qui est mal formé est ignoré : mieux vaut un lien absent qu'un lien ouvert par erreur."""
    t, A = t or time.time(), {}
    if B.reglages(co)['lienPub'] != 1:
        return A
    for i, l in (co.get('liens') or {}).items():
        try:
            if ID.fullmatch(i) and isinstance(l, dict) and not l.get('off') and l['m'] in ('ap', 'ph') and l['t'] / 1000 <= t + 600 and t < l['f'] / 1000 <= l['t'] / 1000 + JOURS * 86400 + 60 \
                    and len(base64.b64decode(l['k'])) == 32 and isinstance(l.get('p'), dict) and l['p'] and (l['m'] == 'ap' or isinstance(l.get('cle'), dict)):
                A[i] = l
        except (KeyError, TypeError, ValueError):
            pass
    return A


def ecrit(f, d):
    with open(f + '.tmp', 'wb') as g:
        g.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode())
    os.chmod(f + '.tmp', 0o644)
    os.replace(f + '.tmp', f)


def demandes(i):
    """Appareils qui demandent l'accès. Écrit par le serveur ouvert sur Internet, donc relu avec méfiance."""
    d, L = f'{PUB}/{i}/d', []
    try:
        F = sorted(os.listdir(d))[:40]
    except OSError:
        return L
    for f in F:
        if not re.fullmatch(r'[A-Za-z0-9_-]{22}\.json', f):
            continue
        try:
            h = os.open(f'{d}/{f}', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with open(h, 'rb') as g:
                s = os.fstat(h)
                if not stat.S_ISREG(s.st_mode) or s.st_size > 2000:
                    continue
                x = json.loads(g.read(2001))
            k = base64.urlsafe_b64decode(x['pk'] + '==')
            if len(k) != 65 or k[0] != 4 or b64(hashlib.sha256(k).digest())[:22] != f[:22]:
                continue
            L.append(dict(r=f[:22], pk=b64(k), nom=re.sub(r'[^\w \'’.-]', '', str(x.get('nom', '')))[:30].strip(), app=re.sub(r'[^\w ]', '', str(x.get('app', '')))[:20], t=int(s.st_mtime * 1000)))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return L


def icc(p):
    """Profil de couleurs de l'original, seul morceau gardé : sans lui, les couleurs d'un iPhone sont fades."""
    with open(p, 'rb') as f:
        b = f.read(1 << 20)
    L = []
    if b[:2] == b'\xff\xd8':
        o = 2
        while o + 4 <= len(b) and b[o] == 255 and b[o + 1] not in (0xda, 0xd9):
            n = struct.unpack('>H', b[o + 2:o + 4])[0]
            if b[o + 1] == 0xe2 and b[o + 4:o + 16] == b'ICC_PROFILE\0':
                L.append(b[o:o + 2 + n])
            o += 2 + n
    else:
        o = b.find(b'colrprof')
        if o > 4:
            n = struct.unpack('>I', b[o - 4:o])[0] - 12
            c = b[o + 8:o + 8 + n]
            if 128 < n < 65000 and len(c) == n:
                L.append(b'\xff\xe2' + struct.pack('>H', n + 16) + b'ICC_PROFILE\0\1\1' + c)
    return b''.join(L)


def jpeg(im, cote, q, prof):
    import cv2
    h, w = im.shape[:2]
    r = min(1, cote / max(h, w)) if cote else 1
    if r < 1:
        im = cv2.resize(im, (max(1, round(w * r)), max(1, round(h * r))), interpolation=cv2.INTER_AREA)
    ok, j = cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, q])
    if not ok:
        raise ValueError('illisible')
    j = j.tobytes()
    return j[:2] + prof + j[2:], im.shape[1], im.shape[0]


def pleine(p):
    """L'image entière, redressée. À défaut, l'aperçu de DSM."""
    import cv2
    im = None
    if B.ext(p) in ('.heic', '.heif'):
        try:
            im = apercus.heic(p)
        except (ValueError, KeyError, IndexError, TypeError, struct.error, cv2.error):
            pass
    if im is None:
        im = cv2.imread(p)
    if im is None and apercus.vignette(p):
        im = cv2.imread(apercus.vignette(p))
    if im is None:
        raise ValueError('illisible')
    return im


def prepare(k, T, orig):
    """Copies refaites à neuf dans T : g (vignette) et v (photo ou vidéo). Rend [largeur, hauteur, 1 si vidéo, octets]."""
    import cv2
    src = B.reel(k)
    if B.est_image(k):
        im, prof, vid = pleine(src), icc(src), 0
        g = jpeg(im, 640, 80, prof)[0]
        v, w, h = jpeg(im, 0 if orig else 2048, 93 if orig else 86, prof)
        with open(T + '/v', 'wb') as f:
            f.write(v)
    else:
        if not films.outil():
            raise ValueError('outil')
        a = f'{B.data()}/films-tv/{films.nom(k)}.mp4'
        a, vid = a if os.path.isfile(a) else src, 1
        m = films.lit(a)
        if not m:
            raise ValueError('illisible')
        if os.path.getsize(a) > MAXV or m['d'] > 3600:
            raise ValueError('longue')
        if m['codec'] == 'h264':
            son = ['-c:a', 'copy'] if m['son'] in ('aac', 'mp3') else ['-c:a', 'libmp3lame', '-b:a', '128k', '-ar', '44100']
            if S.run([films.outil(), '-v', 'error', '-y', '-i', a, '-map', '0:v:0', '-map', '0:a:0?', '-dn', '-sn', '-map_metadata', '-1', '-map_chapters', '-1', '-c:v', 'copy', *son, '-movflags', '+faststart', '-f', 'mp4', T + '/v'],
                     stdin=S.DEVNULL, stderr=S.DEVNULL, timeout=900).returncode:
                raise ValueError('conversion')
        elif m['d'] > LONG:
            raise ValueError('longue')
        elif not films.convertit(a, T + '/v', m):
            raise ValueError('conversion')
        c = cv2.VideoCapture(T + '/v')
        c.set(cv2.CAP_PROP_POS_MSEC, min(1000, m['d'] * 300))
        ok, im = c.read()
        c.release()
        if not ok:
            raise ValueError('illisible')
        g, w, h = jpeg(im, 640, 80, b'')
        if os.path.getsize(T + '/v') > MAXV:
            raise ValueError('longue')
    with open(T + '/g', 'wb') as f:
        f.write(g)
    return [w, h, vid, os.path.getsize(T + '/v')]


def chiffre(cle, F):
    r = S.run([PY, '-I', '-B', B.ICI + '/chiffre.py'], input=json.dumps(dict(k=cle, f=F)), stdout=S.PIPE, stderr=S.PIPE, encoding='utf8')
    if r.returncode or r.stdout.count('ok') != len(F):
        raise RuntimeError('chiffrement refusé : ' + r.stderr[-200:])


def chiffrable():
    try:
        return S.run([PY, '-I', '-c', 'import cryptography.hazmat.primitives.ciphers.aead'], stdin=S.DEVNULL, stdout=S.DEVNULL, stderr=S.DEVNULL, timeout=60).returncode == 0
    except (OSError, S.SubprocessError):
        return False


def montrables(co, cf):
    """Photos qu'un inconnu peut voir au plus : ce que verrait un proche à qui tout est ouvert, moins ce qui est caché à quelqu'un et les espaces personnels."""
    if not B.lit('index.json'):
        return set()
    mal = famille.interdites(co, cf) | {k for k, v in (co.get('cache') or {}).items() if v}
    st = {B.tronc(k) for k in mal if B.est_image(k)}
    return {i[4] for i in famille.visibles(co, cf, '', 'tout', None) if i[4] not in mal and not i[4].startswith('/homes/') and (B.est_image(i[4]) or B.tronc(i[4]) not in st)}


def efface(i):
    if ID.fullmatch(i) and os.path.isdir(f'{PUB}/{i}') and not os.path.islink(f'{PUB}/{i}'):
        shutil.rmtree(f'{PUB}/{i}', ignore_errors=True)


def a_moi(d):
    """Le dossier d'un lien doit être un vrai dossier de ce compte : jamais un lien posé par un autre programme."""
    s = os.lstat(d)
    return stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid()


def ouvre(cf, oui):
    """Autorise ou arrête l'écoute du serveur ; vrai si la demande vient de changer. La liste sert à son contrôle : s'il peut lire un seul de ces dossiers, il refuse d'écouter."""
    f = PUB + '/actif.json'
    if not oui:
        if os.path.exists(f):
            os.unlink(f)
        return False
    p = sorted({'/' + d.split('/')[1] for d in cf['dossiers']})
    d = dict(p=[x for x in (B.partage(n[1:]) for n in p) if x] + [B.data(), B.data() + '/corrections.json', os.path.dirname(B.data()) + '/Photos'])
    try:
        with open(f, encoding='utf8') as g:
            if json.load(g) == d:
                return False
    except (OSError, ValueError):
        pass
    ecrit(f, d)
    return True


def repond():
    """'' si le serveur répond, sinon ce qui l'en empêche."""
    import http.client
    try:
        with open(PUB + '/refus.txt', encoding='utf8') as f:
            r = f.read(20).strip()
            if r:
                return r
    except OSError:
        pass
    try:
        c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=4)
        c.request('GET', '/a/ok')
        return '' if b'syphotos' in c.getresponse().read(100) else 'port'
    except (OSError, http.client.HTTPException):
        return 'serveur'


def accords(i, l):
    """Porte les réponses du propriétaire jusqu'à la page : clé chiffrée pour un seul appareil, ou refus."""
    d = f'{PUB}/{i}'
    ok, non = (x if isinstance(x, dict) else {} for x in (l.get('ok'), l.get('non')))
    for r, x in [*ok.items(), *non.items()]:
        if not ID.fullmatch(r):
            continue
        c = dict(e=str(x['e'])[:200], c=str(x['c'])[:200]) if r in ok and isinstance(x, dict) and x.get('e') and x.get('c') else dict(non=1)
        f = f'{d}/r/{r}.json'
        try:
            with open(f, encoding='utf8') as g:
                pareil = json.load(g) == c
        except (OSError, ValueError):
            pareil = False
        if not pareil:
            ecrit(f, c)
        if os.path.lexists(f'{d}/d/{r}.json'):
            os.unlink(f'{d}/d/{r}.json')
    for f in os.listdir(d + '/r'):   # autorisation retirée
        if f[:-5] not in ok and f[:-5] not in non:
            os.unlink(f'{d}/r/{f}')


def manifeste(i, l, u, W):
    d, L = f'{PUB}/{i}', [[u['f'][k]['n'], *u['f'][k]['i']] for k in W if u['f'].get(k, {}).get('n')]
    with tempfile.TemporaryDirectory(dir=B.data() + '/ia', prefix='lien-') as T:
        with open(T + '/m', 'w', encoding='utf8') as f:
            json.dump(dict(t=str(l.get('n', ''))[:60], l=L), f, ensure_ascii=False)
        chiffre(l['k'], [[T + '/m', d + '/m', 'm']])
    ecrit(d + '/i.json', dict(v=1, m=l['m'], de=str(l.get('de') or 'Quelqu’un')[:30], f=l['f'], **(dict(cle={k: str(l['cle'][k])[:200] for k in ('s', 'v', 'c')}) if l['m'] == 'ph' else {})))


def main(cf=None):
    cf = cf or B.config()
    if not cf:
        return
    v = open(B.data() + '/ia/verrou-liens', 'w')
    try:
        fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return
    try:
        passe(cf)
    finally:
        v.close()


def passe(cf):
    co = B.corrections()
    r, A, U, E = B.reglages(co), actifs(co), B.lit(SUIVI, {}), {}
    la = os.path.isdir(PUB)
    restes = [i for i in os.listdir(PUB) if ID.fullmatch(i) and i not in A] if la else []

    def dit(souci='', **k):
        B.ecrit(ETAT, dict(l=E, souci=souci, maj=int(time.time() * 1000), **k))
    for i in {*restes, *(i for i in U if i not in A)}:   # y compris le reste d'un passage interrompu
        efface(i)
        if U.pop(i, None):
            B.ecrit(SUIVI, U)
    neuf = la and ouvre(cf, r['lienPub'] == 1)
    if r['lienPub'] != 1:
        if os.path.exists(f'{B.data()}/{ETAT}'):
            dit()
        return
    if not la:
        return dit('serveur')
    souci = 'outils' if not B.outil() else 'chiffre' if not chiffrable() else ''
    ecoute = repond()
    for _ in range(6 if neuf else 0):   # le serveur relit la demande toutes les cinq secondes
        if not ecoute:
            break
        time.sleep(2)
        ecoute = repond()
    if not A or souci:
        return dit(souci or ecoute)
    pret, OK = famille.pret(cf, r), montrables(co, cf)

    def etat():
        for i, l in A.items():
            u, x = U.get(i, {}), E.setdefault(i, {})
            f, n = u.get('f', {}), [k for k in l['p'] if k in OK][:MAXP]
            faux = [f[k]['x'] for k in n if f.get(k, {}).get('x')]
            x.update(total=len(n), hors=len(l['p']) - len(n), fait=sum(k in f and not f[k].get('x') for k in n), rate=len(faux), longue=faux.count('longue'), outil=faux.count('outil'), pret=int(os.path.exists(f'{PUB}/{i}/i.json')),
                     dem=[d for d in demandes(i) if d['r'] not in (l.get('ok') or {}) and d['r'] not in (l.get('non') or {})] if l['m'] == 'ap' else [])
        dit(ecoute, **({} if pret else dict(attend=1)))
    for i, l in list(A.items()):
        d = f'{PUB}/{i}'
        U.setdefault(i, dict(f={}, s=0))
        for x in ('', '/r', '/d'):
            if not os.path.lexists(d + x):
                os.mkdir(d + x)
            if not a_moi(d + x):
                raise OSError('dossier de lien suspect')
            os.chmod(d + x, 0o777 if x == '/d' else 0o755)
        accords(i, l)
    B.ecrit(SUIVI, U)
    etat()
    vu = time.time()
    for i, l in sorted(A.items(), key=lambda x: -x[1]['t']):
        if i not in A:
            continue
        d, u, ch = f'{PUB}/{i}', U[i], 0
        W = [k for k in l['p'] if k in OK][:MAXP]
        for k in [k for k in u['f'] if k not in W]:   # retirée du lien, jetée, devenue privée ou cachée
            n, ch = u['f'].pop(k).get('n'), 1
            for x in ('v', 'g'):
                if n and os.path.exists(f'{d}/{x}{n}'):
                    os.unlink(f'{d}/{x}{n}')
        if not pret:   # contrôle des photos intimes en cours : rien de nouveau ne sort
            W = [k for k in W if k in u['f']]
        if ch:
            manifeste(i, l, u, W)
            B.ecrit(SUIVI, U)
        for k in W:
            if k in u['f'] and not (u['f'][k].get('x') == 'outil' and films.outil()):
                continue
            s = os.statvfs(PUB)
            if s.f_bavail * s.f_frsize < LIBRE and not B.RACINE:
                ecoute = ecoute or 'place'
                break
            u['s'] += 1
            n = u['s']
            with tempfile.TemporaryDirectory(dir=B.data() + '/ia', prefix='lien-') as T:   # lisible par ce seul compte, effacé aussitôt
                try:
                    x = prepare(k, T, l.get('q'))
                    chiffre(l['k'], [[T + '/g', f'{d}/g{n}', f'g{n}'], [T + '/v', f'{d}/v{n}', f'v{n}']])
                    u['f'][k] = dict(n=n, i=x)
                except (ValueError, KeyError, OSError, S.SubprocessError) as e:
                    u['f'][k] = dict(x=str(e) if str(e) in ('longue', 'illisible', 'outil') else 'conversion')
            ch = 1
            B.ecrit(SUIVI, U)
            if time.time() - vu > 5:   # pendant une longue préparation, les accords et les arrêts passent quand même
                vu, Z = time.time(), actifs(B.corrections())
                for j in list(A):
                    if j not in Z:
                        efface(j)
                        U.pop(j, None)
                        A.pop(j)
                        E.pop(j, None)
                    else:
                        A[j] = Z[j]
                        accords(j, Z[j])
                B.ecrit(SUIVI, U)
                etat()
                if i not in A:
                    break
        if i in A:
            if ch or not os.path.exists(d + '/i.json') and pret:
                manifeste(i, l, u, W)
            B.ecrit(SUIVI, U)
            etat()


def lance():
    """À part, sans retarder le reste. Renvoie le programme lancé."""
    with open(B.data() + '/ia/journal.txt', 'a') as j:
        return S.Popen([sys.executable, '-B', os.path.abspath(__file__)], stdin=S.DEVNULL, stdout=j, stderr=S.STDOUT, start_new_session=True)


def utile(co):
    """Vrai s'il y a quelque chose à servir, à fermer ou à effacer."""
    return B.reglages(co)['lienPub'] == 1 or bool(B.lit(SUIVI, {})) or os.path.exists(PUB + '/actif.json')


class Veille:
    """Dit quand une réponse, un appareil en attente ou une fin de durée demande un passage. Peu de disque : seulement des dates et des noms de fichiers."""

    def __init__(s):
        s.m, s.L, s.e, s.q, s.p, s.u = None, {}, '', None, None, False

    def tour(s):
        if s.p and s.p.poll() is None:
            return False
        s.p = None
        m = os.stat(B.data() + '/corrections.json').st_mtime_ns
        if m != s.m:
            co = B.corrections()
            s.m, s.L, s.u = m, actifs(co), utile(co)
            r = B.reglages(co)
            s.e = hashlib.md5(json.dumps([r['lienPub'], [co.get(k) for k in ('liens', 'trash', 'reviews', 'cache')] if s.L else 0], sort_keys=True).encode()).hexdigest()
        for i in [i for i, l in s.L.items() if l['f'] / 1000 <= time.time()]:
            del s.L[i]
        q = [s.e, sorted(s.L), sorted((i, *sorted(os.listdir(f'{PUB}/{i}/d'))[:40]) for i in s.L if os.path.isdir(f'{PUB}/{i}/d'))]
        if q == s.q:
            return False
        s.q = q
        return s.u


if __name__ == '__main__':
    if os.getuid() == 0 and not B.RACINE:
        sys.exit(2)
    os.nice(10)
    try:
        main()
    except (OSError, ValueError, RuntimeError) as e:
        B.dit('liens :', type(e).__name__, e)
        sys.exit(1)
