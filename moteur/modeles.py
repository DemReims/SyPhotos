"""Bibliothèques et modèles téléchargés à la demande, jamais livrés dans le paquet. Chaque fichier est contrôlé par son empreinte SHA-256."""
import hashlib, io, os, platform, shutil, urllib.request, zipfile
import base as B

PY = 'https://files.pythonhosted.org/packages/'
HF = 'https://huggingface.co/'
ZOO = 'https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/'
ROUES = {
    'x86_64': [
        ('numpy', PY + '98/5d/5738903efe0ecb73e51eb44feafba32bdba2081263d40c5043568ff60faf/numpy-1.24.4-cp38-cp38-manylinux_2_17_x86_64.manylinux2014_x86_64.whl', 17316263, 'dd80e219fd4c71fc3699fc1dadac5dcf4fd882bfc6f7ec53d30fa197b8ee22dc'),
        ('opencv', PY + 'd1/09/248f86a404567303cdf120e4a301f389b68e3b18e5c0cc428de327da609c/opencv_python_headless-4.10.0.84-cp37-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl', 49858781, '377d08a7e48a1405b5e84afcbe4798464ce7ee17081c1c23619c8b398ff18295'),
        ('onnxruntime', PY + '29/0e/2a5cfe2d7113f4b5c47b51a4dd0a961196cb2cf72d6f1952de36ba1e3147/onnxruntime-1.19.2-cp38-cp38-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl', 13176299, 'b2046fc9560f97947bbc1acbe4c6d48585ef0f12742744307d3364b131ac5778')],
    'aarch64': [
        ('numpy', PY + '25/6f/2586a50ad72e8dbb1d8381f837008a0321a3516dfd7cb57fc8cf7e4bb06b/numpy-1.24.4-cp38-cp38-manylinux_2_17_aarch64.manylinux2014_aarch64.whl', 14039616, 'a5425b114831d1e77e4b5d812b69d11d962e104095a5b9c3b641a218abcc050e'),
        ('opencv', PY + '91/61/f838ce2046f3ec3591ea59ea3549085e399525d3b4558c4ed60b55ed88c0/opencv_python_headless-4.10.0.84-cp37-abi3-manylinux_2_17_aarch64.manylinux2014_aarch64.whl', 29329705, '46071015ff9ab40fccd8a163da0ee14ce9846349f06c6c8c0f2870856ffa45db'),
        ('onnxruntime', PY + '8d/8a/d014952efa42b6977ea740b47c5c3167535dae02e0c7b1891d49dac5db98/onnxruntime-1.19.2-cp38-cp38-manylinux_2_27_aarch64.manylinux_2_28_aarch64.whl', 11490778, '5bd8b875757ea941cbcfe01582970cc299893d1b65bd56731e326a8333f638a3')]}

