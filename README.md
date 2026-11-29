# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

TP maison du cours MLOps (aivancity, PGE3), **en binôme**. **Version de départ** : le prototype
d'un data scientist, qui « marche sur son PC ». À vous d'en faire un service
reproductible, testé, intégré en continu, conteneurisé et livré en **deux versions** (consignes :
`tp-maison-velocite.html`). À rendre le **dimanche 6 décembre 2026 à 23h59**, sur Blackboard : le **projet en ZIP** + le lien du **dépôt GitHub public**.

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle
s'occupe d'une station bien réelle : celle de **Paris-Bercy, devant l'Accor Arena**
(12e). À la sortie d'un concert, des centaines de spectateurs cherchent un vélo
en même temps ; le week-end, Bercy Village et le parc de Bercy attirent du monde.
L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer à
l'avance un camion de vélos.

## Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).

- **Réel** : dates, vacances de la Toussaint (zone C), 1er et 11 Novembre, programmation
  de l'Accor Arena (relevée sur des billetteries en ligne, une date a pu changer),
  météo heure par heure à Bercy (`meteo_bercy.csv`, Open-Meteo, licence CC BY 4.0).
- **Simulé** : le nombre de vélos et la cible. Ce ne sont **pas** des données d'un
  opérateur de vélos. Le script `src/generer_donnees.py` les recrée à l'identique.

