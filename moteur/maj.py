"""Mises à jour : regarde une fois par jour les versions publiées sur GitHub et prépare le paquet. N'installe jamais rien : la personne décide dans l'app.
   Le paquet n'est gardé que si son empreinte SHA-256, son nom et sa version sont ceux annoncés. Aucune information n'est envoyée."""
import hashlib, io, json, os, re, tarfile, time, urllib.request
import base as B

ADR = 'https://api.github.com/repos/DemReims/SyPhotos/releases?per_page=20'
LIENS = 'https://github.com/DemReims/SyPhotos/releases/download/'
PAGE = 'https://github.com/DemReims/SyPhotos/releases/tag/'
NOM = re.compile(r'SyPhotos-(\d{1,4}\.\d{1,4}\.\d{1,4})-(\d{1,6})\.spk')
JOUR, REPRISE, MAX = 20 * 3600, 2 * 3600, 60 << 20


def installee():
    try:
        with open(B.ICI + '/VERSION') as f:
            return f.read().strip()
    except OSError:
        return ''


def num(v):
    return tuple(int(x) for x in re.findall(r'\d+', v))


def lit_url(url, limite):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'SyPhotos'}), timeout=30) as r:
        b = r.read(limite + 1)
    if len(b) > limite:
        raise ValueError('fichier trop gros')
    return b


def choisit(L, v):
    """La plus récente version publiée, plus récente que celle installée, avec un paquet au bon nom et une empreinte. None s'il n'y en a pas."""
    R = []
    for r in L if isinstance(L, list) else []:
        if not isinstance(r, dict) or r.get('draft'):
            continue
        for a in r.get('assets') or []:
            m = NOM.fullmatch(str(a.get('name')))
            h = re.fullmatch(r'sha256:([0-9a-f]{64})', str(a.get('digest')))
            if m and h and r.get('tag_name') == 'v' + m[1] and a.get('browser_download_url') == f'{LIENS}v{m[1]}/{m[0]}' and isinstance(a.get('size'), int) and 0 < a['size'] <= MAX:
                R.append(dict(n=f'{m[1]}-{m[2]}', nom=m[0], sha=h[1], taille=a['size'], lien=a['browser_download_url'], page=PAGE + 'v' + m[1], date=str(r.get('published_at') or '')[:10], notes=notes(r.get('body'))))
    R = [x for x in R if num(x['n']) > num(v)]
    return max(R, key=lambda x: num(x['n'])) if R else None


def notes(t):
    """Les lignes « - … » avant la rubrique d'installation, sans mise en forme : l'app les affiche comme du simple texte."""
    t = re.split(r'(?m)^#+ *Installer', str(t or ''))[0]
    return [re.sub(r'\*\*|`', '', x).strip()[:400] for x in re.findall(r'(?m)^[-*] +(.+)$', t)][:20]


def infos(b):
    """Le fichier INFO du paquet, après contrôle de son contenu."""
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        I = dict(re.findall(r'(?m)^(\w+)="(.*)"\s*$', t.extractfile('INFO').read().decode('utf8', 'replace')))
        if hashlib.md5(t.extractfile('package.tgz').read()).hexdigest() != I.get('checksum'):
            raise ValueError('paquet abîmé')
    return I


def dsm():
    """Version de DSM, comme (7, 2, 64570). () si elle est inconnue."""
    try:
        with open('/etc.defaults/VERSION') as f:
            d = dict(re.findall(r'(?m)^(\w+)="(.*)"', f.read()))
        return num(d['majorversion']) + num(d['minorversion']) + num(d['buildnumber'])
    except (OSError, KeyError):
        return ()


def range_(garde=''):
    """Ne garde que le paquet proposé."""
    d = B.data() + '/maj'
    for f in os.listdir(d) if os.path.isdir(d) else []:
        if f != garde and re.fullmatch(NOM.pattern + r'(\.tmp)?', f):
            os.unlink(d + '/' + f)
    if os.path.isdir(d) and not os.listdir(d):
        os.rmdir(d)


def prepare(x):
    p = f"{B.data()}/maj/{x['nom']}"
    try:
        with open(p, 'rb') as f:
            b = f.read()
        la = hashlib.sha256(b).hexdigest() == x['sha']
    except OSError:
        la = False
    if not la:
        b = lit_url(x['lien'], x['taille'])
        if len(b) != x['taille'] or hashlib.sha256(b).hexdigest() != x['sha']:
            raise ValueError('empreinte différente')
    I = infos(b)
    if I.get('package') != 'SyPhotos' or I.get('version') != x['n']:
        raise ValueError('ce n’est pas le paquet annoncé')
    if not la:
        os.makedirs(os.path.dirname(p), 0o700, exist_ok=True)
        with open(p + '.tmp', 'wb') as f:
            f.write(b)
        os.replace(p + '.tmp', p)
    d = dsm()
    if d and num(I.get('os_min_ver', '')) > d:
        x['dsm'] = I['os_min_ver']   # l'app demande d'abord la mise à jour de DSM
    x['f'] = 'maj/' + x['nom']


def main(r):
    v = installee()
    if not v or B.RACINE and ADR.startswith('https://'):
        return
    e = B.lit('ia/maj.json', {})
    if not r['maj']:
        if e:
            range_()
            os.unlink(B.data() + '/ia/maj.json')
        return
    age, go = time.time() - e.get('t', 0), r.get('majGo', 0)
    if e.get('v') == v and go == e.get('go', 0) and 0 <= age < (REPRISE if e.get('err') else JOUR):
        return
    s = dict(t=time.time(), maj=B.maintenant(), v=v, go=go)
    try:
        x = choisit(json.loads(lit_url(ADR, 8 << 20)), v)
        if x:
            s.update(x)
            prepare(s)
    except Exception as err:   # sans réseau, on garde ce qui était déjà prêt
        s['err'] = f'{type(err).__name__} {err}'[:160]
        if 'n' not in s and num(e.get('n', '')) > num(v):
            s.update({k: e[k] for k in ('n', 'nom', 'sha', 'taille', 'lien', 'page', 'date', 'notes', 'f', 'dsm') if k in e})
    range_(s['nom'] if s.get('f') else '')
    B.ecrit('ia/maj.json', s)
