"""Tests de la porte de qualité (lancer après ./run.sh)."""
import json
import sys

import yaml

sys.path.append("src")
from qualite import porte_qualite  # noqa: E402

SEUILS = {"min_roc_auc": 0.80, "min_f1": 0.55}


def test_un_bon_modele_passe():
    assert porte_qualite({"roc_auc": 0.90, "f1": 0.70}, SEUILS) == []


def test_un_modele_faible_est_bloque():
    assert porte_qualite({"roc_auc": 0.60, "f1": 0.70}, SEUILS) != []
    assert porte_qualite({"roc_auc": 0.90, "f1": 0.30}, SEUILS) != []


def test_le_modele_actuel_passe_la_porte():
    metrics = json.load(open("metrics.json"))
    seuils = yaml.safe_load(open("params.yaml"))["evaluate"]
    assert porte_qualite(metrics, seuils) == []
