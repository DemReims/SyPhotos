"""Ouvre une photo ou une vidéo pour l'analyse : l'aperçu déjà fait par DSM s'il existe, sinon le fichier lui-même. Rien n'est écrit dans la photothèque."""
import os, struct, tempfile
import base as B


def boites(b, a, z):
    while a + 8 <= z:
        n, t = struct.unpack('>I4s', b[a:a + 8]); h = 8
        if n == 1: n = struct.unpack('>Q', b[a + 8:a + 16])[0]; h = 16
        if n == 0: n = z - a
        if n < h or a + n > z: return
        yield t.decode('latin1'), a + h, a + n
        a += n
def heic(p):
    """Image HEIC -> tableau. Les tuiles sont assemblées en un petit flux HEVC, que cv2 sait décoder."""
    import cv2, numpy as np
    b = p if isinstance(p, bytes) else open(p, 'rb').read(); I = lambda o, n: int.from_bytes(b[o:o + n], 'big')
    M = {t: (x, y) for t, x, y in boites(b, 0, len(b))}['meta']; B = {t: (x, y) for t, x, y in boites(b, M[0] + 4, M[1])}
    x = B['pitm'][0]; prim = I(x + 4, 4 if b[x] else 2)
    x, z = B['iinf']; T = {}
    for t, u, _ in boites(b, x + (8 if b[x] else 6), z):
        if t == 'infe' and b[u] >= 2: k = 4 if b[u] == 3 else 2; T[I(u + 4, k)] = b[u + 6 + k:u + 10 + k].decode('latin1')
    x, z = B['iloc']; v = b[x]; so, sl, sb, si = b[x + 4] >> 4, b[x + 4] & 15, b[x + 5] >> 4, b[x + 5] & 15; o = x + 6; w = 4 if v == 2 else 2; N = I(o, w); o += w; LOC = {}
    for _ in range(N):
        i = I(o, w); o += w; m = 0
        if v: m = I(o, 2) & 15; o += 2
        o += 2; base = I(o, sb); o += sb; e = I(o, 2); o += 2; E = []
        for _ in range(e):
            if v: o += si
            a = I(o, so); o += so; n = I(o, sl); o += sl; E.append((base + a, n))
        LOC[i] = (m, E)
    def data(i):
        m, E = LOC[i]; d = B['idat'][0] if m == 1 else 0
        if m > 1: raise ValueError('rangement inconnu')
        return b''.join(b[d + a:d + a + n] for a, n in E)
    x, z = B['iprp']; R = [(t, u, y) for t, u, y in boites(b, x, z)]; P = [q for t, u, y in R if t == 'ipco' for q in boites(b, u, y)]; A = {}
    for t, u, y in R:
        if t != 'ipma': continue
        w = 4 if b[u] else 2; big = b[u + 3] & 1; o = u + 8
        for _ in range(I(u + 4, 4)):
            i = I(o, w); o += w; n = b[o]; o += 1
            for _ in range(n): k = I(o, 2) & 0x7fff if big else b[o] & 0x7f; o += 2 if big else 1; A.setdefault(i, []).append(P[k - 1]) if k else None
    prop = lambda i, t: next(((u, y) for q, u, y in A.get(i, []) if q == t), None)
    if T[prim] == 'grid':
        g = data(prim); L, C = g[2] + 1, g[3] + 1; k = 4 if g[1] & 1 else 2; W, H = (int.from_bytes(g[4 + j * k:4 + (j + 1) * k], 'big') for j in (0, 1)); x, z = B['iref']; w = 4 if b[x] else 2; tu = []
        for t, u, _ in boites(b, x + 4, z):
            if t == 'dimg' and I(u, w) == prim: tu = [I(u + w + 2 + j * w, w) for j in range(I(u + w, 2))]
    else: L = C = 1; tu = [prim]; u = prop(prim, 'ispe')[0]; W, H = I(u + 4, 4), I(u + 8, 4)
    if len(tu) != L * C: raise ValueError('tuiles manquantes')
    flux = []
    for i in tu:
        c = prop(i, 'hvcC')[0]; s = (b[c + 21] & 3) + 1; o = c + 23
        for _ in range(b[c + 22]):
            n = I(o + 1, 2); o += 3
            for _ in range(n): k = I(o, 2); flux.append(b'\0\0\0\1' + b[o + 2:o + 2 + k]); o += 2 + k
        d = data(i); o = 0
        while o + s < len(d): k = int.from_bytes(d[o:o + s], 'big'); flux.append(b'\0\0\0\1' + d[o + s:o + s + k]); o += s + k
    f, t = tempfile.mkstemp(suffix='.hevc')   # lisible par ce compte seul, effacé aussitôt
    try:
        with os.fdopen(f, 'wb') as f: f.write(b''.join(flux))
        c = cv2.VideoCapture(t, cv2.CAP_FFMPEG); F = []
        while len(F) <= len(tu):
            ok, g = c.read()
            if not ok: break
            F.append(g)
        c.release()
    finally: os.unlink(t)
    if len(F) != len(tu): raise ValueError(f'{len(F)} tuiles lues sur {len(tu)}')
    im = np.vstack([np.hstack(F[r * C:(r + 1) * C]) for r in range(L)])[:H, :W]
    for t, u, _ in A.get(prim, []):
        if t == 'irot' and b[u] & 3: im = cv2.rotate(im, {1: cv2.ROTATE_90_COUNTERCLOCKWISE, 2: cv2.ROTATE_180, 3: cv2.ROTATE_90_CLOCKWISE}[b[u] & 3])
        elif t == 'imir': im = cv2.flip(im, 1 if b[u] & 1 == 0 else 0)
    return im


def vignette(p, grand=True):
    """Aperçu de DSM, le plus grand d'abord (ou le plus petit)."""
    d = f'{os.path.dirname(p)}/@eaDir/{os.path.basename(p)}/SYNOPHOTO_THUMB_'
    for n in ('XL', 'M', 'SM') if grand else ('SM', 'M', 'XL'):
        if os.access(d + n + '.jpg', os.R_OK):
            return d + n + '.jpg'


def reduit(im, n=1280):
    import cv2
    k = n / max(im.shape[:2])
    return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im


def ouvre(p):
    """Image BGR de 1280 pixels au plus, ou None."""
    import cv2
    e, im = B.ext(p), None
    v = vignette(p)
    if v and not v.endswith('_SM.jpg'):
        im = cv2.imread(v)
    if im is None and e in ('.heic', '.heif'):
        try:
            im = heic(p)
        except (ValueError, KeyError, IndexError, TypeError, struct.error, cv2.error):
            im = None
    elif im is None and e in B.IMG:
        im = cv2.imread(p)
    if im is None and v:
        im = cv2.imread(v)
    return None if im is None or min(im.shape[:2]) < 8 else reduit(im)


def film(p, n=5):
    """Quelques images réparties dans la vidéo ; à défaut, son aperçu."""
    import cv2
    c, L = cv2.VideoCapture(p, cv2.CAP_FFMPEG), []
    t = int(c.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    for k in range(n if t > n else 1):
        if t > n:
            c.set(cv2.CAP_PROP_POS_FRAMES, int(t * (k + .5) / n))
        ok, g = c.read()
        if ok and min(g.shape[:2]) >= 8:
            L.append(reduit(g))
    c.release()
    if not L:
        im = ouvre(p) if vignette(p) else None
        L = [im] if im is not None else []
    return L
