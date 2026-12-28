#!/usr/bin/env python3
"""SyPhotos, le moteur. Lancé toutes les 15 minutes par une tâche planifiée DSM, au nom du propriétaire (jamais en root).
   Un seul exemplaire tourne à la fois ; une extinction ne fait perdre que la photo en cours.
   Usage : syphotos.py            passe la main aussitôt et travaille à part
           syphotos.py --direct   travaille au premier plan et affiche ce qui se passe
           syphotos.py --direct --rapide   passage court, demandé par la veille (direct.py) après un ajout ou une réponse
           syphotos.py --etat     dit si tout est prêt, sans rien changer"""
import fcntl, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
import analyse, famille, fichiers, inventaire, juge, liens, maj, modeles, nommage, ordi, prives, sante, sauve, tele

HEURES = dict(matin=(7, 10), soir=(19, 23), nuit=(0, 6))


def heure(r):
    a, z = HEURES.get(r['iaQuand'], (0, 24))
    return a <= time.localtime().tm_hour < z


class Passage:
    def __init__(s, cf):
        s.cf, s.et = cf, B.lit('ia/etat.json', {})
        s.co = B.corrections()
        s.r = B.reglages(s.co)
        s.T = {}
        s.v = maj.installee()
        s.lot = dict(t0=time.time(), fait=0, visages=0, animaux=0, ecartees=0)
        s.derniers = []

    def relit(s):
        s.cf, s.co = B.config() or s.cf, B.corrections()
        s.r = B.reglages(s.co)

    def note(s, **k):
        s.et.update(k, maj=B.maintenant())
        B.ecrit('ia/etat.json', s.et)

    def entretien(s, rapide=False):
        """Le petit travail régulier, fait aussi pendant une longue analyse."""
        for nom, f in (('famille', lambda: famille.main(s.cf)), ('photos privées partagées', lambda: prives.main(s.cf)), ('télévision', lambda: tele.main(s.cf)), ('partages par lien', lambda: liens.utile(s.co) and liens.lance()), ('mises à jour', lambda: maj.main(s.r))) if rapide else (('sauvegarde', sauve.main), ('famille', lambda: famille.main(s.cf)), ('photos privées partagées', lambda: prives.main(s.cf)), ('télévision', lambda: tele.main(s.cf)), ('surveillance', lambda: sante.main(s.cf)), ('partages par lien', lambda: liens.utile(s.co) and liens.lance()), ('mises à jour', lambda: maj.main(s.r))):
            try:
                f()
            except Exception as e:   # une tâche secondaire en panne n'arrête pas les autres
                B.dit(nom, ':', type(e).__name__, e)

    def inventaire(s, A):
        s.relit()
        L = inventaire.main(s.cf, A.journaux())
        P, bouge = fichiers.prives(L, s.co, s.r['rangePrive'])
        if famille.demandes(s.cf, s.co) or bouge:
            L = inventaire.main(s.cf, A.journaux())
        ret = s.r.get('nomRetour', 0)
        if ret and ret != s.et.get('nomRetour'):
            bouge = nommage.remet(A.journaux())
            s.note(nomRetour=ret)
        else:
            bouge = nommage.passe(s.cf, s.r, s.co, A.journaux())
        if bouge:
            L = inventaire.main(s.cf, A.journaux())
            s.co = B.corrections()
        s.N = fichiers.arrivees(s.cf, s.r, s.co)
        s.P = P
        return L

    def attend(s, A, Q):
        """Arrivées à retenir : signalées par le contrôle, ou pas encore contrôlées. Répondre « Pas intime » dans l'app les libère."""
        rv = s.co.get('reviews') or {}
        voulu = s.cf['analyse'] and s.r['iaIntime'] != 'non'

        def f(k):
            if rv.get(k) == 'ok' or not voulu or k not in s.N:
                return False
            x = A.J['intime'].d.get(k)
            if x and x[1] and 'intime' in Q and 'objets' in Q and s.r['iaJuge'] and B.est_image(k) and (x[1][0] >= .1 or x[1][1] >= .12) and not A.J['objets'].a(k, '%d-%d|' % s.N[k][1:3] + Q['objets']):
                A.une(k, s.N[k], ['objets'], Q, s.r)   # empreinte dont le juge personnel a besoin, pour décider ou pour apprendre
            return x is None or 'intime' not in Q or analyse.signalee(A, k, s.r)
        return f

    def publie(s, A, L, Q):
        import lecture
        P = dict(s.P)
        for k, x in s.N.items():   # retenues avant l'import : visibles dans « À vérifier »
            if k in A.J['intime'].d and analyse.signalee(A, k, s.r):
                d, ok = lecture.date(x[0], x[2], lecture.fiche(x[3], os.stat(x[3]))) if os.path.exists(x[3]) else ('0000-00-00T00:00:00', 0)
                P[k] = dict(p=x[0], d=d, ok=ok, s=x[1])
        pre = f"/homes/{s.cf['proprietaire']}/Photos/{fichiers.DEPOT}/"
        for k, v in (s.co.get('reviews') or {}).items():   # ses dépôts gardés privés : laissés sur place, montrés dans « Privées »
            if v == 'private' and k.startswith(pre):
                try:
                    q = B.reel(k)
                    t = os.stat(q)
                    d, ok = lecture.date(k[len(pre) - len(fichiers.DEPOT) - 1:], t.st_mtime_ns, lecture.fiche(q, t))
                except OSError:
                    continue
                P[k] = dict(p=k[len(pre) - len(fichiers.DEPOT) - 1:], d=d, ok=ok, s=t.st_size, ou='/home' + k[len('/homes/' + s.cf['proprietaire']):])
        analyse.publie(A, L, s.cf, s.r, P, s.co.get('reviews') or {})

    def groupes(s, A, L, Q, relance=False):
        import personnes, tri
        if 'visages' in Q:
            n = personnes.main(A, Q['visages'].split('-')[0], s.r, relance)
            if relance:
                s.note(visTrouves=n, visFin=B.maintenant())
        if 'animaux' in Q:
            personnes.animaux(A)
        if 'image' in Q:
            tri.doublons(A)
            tri.ratees(A)
        if 'objets' in Q:
            tri.objets(A, len(L))
            tri.scans(A)
            if 'intime' in Q and s.r['iaJuge'] and juge.apprend(A, s.co, Q['intime']):
                A.juge = juge.avis(A, s.r)
                s.publie(A, L, Q)

    def illisibles(s, A, L):
        """ia/illisibles.json : {clé: heure}. « Réessayer » dans l'app les remet dans la file ; sinon elles ne bloquent rien."""
        av = B.lit('ia/illisibles.json', {})
        d = {k: t for k, t in av.items() if k in L}
        re = s.r.get('illRe') or 0
        if re and re != s.et.get('re'):   # une seule fois par demande
            s.note(re=re)
            for k in d:
                for j in A.journaux():
                    j.ote(k)
            d = {}
        d.update({k: time.time() for k in A.rates if k in L and k not in d})
        A.rates.clear()
        if d != av:
            A.flush()
            B.ecrit('ia/illisibles.json', d)

    def change(s):
        """Vrai quand l'app a enregistré quelque chose depuis la dernière lecture."""
        try:
            m = os.stat(B.data() + '/corrections.json').st_mtime_ns
        except OSError:
            return False
        av, s.T['cor'] = s.T.get('cor'), m
        return av is not None and av != m

    def montre(s, A, k, reste, vit, fait):
        """Pour le radar de l'app, toutes les 3 secondes au plus : la photo en cours et les dernières passées."""
        if time.time() - s.T.get('vu', 0) >= 3:
            s.T['vu'] = time.time()
            s.note(etape='analyse', cours=k if analyse.montrable(A, k, s.r) else '', derniers=s.derniers, lot=s.lot, reste=reste, faites=fait, **({'vit': vit} if vit else {}))

    def passee(s, A, k):
        v, a = analyse.trouve(A.vu)
        s.lot['fait'] += 1
        s.lot['visages'] += v
        s.lot['animaux'] += a
        s.lot['ecartees'] += int(analyse.signalee(A, k, s.r))
        s.derniers = (s.derniers + [[k if analyse.montrable(A, k, s.r) else '', v, a]])[-12:]

    def appel(s):
        """La veille signale un ajout ou une réponse pendant une longue analyse."""
        try:
            os.unlink(B.data() + '/ia/appel')
            return True
        except OSError:
            return False

    def une_fois(s, rapide=False):
        A = analyse.Analyse()
        s.note(debut=B.maintenant(), encours=1, erreur='', faites=0, reste=0, etape='preparation', cours='')
        s.appel()
        L = s.inventaire(A)
        Q = {}
        go, vis = s.r.get('iaGo', 0), s.r.get('iaVis', 0)
        demande = bool(go) and go != s.et.get('go')
        actif = lambda: bool(s.cf['analyse']) and (demande or s.r['ia'] and heure(s.r))
        s.entretien(rapide)
        if actif() or ordi.recu():
            def avance(nom, n, t):
                if time.time() - s.T.get('tel', 0) > 5:
                    s.T['tel'] = time.time()
                    s.note(telecharge=[nom, n, t])
            pret = modeles.installe(s.cf, s.r, avance)
            s.note(telecharge=None)
            if pret:
                inventaire.main(s.cf)   # les lieux deviennent possibles
                import vision
                vision.COEURS = max(1, min(int(s.r['iaCoeurs']), os.cpu_count() or 1))
                Q = analyse.quoi(s.cf, s.r)
                A.juge = juge.avis(A, s.r) if 'intime' in Q and 'objets' in Q else None
        fait = 0
        while True:
            Q = Q and analyse.quoi(s.cf, s.r)   # une recherche coupée ou ajoutée entre-temps
            s.illisibles(A, L)
            if Q and not rapide:
                fait += ordi.prend(A, L, Q)   # résultats calculés par l'ordinateur de l'utilisateur
            aide = ordi.vivant()
            if fichiers.importe(s.N, L, s.attend(A, Q)):   # ce qui a déjà une réponse n'attend pas la suite de l'analyse
                L = s.inventaire(A)
            Qi = {k: v for k, v in Q.items() if k == 'intime'}
            Rl = A.reste(L, Q) if Q else []
            R = A.reste(s.N, Qi) + (Rl if not aide and actif() else []) if Q else []   # l'ordinateur s'occupe du reste
            total = len(L) + len(s.N)
            s.note(reste=len(Rl if aide else R), intimeFini=int('intime' not in Q or not any('intime' in x[2] for x in Rl + R)), nb=total, aide=int(aide))
            t0, stop = time.time(), False
            if rapide:
                R = R[:40]   # le reste attend le passage régulier
            for n, (k, x, parties) in enumerate(R):
                if not aide and ordi.vivant():   # l'ordinateur vient d'arriver : il prend la suite
                    break
                if s.change():
                    s.relit()
                    if actif() and analyse.quoi(s.cf, s.r) != Q:
                        break
                s.montre(A, k, len(R) - n, round((time.time() - t0) / n, 2) if n >= 5 and not rapide else 0, fait)
                if n % 20 == 0:
                    A.flush()
                    s.note(faites=fait, reste=len(R) - n, prog=progres(A, L, Q))
                    if time.time() - t0 > (5 if B.RACINE else 600) or n and s.appel():   # montre l'avancement, relit les choix, prend les nouvelles photos
                        break
                    s.relit()
                    if not actif() or maj.installee() != s.v:
                        stop = True
                        break
                fait += A.une(k, x, parties, Q, s.r)
                s.passee(A, k)
            else:
                stop = True
                n = len(R)
            if n >= 20 and not rapide:
                s.note(vit=round((time.time() - t0) / n, 2))   # secondes par photo : l'app en déduit la durée restante
            A.flush()
            s.illisibles(A, L)
            s.note(cours='', etape='rangement', **(dict(derniers=s.derniers, lot=s.lot) if s.lot['fait'] else {}))
            if maj.installee() != s.v:   # l'app vient d'être mise à jour : la nouvelle version prend la suite
                s.note(encours=0, fin=B.maintenant())
                return fait
            s.publie(A, L, Q)
            if Q:
                s.note(faites=fait, prog=progres(A, L, Q), intimeFini=int('intime' not in Q or not A.reste(L, {'intime': Q['intime']})))
            change = fichiers.importe(s.N, L, s.attend(A, Q))
            if s.r['videPerso'] and not rapide:   # la relecture des copies attend le passage régulier
                fichiers.vide()
            if stop and not change:
                break
            s.groupes(A, L, Q) if Q and fait and not rapide else None
            s.entretien(rapide)
            L = s.inventaire(A)
        if rapide:   # groupes, doublons et inscription : au passage régulier
            s.note(encours=0, fin=B.maintenant())
            s.entretien(rapide)
            return fait
        sg = [os.stat(f'{B.data()}/{f}').st_mtime_ns for f in ('corrections.json', 'index.json') if os.path.exists(f'{B.data()}/{f}')]
        relance = bool(vis) and vis != s.et.get('vis')
        if Q and (fait or relance or sg != s.et.get('sg')):
            import vision
            vision.libere()
            s.note(etape='recherche')
            s.groupes(A, L, Q, relance)
        ret = s.r.get('inscrRetour', 0)
        ia = B.lit('ia/inscrire-auto.json', {})
        if ret and ret != ia.get('retour'):
            fichiers.remet()
            B.ecrit('ia/inscrire-auto.json', {**ia, 'retour': ret})
            s.inventaire(A)
        elif s.r['inscrAuto']:
            n, z = fichiers.inscrit(L, s.co)
            if n or z:
                B.ecrit('ia/inscrire-auto.json', {**ia, 'ecrites': n, 'refus': z, 't': B.maintenant(), 'fin': time.time()})
                s.inventaire(A)   # taille des fichiers changée
        s.note(encours=0, fin=B.maintenant(), faites=fait, reste=0, go=go, vis=vis, sg=sg)
        s.entretien()
        if s.r['tele'] == 1 and heure(s.r) and not B.RACINE:   # à part, sans retarder le passage suivant
            with open(B.data() + '/ia/journal.txt', 'a') as j:
                subprocess.Popen([sys.executable, '-B', B.ICI + '/films.py'], stdin=subprocess.DEVNULL, stdout=j, stderr=subprocess.STDOUT, start_new_session=True)
        return fait


