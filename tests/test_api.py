"""Tests de l'API (lancer après ./run.sh : l'API charge models/model.pkl)."""
import sys

import pytest

sys.path.insert(0, ".")

RELEVE = {"heure": 22, "jour_semaine": "mardi", "vacances_scolaires": 0, "jour_ferie": 0,
          "meteo": "pluie", "temperature": 9.5, "velos_dispo": 3,
          "evenement_arena": "concert"}


@pytest.fixture(scope="module")
def api():
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)


def test_health(api):
    reponse = api.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["status"] == "ok"
    assert reponse.json()["version"] == open("VERSION").read().strip()


def test_predict(api):
    reponse = api.post("/predict", json=RELEVE)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert 0 <= corps["risque"] <= 1
    assert isinstance(corps["vide_dans_1h"], bool)


def test_refuse_une_meteo_inconnue(api):
    assert api.post("/predict", json=RELEVE | {"meteo": "neige"}).status_code == 422


@pytest.mark.parametrize("champ, valeur", [
    ("heure", 25), ("heure", -1), ("velos_dispo", -3), ("velos_dispo", 36),
    ("jour_semaine", "funday"), ("evenement_arena", "match"), ("vacances_scolaires", 2),
])
def test_refuse_une_valeur_invalide(api, champ, valeur):
    assert api.post("/predict", json=RELEVE | {champ: valeur}).status_code == 422


def test_refuse_un_champ_inconnu(api):
    assert api.post("/predict", json=RELEVE | {"pluie_mm": 3}).status_code == 422


def test_refuse_un_champ_manquant(api):
    incomplet = {k: v for k, v in RELEVE.items() if k != "heure"}
    assert api.post("/predict", json=incomplet).status_code == 422
