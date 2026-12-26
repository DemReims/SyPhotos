"""Photothèque de démonstration pour les captures du projet : famille inventée et dessinée, données déjà remplies (sans passer par le moteur).
   python3 tests/demo.py /tmp/demo [dossier de photos]
   python3 tests/faux-nas.py web 0 8765 /tmp/demo/homes/camille/SyPhotos        demande Pillow
   Sans dossier de photos, décors et personnes sont dessinés. Avec, ce sont les photos CC0 citées dans demo-photos.json,
   et, dans son sous-dossier « ia », les personnes inventées créées par le modèle FLUX.2 klein 4B : <année>-<décor>-<initiales>.jpg,
   avec leurs visages dans cadres.json."""
import base64, datetime as D, io, json, math, os, random, struct, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../moteur')
import base as B, mots

R = sys.argv[1]
FONDS = sys.argv[2] if len(sys.argv) > 2 else ''
PH = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/demo-photos.json'))['fonds']
IA = json.load(open(FONDS + '/ia/cadres.json')) if FONDS and os.path.exists(FONDS + '/ia/cadres.json') else {}
CADRES = dict(chat=[(0, 0, .6, 1), (.28, 0, 1, 1), (.05, 0, .8, 1), (.05, 0, .98, 1), (.1, 0, 1, 1), (0, 0, .55, .9), (.08, .05, .9, .95)],
              chien=[(0, 0, .72, 1), (.05, .05, .95, .95), (.15, .1, 1, 1), (.2, .2, .9, 1), (0, .3, .65, 1), (0, .28, .6, 1), (.1, .2, 1, .95)])
W, H, Z = 1200, 800, 2
MOI = 'camille'
# identifiant, nom, peau, cheveux, coiffure, habit, taille
GENS = dict(
    c=('c1a0b2d3e4f5', 'Camille', (240, 200, 172), (110, 62, 38), 'long', (226, 92, 76), 1),
    t=('7e0a5b6c7d8e', 'Thomas', (224, 178, 146), (52, 40, 36), 'court', (58, 104, 150), 1.05),
    l=('1e0f9a8b7c6d', 'Léo', (238, 196, 164), (196, 140, 66), 'epis', (84, 160, 110), .8),
    z=('20e1d2c3b4a5', 'Zoé', (240, 204, 178), (150, 84, 44), 'couettes', (240, 184, 70), .74),
    j=('1ea11e5d6c7b', 'Jeanne', (236, 200, 178), (206, 206, 212), 'chignon', (134, 104, 164), .95))
VILLES = [[1, 'Biarritz', 'Nouvelle-Aquitaine', 'FR', 43.4832, -1.5586], [2, 'Annecy', 'Auvergne-Rhône-Alpes', 'FR', 45.9, 6.1167], [3, 'Lyon', 'Auvergne-Rhône-Alpes', 'FR', 45.7485, 4.8467], [4, 'Paris', 'Île-de-France', 'FR', 48.8534, 2.3488],
          [5, 'Saint-Malo', 'Bretagne', 'FR', 48.6493, -2.0257], [6, 'Strasbourg', 'Grand Est', 'FR', 48.5839, 7.7455], [7, 'Rome', 'Latium', 'IT', 41.8919, 12.5113], [8, 'Barcelone', 'Catalogne', 'ES', 41.3888, 2.159], [9, 'Lisbonne', 'Lisbonne', 'PT', 38.7169, -9.1395]]


def mix(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


class Toile:
    def __init__(s, g):
        s.g, s.im = g, Image.new('RGB', (W * Z, H * Z))
        s.d = ImageDraw.Draw(s.im)

    def fond(s, a, b, y0=0, y1=H):
        for y in range(int(y0 * Z), int(y1 * Z)):
            s.d.line((0, y, W * Z, y), mix(a, b, (y - y0 * Z) / ((y1 - y0) * Z)))

    def e(s, x, y, rx, ry, c):
        s.d.ellipse([v * Z for v in (x - rx, y - ry, x + rx, y + ry)], c)

    def r(s, x0, y0, x1, y1, c, ray=0):
        s.d.rounded_rectangle([v * Z for v in (x0, y0, x1, y1)], ray * Z, c)

    def p(s, pts, c):
        s.d.polygon([v * Z for v in pts], c)

    def l(s, pts, c, w):
        s.d.line([v * Z for v in pts], c, int(w * Z), 'curve')

    def halo(s, x, y, r, c, a=120):
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), a)
        s.im.paste(Image.new('RGB', s.im.size, c), (0, 0), m.filter(ImageFilter.GaussianBlur(r / 3)).resize(s.im.size))
        s.d = ImageDraw.Draw(s.im)

    def crete(s, y, amp, c, k=3, pointe=0):
        g, f = s.g, s.g.uniform(0, 9)
        if pointe:
            P, x = [(-50, H)], -50
            while x < W + 200:
                P += [(x, y + g.uniform(0, amp * .3)), (x + g.uniform(90, 170), y - g.uniform(amp * .5, amp))]
                x += g.uniform(220, 340)
            P += [(W + 300, H)]
        else:
            P = [(0, H)] + [(x, y + amp * math.sin(x / W * k * 2 + f) + amp * .4 * math.sin(x / W * k * 5 + f)) for x in range(0, W + 20, 20)] + [(W, H)]
        s.p([v for q in P for v in q], c)
        return P

    def nuage(s, x, y, t, c=(255, 255, 255)):
        for a, b, r in ((-1, .1, .5), (-.35, -.25, .65), (.35, -.1, .6), (1, .15, .45)):
            s.e(x + a * t, y + b * t, r * t, r * t * .72, c)

    def sapin(s, x, y, t, c, neige=0):
        s.r(x - t * .07, y - t * .1, x + t * .07, y + t * .12, (96, 68, 50))
        for k in range(3):
            a, l = y - t * (.08 + k * .34), t * (.46 - k * .11)
            s.p((x - l, a, x + l, a, x, a - t * .56), mix(c, (255, 255, 255), k * .06))
            if neige:
                s.p((x - l * .42, a - t * .33, x + l * .42, a - t * .33, x, a - t * .56), (246, 250, 255))

    def arbre(s, x, y, t, c):
        s.r(x - t * .06, y - t * .5, x + t * .06, y, (112, 80, 58))
        for a, b, r in ((-.24, -.62, .27), (.24, -.62, .27), (0, -.85, .33)):
            s.e(x + a * t, y + b * t, r * t, r * t, mix(c, (255, 255, 255), .1 if b < -.7 else 0))


