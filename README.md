# Les infos d'hier — Site automatisé

Ce dossier contient tout le nécessaire pour héberger et mettre à jour automatiquement votre revue de presse quotidienne gratuitement sur **GitHub Pages**.

## Contenu du dossier
- `index.html` : Le site web complet (mode clair/sombre, recherche, mode express, suivi d'articles lus).
- `editions.json` : La base de données contenant les éditions quotidiennes (initialisée avec l'édition du 3 décembre 2026).
- `update_news.py` : Le script Python qui collecte les actualités de la veille via l'API Gemini et met à jour `editions.json`.
- `.github/workflows/update.yml` : L'automatisation GitHub Actions qui lance le script tous les matins à 6h30.

## Mise en ligne en 4 étapes (3 minutes)

1. **Créer un dépôt GitHub :**
   - Rendez-vous sur [github.com/new](https://github.com/new) et créez un dépôt public nommé par exemple `les-infos-d-hier`.
   - Glissez-déposez tous les fichiers de cette archive (en veillant à conserver le dossier `.github/workflows/update.yml`).

2. **Ajouter votre clé API Gemini (gratuite) :**
   - Récupérez une clé gratuite sur [Google AI Studio](https://aistudio.google.com/apikey).
   - Dans votre dépôt GitHub, allez dans **Settings** > **Secrets and variables** > **Actions** > **New repository secret**.
   - Nom : `GEMINI_API_KEY` | Valeur : votre clé API.

3. **Activer le site web (GitHub Pages) :**
   - Allez dans **Settings** > **Pages**.
   - Sous *Build and deployment* > *Branch*, sélectionnez `main` (dossier `/ (root)`) puis cliquez sur **Save**.
   - Votre site est en ligne à l'adresse `https://VOTRE-PSEUDO.github.io/les-infos-d-hier/`.

4. **Tester l'automatisation immédiatement :**
   - Allez dans l'onglet **Actions** de votre dépôt, cliquez sur **Mise à jour quotidienne des infos** puis sur **Run workflow**.
