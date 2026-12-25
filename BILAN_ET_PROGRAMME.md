# Orbbec Studio — suivi (25/12/2026)

## Fait
- Audit d'orbbec_core et des anciens analyseurs de .bag.
- Nuages sur BagReader (identique sur vrai .bag), carte « Créer le nuage » (onglet 4).
- Code SDK et anciens analyseurs supprimés.
- Plus de .npz vide ; retour d'un danseur après 6 s conservé (non testé sur vraie capture à plusieurs).
- Lecteur découpé en trois fichiers (identique sur vrai .bag).
- Livré, application à confirmer : détection de Blender Windows/Mac, requirements.txt.

## Programme
| Phase | Contenu |
|---|---|
| 3. Interface claire | theme.py et coque (en-tête, étapes, onglets, console Copier/Effacer, progression), puis un patch par onglet |
| 4. Finir | qualité de l'extraction (IR à tester), correction de distorsion des nuages, modèle externe, YOLO multi-corps |
| 5. Documentation | guides installation, capture, pipelines ; version 1.0 |

## Défauts connus
- Aperçu d'extraction déformé en couleur 4:3.
- Trames sans couleur sautées alors que le .npz annonce une cadence régulière.
- Téléchargement du modèle MediaPipe : un fichier partiel est gardé.
- Extrinsèque absente : alignement faux sans avertissement.
- Plus de 400 lignes : clean.py, rigmotion.py, cloud_builder.py, rig_module.py.
- selftest_onglets.py ne teste pas le traitement.

## Non testé
Mac ; export .bag sans lz4 (repli BZ2) avec Orbbec Viewer.

## Phase 3 (interface claire)
- Fait : lots 3.1 à 3.5, lecteur .bag en clair.
- Reste : lot 3.6 (onglet 4).
- Défauts : sélecteur "skel" prend les _clean.npz ; tableaux non affichés dans le lecteur de guides.
- Nettoyage à valider : sdk_loader.py, bag\diag_bag.py, orbbec_core\player_widget.py, orbbec_core\timeline.py.

Retirer aussi rig_module.py de la liste « Plus de 400 lignes