def plage(s):
    g, soir = s.g, s.g.random() < .4
    s.fond((255, 176, 120) if soir else (112, 190, 236), (255, 226, 176) if soir else (214, 240, 250), 0, 430)
    x = g.randint(200, 1000)
    s.halo(x, 330 if soir else 130, 130, (255, 246, 200))
    s.e(x, 330 if soir else 130, 58, 58, (255, 236, 150))
    if not soir:
        [s.nuage(g.randint(50, 1150), g.randint(80, 220), g.randint(50, 90)) for _ in range(3)]
    s.fond((60, 140, 176) if soir else (38, 150, 190), (120, 196, 206), 400, 590)
    for _ in range(26):
        a, b = g.randint(0, W), g.randint(415, 560)
        s.l((a, b, a + g.randint(30, 90), b), (236, 250, 252), 2)
    v = g.randint(150, 1050)
    s.p((v - 40, 425, v + 46, 425, v + 26, 446, v - 24, 446), (150, 74, 56))
    s.p((v, 420, v, 330, v + 48, 414), (255, 255, 255))
    s.p((v - 5, 420, v - 5, 346, v - 36, 414), (240, 110, 90))
    s.crete(585, 9, (250, 252, 250), 3)
    s.crete(596, 9, (240, 212, 160), 3)
    a = g.choice((130, 1070))
    s.l((a, 700, a + 18, 440), (250, 250, 250), 7)
    c = g.choice(((232, 92, 80), (70, 150, 190), (250, 190, 80)))
    s.d.pieslice([k * Z for k in (a - 130, 380, a + 166, 580)], 184, 364, c)
    s.d.pieslice([k * Z for k in (a - 40, 380, a + 76, 580)], 184, 364, (255, 250, 240))


def montagne(s, neige=0):
    g = s.g
    s.fond((126, 190, 236), (226, 242, 250), 0, 560)
    [s.nuage(g.randint(0, W), g.randint(70, 200), g.randint(45, 80)) for _ in range(3)]
    P = s.crete(500, 300, (126, 142, 172), pointe=1)
    for i in range(2, len(P) - 1, 2):
        (x, y), (x0, y0), (x1, y1) = P[i], P[i - 1], P[i + 1]
        k = .34
        s.p((x, y, *mix((x, y), (x1, y1), k), *mix((x, y), (x1, y1 + 60), k * .8), *mix((x, y), (x0, y0 + 90), k * .7), *mix((x, y), (x0, y0), k)), (250, 252, 255))
    c = [(238, 244, 250), (222, 232, 244)] if neige else [(104, 160, 104), (134, 186, 110)]
    s.crete(540, 40, mix(c[0], (90, 120, 140), .25), 2)
    for _ in range(12):
        x = g.randint(0, W)
        s.sapin(x, g.randint(560, 610), g.randint(70, 130), (50, 106, 84), neige)
    s.crete(630, 26, c[1], 2)
    if neige:
        for _ in range(170):
            s.e(g.randint(0, W), g.randint(0, H), *[g.choice((2, 3, 4))] * 2, (255, 255, 255))


def foret(s):
    g = s.g
    C = [(206, 110, 52), (226, 160, 60), (178, 76, 52)] if s.automne else [(74, 142, 88), (104, 170, 96), (58, 118, 82)]
    s.fond((250, 232, 196) if s.automne else (206, 236, 226), (236, 246, 230), 0, H)
    s.halo(800, 200, 260, (255, 250, 214), 160)
    for k, y in enumerate((520, 580, 660)):
        s.crete(y, 14, mix(C[2], (236, 240, 220), .5 - k * .2), 3)
        for _ in range(9 - k * 2):
            s.arbre(g.randint(0, W), y + 20, g.randint(230, 330) + k * 40, mix(g.choice(C), (236, 240, 220), .42 - k * .18))
    s.crete(690, 14, mix(C[1], (120, 100, 60), .35), 3)
    for _ in range(90 if s.automne else 30):
        s.e(g.randint(0, W), g.randint(690, H), 8, 4, g.choice(C))


