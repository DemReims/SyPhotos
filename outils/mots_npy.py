"""Recalcule moteur/mots.npy après un ajout dans moteur/mots.py. Demande les modèles « objets » et « mots » (voir moteur/modeles.py).
   SYPHOTOS_RACINE=<dossier d'essai> SYPHOTOS_COMPTE=<compte> python3 outils/mots_npy.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../moteur')
import numpy as np
import base as B, mots, vision

L = [m for _, X in mots.R for m in X]
v = vision.unite(vision.textes(['une photo de ' + f for f, _ in L]) + vision.textes(['a photo of ' + e for _, e in L]))
np.save(B.ICI + '/mots.npy', v.astype(np.float16))
print(len(L), 'mots')
