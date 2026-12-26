# Licences tierces / Third-party licences

Le code de SyPhotos est sous licence MIT. Les éléments ci-dessous gardent la leur.
SyPhotos's own code is MIT. The items below keep their own licences.

## Livré avec l'app / Shipped with the app

| Élément | Licence |
|---|---|
| `web/villes.bin` : positions des villes, tirées de [GeoNames](https://www.geonames.org/) (données réduites et converties) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `moteur/mots.npy` : empreintes de 290 mots calculées avec SigLIP 2 | Modèle sous Apache-2.0 |

## Téléchargé par le NAS, si l'analyse est activée / Downloaded by the NAS, only if analysis is on

Rien de tout cela n'est redistribué ici : chaque NAS télécharge depuis la source d'origine et contrôle l'empreinte SHA-256 du fichier (`moteur/modeles.py`).
None of this is redistributed here: each NAS downloads from the original source and checks the SHA-256.

| Élément | Usage | Licence annoncée |
|---|---|---|
| NumPy 1.24.4 | calcul | BSD-3-Clause |
| OpenCV 4.10 (headless) | images | Apache-2.0, avec FFmpeg (LGPL-2.1) |
| ONNX Runtime 1.19.2 | modèles | MIT |
| [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | visages | MIT |
| [SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface) | visages | Apache-2.0 |
| [InsightFace buffalo_l](https://github.com/deepinsight/insightface) | visages, **au choix** | **Recherche non commerciale seulement** |
| [vit-base-nsfw-detector](https://huggingface.co/AdamCodd/vit-base-nsfw-detector) | photos intimes | Apache-2.0 |
| [NudeNet 320n](https://github.com/notAI-tech/NudeNet) | photos intimes, **au choix** | **AGPL-3.0** (dépôt) |
| [YOLOX-S](https://github.com/Megvii-BaseDetection/YOLOX) | animaux | Apache-2.0 |
| [DINOv2 small](https://huggingface.co/onnx-community/dinov2-small) | animaux | Apache-2.0 (modèle d'origine) |
| [SigLIP 2 base](https://huggingface.co/onnx-community/siglip2-base-patch16-224-ONNX) | objets | Apache-2.0 |
| [GeoNames](https://www.geonames.org/) `cities500` | lieux | CC BY 4.0 |

InsightFace et NudeNet ne sont téléchargés qu'après l'accord explicite de l'utilisateur dans l'app. C'est à chacun de vérifier que son usage respecte ces licences.
InsightFace and NudeNet are only downloaded after the user explicitly accepts their licence in the app.

## Images de la présentation / Pictures on the project page

Elles servent seulement aux captures du dossier `docs` et ne sont pas dans le paquet installé sur le NAS.
Only used in the screenshots in `docs`; not part of the package installed on the NAS.

| Élément | Licence |
|---|---|
| Paysages, fêtes et animaux : [StockSnap](https://stocksnap.io), liste dans `tests/demo-photos.json` | [CC0](https://stocksnap.io/license) |
| Personnes : aucune n'existe, images créées avec [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) / none of the people exist | Modèle sous Apache-2.0 |

Merci aux photographes / Thanks to the photographers: Aaron Burden, Anders Jildén, Antonio Grosz, Arno Smit, Ashton H., Ben Warren, Bernard Spragg, Burst, Daniel Roe, Dominik Dombrowski, Elliott Chau, Erwan Hesry, Ethan Brooke, Flo Dahm, Free Nature Stock, Freestocks.org, Ian Livesey, Ian Schneider, Jay Mantri, Jeff Hollett, Joey Kyber, Johannes Plenio, Jonas Alferez, Josh Felise, Kelly Ishmael, Lukas Neasi, Lukasz Szmigiel, Macro Mama, Mary, Matt Bango, Michal Kulesza, Mike Enerio, Nature Backgrounds, Negative Space, Nick Karvounis, Nitish Meena, Paulina Lohunko, Ravali Yan, Roberto Nickson, Scott Webb, Sebastian Unrau, Sebastien Gabriel, Skitter Photo, Snapwire, Sven Scheuermeier, Thong Vo, Tj Holowaychuk, Tommy Lisbin, Tricia Gray, Tyler Lastovich, Verne Ho, Vikram Mudaliar, Wanda Bowers, Zachary Staines, eberhard grossgasteiger, frank mckenna.
