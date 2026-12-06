# Changelog

Toutes les évolutions notables du projet VéloCité sont notées ici.
Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions selon
[SemVer](https://semver.org/lang/fr/).

## [1.0.0] - 2026-12-06

Première version livrable : le prototype corrigé (étapes 1 à 6 du sujet).

### Métriques (jeu de test, `./run.sh`, identiques à chaque exécution)

| accuracy | F1     | ROC AUC |
|----------|--------|---------|
| 0.7807   | 0.5874 | 0.8588  |

Seuils de la porte de qualité : ROC AUC ≥ 0.80, F1 ≥ 0.55 → modèle accepté.

### Ajouté
- `run.sh` : enchaîne vérification md5 → prepare → train → evaluate → porte de qualité.
- Vérification de l'empreinte md5 des données brutes avant l'entraînement.
- Porte de qualité : `run.sh` s'arrête si ROC AUC ou F1 passent sous les seuils de `params.yaml`.
- Tests pytest : données, porte de qualité, API.
- CI GitHub Actions (`./run.sh` + `pytest` à chaque push et pull request), badge dans le README.
- `Dockerfile` (`python:3.12-slim`, utilisateur non-root) et `compose.yaml` avec healthcheck.
- `/health` renvoie la version (fichier `VERSION`).
- Dependabot pour `requirements.txt` et les GitHub Actions.

### Corrigé
- Métriques différentes à chaque exécution : graines lues dans `params.yaml`.
- Installation non reproductible : versions épinglées (`==`) dans `requirements.txt`.
- API : entrées invalides (`"meteo": "neige"`, `"heure": 25`) → erreur 422 au lieu de 500.
- Empreinte md5 fausse sous Windows : `.gitattributes` fixe les fins de ligne.

[1.0.0]: https://github.com/BOUADEIKHEIREDDINE/velocite/releases/tag/v1.0.0
