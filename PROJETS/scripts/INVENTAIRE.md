# Orbbec Studio — inventaire (phase 1)

Établi d'après les noms, tailles et lignes de dépendances, sans lecture du code. Verdicts à confirmer par les lots.

## 1. Classement

| Fichier | Lignes | Verdict | Motif |
|---|---|---|---|
| `_avant_reorganisation\analyze_rig.py` | 226 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\check_capture.py` | 154 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\check_env.py` | 170 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\clean_skeleton.py` | 126 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\diag_bag.py` | 111 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\extract_skeleton.py` | 108 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\fix_rig.py` | 90 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\make_blend.py` | 22 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\make_model.py` | 22 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\npz_to_blend.py` | 228 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\npz_to_model.py` | 243 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\regress.py` | 107 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\rigmotion.py` | 428 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\selftest.py` | 333 | supprimer | ancienne copie (voir risque Git) |
| `_avant_reorganisation\skeleton_report.py` | 210 | supprimer | ancienne copie (voir risque Git) |
| `bag\diag_bag.py` | 117 | supprimer | dépend de pyorbbecsdk |
| `check_capture.py` | 5 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `check_tracks.py` | 5 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `clean_skeleton.py` | 5 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `diagnose_lean.py` | 59 | à vérifier | diagnostic ponctuel ? |
| `export_bvh.py` | 166 | garder | export BVH |
| `export_streams.py` | 173 | refactorer | utilise BagReader ; constantes de profondeur dupliquées |
| `extract_cloud.py` | 7 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `extract_skeleton.py` | 7 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `extraction\check_capture.py` | 242 | garder | contrôle de capture |
| `extraction\check_tracks.py` | 155 | garder | contrôle des pistes |
| `extraction\clean_skeleton.py` | 135 | garder | nettoyage |
| `extraction\cloud_extractor.py` | 284 | refactorer | remplacer pyorbbecsdk par BagReader |
| `extraction\extract_skeleton.py` | 124 | garder | extraction |
| `extraction\play_overlay.py` | 281 | garder | utilise BagReader |
| `extraction\regress.py` | 113 | à vérifier | test de régression ? |
| `extraction\skeleton_report.py` | 216 | garder | utilise BagReader |
| `extraction\view_skeleton.py` | 381 | refactorer | 381 lignes, proche du plafond |
| `make_blend.py` | 7 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `make_cloud.py` | 7 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `make_model.py` | 7 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `modeles3d\analyze_rig.py` | 226 | à vérifier | outil de diagnostic ? |
| `modeles3d\camera_height.py` | 94 | à vérifier | appelé par qui ? |
| `modeles3d\check_env.py` | 176 | fusionner | avec outils\check_env (probable doublon) |
| `modeles3d\check_model.py` | 233 | garder | contrôle de modèle |
| `modeles3d\cloud_builder.py` | 513 | refactorer | 513 lignes |
| `modeles3d\cloud_scene_bpy.py` | 126 | garder | scène Blender |
| `modeles3d\correct_model.py` | 255 | à vérifier | appelé par qui ? |
| `modeles3d\fix_rig.py` | 90 | à vérifier | appelé par qui ? |
| `modeles3d\make_blend.py` | 22 | à vérifier | 22 lignes, lien avec le relais racine |
| `modeles3d\make_model.py` | 22 | à vérifier | 22 lignes, lien avec le relais racine |
| `modeles3d\npz_to_blend.py` | 228 | garder | export .blend |
| `modeles3d\npz_to_model.py` | 288 | garder | modèle animé |
| `modeles3d\rig_profiles.py` | 40 | garder | profils de rig |
| `modeles3d\rigify_def.py` | 128 | garder | définitions Rigify |
| `modeles3d\rigmotion.py` | 546 | refactorer | 546 lignes |
| `modeles3d\selftest.py` | 340 | fusionner | avec outils\selftest (probable doublon) |
| `orbbec_core\__init__.py` | 6 | garder | exports du paquet |
| `orbbec_core\bag_reader.py` | 524 | refactorer | lecteur conservé, 524 lignes à découper |
| `orbbec_core\calib.py` | 140 | refactorer | message citant bag_info à corriger |
| `orbbec_core\clean_viz.py` | 91 | garder |  |
| `orbbec_core\clean.py` | 833 | refactorer | 833 lignes |
| `orbbec_core\detect.py` | 173 | garder |  |
| `orbbec_core\extract.py` | 210 | garder | utilise BagReader |
| `orbbec_core\floor.py` | 139 | garder |  |
| `orbbec_core\frame_decode.py` | 94 | supprimer | pyorbbecsdk ; aucun import trouvé |
| `orbbec_core\lift3d.py` | 147 | garder |  |
| `orbbec_core\npzv2.py` | 137 | garder | format npz |
| `orbbec_core\player_widget.py` | 124 | à vérifier | doublon probable avec orbbec_player |
| `orbbec_core\timeline.py` | 86 | à vérifier | doublon probable avec orbbec_player |
| `orbbec_core\tracks.py` | 180 | garder |  |
| `orbbec_export\__init__.py` | 2 | garder |  |
| `orbbec_export\bag_io.py` | 123 | fusionner | lecture vers orbbec_core, écriture avec bag_writer |
| `orbbec_export\bag_profile.py` | 45 | à vérifier |  |
| `orbbec_export\bag_resize.py` | 145 | à vérifier |  |
| `orbbec_export\bag_scan.py` | 127 | fusionner | dans orbbec_core |
| `orbbec_export\bag_trim.py` | 212 | refactorer | imports à rebrancher |
| `orbbec_export\bag_writer.py` | 169 | refactorer | importe bag_io |
| `orbbec_play_bag.py` | 68 | à vérifier | lanceur probable du lecteur |
| `orbbec_player\__init__.py` | 2 | garder |  |
| `orbbec_player\bag_player.py` | 225 | garder | s'appuie sur BagReader |
| `orbbec_player\export_panel.py` | 258 | garder |  |
| `orbbec_player\frame_decode.py` | 54 | garder | sans lien d'import avec celui d'orbbec_core |
| `orbbec_player\player_widget.py` | 135 | garder |  |
| `orbbec_player\timeline.py` | 127 | garder |  |
| `orbbec_studio.py` | 23 | garder | lanceur, gelé |
| `orbbec_studio\__init__.py` | 2 | garder |  |
| `orbbec_studio\app.py` | 129 | refactorer | coque v2 (phase 3), gelé |
| `orbbec_studio\bag_info.py` | 264 | supprimer | encore importé par bag_module : le modifier d'abord |
| `orbbec_studio\bag_rosbag.py` | 95 | supprimer | importé par bag_info : à retirer avec lui |
| `orbbec_studio\context.py` | 28 | garder | gelé |
| `orbbec_studio\file_explorer.py` | 251 | garder |  |
| `orbbec_studio\markdown_viewer.py` | 150 | garder |  |
| `orbbec_studio\module.py` | 27 | garder | gelé |
| `orbbec_studio\modules\__init__.py` | 0 | garder |  |
| `orbbec_studio\modules\bag_module.py` | 126 | refactorer | retirer le repli sur bag_info |
| `orbbec_studio\modules\cloud_module.py` | 224 | à vérifier | onglet annoncé « à construire » |
| `orbbec_studio\modules\extract_module.py` | 297 | garder |  |
| `orbbec_studio\modules\guides_module.py` | 108 | garder |  |
| `orbbec_studio\modules\registry.py` | 17 | garder | gelé |
| `orbbec_studio\modules\rig_module.py` | 405 | refactorer | 405 lignes |
| `orbbec_studio\paths.py` | 88 | refactorer | chemins Mac (phase 2), gelé |
| `orbbec_studio\pipeline_bar.py` | 97 | garder |  |
| `orbbec_studio\runner.py` | 162 | garder | gelé |
| `orbbec_studio\scroll.py` | 36 | garder |  |
| `orbbec_studio\theme.py` | 183 | refactorer | thème clair (phase 3), gelé |
| `orbbec_studio\widgets.py` | 374 | refactorer | 374 lignes, gelé |
| `orbbec_trim_bag.py` | 109 | refactorer | importe bag_scan, à rebrancher |
| `outils\apply_patch.py` | 170 | garder |  |
| `outils\audit_scripts.py` | 71 | à vérifier |  |
| `outils\check_env.py` | 176 | refactorer | retirer le test pyorbbecsdk |
| `outils\selftest_onglets.py` | 106 | garder |  |
| `outils\selftest.py` | 340 | à vérifier | lien avec modeles3d\selftest |
| `play_overlay.py` | 5 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `reorganiser.py` | 341 | supprimer | script de rangement ponctuel d'après son nom |
| `sdk_loader.py` | 54 | supprimer | après réécriture de cloud_extractor |
| `tilt_skeleton.py` | 127 | à vérifier | correction encore utile ? |
| `view_skeleton.py` | 5 | à vérifier | 5 à 7 lignes : relais probable, qui l'appelle ? |
| `z_zip_pour_claude.py` | 91 | à vérifier | utilitaire personnel ? |

## 2. Doublons de lecture des `.bag`

| Code | Rôle supposé | Proposition |
|---|---|---|
| `orbbec_core\bag_reader.py` | lecteur principal | **Garder**, et découper |
| `orbbec_export\bag_io.py`, `bag_scan.py` | analyse pour la découpe et l'écriture | Fusionner la lecture dans `orbbec_core` |
| `orbbec_studio\bag_info.py`, `bag_rosbag.py` | métadonnées de l'onglet 1, en repli | Supprimer après modification de `bag_module.py` |

Avant de fusionner : vérifier que `orbbec_core` offre le parcours des messages dont `bag_trim` a besoin.

## 3. Usages restants

**pyorbbecsdk**
- Supprimer : `sdk_loader.py`, `bag\diag_bag.py`, `orbbec_core\frame_decode.py`, `_avant_reorganisation\diag_bag.py`.
- Modifier : `extraction\cloud_extractor.py`, `outils\check_env.py`, `modeles3d\check_env.py` (et `_avant_reorganisation\check_env.py`, supprimé avec le dossier).
- Simples mentions en commentaire : `orbbec_play_bag.py`, `orbbec_core\bag_reader.py`, `orbbec_player\bag_player.py`.

**rosbags** : aucune ligne trouvée. À retirer de la commande `pip install` s'il y figure encore.

## 4. Lots de lecture

| Lot | Thème | Fichiers à joindre |
|---|---|---|
| 1 | core : lecture, extraction | `orbbec_core\` : `__init__`, `bag_reader`, `calib`, `extract`, `detect`, `lift3d`, `tracks` |
| 2 | core : nettoyage, affichage | `orbbec_core\` : `clean`, `clean_viz`, `floor`, `npzv2`, `player_widget`, `timeline` |
| 3 | export | `orbbec_export\` : `bag_io`, `bag_scan`, `bag_trim`, `bag_writer`, `bag_resize`, `bag_profile` ; `orbbec_trim_bag` |
| 4 | lecteur | `orbbec_player\` : `__init__`, `bag_player`, `export_panel`, `frame_decode`, `player_widget`, `timeline` ; `orbbec_play_bag`, `export_streams` |
| 5 | extraction A | `extraction\` : `extract_skeleton`, `check_capture`, `check_tracks`, `clean_skeleton` ; les 4 relais racine de même nom |
| 6 | extraction B | `extraction\` : `play_overlay`, `view_skeleton`, `skeleton_report`, `regress` ; racine : `play_overlay`, `view_skeleton`, `diagnose_lean`, `tilt_skeleton` |
| 7 | nuages | `extraction\cloud_extractor`, `modeles3d\cloud_builder`, `modeles3d\cloud_scene_bpy` ; racine : `extract_cloud`, `make_cloud`, `sdk_loader` |
| 8 | modèles | `modeles3d\` : `npz_to_blend`, `npz_to_model`, `rigmotion`, `rig_profiles`, `rigify_def`, `make_blend`, `make_model` ; `export_bvh` |
| 9 | rig | `modeles3d\` : `analyze_rig`, `check_model`, `correct_model`, `fix_rig`, `camera_height` ; racine : `make_blend`, `make_model` |
| 10 | outils | `outils\` : `check_env`, `selftest`, `selftest_onglets`, `audit_scripts` ; `modeles3d\check_env`, `modeles3d\selftest` ; `reorganiser`, `z_zip_pour_claude` |
| 11 | studio : coque | `orbbec_studio\` : `app`, `module`, `context`, `paths`, `runner`, `theme`, `widgets`, `modules\registry` |
| 12 | studio : captures, guides | `orbbec_studio\` : `modules\bag_module`, `bag_info`, `bag_rosbag`, `file_explorer`, `markdown_viewer`, `modules\guides_module` |
| 13 | studio : autres onglets | `orbbec_studio\` : `modules\extract_module`, `modules\rig_module`, `modules\cloud_module`, `pipeline_bar`, `scroll` ; `orbbec_studio.py` |

## 5. Risques

- `_avant_reorganisation\` : vérifier avec `git ls-files _avant_reorganisation` qu'il est suivi. Sinon le tag de sauvegarde ne le contient pas.
- `sdk_loader.py` et le SDK : les retirer seulement après la réécriture de `cloud_extractor.py`, sinon l'extraction des nuages casse.
- La recherche de texte ne voit ni tous les imports ni les appels de scripts par leur nom : aucune suppression avant le lot concerné.
