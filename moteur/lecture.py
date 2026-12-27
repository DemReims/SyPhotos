"""Lit dans les fichiers, sans rien installer et sans rien modifier : date de prise de vue, position GPS et mots-clés."""
import datetime, os, re, struct, time
from base import IMG, ext

MOV = {'.mov', '.mp4', '.m4v', '.3gp'}
TETE = 262144


def tiff(b):
    """Dates et position d'un bloc EXIF : ({0x9003: '2024:05:01 12:00:00'}, (lat, lon) ou None). None si le bloc est illisible."""
    e = {b'II*\0': '<', b'MM\0*': '>'}.get(b[:4])
    if not e or len(b) < 8:
        return None

    def ifd(o):
        if o + 2 > len(b):
            return {}
        return {t: (ty, n, v, o + 2 + 12 * k + 8) for k in range(min(struct.unpack_from(e + 'H', b, o)[0], 300)) if o + 14 + 12 * k <= len(b)
                for t, ty, n, v in [struct.unpack_from(e + 'HHII', b, o + 2 + 12 * k)]}
    d0 = ifd(struct.unpack_from(e + 'I', b, 4)[0])
    d1 = ifd(d0[0x8769][2]) if 0x8769 in d0 else {}
    dates = {}
    for D in (d0, d1):
        for t in (0x132, 0x9003, 0x9004):
            if t in D and D[t][0] == 2 and D[t][1] < 200:
                dates[t] = b[D[t][2]:D[t][2] + D[t][1]].split(b'\0')[0].decode('latin1').strip()
    pos = None
    if 0x8825 in d0:
        g, z = ifd(d0[0x8825][2]), []
        for r, c, neg, top in ((1, 2, b'S', 90), (3, 4, b'W', 180)):
            if r in g and c in g and g[c][1] >= 3 and g[c][2] + 24 <= len(b):
                q = struct.unpack_from(e + '6I', b, g[c][2])
                v = sum(q[2 * k] / q[2 * k + 1] / 60 ** k if q[2 * k + 1] else 0 for k in range(3))
                if 0 <= v <= top:
                    z.append(-v if b[g[r][3]:g[r][3] + 1].upper() == neg else v)
        if len(z) == 2 and abs(z[0]) + abs(z[1]) > .001:
            pos = (round(z[0], 5), round(z[1], 5))
    return dates, pos


def exif(b):
    k = b.find(b'Exif\0\0')
    while k >= 0:
        r = tiff(b[k + 6:k + 6 + 65536])
        if r:
            return r
        k = b.find(b'Exif\0\0', k + 6)


def film(f, taille):
    """(date locale, position) d'un MOV ou MP4."""
    o = 0
    while o + 8 <= taille:
        f.seek(o)
        h = f.read(16)
        n, t = struct.unpack('>I4s', h[:8])
        if n == 1 and len(h) == 16:
            n = struct.unpack('>Q', h[8:16])[0]
        if t == b'moov':
            f.seek(o)
            b = f.read(min(n or taille, 1 << 24))
            d, pos = '', None
            m = re.search(rb'([+-]\d{1,2}\.\d{2,8})([+-]\d{1,3}\.\d{2,8})(?:[+-][\d.]+)?(?:CRS[^/]*)?/', b)
            if m and abs(float(m[1])) <= 90 and abs(float(m[2])) <= 180 and abs(float(m[1])) + abs(float(m[2])) > .001:
                pos = (round(float(m[1]), 5), round(float(m[2]), 5))
            m = re.search(rb'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)[+-]\d\d:?\d\d', b)
            k = b.find(b'mvhd')
            if m:
                d = m[1].decode()
            elif k > 0:
                s = struct.unpack_from('>Q' if b[k + 4] else '>I', b, k + 8)[0] - 2082844800
                if s > 6e8:
                    d = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(s))
            return d, pos
        if n < 8:
            break
        o += n
    return '', None


def forme(p):
    """Largeur / hauteur d'une vidéo MOV ou MP4 telle qu'elle doit être affichée, rotation comprise. 0 si on ne sait pas."""
    try:
        n = os.path.getsize(p)
        with open(p, 'rb') as f:
            o = 0
            while ext(p) in MOV and o + 8 <= n:
                f.seek(o)
                h = f.read(16)
                z, t = struct.unpack('>I4s', h[:8])
                if z == 1 and len(h) == 16:
                    z = struct.unpack('>Q', h[8:16])[0]
                if t == b'moov':
                    f.seek(o)
                    b = f.read(min(z or n, 1 << 24))
                    k = b.find(b'tkhd')
                    while k > 0:
                        q = k + (92 if b[k + 4] else 80)   # largeur et hauteur suivent la matrice de rotation
                        w, l = (x / 65536 for x in struct.unpack_from('>II', b, q))
                        a, c = (abs(x) for x in struct.unpack_from('>ii', b, q - 36))
                        if w and l:
                            return round(l / w if c > a else w / l, 4)
                        k = b.find(b'tkhd', k + 4)
                    return 0
                if z < 8:
                    break
                o += z
    except (OSError, struct.error, IndexError):
        pass
    return 0