def ville(s):
    g = s.g
    s.fond((36, 40, 92), (250, 146, 120), 0, 640)
    s.halo(900, 520, 200, (255, 210, 150), 170)
    for _ in range(60):
        s.e(g.randint(0, W), g.randint(0, 260), 1.6, 1.6, (255, 255, 255))
    for k, (c, h) in enumerate((((112, 84, 130), 300), ((66, 58, 104), 230), ((34, 34, 68), 160))):
        x = -20
        while x < W:
            l, t = g.randint(70, 130), 690 - g.randint(h - 90, h + 60) + k * 20
            s.r(x, t, x + l, H, c)
            if k:
                for a in range(int(x) + 14, int(x + l) - 16, 24):
                    for b in range(int(t) + 18, 680, 32):
                        if g.random() < .5:
                            s.r(a, b, a + 11, b + 16, (255, 214, 130))
            x += l + g.randint(0, 8)
    s.fond((60, 56, 96), (30, 30, 60), 700, H)


def fete(s, noel=0):
    g = s.g
    c = g.choice(((246, 214, 196), (206, 226, 232), (240, 226, 190)))
    s.fond(c, mix(c, (255, 255, 255), .4), 0, 620)
    s.fond((176, 126, 92), (150, 104, 76), 620, H)
    F = [(232, 92, 80), (250, 190, 80), (84, 160, 170), (134, 104, 164)]
    if noel:
        s.sapin(950, 700, 460, (44, 112, 82))
        for _ in range(34):
            y = g.uniform(300, 650)
            s.e(950 + g.uniform(-.42, .42) * (y - 170) * .7, y, 9, 9, g.choice(F))
        s.p((950, 82, 962, 112, 994, 114, 969, 134, 978, 165, 950, 147, 922, 165, 931, 134, 906, 114, 938, 112), (255, 214, 90))
        for k in range(4):
            x, a = 780 + k * 100, F[k]
            s.r(x, 670, x + 80, 740, a, 5)
            s.r(x + 34, 670, x + 46, 740, (255, 246, 230))
        s.r(90, 90, 360, 330, (255, 255, 255), 8)
        s.r(104, 104, 346, 316, (44, 62, 112))
        for _ in range(40):
            s.e(g.randint(110, 340), g.randint(110, 310), 3, 3, (255, 255, 255))
        return
    for k in range(13):
        x, y = k * 100, 70 + 46 * math.sin(k / 12 * math.pi)
        s.l((x - 100, 70 + 46 * math.sin((k - 1) / 12 * math.pi), x, y), (150, 130, 120), 3)
        s.p((x - 70, y - 4, x - 14, y - 2, x - 42, y + 58), F[k % 4])
    for k in range(6):
        x, y = g.choice((g.randint(40, 200), g.randint(1000, 1160))), g.randint(190, 380)
        s.l((x, y + 50, x + g.randint(-10, 10), 560), (170, 160, 150), 2)
        s.e(x, y, 42, 52, F[k % 4])
        s.e(x - 13, y - 18, 9, 13, mix(F[k % 4], (255, 255, 255), .5))
    s.gateau = 1


def gateau(s):
    s.r(0, 690, W, H, (250, 246, 240))
    s.r(490, 590, 710, 700, (250, 224, 206), 12)
    s.r(490, 590, 710, 628, (232, 120, 120), 12)
    s.r(530, 520, 670, 600, (255, 240, 226), 10)
    s.r(530, 520, 670, 548, (232, 120, 120), 10)
    for k in range(5):
        x = 550 + k * 25
        s.r(x - 4, 478, x + 4, 522, (100, 170, 190))
        s.halo(x, 466, 16, (255, 236, 170), 200)
        s.e(x, 466, 6, 11, (255, 180, 60))


def jardin(s):
    g = s.g
    s.fond((140, 204, 240), (224, 244, 250), 0, 520)
    [s.nuage(g.randint(0, W), g.randint(80, 190), g.randint(50, 80)) for _ in range(2)]
    x = g.choice((140, 800))
    s.r(x, 270, x + 270, 540, (250, 238, 220))
    s.p((x - 30, 276, x + 300, 276, x + 135, 150), (200, 96, 76))
    s.r(x + 106, 410, x + 166, 540, (96, 130, 150), 4)
    for a in (30, 196):
        s.r(x + a, 330, x + a + 46, 384, (150, 206, 226), 4)
    s.arbre(560, 560, 330, (92, 164, 96))
    s.crete(530, 12, (120, 184, 100), 3)
    s.crete(640, 12, (146, 204, 112), 3)
    for _ in range(46):
        a, b, c = g.randint(0, W), g.randint(610, H), g.choice(((250, 120, 130), (255, 214, 90), (255, 255, 255), (170, 130, 210)))
        s.l((a, b, a, b + 20), (80, 146, 80), 3)
        for k in range(5):
            s.e(a + 7 * math.cos(k * 1.257), b + 7 * math.sin(k * 1.257), 5, 5, c)
        s.e(a, b, 4, 4, (250, 190, 80))


