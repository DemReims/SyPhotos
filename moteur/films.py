"""Vidéos pour la télévision. Lit leurs proportions, et prépare si l'option « teleFilms » est activée une version légère : films-tv/<empreinte>.mp4 (H.264, 1080p au plus, 6 Mbit/s au plus, image redressée).
   Les originaux ne sont jamais modifiés. Ne travaille que sur les vidéos de tv.json : ce qui en sort (privée, à vérifier, corbeille) perd sa version légère.
   ia/films-tv.json : {empreinte: [clé, taille, proportion affichée, secondes, état, essais]} ; état : 'ok' version prête, '' original lisible tel quel, 'a' à convertir, 'x' impossible."""
import fcntl, os, re, shutil, subprocess as S, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
import lecture

DEBIT = 10       # Mbit/s : au-delà, le Wi-Fi d'une télévision peine
LIBRE = 30e9     # place toujours laissée sur le volume, ou un dixième du volume
VIEUX = {'.avi', '.wmv', '.mpg', '.mpeg', '.mts', '.3gp'}   # formats que les télévisions lisent mal
_ff, _cv = [], []


def outil():
    """ffmpeg capable d'écrire du H.264 : celui des codecs de Synology. '' s'il manque."""
    if not _ff:
        p = '/var/packages/CodecPack/target/bin/ffmpeg41'
        p = p if os.path.exists(p) else B.RACINE and shutil.which('ffmpeg') or ''
        try:
            _ff.append(p if p and b'libx264' in S.run([p, '-hide_banner', '-encoders'], stdin=S.DEVNULL, stdout=S.PIPE, stderr=S.DEVNULL, timeout=30).stdout else '')
        except (OSError, S.SubprocessError):
            _ff.append('')
    return _ff[0]


def nom(k):
    return f'{B.fnv(k):08x}'


def lit(p):
    """Ce que dit l'en-tête, sans décoder d'image : codec, dimensions affichées, images par seconde, durée, débit, rotation, son."""
    e = S.run([outil(), '-hide_banner', '-i', p], stdin=S.DEVNULL, stdout=S.DEVNULL, stderr=S.PIPE, timeout=60).stderr.decode('utf8', 'replace')
    v = re.search(r'Stream #\S+ Video: (\w+)[^\n]*', e)
    t = re.search(r'Duration: (\d+):(\d+):([\d.]+)', e)
    z = v and re.search(r'[ ,](\d{2,5})x(\d{2,5})', v[0])
    if not z or not t:
        return None
    a, s = re.search(r'Stream #\S+ Audio: (\w+)', e), re.search(r'SAR (\d+):(\d+)', v[0])
    f = re.search(r'([\d.]+)(k?) fps', v[0]) or re.search(r'([\d.]+)(k?) tbr', v[0])
    r = re.search(r'rotation of (-?[\d.]+)', e)
    w, h, s = int(z[1]), int(z[2]), int(s[1]) / int(s[2]) if s and int(s[1]) and int(s[2]) else 1
    r, d = round(float(r[1])) % 360 if r else 0, int(t[1]) * 3600 + int(t[2]) * 60 + float(t[3])
    f = float(f[1]) * (1000 if f[2] else 1) if f else 30
    c = re.search(r'\((?:(?:tv|pc), )?(bt709|bt2020nc|smpte170m|bt470bg)[/,)]', v[0])
    w = round(w * s)
    if r % 180:
        w, h = h, w
    return dict(norme=c[1] if c else '', codec=v[1], w=w, h=h, sar=s, fps=f if 5 <= f <= 1000 else 30, d=d, rot=r, son=a[1] if a else '', mbps=os.path.getsize(p) * 8 / d / 1e6 if d > 0 else 0)


def lourde(m, p):
    return B.ext(p) in VIEUX or m['mbps'] > DEBIT or max(m['w'], m['h']) > 1920 or m['fps'] > 61 or m['rot'] != 0 or abs(m['sar'] - 1) > .01


def cible(m):
    k = min(1, 1920 / m['w'], 1080 / m['h'])
    return max(2, round(m['w'] * k / 2) * 2), max(2, round(m['h'] * k / 2) * 2)


def lecteur_juste():
    """Vrai si ce cv2 tient compte de la norme de couleur annoncée par la vidéo (cela dépend de sa version). Mesuré une fois, sur un aplat rouge fabriqué."""
    if not _cv:
        import cv2
        t = f'{B.data()}/ia/essai-couleur.mp4'
        try:
            S.run([outil(), '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=red:s=64x64:d=0.2', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-qp', '1', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', t], stdin=S.DEVNULL, stderr=S.DEVNULL, timeout=60)
            ok, f = cv2.VideoCapture(t, cv2.CAP_FFMPEG).read()
            _cv.append(bool(ok and f[32, 32, 2] > 245))
        finally:
            if os.path.exists(t):
                os.unlink(t)
    return _cv[0]


