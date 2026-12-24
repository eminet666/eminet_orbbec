# Orbbec Studio — bilan, audit et programme de refonte (24/12/2026)

## 1. Ce qui a été examiné (et ses limites)
Vus : README, CONTRAT, prompts.txt, guide de style, le skill `outils-python-pipeline` (zip), les 3 guides du projet Claude (installation, capture, pipelines), ~35 fichiers `.py` envoyés pendant les conversations.
Non vus : les instructions personnalisées du projet Claude actuel (je n'ai accès qu'à ses fichiers), `clean_skeleton.py`, `check_capture.py`, les scripts 3D, `orbbec_export\`, `orbbec_player\`, `bag_rosbag.py`. Les verdicts sur ces fichiers sont donc à confirmer par l'audit (phase 1).

## 2. Audit des documents

| Document | Verdict | Action |
|---|---|---|
| `guide_1_installation…` | **Obsolète** : compilation de `pyorbbecsdk`, CMake, Visual Studio C++, `depthengine.dll`, `test_minimal.py` | Réécrire (phase 5) : Python + venv + paquets + Orbbec Viewer. Retirer du projet Claude. |
| `guide_2_capture…` | **Valide à 80 %** (réglages Orbbec Viewer, protocole de tournage) | Garder ; corriger les chemins et retirer les mentions du SDK Python. |
| `guide_3_pipelines…` | **Obsolète** : anciens onglets, anciens scripts (`orbbec_extract_skeleton_3d.py`…), ancien `orbbec_studio_gui.py` | Réécrire après la phase 4. Retirer du projet Claude. |
| `prompts.txt` | **Obsolète** (parties P et D faites, numéros d'onglets changés) | Remplacé par `PROMPT_01.md` et les prompts suivants. |
| `style_flat_design_google_like.md` | **Doublon** du `references/style.md` du skill, avec 2 contradictions (fenêtre minimale 960×540 contre 960×700 ; variantes de boutons) | Fusionné dans le skill (zip fourni). Supprimer le fichier seul. |
| `CONTRAT.md` | **À jour après correction** : section patch contredisait `apply_patch.py` | Version corrigée fournie ; les règles de patch sont maintenant dans le skill. |
| `README.md` | **À corriger** : demandait `pyorbbecsdk` et `rosbags` | Version corrigée fournie. |
| Skill `outils-python-pipeline` | **Bon**, avec 4 incohérences corrigées (voir §3) | Zip mis à jour à réimporter. |

## 3. Incohérences trouvées
1. **Patch** : le skill nommait `patch_v_r.zip`, le contrat `patch_<onglet>_<date>.zip` ; le manifest du contrat n'avait pas `protected` (donc `apply_patch.py` ne refusait aucun fichier gelé) et `selftest` était une liste d'onglets alors que `apply_patch.py` attend une commande. Corrigé : un seul format, `make_patch.py` accepte maintenant `--protected` et `--selftest` (testé avec `apply_patch.py`).
2. **Style** : l'application actuelle est en thème sombre, le skill et le guide de style en thème clair. La refonte de l'interface (phase 3) règle l'écart.
3. **Structure** : le skill propose `app\core`, `app\ui`, `data\`, `results\` ; le projet utilise `orbbec_core`, `orbbec_studio`, `captures\`, `exports\`. À trancher en phase 0.
4. **Trois analyseurs de `.bag`** : `orbbec_core\bag_reader.py`, `orbbec_export\bag_io.py` + `bag_scan.py`, `orbbec_studio\bag_rosbag.py` + `bag_info.py`. Ils classent parfois les flux différemment (la bannière de l'onglet 1 n'affichait pas le flux Depth). Cible : un seul, `BagReader`.
5. **Dépendances** : `pyorbbecsdk` n'est plus utilisé que par `frame_decode.py` (à confirmer) ; `rosbags` figurait dans les prérequis mais le lecteur maison ne l'utilise pas (à confirmer) ; `pillow` est requis par le lecteur et n'était listé nulle part.
6. **Tests** : `selftest_onglets.py` ne vérifie que la présence de texte dans les fichiers. Aucun test sur le traitement lui-même.
7. **Taille** : `bag_reader.py` fait 523 lignes (repère : 300, plafond : 400).

## 4. À supprimer ou retirer (après vérification par l'audit)
`frame_decode.py` · `bag_rosbag.py` et `bag_info.py` (si plus utilisés) · `orbbec_export\bag_io.py` + `bag_scan.py` (si fusionnés dans `BagReader`) · dossier `pyorbbecsdk\`, `build\`, `.pyd`, `OrbbecSDK.dll`, `depthengine.dll` copiés dans le venv · Visual Studio Build Tools et pybind11 · `rosbags` du `pip install` · `test_minimal.py` · `Lancer_Studio_Orbbec.bat` à conserver mais à recréer si le lanceur change.
Ne pas supprimer : Orbbec Viewer (capture, Windows uniquement).

## 5. Programme de refonte

| Phase | Contenu | Livrable |
|---|---|---|
| **0. Préparer** | Sauvegarde Git, nouveau projet Claude, instructions, skill mis à jour, décision sur la structure des dossiers | Dépôt étiqueté `v0.7-avant-refonte`, projet prêt |
| **1. Audit du code** | Inventaire fichier par fichier, doublons, usages de `pyorbbecsdk`, lots de lecture (6 à 8 fichiers par conversation) | `INVENTAIRE.md` |
| **2. Socle** | Un seul lecteur `.bag`, suppression de `pyorbbecsdk`, chemins multiplateformes (Blender Mac), tests sur données factices | Patch « socle », `requirements.txt` |
| **3. Interface v2** | `theme.py` clair, coque (en-tête, bandeau d'étapes, onglets, console avec Copier/Effacer, progression), `Collapsible`, carte verdict ; migration onglet par onglet | Un patch par onglet |
| **4. Finir le programme** | Onglet nuages de points (`.txt`/`.npz` → `.obj`/`.glb`/`.fbx`), qualité de l'extraction (images médiocres, IR en renfort à tester), parentage avec modèle externe, export des flux en `.mp4` (déjà fait) | Patchs par fonction |
| **5. Documentation** | Guides réécrits (installation, capture, pipelines), README, version 1.0 | Dossier `guides\` |

Ordre : 0 → 1 → 2 → 3 → 4 → 5. Les onglets de la phase 4 peuvent se traiter en parallèle une fois le socle et l'interface v2 gelés.

## 6. Redémarrage pas à pas
1. **Sauvegarde** : `git add -A`, `git commit -m "avant refonte"`, `git tag v0.7-avant-refonte`.
2. **Skill** : réimporter `outils-python-pipeline.zip` (remplace l'ancien).
3. **Nouveau projet Claude** « Orbbec Studio v1 » : coller `INSTRUCTIONS_PROJET.md` dans les instructions.
4. **Fichiers du projet** (petits, relus à chaque message) : `README.md`, `CONTRAT.md`, `BILAN_ET_PROGRAMME.md`. Rien d'autre : pas de code, pas d'anciens guides.
5. **Inventaires** : lancer les deux commandes ci-dessous dans `D:\GITHUB\eminet_orbbec\PROJETS\scripts`.
6. **Première conversation** : coller `PROMPT_01.md`, joindre `inventaire_fichiers.txt` et `inventaire_dependances.txt`.
7. Une conversation par lot. Terminer chacune par « handoff » pour en garder un résumé.

```powershell
Get-ChildItem -Recurse -Filter *.py | Where-Object { $_.FullName -notmatch '__pycache__|\\\.venv|_patch_backup' } | ForEach-Object { "{0,5}  {1}" -f (Get-Content $_.FullName).Count, $_.FullName.Replace((Get-Location).Path + '\', '') } | Sort-Object { $_.Substring(7) } | Set-Content inventaire_fichiers.txt -Encoding utf8
Select-String -Path (Get-ChildItem -Recurse -Filter *.py | Where-Object { $_.FullName -notmatch '__pycache__|\\\.venv|_patch_backup' }).FullName -Pattern 'pyorbbecsdk|rosbags|BagReader|bag_info|bag_rosbag|bag_io|bag_scan' | ForEach-Object { "{0}:{1}: {2}" -f $_.Path.Replace((Get-Location).Path + '\', ''), $_.LineNumber, $_.Line.Trim() } | Set-Content inventaire_dependances.txt -Encoding utf8
```
Ces deux commandes n'ont pas été testées sous Windows.

## 7. Économie de tokens
Projet Claude : 3 fichiers courts seulement. Une conversation par lot. Joindre uniquement les fichiers du lot. Pas de renvoi de fichiers non modifiés. Demander « handoff » avant de changer de conversation.