def lac(s):
    g = s.g
    s.fond((250, 190, 170), (255, 232, 200), 0, 430)
    s.crete(400, 180, (150, 130, 170), pointe=1)
    s.crete(410, 30, (110, 130, 140), 2)
    s.fond((130, 160, 190), (206, 200, 206), 430, H)
    for _ in range(30):
        a, b = g.randint(0, W), g.randint(450, 780)
        s.l((a, b, a + g.randint(40, 120), b), (240, 226, 220), 2)
    for k in range(3):
        x, y, t = 180 + k * 380 + g.randint(-50, 50), g.randint(120, 260), g.randint(46, 78)
        c = ((232, 92, 80), (250, 190, 80), (84, 160, 170))[k]
        s.p((x - t * .7, y + t * .7, x + t * .7, y + t * .7, x + 12, y + t * 1.7, x - 12, y + t * 1.7), c)
        s.e(x, y, t, t, c)
        s.e(x, y, t * .4, t, (255, 246, 230))
        s.r(x - 12, y + t * 1.8, x + 12, y + t * 1.8 + 18, (130, 90, 60), 3)


def personne(s, q, x, y, t):
    """Buste dessiné ; renvoie le cadre du visage, en proportions de l'image."""
    _, _, peau, chev, style, habit, k = GENS[q]
    t *= k
    f = lambda c, v: tuple(int(a * v) for a in c)
    if style == 'long':
        s.r(x - t * .98, y - t * .7, x + t * .98, y + t * 1.5, chev, t * .7)
    if style == 'couettes':
        for a in (-1, 1):
            s.e(x + a * t * 1.12, y + t * .25, t * .36, t * .55, chev)
            s.e(x + a * t * .92, y - t * .2, t * .13, t * .13, (232, 92, 80))
    if style == 'chignon':
        s.e(x, y - t * 1.28, t * .42, t * .38, chev)
    s.r(x - t * 1.25, y + t * 1.32, x + t * 1.25, H + 80, habit, t * .6)
    s.r(x - t * .3, y + t * .7, x + t * .3, y + t * 1.5, f(peau, .88), t * .2)
    s.e(x, y - t * .12, t * .95, t * 1.02, chev)
    for a in (-1, 1):
        s.e(x + a * t * .84, y + t * .1, t * .15, t * .2, f(peau, .92))
    s.e(x, y + t * .08, t * .82, t * .94, peau)
    if style == 'epis':
        for a in range(-3, 4):
            s.p((x + a * t * .24 - t * .2, y - t * .56, x + a * t * .24 + t * .2, y - t * .56, x + a * t * .28, y - t * (1.3 - abs(a) * .07)), chev)
    else:
        s.d.pieslice([v * Z for v in (x - t * .86, y - t * .98, x + t * .86, y + t * .34)], 180, 360, chev)
        if style in ('long', 'couettes'):
            s.p((x - t * .86, y - t * .36, x + t * .5, y - t * .4, x - t * .5, y + t * .04), chev)
    for a in (-1, 1):
        s.e(x + a * t * .32, y + t * .12, t * .095, t * .13, (46, 36, 40))
        s.e(x + a * t * .29, y + t * .07, t * .035, t * .045, (255, 255, 255))
        s.d.arc([v * Z for v in (x + a * t * .32 - t * .17, y - t * .22, x + a * t * .32 + t * .17, y + t * .06)], 205, 335, f(chev, .75), int(t * .05 * Z))
        s.e(x + a * t * .5, y + t * .4, t * .14, t * .09, mix(peau, (240, 120, 110), .4))
    if q == 't':
        s.d.arc([v * Z for v in (x - t * .8, y - t * .8, x + t * .8, y + t * 1.02)], 25, 155, f(chev, 1.1), int(t * .1 * Z))
    if q == 'j':
        for a in (-1, 1):
            s.d.ellipse([v * Z for v in (x + a * t * .33 - t * .24, y - t * .1, x + a * t * .33 + t * .24, y + t * .34)], None, (90, 80, 100), int(t * .04 * Z))
    s.d.arc([v * Z for v in (x - t * .07, y + t * .22, x + t * .07, y + t * .38)], 20, 160, f(peau, .72), int(t * .04 * Z))
    s.d.chord([v * Z for v in (x - t * .28, y + t * .3, x + t * .28, y + t * .72)], 10, 170, (176, 62, 66))
    return [round(max(0, v), 4) for v in ((x - t * .85) / W, (y - t * .95) / H, (x + t * .85) / W, (y + t * 1.05) / H)]