def progres(A, L, Q):
    """{partie: [faites, total]}, affiché dans l'app."""
    return {p: [sum(1 for k, x in L.items() if A.J[p].a(k, '%d-%d|' % x[1:3] + v)), len(L)] for p, v in Q.items()}


def main():
    cf = B.config()
    if '--etat' in sys.argv:
        print('compte :', B.compte(), '\nconfiguré :', 'oui' if cf else 'non, ouvre SyPhotos dans DSM', '\nbibliothèques d’analyse :', 'installées' if B.outil() else 'absentes')
        return 0
    if hasattr(os, 'getuid') and os.getuid() == 0 and not B.RACINE:
        print('SyPhotos ne doit pas être lancé en root : choisis ton propre compte dans la tâche planifiée.')
        return 2
    if '--direct' not in sys.argv:   # la tâche planifiée se termine aussitôt
        with open(B.data() + '/ia/journal.txt', 'a') as j:
            if j.tell() > 2e6:
                j.truncate(0)
            subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), '--direct'], stdin=subprocess.DEVNULL, stdout=j, stderr=subprocess.STDOUT, start_new_session=True)
        return 0
    B.ecrit('ia/vu.json', dict(t=time.time(), maj=B.maintenant(), v=open(B.ICI + '/VERSION').read().strip() if os.path.exists(B.ICI + '/VERSION') else ''))   # l'assistant sait que la tâche planifiée fonctionne
    if not cf:
        B.dit('SyPhotos n’est pas encore configuré : ouvre l’app dans DSM.')
        return 0
    v = open(B.data() + '/ia/verrou', 'w')
    try:
        fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 3 if '--rapide' in sys.argv else 0
    if not B.RACINE:
        os.nice(15)
        if '--rapide' not in sys.argv and B.reglages(B.corrections())['direct']:
            subprocess.Popen([sys.executable, '-B', B.ICI + '/direct.py'], stdin=subprocess.DEVNULL, stdout=open(B.data() + '/ia/journal.txt', 'a'), stderr=subprocess.STDOUT, start_new_session=True)
    p = Passage(cf)
    try:
        p.une_fois('--rapide' in sys.argv)
        return 0
    except (Exception, SystemExit) as e:
        p.note(erreur=str(e)[:200] or type(e).__name__, encours=0, fin=B.maintenant())
        B.dit('ARRÊT', type(e).__name__, e)
        return 1


if __name__ == '__main__':
    sys.exit(main())