def couleurs(norme):
    """Matrice (ordre B, V, R) qui redresse une image lue à tort en norme 601. None s'il n'y a rien à redresser."""
    import numpy as np
    K = {'bt709': (.2126, .0722), 'bt2020nc': (.2627, .0593)}
    if norme not in K or lecteur_juste():
        return None

    def M(kr, kb):
        g = 1 - kr - kb
        return np.array([[kb, g, kr], [.5, -g / (2 * (1 - kb)), -kr / (2 * (1 - kb))], [-kb / (2 * (1 - kr)), -g / (2 * (1 - kr)), .5]])
    return (np.linalg.inv(M(*K[norme])) @ M(.299, .114)).astype('float32')


def images(p, m, w, h, fps, ecrit, stop):
    """Le ffmpeg de Synology ne lit pas le HEVC des iPhone : cv2 lit, il écrit. L'heure de chaque image commande, le son ne se décale donc pas. False si on a demandé l'arrêt."""
    import cv2
    cv2.setNumThreads(2)
    v, X, n, b, t0 = cv2.VideoCapture(p, cv2.CAP_FFMPEG), couleurs(m['norme']), 0, None, None
    try:
        while v.grab():
            if stop():
                return False
            x = v.get(cv2.CAP_PROP_POS_MSEC) / 1000
            t0 = x if t0 is None else t0
            k = int((x - t0) * fps + .5)
            if k < n:
                continue
            while b is not None and n < k and n < (m['d'] + 1) * fps:
                ecrit(b)
                n += 1
            ok, f = v.retrieve()
            if not ok:
                continue
            if f.shape[1] != w or f.shape[0] != h:
                f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
            b = (f if X is None else cv2.transform(f, X)).tobytes()
            ecrit(b)
            n += 1
        return True
    finally:
        v.release()


def convertit(p, o, m, stop=lambda: False):
    """True si o est prêt et relu, False si c'est impossible, None si on a demandé l'arrêt. Écrit à part : une coupure ne laisse jamais une vidéo incomplète."""
    w, h = cible(m)
    fps = m['fps'] if m['fps'] <= 61 else m['fps'] / max(2, round(m['fps'] / 60))
    t = o + '.partiel'
    son = ['-c:a', 'copy'] if m['son'] in ('aac', 'mp3') else ['-c:a', 'libmp3lame', '-b:a', '128k', '-ar', '44100']
    fin = ['-map_metadata', '-1', '-c:v', 'libx264', '-preset', 'superfast', '-threads', '3', '-crf', '23', '-maxrate', '6M', '-bufsize', '9M', '-g', str(round(fps * 2)), '-pix_fmt', 'yuv420p', *son, '-movflags', '+faststart', '-f', 'mp4', t]
    debut, hevc, q = [outil(), '-v', 'error', '-nostats', '-y'], m['codec'] == 'hevc', None
    try:
        if hevc:
            q = S.Popen([*debut, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', f'{fps:.5f}', '-i', '-', '-i', p, '-map', '0:v', '-map', '1:a:0?', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', *fin], stdin=S.PIPE, stderr=S.DEVNULL)
            try:
                if not images(p, m, w, h, fps, q.stdin.write, stop):
                    return None
                q.stdin.close()
            except BrokenPipeError:
                return False
        else:
            q = S.Popen([*debut, '-i', p, '-map', '0:v:0', '-map', '0:a:0?', '-vf', f'fps={fps:.5f},scale={w}:{h}:flags=bilinear,setsar=1', *fin], stdin=S.DEVNULL, stderr=S.DEVNULL)
        while q.poll() is None:
            if stop():
                return None
            try:
                q.wait(2)
            except S.TimeoutExpired:
                pass
        r = lit(t) if q.returncode == 0 and os.path.exists(t) else None
        if not r or abs(r['d'] - m['d']) > max(.7, m['d'] * .03) or (r['w'], r['h']) != (w, h):
            return False
        os.chmod(t, 0o600)
        os.replace(t, o)
        return True
    finally:
        if q and q.poll() is None:
            q.kill()
            q.wait()
        if os.path.exists(t):
            os.unlink(t)


def garde(h, noms):
    """Retire du dossier films-tv tout ce qui ne correspond plus à une vidéo montrée, aperçus de DSM compris."""
    d = h + '/films-tv'
    for x in os.listdir(d) if os.path.isdir(d) else ():
        if x != '@eaDir' and x[:8] not in noms:
            os.unlink(f'{d}/{x}')
    for x in os.listdir(d + '/@eaDir') if os.path.isdir(d + '/@eaDir') else ():
        if x[:8] not in noms:
            shutil.rmtree(f'{d}/@eaDir/{x}', ignore_errors=True)


def videos():
    """Vidéos que le propriétaire voit sur la télévision : [(rang, clé)], favorites d'abord puis récentes."""
    T = B.lit('tv.json') or dict(p=[], fav=[])
    fav = set(T.get('fav') or [])
    return [(n, x[0] if x[0][0] == '/' else T['root'] + x[0]) for n, x in sorted(enumerate(T['p']), key=lambda z: (z[0] not in fav, z[0])) if x[2] & 1]


