Phase 1 — audit du code (lecture seule, aucun changement de code).

Contexte : Orbbec Studio v0.7 est fonctionnel mais hétérogène. Je repars sur un nouveau projet sans pyorbbecsdk, avec une interface claire (flat Google) et un seul lecteur de .bag. Lis README.md et BILAN_ET_PROGRAMME.md (joints).

Je joins :
- inventaire_fichiers.txt : tous les .py avec leur nombre de lignes ;
- inventaire_dependances.txt : les lignes qui citent pyorbbecsdk, rosbags, BagReader ou les modules bag_* .

Fais :
1. Classe chaque fichier : garder / refactorer / fusionner / supprimer / à vérifier. Une ligne par fichier, en tableau, d'après son nom et ses dépendances ; ne devine pas le contenu des fichiers non vus.
2. Liste les doublons de lecture des .bag (bag_reader, bag_io, bag_scan, bag_rosbag, bag_info...) et propose lequel garder.
3. Liste les usages restants de pyorbbecsdk (fichiers à supprimer ou à modifier) et de rosbags.
4. Découpe l'audit de code en lots de 6 à 8 fichiers, dans l'ordre : orbbec_core, orbbec_export, orbbec_player, scripts de traitement, orbbec_studio. Pour chaque lot, dis quels fichiers je dois te joindre.
5. Pose au maximum 3 questions de cadrage (par exemple : garder les noms de dossiers captures\ et exports\ ou adopter app\core, app\ui, results\).

Réponse concise. Ne propose aucun code dans cette conversation.