def mots(b):
    """Mots-clés déjà écrits dans le fichier (XMP dc:subject, sinon IPTC)."""
    from xml.sax.saxutils import unescape
    L = []
    for m in re.finditer(rb'<dc:subject>(.*?)</dc:subject>', b, re.S):
        L += [unescape(x.decode('utf8', 'replace'), {'&quot;': '"', '&apos;': "'", '&#39;': "'"}).strip() for x in re.findall(rb'<rdf:li[^>]*>([^<]*)</rdf:li>', m[1])]
    if not L:
        k = b.find(b'Photoshop 3.0\0')
        while k >= 0 and (k := b.find(b'\x1c\x02\x19', k)) >= 0:
            n = int.from_bytes(b[k + 3:k + 5], 'big')
            if n > 256:
                break
            x = b[k + 5:k + 5 + n]
            try:
                L.append(x.decode('utf8').strip())
            except UnicodeDecodeError:
                L.append(x.decode('latin1').strip())
            k += 5 + n
    return [x for x in dict.fromkeys(L) if x and len(x) <= 80 and x.isprintable()][:60]


def propre(s):
    """'2024:05:01 12:00:00' -> '2024-05-01T12:00:00', '' si la date est absurde ou factice."""
    m = re.match(r'(\d{4})[:/-](\d\d)[:/-](\d\d)[ T](\d\d):(\d\d):(\d\d)', s or '')
    if not m:
        return ''
    try:
        d = datetime.datetime(*map(int, m.groups()))
    except ValueError:
        return ''
    return d.isoformat() if 1900 <= d.year and d <= datetime.datetime.now() + datetime.timedelta(2) and not (d.month == d.day == 1 and d.hour == d.minute == d.second == 0) else ''


def du_nom(b):
    """Date écrite dans le nom du fichier : IMG_20240501_120000, 2024-05-01 12.00.00, Screenshot_2024-05-01…"""
    for r, o in ((r'(?<!\d)((?:19|20)\d\d)[-_.]?([01]\d)[-_.]?([0-3]\d)[-_ T.à]{1,4}([0-2]\d)[-_.:hH]?([0-5]\d)[-_.:mM]?([0-5]\d)', (1, 2, 3, 4, 5, 6)),
                 (r'(?<!\d)([0-3]\d)[-_.]?([01]\d)[-_.]?((?:19|20)\d\d)[-_ ]([0-2]\d)[-_.:]?([0-5]\d)[-_.:]?([0-5]\d)(?!\d)', (3, 2, 1, 4, 5, 6))):
        m = re.search(r, b)
        d = m and propre('%s-%s-%sT%s:%s:%s' % tuple(m[k] for k in o))
        if d:
            return d
    m = re.search(r'(?<!\d)((?:19|20)\d\d)[-_.]?([01]\d)[-_.]?([0-3]\d)(?!\d)', b)
    return (m and propre('%s-%s-%sT12:00:00' % m.groups())) or ''


def du_dossier(p):
    """(année, mois) d'après les dossiers : 2024/05, 2024/2024-05 Vacances, 2024-05-12 Noël…"""
    y = mo = 0
    for d in p.split('/')[:-1]:
        m = re.match(r'((?:19|20)\d\d)(?:[-_. ]([01]\d)(?!\d))?', d)
        if m:
            y, mo = int(m[1]), int(m[2] or 0) or (mo if int(m[1]) == y else 0)
        elif y and re.match(r'(0[1-9]|1[0-2])(?!\d)', d):
            mo = int(d[:2])
    return y, mo if mo <= 12 else 0


def fiche(p, s):
    """[date, date sûre 0|1, latitude, longitude, [mots-clés]] d'un fichier."""
    e, d, pos, L = ext(p), '', None, []
    try:
        with open(p, 'rb') as f:
            if e in IMG:
                b = f.read(TETE)
                r = exif(b)
                if not r and b[4:8] == b'ftyp' and s.st_size < 3e7:   # HEIC : le bloc EXIF peut être à la fin
                    b += f.read()
                    r = exif(b)
                if r:
                    d = propre(r[0].get(0x9003)) or propre(r[0].get(0x9004))
                    pos = r[1]
                if not d:
                    m = re.search(rb'photoshop:DateCreated(?:="|>)\s*(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)', b)
                    d = propre(m[1].decode()) if m else ''
                L = mots(b)
            elif e in MOV:
                d, pos = film(f, s.st_size)
                d = propre(d)
    except (OSError, struct.error, ValueError):
        pass
    ok = 1
    n = os.path.basename(p)
    if not d:
        d = du_nom(os.path.splitext(n)[0])
        ok = 1 if d else 0   # le jour écrit dans le nom est sûr, même sans l'heure
    return [d, ok, pos[0] if pos else None, pos[1] if pos else None, L]


def date(rel, s, x):
    """Date affichée : celle du fichier, sinon l'année et le mois du dossier, sinon le mois d'enregistrement (jamais présenté comme sûr)."""
    if x[0]:
        return x[0], x[1]
    y, m = du_dossier(rel)
    if y:
        return ('%04d-%02d-01T00:00:00' % (y, m) if m else '%04d-00-00T00:00:00' % y), 0
    t = time.localtime(s / 1e9)
    return ('%04d-%02d-01T00:00:00' % (t.tm_year, t.tm_mon) if t.tm_year > 1990 else '0000-00-00T00:00:00'), 0
