# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

[![CI](https://github.com/BOUADEIKHEIREDDINE/velocite/actions/workflows/ci.yml/badge.svg)](https://github.com/BOUADEIKHEIREDDINE/velocite/actions/workflows/ci.yml)

TP maison du cours MLOps (aivancity, PGE3), **en binôme : Kheireddine BOUADI et Mohamed BEN AMOR**.

Un data scientist nous a confié son prototype, qui « marche sur son PC ». Nous en avons fait un
vrai service : versionné dans Git, reproductible (graines, versions épinglées, md5), testé avec
une porte de qualité, vérifié par une CI, conteneurisé (Docker + compose) et livré en deux
versions étiquetées, `v1.0.0` et `v1.1.0`.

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
src/verifier_donnees.py    vérifie l'empreinte md5 des données brutes
src/qualite.py             porte de qualité (seuils de params.yaml)
run.sh                     enchaîne md5 -> prepare -> train -> evaluate -> porte de qualité
app/main.py                API FastAPI (/health avec la version, /predict avec entrées validées)
tests/                     tests pytest : données, porte de qualité, API
Dockerfile, compose.yaml   image python:3.12-slim (non-root) et service avec healthcheck
VERSION, CHANGELOG.md      version livrée et historique des versions (métriques avant / après)
.github/                   CI (lint + tests), publication GHCR, Dependabot
ruff.toml, .pre-commit-config.yaml, requirements-dev.txt   lint (bonus)
```

## Tout relancer depuis un poste neuf (Python 3.12)

```bash
git clone https://github.com/BOUADEIKHEIREDDINE/velocite.git
cd velocite
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
./run.sh                           # md5 -> prepare -> train -> evaluate -> porte de qualité
pytest                             # tests données, porte de qualité et API
```

`./run.sh` affiche les métriques et s'arrête (code 1) si le modèle passe sous les seuils.
Sous Windows, lancez-le depuis Git Bash ou WSL. Sur Mac, `md5sum` n'existe pas : `md5 -r fichier` donne la même empreinte (le contrôle de
`run.sh` est fait en Python, il marche partout).

### Ou avec Docker

Pas besoin d'installer Python : l'image utilise `python:3.12-slim` et les versions épinglées, et
relance la chaîne pendant le build (vérification md5, entraînement, seuils).

```bash
VERSION=$(cat VERSION) docker compose up -d --build   # image velocite:<VERSION>
docker compose ps                                     # attendre « healthy »
```

`compose.yaml` ajoute un **healthcheck** : toutes les 10 s, Docker appelle `/health` dans le
conteneur (avec Python, car `python:3.12-slim` n'a pas `curl`). Après 3 échecs, le service passe
`unhealthy`.

```console
$ docker compose ps
NAME             IMAGE            COMMAND                  SERVICE   CREATED          STATUS                    PORTS
velocite-api-1   velocite:1.0.0   "uvicorn app.main:ap…"   api       25 seconds ago   Up 25 seconds (healthy)   0.0.0.0:8000->8000/tcp

$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.0.0"}

$ # sortie de concert, mardi 22h, pluie, 3 vélos restants
$ curl -s -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.74,"vide_dans_1h":true}

$ # même relevé avec "meteo": "neige" -> refusé
$ curl -s -w "\nHTTP %{http_code}\n" -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'","input":"neige","ctx":{"expected":"'soleil', 'nuageux' or 'pluie'"}}]}
HTTP 422
```

Arrêter : `docker compose down`.

## Utilisation (toujours depuis la racine du projet, après `./run.sh`)

```bash
python src/predict.py data/raw/releves.csv   # prédictions sur un CSV
uvicorn app.main:app --port 8000             # API sans Docker, puis http://127.0.0.1:8000/docs
```

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## Défauts trouvés

On a lancé le prototype plusieurs fois et testé l'API avec des valeurs bizarres. Voilà ce
qu'on a trouvé.

### 1. Les métriques changent à chaque fois

On a lancé `prepare → train → evaluate` deux fois de suite sans rien toucher :

| Exécution | accuracy | f1 | roc_auc |
|---|---|---|---|
| 1 | 0.8364 | 0.6615 | 0.9051 |
| 2 | 0.8030 | 0.6131 | 0.8559 |

Pas les mêmes résultats. Il y a deux raisons :

- dans `src/prepare.py`, `train_test_split` n'a pas de `random_state`, donc le découpage
  train / test change à chaque fois ;
- dans `src/train.py`, le `RandomForestClassifier` n'a pas de `random_state` non plus, donc
  même avec le même découpage la forêt est différente (les arbres sont tirés au hasard).

Le pire c'est que les graines sont déjà dans `params.yaml` (`seed: 42`), mais le code ne les
lit jamais.

**Solution :** lire les graines dans `params.yaml` et les passer en `random_state` aux deux
endroits, et un `run.sh` qui lance tout dans le bon ordre. Deux `./run.sh` de suite doivent
donner les mêmes métriques.

### 2. Dans six mois ou sur un autre PC, ça ne s'installera pas pareil

Dans `requirements.txt` il n'y a aucune version (`pandas`, `scikit-learn`…). Donc `pip install`
prend la dernière version du jour. Dans six mois scikit-learn ou pandas auront changé, les
résultats peuvent être différents ou le code peut carrément casser. Et rien ne vérifie non plus
que `releves.csv` n'a pas été modifié.

**Solution :**
- épingler toutes les versions avec `==` dans `requirements.txt` (on les récupère avec
  `pip freeze`) ;
- vérifier l'empreinte md5 de `data/raw/releves.csv` avant d'entraîner ;
- en plus, Docker avec `python:3.12-slim` : tout le monde a le même Python et le même système.
  Mais Docker seul ne suffit pas : sans versions épinglées, le `pip install` dans le Dockerfile
  prendrait quand même les dernières versions au moment du build.

### 3. L'API plante ou répond n'importe quoi

| Ce qu'on envoie à `/predict` | Ce qui se passe | Ce qui devrait se passer |
|---|---|---|
| `"meteo": "neige"` | **500** (`KeyError: 'neige'` dans `preparer()`) | **422** |
| `"heure": 25` | **200** avec une prédiction (`{"risque": 0.622, "vide_dans_1h": true}`) | **422** |

Le schéma `Releve` dans `app/main.py` accepte n'importe quel texte pour `meteo`, `jour_semaine`
et `evenement_arena`, et n'importe quel entier pour `heure`, `velos_dispo`, etc.

Pour `neige`, l'API plante et renvoie 500 alors que c'est le client qui a envoyé une mauvaise
valeur, pas le serveur qui a un bug. Pour `heure: 25` c'est encore pire : l'API répond
normalement avec une prédiction qui n'a aucun sens, et personne ne le voit.

**Solution :** valider les entrées dans `Releve` avec `Literal[...]` pour les valeurs texte et
`Field(ge=..., le=...)` pour les bornes (heure 0-23, vélos 0-35, 0 ou 1 pour vacances et férié),
et refuser les champs en trop. FastAPI renvoie alors un 422 qui dit quel champ est faux. On
ajoute des tests pytest pour ces cas.

### 4. Rien n'empêche de livrer un modèle moins bon

`evaluate.py` écrit les métriques dans `metrics.json` et c'est tout. Personne ne les regarde.
Un modèle à 0.60 de ROC AUC serait livré pareil qu'un modèle à 0.95. Il n'y a pas de seuil, pas
de test sur le modèle (les tests de l'API sont vides), pas de CI, et on lance les étapes à la
main. Et sans graine, quand les métriques bougent de 0.86 à 0.91 toutes seules, on ne peut même
pas savoir si un modèle est vraiment moins bon ou si c'est le hasard.

**Solution :** des seuils minimum de ROC AUC et de F1 dans `params.yaml`, `run.sh` qui s'arrête
si le modèle est en dessous, des tests pytest (données, seuil, API), et une CI GitHub Actions
qui lance `./run.sh` et `pytest` à chaque push et pull request.

### 5. `/health` ne donne pas la version

`/health` renvoie juste `{"status": "ok"}`. On ne sait pas quelle version tourne, donc
impossible de vérifier un passage de la v1.1.0 à la v1.0.0 par exemple.

**Solution :** un fichier `VERSION` lu par l'API et renvoyé dans `/health`, plus un
`CHANGELOG.md` et des tags Git `v1.0.0` / `v1.1.0`.

### 6. Sous Windows, l'empreinte md5 des données est fausse

Sous Windows, Git convertit par défaut les fins de ligne en CRLF au moment du clone
(`core.autocrlf=true`). `releves.csv` change donc d'octets, et son md5 devient
`c655588fcf8c9c27a3b72892c76ab9fc` au lieu de `085c66ad831a5ad760de91d04b73a920` :
`run.sh` s'arrête alors que les données sont bonnes. Même problème pour `run.sh`
(`set: pipefail\r`).

**Solution :** un fichier `.gitattributes` qui interdit la conversion pour les `.csv`
(`-text`) et force des fins de ligne LF pour les `.sh`. Le md5 est alors le même sur
Windows, Mac, Linux et dans la CI.

## Seuils de qualité

Dans `params.yaml` : **ROC AUC ≥ 0.80** et **F1 ≥ 0.55**. La v1.1.0 obtient
0.8526 et 0.6154 (la v1.0.0 : 0.8588 et 0.5874).

- **ROC AUC 0.80** : un modèle au hasard fait 0.5. À 0.80, le modèle classe bien les
  heures à risque devant les heures calmes dans 4 cas sur 5.
- **F1 0.55** : la classe « vide » est minoritaire, donc l'accuracy ne suffit pas. Le F1
  vérifie qu'on détecte vraiment les heures où la station se vide, sans trop de fausses
  alertes (un camion envoyé pour rien coûte cher).
- Les seuils sont un peu sous les résultats actuels : un réglage qui dégrade le modèle
  est bloqué, mais sans échec au moindre petit écart.

Preuve que `run.sh` s'arrête (seuil ROC AUC monté exprès à 0.95) :

```console
$ ./run.sh; echo "code de sortie : $?"
{'accuracy': 0.7807, 'f1': 0.5874, 'roc_auc': 0.8588}
PORTE DE QUALITÉ : modèle refusé -> roc_auc 0.8588 < 0.95
code de sortie : 1
```

## Versions : v1.0.0 et v1.1.0

Les deux versions sont des étiquettes Git (`v1.0.0`, `v1.1.0`) et des images Docker
(`velocite:1.0.0`, `velocite:1.1.0`). Le détail est dans le [`CHANGELOG.md`](CHANGELOG.md).

| Version | max_depth | accuracy | F1     | ROC AUC |
|---------|-----------|----------|--------|---------|
| 1.0.0   | 8         | 0.7807   | 0.5874 | 0.8588  |
| 1.1.0   | 12        | 0.8141   | 0.6154 | 0.8526  |

**Les métriques ne changent plus** : deux `./run.sh` de suite (v1.1.0), même résultat, et
`git status` reste propre.

```console
$ ./run.sh && cat metrics.json
Données OK : data/raw/releves.csv (md5 085c66ad831a5ad760de91d04b73a920)
train : (1075, 9) test : (269, 9)
Modèle enregistré dans models/model.pkl
{'accuracy': 0.8141, 'f1': 0.6154, 'roc_auc': 0.8526}
Porte de qualité OK
{
  "accuracy": 0.8141,
  "f1": 0.6154,
  "roc_auc": 0.8526
}

$ ./run.sh && cat metrics.json
Données OK : data/raw/releves.csv (md5 085c66ad831a5ad760de91d04b73a920)
train : (1075, 9) test : (269, 9)
Modèle enregistré dans models/model.pkl
{'accuracy': 0.8141, 'f1': 0.6154, 'roc_auc': 0.8526}
Porte de qualité OK
{
  "accuracy": 0.8141,
  "f1": 0.6154,
  "roc_auc": 0.8526
}
```

**La v1.1.0 est-elle meilleure ?** Oui pour notre usage : le F1 gagne 0.028 (on repère plus
d'heures où la station se vide) pour un ROC AUC qui ne perd que 0.006 et reste au-dessus du seuil.
**La garderiez-vous en service ?** Oui : la porte de qualité l'accepte, et si elle déçoit,
on revient à `velocite:1.0.0` en une commande, comme ci-dessous.

**Passer d'une version à l'autre** (construire avec `git checkout v1.0.0 && docker build -t velocite:1.0.0 .`,
idem pour `v1.1.0`) :

```console
$ docker run -d --rm --name velocite -p 8000:8000 velocite:1.1.0
a474904ebeee
$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.1.0"}
$ docker stop velocite
velocite
$ docker run -d --rm --name velocite -p 8000:8000 velocite:1.0.0
4403b5bf163c
$ curl -s http://127.0.0.1:8000/health
{"status":"ok","version":"1.0.0"}
```

## Bonus

- **Dependabot** (`.github/dependabot.yml`) : chaque semaine, GitHub vérifie `requirements.txt` et
  les actions du workflow, et ouvre une pull request si une version plus récente existe. La CI la
  teste avant qu'on la fusionne, donc les versions restent épinglées sans prendre de retard.
  Dès son activation, Dependabot a ouvert 5 PR (#9 à #13) ; on ne les fusionne pas avant le rendu
  pour garder les versions, et donc les métriques, de la v1.1.0.
- **Image non-root** (`USER velocite` dans le `Dockerfile`) : si l'API est compromise, l'attaquant
  n'a pas les droits root dans le conteneur. Preuve :

```console
$ docker compose exec api whoami
velocite
```

- **ruff + pre-commit** (`ruff.toml`, `.pre-commit-config.yaml`) : ruff repère les erreurs
  probables (import inutilisé, variable non définie) et les fautes de style avant chaque
  `git commit`, et la CI a un job « Lint » qui refait `ruff check .` sur une machine neuve.
  Installation, une fois par poste :

```bash
pip install -r requirements-dev.txt
pre-commit install          # ruff se lance ensuite à chaque git commit
pre-commit run --all-files  # ruff check....Passed
```

- **Publication sur GHCR** (`.github/workflows/publish.yml`) : à chaque étiquette `v*`, GitHub
  construit l'image et la publie sur GitHub Container Registry, avec le jeton automatique
  `GITHUB_TOKEN` (aucun autre secret). L'image apparaît dans l'onglet « Packages » du dépôt :

```bash
docker pull ghcr.io/bouadeikheireddine/velocite:1.1.0
```