def bete(s, q, x, y, t):
    """Chat Pixel ou chien Biscuit, assis ; renvoie son cadre."""
    c, v = ((112, 116, 130), (226, 228, 234)) if q == 'chat' else ((206, 150, 92), (250, 236, 214))
    s.e(x, y + t * 1.5, t * .78, t * 1.1, c)
    s.e(x, y + t * 1.65, t * .42, t * .8, v)
    if q == 'chat':
        s.l((x + t * .6, y + t * 2.2, x + t * 1.3, y + t * 1.9, x + t * 1.25, y + t * 1.1), c, t * .24)
        for a in (-1, 1):
            s.p((x + a * t * .75, y - t * .3, x + a * t * .16, y - t * .62, x + a * t * .72, y - t * 1.15), c)
            s.p((x + a * t * .64, y - t * .42, x + a * t * .34, y - t * .6, x + a * t * .64, y - t * .92), (232, 170, 170))
    s.e(x, y, t * .86, t * .76, c)
    if q == 'chien':
        for a in (-1, 1):
            s.e(x + a * t * .82, y + t * .1, t * .24, t * .58, mix(c, (90, 56, 30), .45))
    s.e(x, y + t * .32, t * .46, t * .34, v)
    for a in (-1, 1):
        s.e(x + a * t * .34, y - t * .1, t * .13, t * .16, (214, 200, 90) if q == 'chat' else (50, 36, 30))
        s.e(x + a * t * .34, y - t * .1, t * .06 if q == 'chat' else t * .08, t * .13, (24, 22, 26))
        s.e(x + a * t * .3, y - t * .15, t * .035, t * .035, (255, 255, 255))
        if q == 'chat':
            for k in (-1, 0, 1):
                s.l((x + a * t * .3, y + t * .3 + k * t * .05, x + a * t * .95, y + t * .26 + k * t * .15), (240, 240, 244), 2)
        s.d.arc([k * Z for k in (x + a * t * .12 - t * .12, y + t * .26, x + a * t * .12 + t * .12, y + t * .48)], 10, 170, (70, 50, 50), int(t * .05 * Z))
    s.e(x, y + t * .22, t * .11, t * .075, (230, 130, 140) if q == 'chat' else (40, 30, 30))
    s.r(x - t * .5, y + t * .66, x + t * .5, y + t * .8, (232, 92, 80) if q == 'chien' else (84, 160, 170), t * .06)
    return [round(min(1, max(0, v)), 4) for v in ((x - t * 1.05) / W, (y - t * 1.1) / H, (x + t * 1.05) / W, (y + t * 2.4) / H)]


DECOR = dict(plage=plage, montagne=montagne, neige=lambda s: montagne(s, 1), foret=foret, automne=foret, ville=ville, fete=fete, noel=lambda s: fete(s, 1), jardin=jardin, lac=lac, montgolfiere=lac)
VU = dict(plage=['plage', 'mer'], montagne=['montagne', 'nuages'], neige=['montagne', 'neige'], foret=['forêt', 'arbre'], automne=['forêt', 'feuilles d’automne'], ville=['route'],
          fete=['cadeaux', 'ballons de fête'], noel=['sapin de Noël', 'cadeaux'], jardin=['fleurs'], lac=['lac', 'montagne'], montgolfiere=['montgolfière'], chat=['chat'], chien=['chien'])


def dessine(a):
    p, decor, qui, graine, effet, tour = a
    g = random.Random(graine)
    s = Toile(g)
    s.automne, s.gateau = decor == 'automne', 0
    ia = f"{p.split('/')[2][:4] if effet != 'scan' else 'scan'}-{decor}-{''.join(qui)}"
    if qui and ia in IA:
        return fini(p, Image.open(f'{FONDS}/ia/{ia}.jpg').convert('RGB'), [[q, *c] for q, c in IA[ia].items()], [], effet)
    if FONDS:
        L = PH[decor]
        im = Image.open(f'{FONDS}/{L[tour % len(L)]}.jpg').convert('RGB')
        if tour >= len(L):   # deuxième usage : retournée et recadrée
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            im = im.crop((int(im.width * .1), int(im.height * .08), im.width, int(im.height * .92)))
        if decor in CADRES:
            c = CADRES[decor][tour % len(L)]
            c = [round(v, 4) for v in ((1 - c[2], c[1], 1 - c[0], c[3]) if tour >= len(L) else c)]
            return fini(p, im, [], [[decor, *c]], effet)
        if not qui:
            return fini(p, im, [], [], effet)
        s.im = ImageOps.fit(im, (W * Z, H * Z), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5))
        s.d = ImageDraw.Draw(s.im)
    else:
        if decor in CADRES:
            qui, decor = [decor], 'jardin'
        DECOR[decor](s)
    F, A, n = [], [], len(qui)
    gens, betes = [q for q in qui if q in GENS], [q for q in qui if q not in GENS]
    for k, q in enumerate(gens):
        t = {1: 150, 2: 125, 3: 108}.get(len(gens), 90)
        x = W * (k + 1) / (len(gens) + 1) if len(gens) > 1 else g.choice((360, 600, 820))
        F.append([q, *personne(s, q, x + g.randint(-20, 20), 440 + (1 - GENS[q][6]) * 200 + g.randint(-14, 14), t)])
    if s.gateau:
        gateau(s)
    for q in betes:
        x, t = (g.choice((170, 1030)), 84) if gens else (g.randint(480, 720), 150)
        A.append([q, *bete(s, q, x, 560 if gens else 400, t)])
    return fini(p, s.im.resize((W, H), Image.LANCZOS), F, A, effet)


