Projet : Orbbec Studio v1 — interface Tkinter (Python 3.12, Windows ; traitement aussi sur Mac) qui transforme des captures .bag de la caméra Orbbec Femto Bolt en mouvement 3D : squelette (MediaPipe, YOLO), nettoyage, export BVH / Blender / FBX / GLB, nuages de points. La capture se fait avec Orbbec Viewer, jamais dans l'interface.

Règles
- Français. Réponses courtes. Un lot à la fois, plan validé avant de coder.
- Utiliser le skill outils-python-pipeline (méthode, style flat clair, patch ZIP, commandes PowerShell prêtes à copier).
- Aucune dépendance à pyorbbecsdk. Les .bag sont lus par orbbec_core (un seul lecteur).
- Ne jamais modifier du code non vu : demander les fichiers appelés. Ne toucher qu'aux fichiers du lot.
- Tester avant de livrer ; dire ce qui n'est pas testé (Windows, Mac, vrais .bag).
- Un clic = une étape ; aucun enchaînement automatique des traitements.
- Fichiers de 300 lignes environ (plafond 400), découpés par responsabilité.
- Signaler les risques : suppression de données, versions, chemins.
- Documents de référence du projet : README.md, CONTRAT.md, BILAN_ET_PROGRAMME.md. Les anciens guides et prompts.txt sont obsolètes.
- venv : D:\GITHUB\eminet_orbbec\.venv312
- Commandes PowerShell : pause (Espace) avant chaque étape, Échap pour arrêter.