# nom : [(fichier, adresse, taille téléchargée, sha256 du fichier final, fichier à extraire de l'archive ou None)]
MODELES = {
    'yunet': [('yunet.onnx', ZOO + 'face_detection_yunet/face_detection_yunet_2023mar.onnx', 232589, '8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4', None),
              ('sface.onnx', ZOO + 'face_recognition_sface/face_recognition_sface_2021dec.onnx', 38696353, '0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79', None)],
    'insightface': [(f, 'https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip', 288621354, h, m) for f, h, m in (
        ('detection.onnx', '5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91', 'det_10g.onnx'),
        ('recognition.onnx', '4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43', 'w600k_r50.onnx'))],
    'image': [('intime-image.onnx', HF + 'AdamCodd/vit-base-nsfw-detector/resolve/8587de998f441aac03fdd57a85d2e4cb808c7d64/onnx/model_fp16.onnx', 172385122, 'e9693884a06af5d9bef115f730e128deeb39c1850a3c43c21f3f49103d32a77f', None)],
    'nudenet': [('intime-corps.onnx', PY + '1c/ee/1aa02d44ba958cc77e16ff1e41a0aac5e721037db7bf62b9c9d124917f87/nudenet-3.4.2-py3-none-any.whl', 10595223, 'c15d8273adad2d0a92f014cc69ab2d6c311a06777a55545f2c4eb46f51911f0f', 'nudenet/320n.onnx')],
    'animaux': [('animaux.onnx', 'https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx', 35858002, 'c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063', None),
                ('ressemblance.onnx', HF + 'onnx-community/dinov2-small/resolve/8b1f705a3a7f6f062f6bdd21986c1583d3ef105d/onnx/model.onnx', 88532934, 'f22797eabf810a75e41de68d378541ebea372122b25c4ce3ef25ff618250c20a', None)],
    'objets': [('objets.onnx', HF + 'onnx-community/siglip2-base-patch16-224-ONNX/resolve/dedd1e35000301332db9d8d769b3c0f9d5af72ad/onnx/vision_model.onnx', 371807752, 'c0573e3f4140c3a7c4e9cc5912bd6b26a033b46a6a8e8af26cbea262b163bcad', None)],
    'mots': [('objets-texte.onnx', HF + 'onnx-community/siglip2-base-patch16-224-ONNX/resolve/dedd1e35000301332db9d8d769b3c0f9d5af72ad/onnx/text_model_fp16.onnx', 564862230, '711da56ada0a4aa11c7dd3320df741081a3cae4f0ae1b5e5c6d5b294738d0eb0', None),
             ('objets-texte.json', HF + 'onnx-community/siglip2-base-patch16-224-ONNX/resolve/dedd1e35000301332db9d8d769b3c0f9d5af72ad/tokenizer.json', 34363039, 'cb9140fae3ac5122c972d37adf83e1248471a38147ad76f8215c8872c6fd8322', None)],
}
A_ACCEPTER = {'insightface', 'nudenet'}   # licences particulières : rien n'est téléchargé sans l'accord du propriétaire dans l'app
VILLES = 'https://download.geonames.org/export/dump/'


def voulus(cf, r):
    """Modèles nécessaires d'après les choix du propriétaire."""
    if not cf['analyse']:
        return []
    ok = lambda m: m not in A_ACCEPTER or bool(cf['licences'].get(m))
    L = []
    if r['iaVisages']:
        L.append('insightface' if cf['modeles'].get('visages') == 'insightface' and ok('insightface') else 'yunet')
    if r['iaIntime'] != 'non':
        if r['iaIntime'] == 'deux' or not ok('nudenet'):
            L.append('image')
        if ok('nudenet'):
            L.append('nudenet')
    if r['iaAnimaux']:
        L.append('animaux')
    if r['iaObjets']:
        L.append('objets')
    return L


def chemin(f):
    return B.data() + '/ia/modeles/' + f


def pret(m):
    return all(os.path.exists(chemin(x[0])) for x in MODELES[m])


def tire(url, vers, taille, avance):
    """Téléchargement avec reprise : une coupure ne fait pas recommencer à zéro."""
    os.makedirs(os.path.dirname(vers), 0o700, exist_ok=True)
    o = os.path.getsize(vers) if os.path.exists(vers) else 0
    if o >= taille:
        if o == taille:
            return
        os.unlink(vers)
        o = 0
    q = urllib.request.Request(url, headers={'User-Agent': 'SyPhotos', **({'Range': f'bytes={o}-'} if o else {})})
    with urllib.request.urlopen(q, timeout=60) as r, open(vers, 'ab' if o and r.status == 206 else 'wb') as f:
        n = f.tell()
        for b in iter(lambda: r.read(1 << 20), b''):
            f.write(b)
            n += len(b)
            avance(n)
    if n < taille:   # connexion coupée : la suite au prochain passage
        raise OSError('téléchargement interrompu, il reprendra')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def espace(octets):
    if shutil.disk_usage(B.data()).free < octets * 2.5 + 1e9:
        raise OSError('place insuffisante sur le volume')