def fini(p, im, F, A, effet):
    if effet == 'flou':
        im = im.filter(ImageFilter.GaussianBlur(16))
    if effet == 'noir':
        im = Image.new('RGB', im.size, (6, 6, 8))
    if effet == 'scan':
        q = im.convert('L')
        im = Image.merge('RGB', [q.point(lambda v, m=m, b=b: int(b + v * m)) for m, b in ((.78, 48), (.7, 38), (.56, 30))])
        c = Image.new('RGB', (im.width + 60, im.height + 60), (246, 240, 226))
        c.paste(im, (30, 30))
        im = c
    if effet == 'copie':
        im = im.resize((im.width * 2 // 3, im.height * 2 // 3))
    os.makedirs(os.path.dirname(R + p), exist_ok=True)
    im.save(R + p, quality=88)
    q = im.resize((2, 2), Image.BOX)
    T = struct.pack('<I4HB', B.fnv(p), *((r >> 3) << 11 | (v >> 2) << 5 | b >> 3 for r, v, b in (q.getpixel((x, y)) for y in (0, 1) for x in (0, 1))), min(255, round(40 * im.width / im.height)))
    return p, F, A, os.path.getsize(R + p), T


def main():
    g = random.Random(11)
    # année, mois, premier jour, événement, décor, ville, ce que montre chaque photo : des initiales, rien, ou « @ » pour un animal
    E = [(2016, 7, 9, 'Vacances à la mer', 'plage', 0, ',,,'), (2017, 5, 14, 'Week-end à Lyon', 'ville', 2, ',,'), (2017, 10, 21, 'Balade en forêt', 'automne', 1, ',,'), (2018, 12, 25, 'Noël', 'noel', 2, ',,'),
         (2019, 2, 16, 'Ski à Annecy', 'neige', 1, ',,,'), (2019, 8, 10, 'Vacances à Saint-Malo', 'plage', 4, ',,,'), (2020, 5, 8, 'Au jardin', 'jardin', 2, ',,@chat,'), (2020, 9, 12, 'Au bord du lac', 'lac', 1, ',,,'),
         (2021, 7, 17, 'Feu d’artifice', 'ville', 3, ',,'), (2021, 12, 26, 'Noël', 'noel', 5, ',,@chat,'), (2022, 4, 23, 'Biscuit arrive', 'foret', 2, '@chien,,@chien,'), (2022, 8, 6, 'Vacances à la mer', 'plage', 0, ',,,'),
         (2023, 1, 28, 'Ski à Annecy', 'neige', 1, ',,,'), (2023, 10, 28, 'Balade en forêt', 'automne', 2, ',@chien,,'), (2023, 12, 26, 'Noël', 'noel', 2, ',,'), (2024, 5, 4, 'Week-end à Lyon', 'ville', 2, ',,,'),
         (2024, 8, 17, 'Randonnée', 'montagne', 1, ',,,,'), (2025, 4, 12, 'Au jardin', 'jardin', 2, ',@chat,,,@chien'), (2025, 7, 19, 'Vacances à Saint-Malo', 'plage', 4, ',,,ctlz,,'), (2025, 12, 26, 'Noël', 'noel', 5, 'lz,,@chat,'),
         (2026, 3, 21, 'Anniversaire de Léo', 'fete', 2, 'l,,'), (2026, 5, 23, 'Au jardin', 'jardin', 2, ',jz,,@chat'), (2026, 7, 11, 'Montgolfières', 'montgolfiere', 1, ',,,,,,'), (2026, 7, 25, 'Au bord du lac', 'lac', 1, ',,,,'), (2026, 8, 8, 'Randonnée', 'montagne', 1, ',,,,,'), (2026, 10, 24, 'Balade en forêt', 'automne', 3, 'ct,,z,@chien,,,,')]
    T, X = [], {}
    num, TOUR = 1000, {}

    def tour(d):
        TOUR[d] = TOUR.get(d, -1) + 1
        return TOUR[d]
    for a, m, j, ev, decor, v, Q in E:
        for k, q in enumerate(Q.split(',')):
            num += 1
            dec = q[1:] or decor if q[:1] == '@' else decor
            d = D.datetime(a, m, j, 10 + k, g.randint(0, 59), g.randint(0, 59)) + D.timedelta(days=0 if m == 12 else k // 3)
            p = f'/photo/{a}/{a}-{m:02} {ev}/IMG_{num}.jpg'
            T.append((p, dec, [] if q[:1] == '@' else list(q), num, '', tour(dec)))
            X[p] = (d, v, ev, dec)

    def plus(p, d, *a, v=2, ev='', s=1, t=None):
        T.append((p, *a, tour(a[0]) if t is None else t))
        X[p] = (d, v if s else None, ev, a[0])
    ref = lambda ev, k: [t for t in T if ev in t[0]][k]
    dups = []
    for ev, k in (('2026-08 Rand', 1), ('2026-07 Mont', 0), ('2024-08 Rand', 0), ('2025-07 Vac', 2)):   # mêmes images, réduites par une messagerie
        t = ref(ev, k)
        p = t[0].replace('.jpg', ' (copie).jpg')
        plus(p, X[t[0]][0], t[1], t[2], t[3], 'copie', v=X[t[0]][1], t=t[5])
        dups.append(['copie', [t[0], p]])
    for ev, k in (('2026-07 Mont', 2), ('2025-12 Noël', 1)):   # prises à la suite
        t, L = ref(ev, k), []
        for n in (1, 2):
            p = t[0].replace('.jpg', f'_{n}.jpg')
            plus(p, X[t[0]][0] + D.timedelta(seconds=2 * n), t[1], t[2], t[3] + n, '', v=X[t[0]][1], t=t[5])
            L.append(p)
        dups.append(['serie', [t[0], *L]])
    rat = {}
    for n, (decor, q, ef, y) in enumerate((('plage', [], 'flou', 2025), ('foret', [], 'noir', 2024), ('jardin', [], 'flou', 2025), ('ville', [], 'flou', 2024))):
        p = f'/photo/{y}/{y}-09 Divers/IMG_{2000 + n}.jpg'
        plus(p, D.datetime(y, 9, 3 + n, 15, 2), decor, q, 2000 + n, ef)
        rat[p] = [0 if ef == 'noir' else 2, 1.5]
    sc = []
    for n in range(8):
        p = f'/photo/Vieilles photos/scan_{n + 1:03}.jpg'
        plus(p, D.datetime(1, 1, 1), ('jardin', 'plage')[n // 4], [], 3000 + n, 'scan', s=0)
        sc.append(p)
    veri, priv = [], []
    for n in range(9):
        p = f'/photo/2026/2026-08 Plage/IMG_{4000 + n}.jpg'
        plus(p, D.datetime(2026, 8, 20 + n // 5, 11, 4 * n % 60), 'plage', [], 4000 + n, '', v=0)
        (veri if n < 6 else priv).append(p)
    corb = []
    for n in range(2):
        p = f'/photo/2025/2025-09 Divers/IMG_{5000 + n}.jpg'
        plus(p, D.datetime(2025, 9, 9 + n, 9, 9), 'ville', [], 5000 + n, '')
        corb.append(p)
    depot = [(f'/homes/{MOI}/Photos/A trier/photo_{n + 1}.jpg', d, q, 6000 + n, '', 2 + n) for n, (d, q) in enumerate((('lac', []), ('jardin', []), ('foret', []), ('montgolfiere', [])))]
    with ProcessPoolExecutor(6) as ex:
        Z_ = {r[0]: r[1:] for r in ex.map(dessine, T + depot, chunksize=4)}

    I = []
    for p, (d, v, ev, decor) in X.items():
        sur = d.year > 1
        I.append([p[7:], d.strftime('%Y-%m-%dT%H:%M:%S') if sur else '0000-00-00T12:00:00', int(sur), Z_[p][2] * 24, p])
    I.sort(key=lambda i: i[1], reverse=True)
    S = f'{R}/homes/{MOI}/SyPhotos'
    os.makedirs(S + '/ia', exist_ok=True)
    os.makedirs(S + '/sauvegardes', exist_ok=True)

    def ecrit(n, o):
        json.dump(o, open(f'{S}/{n}', 'w'), ensure_ascii=False)
    N = len(I)
    faces, groupes = {}, {q: GENS[q][0] for q in GENS}
    for p, (F, A, *_) in ((k, Z_[k]) for k in X):
        L = []
        for k, (q, *c) in enumerate(F):
            gid = groupes[q]
            if '/2026-10' in p and L == [] and len(F) == 1:
                gid = 'aa01bb02cc03'   # visage pas encore rattaché : l'app demande si c'est la même personne
            L.append([f'{B.fnv(p + q):08x}{k:04x}', gid, *c])
        if L:
            faces[p] = L
    ids = [*groupes.values(), 'aa01bb02cc03']
    ecrit('index.json', dict(root='/photo/', total=N, items=I))
    ecrit('people.json', dict(people=[dict(id=i, cover='', years=[], photos=[]) for i in ids], faces=faces, scanned=N, hints=[dict(a='aa01bb02cc03', b=groupes['z'], s=.62)]))
    par = {i[4]: i for i in I}
    ecrit('private.json', dict(root='/photo/', items=[[p, .62, .1, 'ventre', par[p][1], 1, par[p][3], p[7:]] for p in veri + priv], scanned=N, total=N, ou={}))
    ecrit('lieux.json', dict(v=VILLES, f={p: x[1] for p, x in X.items() if x[1] is not None}))
    t = [f for _, L in mots.R for f, _ in L]
    ecrit('objets.json', dict(t=t, r=[[n, len(L)] for n, L in mots.R], f={p: [t.index(m) for m in VU[x[3]] if m in t] for p, x in X.items() if p not in rat}, fait=N, total=N))
    AN = {p: [[f'an{B.fnv(p):08x}', 'gchat' if q == 'chat' else 'gchien', q, *c] for q, *c in Z_[p][1]] for p in X if Z_[p][1]}
    def rond(g):   # comme le moteur : un petit portrait dans les données
        p, a = min(((p, a[0]) for p, a in AN.items() if a[0][1] == g), key=lambda x: x[0].replace('IMG_', '') if g == 'gchat' else -B.fnv(x[0]))
        im = Image.open(R + p)
        im = ImageOps.fit(im.crop([round(v * k) for v, k in zip(a[3:], (im.width, im.height) * 2)]), (160, 160))
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=88)
        return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    ecrit('animaux.json', dict(g=[['gchat', 'chat', rond('gchat')], ['gchien', 'chien', rond('gchien')]], f=AN))
    ecrit('dups.json', dict(groups=dups))
    ecrit('ratees.json', dict(f=rat, seuil=20, fait=N, total=N))
    ecrit('scans.json', dict(g=[sc[:4], sc[4:]]))
    TG = ['famille', 'vacances', 'mamie', 'sport', 'à imprimer']
    ecrit('tags.json', dict(t=TG, f={p: L for p, x in X.items() for L in [[k for k, ok in enumerate((len(Z_[p][0]) > 2, 'Vacances' in x[2], any(f[0] == 'j' for f in Z_[p][0]), x[3] in ('neige', 'montagne'), B.fnv(p) % 9 == 0)) if ok]] if L}))
    ecrit('tag-visages.json', dict(p={}, g={}))
    open(S + '/teintes.bin', 'wb').write(b''.join(Z_[p][3] for p in X))
    ecrit('config.json', dict(v=1, proprietaire=MOI, dossiers=['/photo'], ignores=[], perso=0, comptes=[MOI, 'thomas', 'jeanne'], analyse=1, modeles=dict(visages='yunet'), licences={}))
    now = D.datetime.now()
    ms = int(now.timestamp() * 1000)
    vis = lambda q: sum(1 for p in X if p not in veri + priv + corb and any(f[0] == q for f in Z_[p][0]))
    g_ = lambda q: groupes[q]
    alb = lambda n, k, u, f: dict(n=n, t=ms - k, p={p: 1 for p, x in X.items() if p not in veri + priv + corb and f(p, x)}, u=u)
    ecrit('corrections.json', dict(
        names={GENS[q][0]: GENS[q][1] for q in GENS}, merges={}, rejects={}, pets=dict(gchat='Pixel', gchien='Biscuit'),
        self={MOI: g_('c')}, births={g_('c'): dict(d='1988-02-11'), g_('t'): dict(d='1986-09-30'), g_('l'): dict(d='2018-03-21'), g_('z'): dict(d='2020-01-24'), g_('j'): dict(d='1957-01-08')},
        links={f"{g_('c')}|{g_('t')}": 'conjoint', f"{g_('c')}|{g_('l')}": 'enfant', f"{g_('c')}|{g_('z')}": 'enfant', f"{g_('c')}|{g_('j')}": 'parent'},
        reviews={p: 'private' for p in priv}, trash={p: dict(t=ms - 86400000 * 3, p=p[7:], d=par[p][1], ok=1, s=par[p][3], f='') for p in corb},
        albums=dict(a1=alb('Les plus belles vacances', 9, ['thomas', 'jeanne'], lambda p, x: 'Vacances' in x[2]), a2=alb('Pour Mamie', 8, ['jeanne'], lambda p, x: any(f[0] == 'j' for f in Z_[p][0])), a3=alb('Pixel et Biscuit', 7, [], lambda p, x: bool(Z_[p][1]))),
        tagno={'|' + x: 1 for x in TG}, favs={p: 1 for p, x in X.items() if p not in veri + priv + corb and x[3] != 'noel' and B.fnv(p) % 6 == 0}, partage=dict(thomas=dict(m='tout'), jeanne=dict(m='lui', p=g_('z'))),
        settings=dict(partageOk=1, ratees=1, datescans=1, names=1, theme='dark', blur=0, hide=['videos'])))
    ecrit('ia/partage-etat.json', dict(comptes=['jeanne', 'leo', 'thomas'], pret=True, feu=True, thomas=dict(ouvert=1, demande=1, visibles=N - len(veri + priv + corb), regle=['tout', None]), jeanne=dict(ouvert=1, demande=1, visibles=vis('z'), regle=['lui', g_('z')])))
    mj = now.isoformat(timespec='seconds')
    ecrit('ia/etat.json', dict(debut=mj, fin=mj, maj=mj, encours=0, erreur='', faites=6, reste=0, intimeFini=1, nb=N, prog={k: [N, N] for k in ('visages', 'intime', 'animaux', 'objets', 'image')}, go=0, vis=0, v='0.1.0'))
    P = [('raid', 'Matériel', 'Protection contre une panne de disque', 'ok', 'Tous les disques répondent et se protègent entre eux.'), ('disques', 'Matériel', 'Disques', 'ok', '4 disques en bon état, 38 °C au plus.'), ('place', 'Matériel', 'Place libre', 'ok', '5,2 To libres, 54 % utilisés.'),
         ('tel-camille', 'Envoi des téléphones', MOI, 'ok', 'Photo la plus récente : aujourd’hui.'), ('tel-thomas', 'Envoi des téléphones', 'thomas', 'ok', 'Photo la plus récente : hier.'), ('tel-jeanne', 'Envoi des téléphones', 'jeanne', 'warn', 'Photo la plus récente : il y a 21 jours. Ouvre Synology Photos sur ce téléphone et vérifie la sauvegarde.'),
         ('analyse', 'Tâches de l’app', 'Analyse des photos', 'ok', 'À jour.'), ('reponses', 'Copies', 'Copie quotidienne de tes réponses', 'ok', '30 copies.'), ('hors', 'Copies', 'Copie des photos hors du NAS', 'info', 'SyPhotos ne la vérifie pas. Garde toujours une copie ailleurs, par exemple avec Hyper Backup.')]
    ecrit('ia/sante.json', dict(maj=mj, points=[dict(k=k, g=a, n=n, e=e, d=d, **(dict(u=n) if k[:4] == 'tel-' else {})) for k, a, n, e, d in P], disques=[], tel=[], alertes=[]))
    ecrit('sauvegardes/liste.json', [dict(f=f'{x}.json', j=str(x), t=f'{x}T03:00:00', names=5, merges=2, reviews=3, tags=14, dates=6, faces=1, albums=3) for k in range(5) for x in [now.date() - D.timedelta(days=k)]])
    print(N, 'photos dans', R)


if __name__ == '__main__':
    main()