def entete(k):
    """[clé, taille, proportion, secondes, état, essais]"""
    p = B.reel(k)
    s, forme = os.path.getsize(p), lecture.forme(p)
    if not outil():
        return [k, s, forme, 0, '?', 0]   # relu si l'outil est installé plus tard
    try:
        m = lit(p)
    except (OSError, S.SubprocessError):
        m = None
    return [k, s, round(m['w'] / m['h'], 4), round(m['d'], 1), 'a' if lourde(m, p) else '', 0] if m else [k, s, forme, 0, 'x', 0]


def main(duree=840):
    """Un quart d'heure environ, relancé par syphotos.py. S'arrête si l'option est coupée ou si une nouvelle version du programme arrive."""
    r = B.reglages(B.corrections())
    if r['tele'] != 1:
        return
    vr = open(B.data() + '/ia/verrou-films', 'w')
    try:
        fcntl.flock(vr, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return
    D, fin, moi = B.data(), time.time() + duree, os.stat(__file__).st_mtime_ns
    L, E, et = videos(), B.lit('ia/films-tv.json', {}), [0, False]
    noms = {nom(k) for _, k in L}
    avant = {f: list(e) for f, e in E.items()}

    def stop():
        if time.time() - et[0] > 5:
            et[0] = time.time()
            z = B.reglages(B.corrections())
            et[1] = z['tele'] != 1 or z['teleFilms'] != 1 or not os.path.exists(__file__) or os.stat(__file__).st_mtime_ns != moi
        return et[1]
    garde(D, noms)
    for x in os.listdir(D + '/films-tv') if os.path.isdir(D + '/films-tv') else ():   # reste d'une coupure
        if x.endswith('.partiel'):
            os.unlink(f'{D}/films-tv/{x}')
    for f in [f for f in E if f not in noms]:
        del E[f]
    for n, (_, k) in enumerate(L):   # les proportions d'abord ; le reste du passage sert à convertir
        if time.time() > fin - duree * .4:
            break
        f = nom(k)
        try:
            e, s = E.get(f), os.path.getsize(B.reel(k))
            if e and e[:2] == [k, s] and (e[4] != 'ok' or os.path.exists(f'{D}/films-tv/{f}.mp4')) and not (e[4] == '?' and outil()):
                continue
            if os.path.exists(f'{D}/films-tv/{f}.mp4'):   # vidéo remplacée
                os.unlink(f'{D}/films-tv/{f}.mp4')
            E[f] = entete(k)
        except OSError:
            continue
        if n % 200 == 199:
            B.ecrit('ia/films-tv.json', E)
    if E != avant:
        B.ecrit('ia/films-tv.json', E)
    sans = False
    if r['teleFilms'] == 1 and outil():
        cv = B.outil()
        os.makedirs(D + '/films-tv', 0o700, exist_ok=True)
        for _, k in L:
            f = nom(k)
            e, v = E.get(f), os.statvfs(D)
            if not e or e[4] != 'a':
                continue
            sans = v.f_bavail * v.f_frsize < max(LIBRE, v.f_blocks * v.f_frsize * .1) and not B.RACINE
            if time.time() > fin or sans or stop():
                break
            try:
                m = lit(B.reel(k))
                if m and m['codec'] == 'hevc' and not cv:
                    continue   # demande les bibliothèques d'analyse
                limite = time.time() + 600 + 20 * e[3]
                ok = convertit(B.reel(k), f'{D}/films-tv/{f}.mp4', m, lambda: stop() or time.time() > limite) if m else False
            except Exception as x:   # une vidéo abîmée n'arrête pas les autres
                B.dit('vidéos pour la télévision :', type(x).__name__)
                ok = False
            if ok is None:
                if stop():
                    break
                ok = False   # beaucoup trop longue pour ce NAS
            if k not in {x for _, x in videos()}:   # rendue privée ou supprimée pendant la conversion
                if os.path.exists(f'{D}/films-tv/{f}.mp4'):
                    os.unlink(f'{D}/films-tv/{f}.mp4')
                continue
            e[4] = 'ok' if ok else 'x'
            B.ecrit('ia/films-tv.json', E)
    R = [e for e in E.values() if e[4] == 'a']
    B.ecrit('ia/films-tv-etat.json', dict(outil=bool(outil()), pretes=sum(e[4] == 'ok' for e in E.values()), reste=len(R), heures=round(sum(e[3] for e in R) / 3600, 1), impossibles=sum(e[4] == 'x' for e in E.values()), plein=sans, maj=B.maintenant()))


if __name__ == '__main__':
    if hasattr(os, 'getuid') and os.getuid() == 0 and not B.RACINE:
        sys.exit(2)
    os.nice(15)
    main()