def installe(cf, r, avance=lambda nom, n, total: None):
    """Télécharge ce qui manque. Renvoie True quand l'analyse peut démarrer."""
    if not cf['analyse']:
        return False
    tmp = B.data() + '/ia/telechargement/'
    if not B.outil():
        a = {'x86_64': 'x86_64', 'aarch64': 'aarch64', 'arm64': 'aarch64'}.get(platform.machine())
        if not a:
            raise OSError('processeur non pris en charge pour l’analyse : ' + platform.machine())
        neuf = B.data() + '/ia/lib-neuf'
        shutil.rmtree(neuf, ignore_errors=True)
        espace(sum(x[2] for x in ROUES[a]))
        for n, u, t, h in ROUES[a]:
            f = tmp + n + '.whl'
            tire(u, f, t, lambda k: avance(n, k, t))
            if sha(f) != h:
                os.unlink(f)
                raise OSError('fichier abîmé, il sera repris : ' + n)
            with zipfile.ZipFile(f) as z:
                if any(x.startswith('/') or '..' in x.split('/') for x in z.namelist()):
                    raise OSError('archive refusée : ' + n)
                z.extractall(neuf)
        shutil.rmtree(B.data() + '/ia/lib', ignore_errors=True)
        os.rename(neuf, B.data() + '/ia/lib')
        shutil.rmtree(tmp, ignore_errors=True)
        if not B.outil():
            raise OSError('les bibliothèques d’analyse ne se chargent pas sur ce NAS')
        B.dit('bibliothèques installées')
    L = voulus(cf, r)
    if B.corrections().get('mots') and 'objets' in L:   # mots ajoutés par l'utilisateur : le modèle de texte devient nécessaire
        L.append('mots')
    for m in L:
        for f, u, t, h, dedans in MODELES[m]:
            if os.path.exists(chemin(f)):
                continue
            espace(t)
            z = tmp + u.rsplit('/', 1)[-1]
            tire(u, z, t, lambda k: avance(m, k, t))
            v = tmp + f + '.essai'
            if dedans:
                with zipfile.ZipFile(z) as a, a.open(dedans) as i, open(v, 'wb') as o:
                    shutil.copyfileobj(i, o, 1 << 20)
            else:
                os.replace(z, v)
            if sha(v) != h:
                shutil.rmtree(tmp, ignore_errors=True)
                raise OSError('modèle abîmé, il sera repris : ' + f)
            os.makedirs(os.path.dirname(chemin(f)), 0o700, exist_ok=True)
            os.replace(v, chemin(f))
            B.dit('modèle installé :', f)
    shutil.rmtree(tmp, ignore_errors=True)
    if not os.path.exists(B.data() + '/ia/villes.tsv'):
        try:
            villes()
        except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile) as e:   # les lieux attendront, le reste continue
            B.dit('noms des villes indisponibles :', type(e).__name__)
    return True


def villes(source=VILLES):
    """GeoNames (CC BY 4.0) -> ia/villes.tsv : identifiant, nom, région, pays, latitude, longitude, habitants."""
    FR = {'New Aquitaine': 'Nouvelle-Aquitaine', 'Brittany': 'Bretagne', 'Normandy': 'Normandie', 'Corsica': 'Corse', 'Bourgogne-Franche-Comte': 'Bourgogne-Franche-Comté', "Provence-Alpes-Côte d'Azur": 'Provence-Alpes-Côte d’Azur'}
    lis = lambda n: urllib.request.urlopen(urllib.request.Request(source + n, headers={'User-Agent': 'SyPhotos'}), timeout=120).read(1 << 27)
    reg = dict(l.split('\t')[:2] for l in lis('admin1CodesASCII.txt').decode('utf8').splitlines() if '\t' in l)
    n, p = 0, B.data() + '/ia/villes.tsv'
    with zipfile.ZipFile(io.BytesIO(lis('cities500.zip'))) as z, open(p + '.tmp', 'w', encoding='utf8') as o:
        for l in io.TextIOWrapper(z.open('cities500.txt'), encoding='utf8'):
            c = l.rstrip('\n').split('\t')
            if c[7] in ('PPLX', 'PPLH', 'PPLQ', 'PPLW', 'PPLCH'):   # quartiers et lieux disparus
                continue
            r = reg.get(c[8] + '.' + c[10], '')
            o.write('\t'.join((c[0], c[1], FR.get(r, r), c[8], c[4], c[5], c[14] or '0')) + '\n')
            n += 1
    if n < 1:
        raise ValueError('liste des villes vide')
    os.replace(p + '.tmp', p)
    B.dit(n, 'villes installées')
