"""Modèles d'analyse, sur le processeur du NAS, ou sur l'ordinateur de l'utilisateur s'il le demande (ordi.py)."""
import os
import cv2, numpy as np, onnxruntime as ort
import modeles as M

ort.set_default_logger_severity(3)
REF = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366], [41.5493, 92.3655], [70.7299, 92.2041]], np.float32)
PARTIES = {2: 'fesses', 3: 'poitrine', 4: 'sexe', 6: 'anus', 14: 'sexe'}
ESPECES = {14: 'oiseau', 15: 'chat', 16: 'chien', 17: 'cheval', 18: 'mouton', 19: 'vache', 20: 'éléphant', 21: 'ours', 22: 'zèbre', 23: 'girafe'}
COEURS = 2
PAR = {}   # {modèle: où le calculer}, rempli seulement sur l'ordinateur de l'utilisateur
_s = {}


def ses(n, fixe=None):
    if n not in _s:
        o = ort.SessionOptions()
        o.intra_op_num_threads = COEURS
        o.log_severity_level = 3
        for k, v in (fixe or {}).items():
            o.add_free_dimension_override_by_name(k, v)
        P = PAR.get(n, ['CPUExecutionProvider'])
        if P[0] == 'DmlExecutionProvider':   # demandé par DirectML
            o.enable_mem_pattern = False
        _s[n] = ort.InferenceSession(M.chemin(n + '.onnx'), o, providers=P)
    return _s[n]


def libere():
    _s.clear()


def unite(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)


