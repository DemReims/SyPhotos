"""Page « État du NAS » : disques, place libre, envoi des téléphones et tâches de l'app. Lecture seule, sans droit particulier.
   Un problème vu deux fois de suite devient une alerte dans l'app et une seule notification DSM, au propriétaire."""
import glob, os, re, subprocess, time
import base as B

MOIS = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()


def lire(p, d=''):
    try:
        return open(p).read().strip()
    except OSError:
        return d


def jour(t):
    x = time.localtime(t)
    return f"{'1er' if x.tm_mday == 1 else x.tm_mday} {MOIS[x.tm_mon - 1]} {x.tm_year}"


def disques(base='/run/synostorage/disks'):
    L = []
    for d in sorted(glob.glob(base + '/sd*') + glob.glob(base + '/sata*') + glob.glob(base + '/nvme*')):
        r = lambda k: lire(f'{d}/{k}')
        num = lambda k: int(r(k)) if re.fullmatch(r'-?\d+', r(k)) else 0
        mal = any(r(k) not in ('', 'normal', 'not_support') for k in ('smart', 'seq_status', 'unc_status', 'predict_status', 'reset_fail_status', 'timeout_status'))
        b, t = num('bad_sec_ct'), num('temperature')
        L.append(dict(n=os.path.basename(d), modele=r('model'), temp=t, e='bad' if mal else 'warn' if b > 0 or t >= 55 else 'ok', d='anomalie signalée par DSM' if mal else f'{b} secteurs défectueux' if b > 0 else f'{t} °C' + (', trop chaud' if t >= 55 else '')))
    return L


def grappe(txt):
    if re.search(r'\[[U_]*_[U_]*\]', txt):
        return 'bad', 'Un disque manque dans la grappe : les photos ne sont plus protégées contre une autre panne.'
    m = re.search(r'(resync|check|recovery|reshape)\s*=\s*([\d.]+)%', txt)
    if m:
        return 'run', ('Reconstruction' if m[1] == 'recovery' else 'Vérification périodique des disques') + ' en cours, ' + m[2].replace('.', ',') + ' %.'
    return ('ok', 'Tous les disques répondent et se protègent entre eux.') if re.search(r'\[UU+\]', txt) else ('info', 'Un seul disque, ou état illisible : pas de protection contre une panne.')


def telephones(cf, av):
    """Photo la plus récente par compte. Le parcours est long : une fois toutes les 6 heures."""
    if av.get('telT', 0) > time.time() - 21600 and av.get('tel'):
        return av['tel'], av['telT']
    L, old = [], {x['u']: x for x in av.get('tel') or []}
    for u in dict.fromkeys([cf['proprietaire'], *cf['comptes']]):
        n = m = 0
        try:
            b = B.reel(f'/homes/{u}/Photos/MobileBackup')
        except FileNotFoundError:
            continue
        for d, s, f in os.walk(b):
            s[:] = [x for x in s if x != '@eaDir']
            for x in f:
                if B.ext(x) in B.IMG | B.VID:
                    try:
                        t = os.stat(f'{d}/{x}').st_mtime
                    except OSError:
                        continue
                    n += 1
                    m = t if m < t <= time.time() else m
        o = old.get(u) or {}
        if n or o:   # les fichiers copiés peuvent avoir quitté ce dossier : la dernière date connue est gardée
            L.append(dict(u=u, n=max(n, o.get('n', 0)), t=max(int(m), o.get('t', 0))))
    return L, int(time.time())