| Colonne | Signification |
|---|---|
| `date_heure` | date et heure du relevé (heure de Paris) |
| `heure` | 0 à 23 |
| `jour_semaine` | `lundi` … `dimanche` |
| `vacances_scolaires` | 1 pendant les vacances de la Toussaint |
| `jour_ferie` | 1 le 1er et le 11 novembre |
| `meteo` | `soleil`, `nuageux` ou `pluie` (vraie météo de l'heure) |
| `temperature` | température de l'heure, en °C (Open-Meteo) |
| `velos_dispo` | vélos présents au moment du relevé (0 à 35) |
| `evenement_arena` | `aucun`, `concert` ou `spectacle` (de 18 h à 23 h les soirs d'événement) |
| `evenement_nom` | nom de l'artiste ou du spectacle (vide sinon) |
| `vide_dans_1h` | **cible** : 1 si la station a été vide dans l'heure suivante |

## Structure

```
data/raw/releves.csv       données (cible incluse)
data/raw/meteo_bercy.csv   vraie météo horaire à Bercy
params.yaml                paramètres
src/generer_donnees.py     recrée releves.csv (déjà fait)
src/prepare.py             encodage + découpage -> data/processed/
src/train.py               entraînement -> models/model.pkl
src/evaluate.py            évaluation -> metrics.json
src/predict.py             prédiction sur un CSV
app/main.py                API FastAPI (/health, /predict)
tests/                     tests pytest (test_api.py : squelette à compléter)
```

## Installation (Python 3.12 conseillé)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Sur Mac, `md5sum` n'existe pas : `md5 -r fichier` donne la même empreinte.

## Utilisation (toujours depuis la racine du projet)

```bash
python src/prepare.py
python src/train.py
python src/evaluate.py
python src/predict.py data/raw/releves.csv
pytest                             # test_api.py : 2 tests « skipped » à compléter
uvicorn app.main:app --port 8000   # puis http://127.0.0.1:8000/docs
```

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## Défauts trouvés

Le prototype « marche sur le PC du data scientist », mais nous l'avons lancé plusieurs fois et
interrogé avec les questions du cours. Voici les défauts trouvés, leur cause et la correction
retenue (chaque correction est faite dans l'étape du TP indiquée).

### 1. Les métriques changent à chaque exécution

**Constat.** Trois exécutions de la chaîne `prepare → train → evaluate`, sans rien modifier :

| Exécution | accuracy | f1 | roc_auc |
|---|---|---|---|
| 1 | 0.8364 | 0.6615 | 0.9051 |
| 2 | 0.8030 | 0.6131 | 0.8559 |
| 3 (`prepare` puis `evaluate`, **sans** `train`) | 0.9145 | 0.8160 | 0.9724 |

**Causes (il y en a deux).**

- `src/prepare.py` : `train_test_split` est appelé **sans `random_state`**. Le découpage
  entraînement / test change à chaque exécution, donc le modèle n'est jamais évalué sur le même
  jeu de test.
- `src/train.py` : `RandomForestClassifier` est créé **sans `random_state`**. La forêt tire
  au hasard les lignes de chaque arbre (bootstrap) et les variables candidates à chaque nœud :
  même sur le même découpage, on obtient une forêt différente à chaque fois.

Les graines existent pourtant dans `params.yaml` (`prepare.seed` et `train.seed`), mais **le
code ne les lit jamais**.

**Effet aggravant.** L'exécution 3 montre un piège : en relançant `prepare` sans relancer
`train`, l'ancien modèle est évalué sur un nouveau jeu de test qui contient des lignes qu'il a
vues à l'entraînement (fuite de données). Le score grimpe à 0.97 de ROC AUC alors que le
modèle n'est pas meilleur, et rien ne le signale.

**Correction (étape 3).** Lire les graines dans `params.yaml` et les passer en `random_state`
à `train_test_split` et à `RandomForestClassifier` ; un script `run.sh` enchaîne toujours les
étapes dans le bon ordre. Deux `./run.sh` de suite doivent donner exactement les mêmes métriques.

### 2. L'installation ne sera pas la même dans six mois, ni sur une autre machine

**Constat.** `requirements.txt` liste les paquets **sans version** (`pandas`, `scikit-learn`…) :
`pip install` prend la dernière version disponible le jour de l'installation.

**Cause.** Aucune version n'est épinglée, et rien ne vérifie que les données sont celles
attendues. Dans six mois, une nouvelle version de scikit-learn, numpy ou pandas peut changer les
résultats, voire casser le code (API modifiée, modèle `pickle` illisible). Un `releves.csv`
modifié passerait aussi inaperçu.

**Correction (étape 3).** Versions épinglées avec `==` dans `requirements.txt` ; empreinte md5
de `data/raw/releves.csv` vérifiée par `run.sh` avant l'entraînement.

### 3. L'API plante ou accepte des relevés absurdes

**Constat.**

| Requête envoyée à `/predict` | Ce qui se passe | Ce qui devrait se passer |
|---|---|---|
| `"meteo": "neige"` | **500 Internal Server Error** : `KeyError: 'neige'` dans `preparer()` | **422** : valeur refusée, avec le champ en cause |
| `"heure": 25` | **200 OK** et une prédiction (`{"risque": 0.622, "vide_dans_1h": true}`) | **422** : l'heure doit être entre 0 et 23 |

**Cause.** Le schéma Pydantic `Releve` de `app/main.py` est trop permissif : `meteo`,
`jour_semaine` et `evenement_arena` sont de simples `str`, et `heure`, `velos_dispo`,
`vacances_scolaires`, `jour_ferie` des `int` sans bornes. Une valeur inconnue fait planter
l'encodage : l'API répond 500, comme si le serveur avait un bug, alors que c'est le client qui
s'est trompé. Une valeur hors domaine passe sans erreur, et la forêt « range » l'heure 25 avec
23 : l'API renvoie une prédiction **fausse, en silence**. C'est le cas le plus dangereux, car
personne ne s'en rend compte.

**Correction (étape 6).** Valider les entrées dans `Releve` : `Literal[...]` pour les valeurs
catégorielles, `Field(ge=..., le=...)` pour les bornes (heure de 0 à 23, vélos de 0 à 35,
indicateurs 0 ou 1), et refus des champs inconnus. FastAPI renvoie alors un 422 qui indique le
champ invalide. Des tests pytest vérifient ces cas.

### 4. Rien n'empêche de livrer un modèle moins bon

**Constat.** `evaluate.py` calcule les métriques et les écrit dans `metrics.json`, mais
**personne ne les vérifie**. Un modèle à 0.60 de ROC AUC serait enregistré et servi par l'API
exactement comme un modèle à 0.95.

**Cause.** Pas de seuil de qualité, pas de test sur le modèle (les tests de l'API sont des
squelettes « skipped »), pas d'intégration continue pour lancer les tests, et des étapes lancées
à la main, dans n'importe quel ordre (voir l'exécution 3 du défaut n° 1). L'absence de graine
aggrave le problème : quand les métriques varient de 0.86 à 0.97 d'une exécution à l'autre, on
ne peut pas distinguer un vrai recul du hasard.

**Correction (étapes 4 et 5).** Seuils minimums de ROC AUC et de F1 dans `params.yaml`
(justifiés à partir des métriques reproductibles) ; `run.sh` s'arrête en erreur si le modèle
est en dessous ; tests pytest sur les données, la porte de qualité et l'API ; un workflow
GitHub Actions lance `./run.sh` et `pytest` à chaque push et à chaque pull request.

### 5. `/health` ne dit pas quelle version répond

**Constat.** `/health` renvoie seulement `{"status": "ok"}`.

**Cause.** Le projet n'a aucune notion de version : impossible de savoir quelle version du
service est en production, ni de prouver un retour en arrière.

**Correction (étapes 6 et 7).** Un fichier `VERSION` lu par l'API et renvoyé par `/health` ;
`CHANGELOG.md` et étiquettes Git `v1.0.0` / `v1.1.0`.