def carre(im, n):
    h, w = im.shape[:2]
    k = n / max(h, w)
    r = cv2.resize(im, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
    p = np.zeros((n, n, 3), np.uint8)
    p[:r.shape[0], :r.shape[1]] = r
    return p, k


def nms(B, S, seuil=.4):
    o, garde = np.argsort(-S), []
    A = np.maximum(B[:, 2] - B[:, 0], 0) * np.maximum(B[:, 3] - B[:, 1], 0)
    while len(o):
        i, r = o[0], o[1:]
        garde.append(int(i))
        w = np.maximum(np.minimum(B[i, 2], B[r, 2]) - np.maximum(B[i, 0], B[r, 0]), 0)
        h = np.maximum(np.minimum(B[i, 3], B[r, 3]) - np.maximum(B[i, 1], B[r, 1]), 0)
        u = w * h
        o = r[u / np.maximum(A[i] + A[r] - u, 1e-6) <= seuil]
    return garde


# --- Visages, avec InsightFace (en option) ou avec les modèles libres d'OpenCV
def scrfd(im, taille=640, seuil=.55):
    p, k = carre(im, taille)
    o = ses('detection').run(None, {'input.1': ((p[:, :, ::-1].astype(np.float32) - 127.5) / 128).transpose(2, 0, 1)[None]})
    B, S, K = [], [], []
    for n, st in enumerate((8, 16, 32)):
        sc = o[n][:, 0]
        m = sc > seuil
        if not m.any():
            continue
        g = taille // st
        yy, xx = np.mgrid[:g, :g]
        c = np.repeat(np.stack([xx, yy], -1).reshape(-1, 2) * st, 2, 0)[m].astype(np.float32)
        d, q = o[n + 3][m] * st, o[n + 6][m] * st
        B.append(np.hstack([c - d[:, :2], c + d[:, 2:]]))
        S.append(sc[m])
        K.append(q.reshape(-1, 5, 2) + c[:, None])
    if not B:
        return []
    B, S, K = np.vstack(B) / k, np.concatenate(S), np.vstack(K) / k
    return [(B[i], float(S[i]), K[i]) for i in nms(B, S)]


def aligne(im, kps):
    m, _ = cv2.estimateAffinePartial2D(kps.astype(np.float32), REF, method=cv2.LMEDS)
    return None if m is None else cv2.warpAffine(im, m, (112, 112))


def visages(im, moteur, taille=640, passes=2):
    """[(boîte en pixels, note, netteté, empreinte normée)]"""
    R = []
    if moteur == 'insightface':
        F = scrfd(im, taille)
    else:
        if 'yunet' not in _s:
            _s['yunet'] = cv2.FaceDetectorYN.create(M.chemin('yunet.onnx'), '', (320, 320), .7, .3, 5000)
        k = min(1, taille * 1.5 / max(im.shape[:2]))
        r = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
        _s['yunet'].setInputSize((r.shape[1], r.shape[0]))
        f = _s['yunet'].detect(r)[1]
        F = [] if f is None else [(np.array([x[0], x[1], x[0] + x[2], x[1] + x[3]]) / k, float(x[14]), x[4:14].reshape(5, 2) / k) for x in f]
    h, w = im.shape[:2]
    for b, s, kps in F:
        if min(b[2] - b[0], b[3] - b[1]) < 24:   # trop petit pour être reconnu
            continue
        a = aligne(im, kps)
        if a is None:
            continue
        net = float(cv2.Laplacian(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
        e = 0
        for v in (a, a[:, ::-1])[:passes]:
            if moteur == 'insightface':
                e = e + ses('recognition').run(None, {'input.1': ((v[:, :, ::-1].astype(np.float32) - 127.5) / 127.5).transpose(2, 0, 1)[None]})[0][0]
            else:
                e = e + unite(ses('sface').run(None, {ses('sface').get_inputs()[0].name: v[:, :, ::-1].astype(np.float32).transpose(2, 0, 1)[None]})[0][0])
        R.append((np.clip(b / [w, h, w, h], 0, 1), s, net, unite(np.asarray(e))))
    return R


# --- Photos intimes : un contrôle du corps (NudeNet, en option) et un contrôle de l'image entière
def corps(im):
    p, _ = carre(im, 640)
    o = ses('intime-corps').run(None, {'images': (p[:, :, ::-1].astype(np.float32) / 255).transpose(2, 0, 1)[None]})[0][0][4:]
    d = {}
    for c, n in PARTIES.items():
        d[n] = max(d.get(n, 0), float(o[c].max()))
    q = max(d, key=d.get)
    return d[q], q


def entiere(im):
    x = cv2.resize(im, (384, 384), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 127.5 - 1
    z = ses('intime-image').run(None, {'pixel_values': x.transpose(2, 0, 1)[None]})[0][0].astype(np.float64)
    z = np.exp(z - z.max())
    return float(z[1] / z.sum())


# --- Animaux
GR = np.concatenate([np.stack([*np.meshgrid(np.arange(640 // s), np.arange(640 // s)), np.full((640 // s, 640 // s), s)], -1).reshape(-1, 3) for s in (8, 16, 32)]).astype(np.float32)


def animaux(im, seuil=.5):
    """[(espèce, note, boîte en pixels)]"""
    r = min(640 / im.shape[0], 640 / im.shape[1])
    h, w = round(im.shape[0] * r), round(im.shape[1] * r)
    p = np.full((640, 640, 3), 114, np.float32)
    p[:h, :w] = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA if r < 1 else cv2.INTER_LINEAR)
    s = ses('animaux')
    o = s.run(None, {s.get_inputs()[0].name: p.transpose(2, 0, 1)[None]})[0][0]
    c = o[:, 5:] * o[:, 4:5]
    k = c.argmax(1)
    v = c[np.arange(len(c)), k]
    g = (v >= seuil) & np.isin(k, list(ESPECES))
    if not g.any():
        return []
    o, k, v, G = o[g], k[g], v[g], GR[g]
    xy, wh = (o[:, :2] + G[:, :2]) * G[:, 2:], np.exp(o[:, 2:4]) * G[:, 2:]
    b = np.concatenate([xy - wh / 2, xy + wh / 2], 1) / r
    H, W = im.shape[:2]
    return [(ESPECES[int(k[i])], float(v[i]), np.clip(b[i], 0, [W, H, W, H])) for i in nms(b, v, .45)]


def allure(im, b):
    """Empreinte de l'apparence d'un animal (DINOv2)."""
    x0, y0, x1, y1 = (int(z) for z in b)
    c = im[y0:y1, x0:x1]
    q = max(c.shape[:2])
    p = np.full((q, q, 3), 114, np.uint8)
    a, e = (q - c.shape[0]) // 2, (q - c.shape[1]) // 2
    p[a:a + c.shape[0], e:e + c.shape[1]] = c
    x = (cv2.resize(p, (224, 224), interpolation=cv2.INTER_AREA)[:, :, ::-1] / 255 - (.485, .456, .406)) / (.229, .224, .225)
    s = ses('ressemblance', dict(batch_size=1, num_channels=3, height=224, width=224))
    v = s.run(None, {s.get_inputs()[0].name: x.astype(np.float32).transpose(2, 0, 1)[None]})[0][0]
    return unite(np.concatenate([v[0], v[1:].mean(0)]))


# --- Objets : une empreinte par image et une par mot, comparables entre elles (SigLIP 2)
def contenu(im):
    x = cv2.resize(im, (224, 224), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 127.5 - 1
    s = ses('objets', dict(batch_size=1, num_channels=3, height=224, width=224))
    return unite(s.run(['pooler_output'], {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0])


class Decoupe:
    """Découpage des mots attendu par SigLIP 2 (BPE de Gemma), en Python pur."""

    def __init__(s, f):
        import json
        m = json.load(open(f, encoding='utf8'))['model']
        s.v = m['vocab']
        s.r = {tuple(x) if isinstance(x, list) else tuple(x.split(' ', 1)): n for n, x in enumerate(m['merges'])}

    def __call__(s, t):
        L = list(t.lower().replace(' ', '▁'))
        while len(L) > 1:
            k = min(range(len(L) - 1), key=lambda i: s.r.get((L[i], L[i + 1]), 1 << 60))
            if (L[k], L[k + 1]) not in s.r:
                break
            L[k:k + 2] = [L[k] + L[k + 1]]
        out = []
        for x in L:
            out += [s.v[x]] if x in s.v else [s.v['<0x%02X>' % b] for b in x.encode()]
        return out


def textes(L):
    if 'decoupe' not in _s:
        _s['decoupe'] = Decoupe(M.chemin('objets-texte.json'))
    s, out = ses('objets-texte'), []
    for x in L:
        i = _s['decoupe'](x)[:63] + [1]
        out.append(s.run(['pooler_output'], {s.get_inputs()[0].name: np.array([i + [0] * (64 - len(i))], np.int64)})[0][0].astype(np.float32))
    return unite(np.stack(out))
