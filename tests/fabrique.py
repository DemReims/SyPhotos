"""Fabrique une petite photothèque de test : paysages, visages et vidéos dessinés. Aucune vraie photo.
   python3 fabrique.py <dossier>     demande Pillow, et ffmpeg pour la vidéo"""
import os, random, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFilter

R = sys.argv[1]
COULEURS = [(214, 170, 140), (150, 104, 78), (238, 200, 176), (112, 76, 58)]


def paysage(g, w=1200, h=800):
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    a, b = [tuple(g.randint(60, 255) for _ in range(3)) for _ in range(2)]
    for y in range(h):
        d.line((0, y, w, y), tuple(int(a[k] + (b[k] - a[k]) * y / h) for k in range(3)))
    for _ in range(5):
        x = g.randint(-200, w)
        d.polygon([(x, h), (x + g.randint(150, 400), g.randint(200, 600)), (x + g.randint(420, 800), h)], fill=tuple(g.randint(30, 200) for _ in range(3)))
    d.ellipse((900, 80, 1020, 200), fill=(255, 230, 120))
    for _ in range(300):
        x, y = g.randint(0, w), g.randint(h // 2, h)
        d.line((x, y, x + g.randint(-12, 12), y - g.randint(5, 30)), fill=tuple(g.randint(20, 220) for _ in range(3)), width=2)
    return im


def visage(im, p, x, y, t, g):
    """Un personnage dessiné, reconnaissable d'une image à l'autre : mêmes couleurs, mêmes proportions."""
    q = random.Random(p)
    peau, chev, yeux = COULEURS[p % 4], tuple(q.randint(10, 150) for _ in range(3)), tuple(q.randint(20, 120) for _ in range(3))
    s = Image.new('RGBA', (t * 3, t * 4))
    d = ImageDraw.Draw(s)
    fonce = lambda c, k: tuple(int(v * k) for v in c)
    e, o = .30 + q.random() * .1, .05 + q.random() * .03
    X, Y = t * 1.5, t * 1.9
    d.rectangle((X - t * .32, Y + t, X + t * .32, Y + t * 1.7), fill=fonce(peau, .8))
    d.ellipse((X - t * 1.02, Y - t * 1.4, X + t * 1.02, Y + t * (.2 + .7 * (p % 2))), fill=chev)
    d.ellipse((X - t * .8, Y - t * 1.1, X + t * .8, Y + t * 1.15), fill=peau)
    d.pieslice((X - t * .85, Y - t * 1.25, X + t * .85, Y - t * .1), 180, 360, fill=chev)
    for k in (-1, 1):
        a = X + k * t * e
        d.arc((a - t * .24, Y - t * .5, a + t * .24, Y - t * .1), 200, 340, fill=fonce(chev, .7), width=max(2, t // 14))
        d.ellipse((a - t * .19, Y - t * .27, a + t * .19, Y - t * .05), fill=(250, 250, 250))
        d.ellipse((a - t * .09, Y - t * .26, a + t * .09, Y - t * .06), fill=yeux)
        d.ellipse((a - t * .04, Y - t * .2, a + t * .04, Y - t * .12), fill=(5, 5, 5))
    d.polygon([(X - t * .05, Y - t * .1), (X + t * .05, Y - t * .1), (X + t * (.1 + o), Y + t * .3), (X - t * (.1 + o), Y + t * .3)], fill=fonce(peau, .9))
    d.ellipse((X - t * .1, Y + t * .24, X - t * .03, Y + t * .31), fill=fonce(peau, .5))
    d.ellipse((X + t * .03, Y + t * .24, X + t * .1, Y + t * .31), fill=fonce(peau, .5))
    d.chord((X - t * .3, Y + t * .38, X + t * .3, Y + t * .78), 10, 170, fill=(170, 50, 60))
    s = s.filter(ImageFilter.GaussianBlur(t / 45)).rotate(g.uniform(-6, 6), Image.BICUBIC)
    im.paste(s, (int(x - X), int(y - Y)), s)


def range_(im, p, quand=None, gps=None, tags=None, q=90, sur=True):
    p = R + '/' + p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    e = Image.Exif()
    k = {}
    if quand:
        e.get_ifd(0x8769)[0x9003] = quand
    if gps:
        dms = lambda v: (int(v), int(v % 1 * 60), round(v * 60 % 1 * 60, 2))
        e.get_ifd(0x8825).update({1: 'N' if gps[0] >= 0 else 'S', 2: dms(abs(gps[0])), 3: 'E' if gps[1] >= 0 else 'W', 4: dms(abs(gps[1]))})
    if tags:
        k['xmp'] = ('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:subject><rdf:Bag>' + ''.join(f'<rdf:li>{t}</rdf:li>' for t in tags) + '</rdf:Bag></dc:subject></rdf:Description></rdf:RDF></x:xmpmeta>').encode()
    im.save(p, quality=q, exif=e, **k)
    t = time.time() - 86400 * 40
    os.utime(p, (t, t))
    return p


def main():
    g = random.Random(5)
    LIEUX = [(48.857, 2.352), (45.764, 4.836), (43.70, 7.26)]
    for n in range(24):
        im = paysage(g)
        P = [n % 3] + ([(n + 1) % 3] if n % 4 == 0 else [])
        for j, p in enumerate(P):
            visage(im, p, 330 + j * 480, 420, g.randint(120, 170), g)
        range_(im, f'photo/{2019 + n // 8}/{2019 + n // 8}-0{n % 8 + 1} Vacances/IMG_{n:04}.jpg', f'{2019 + n // 8}:0{n % 8 + 1}:{n % 27 + 1:02} 1{n % 9}:20:3{n % 9}', LIEUX[n % 3], ['famille', 'Zoé'] if n % 3 == 0 else ['mer'] if n % 5 == 0 else None)
    a = paysage(g)
    range_(a, 'photo/2022/Noël/IMG_1000.jpg', '2022:12:25 10:00:00')
    range_(a.resize((900, 600)), 'photo/2022/Noël/copie de IMG_1000.jpg', '2022:12:25 10:00:00', q=80)
    range_(paysage(g), 'photo/Divers/20230704_153000.jpg')
    range_(paysage(g), 'photo/2018/sans date.jpg')
    range_(Image.new('RGB', (800, 600), (4, 4, 4)), 'photo/2021/noire.jpg', '2021:05:05 11:11:11')
    range_(paysage(g).filter(ImageFilter.GaussianBlur(25)), 'photo/2021/floue.jpg', '2021:05:06 11:11:11')
    for u, n0 in (('proprio', 2000), ('zoe', 3000)):
        for n in range(3):
            range_(paysage(g), f'homes/{u}/Photos/MobileBackup/iPhone/2024/06/IMG_{n0 + n}.jpg', f'2024:06:1{n} 09:00:0{n}')
        range_(paysage(g), f'homes/{u}/Photos/A trier/depot_{u}.jpg', '2024:07:01 09:00:00')
    os.makedirs(R + '/homes/leo/Photos', exist_ok=True)
    v = R + '/photo/2023/2023-08 Plage/film.mp4'
    os.makedirs(os.path.dirname(v), exist_ok=True)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=size=640x360:rate=10:duration=3', '-metadata', 'creation_time=2023-08-10T10:00:00Z', '-pix_fmt', 'yuv420p', v], check=True)


if __name__ == '__main__':
    main()