def points(cf, r, co, av):
    P = []
    add = lambda k, g, n, e, d, **x: P.append(dict(k=k, g=g, n=n, e=e, d=d, **x))
    dq = disques()
    add('raid', 'Matériel', 'Protection contre une panne de disque', *grappe(lire('/proc/mdstat')))
    mal = [x for x in dq if x['e'] != 'ok']
    add('disques', 'Matériel', 'Disques', 'bad' if any(x['e'] == 'bad' for x in mal) else 'warn' if mal else 'ok' if dq else 'info',
        ' · '.join(f"{x['n']} : {x['d']}" for x in mal) or (f"{len(dq)} disques en bon état, {max(x['temp'] for x in dq)} °C au plus." if dq else 'État illisible sur ce modèle.'))
    v = os.statvfs(B.data())
    p = 100 - 100 * v.f_bavail / v.f_blocks
    add('place', 'Matériel', 'Place libre', 'bad' if p > 93 else 'warn' if p > 85 else 'ok', f'{v.f_bavail * v.f_frsize / 1e12:.1f} To libres, {p:.0f} % utilisés.'.replace('.', ',', 1))
    tel, tt = telephones(cf, av)
    suivi, lim = r.get('suiviTel') or [cf['proprietaire'], *cf['comptes']], r['telSeuil']
    for x in tel:
        j, s = int((time.time() - x['t']) / 86400), x['u'] in suivi
        add('tel-' + x['u'], 'Envoi des téléphones', x['u'], 'info' if not s else 'warn' if j > lim else 'ok', f"Photo la plus récente : {jour(x['t'])}" + (f', il y a {j} jours.' if j > 1 else '.') + (' Ouvre Synology Photos sur ce téléphone et vérifie la sauvegarde.' if s and j > lim else ''), u=x['u'])
    et = B.lit('ia/etat.json', {})
    if cf['analyse']:
        add('analyse', 'Tâches de l’app', 'Analyse des photos', 'info' if not r['ia'] else 'bad' if et.get('erreur') else 'run' if et.get('encours') else 'ok',
            'Coupée dans les réglages.' if not r['ia'] else 'Arrêtée sur une erreur : ' + et['erreur'] if et.get('erreur') else 'En cours.' if et.get('encours') else 'À jour.')
    L = B.lit('sauvegardes/liste.json', [])
    add('reponses', 'Copies', 'Copie quotidienne de tes réponses', 'ok' if L else 'info', f"{len(L)} copie{'s' * (len(L) > 1)}." if L else 'La première suivra ta première réponse dans l’app.')
    add('hors', 'Copies', 'Copie des photos hors du NAS', 'info', 'SyPhotos ne la vérifie pas. Garde toujours une copie ailleurs, par exemple avec Hyper Backup.')
    sc = [u for u, x in B.lit('ia/partage-etat.json', {}).items() if isinstance(x, dict) and x.get('souci')]
    if sc:
        add('partage', 'Tâches de l’app', 'Accès de la famille', 'bad', 'Accès gardé fermé pour ' + ', '.join(sc) + '.')
    return P, dq, tel, tt


def notifie(k, u):
    """Les textes sont ceux déclarés par le paquet (texts/) : DSM n'en accepte pas d'autres."""
    t = 'tel' if k.startswith('tel-') else 'materiel' if k in ('raid', 'disques', 'place') else 'tache'
    try:
        return subprocess.run(['/usr/syno/bin/synodsmnotify', '-c', 'SYNO.SDS.SyPhotos', '-l', 'warn', u, 'SyPhotos:alerte:titre', 'SyPhotos:alerte:' + t], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def main(cf):
    co, av = B.corrections(), B.lit('ia/sante.json', {})
    r = B.reglages(co)
    P, dq, tel, tt = points(cf, r, co, av)
    vus, al = {x['k']: x for x in av.get('alertes', [])}, []
    for p in P:
        if p['e'] in ('bad', 'warn'):
            a = vus.get(p['k'], dict(k=p['k'], depuis=B.maintenant(), n=0))
            a.update(t=p['n'], d=p['d'], e=p['e'], g=p['g'], n=a['n'] + 1)
            if a['n'] >= 2 and not a.get('dit') and r['alerte'] and not B.RACINE and notifie(p['k'], cf['proprietaire']):
                a['dit'] = B.maintenant()
            al.append(a)
    B.ecrit('ia/sante.json', dict(maj=B.maintenant(), points=P, disques=dq, tel=tel, telT=tt, alertes=al))
