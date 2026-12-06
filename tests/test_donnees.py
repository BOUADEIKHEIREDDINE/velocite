"""Tests sur les données brutes."""
import hashlib

import pandas as pd
import yaml

CHEMIN = "data/raw/releves.csv"
df = pd.read_csv(CHEMIN)


def test_empreinte_md5():
    attendu = yaml.safe_load(open("params.yaml"))["data"]["md5"]
    assert hashlib.md5(open(CHEMIN, "rb").read()).hexdigest() == attendu


def test_nombre_de_lignes_et_colonnes():
    assert len(df) == 1344
    assert list(df.columns) == ["date_heure", "heure", "jour_semaine", "vacances_scolaires",
                                "jour_ferie", "meteo", "temperature", "velos_dispo",
                                "evenement_arena", "evenement_nom", "vide_dans_1h"]


def test_pas_de_valeur_manquante():
    assert df.drop(columns=["evenement_nom"]).isna().sum().sum() == 0


def test_valeurs_autorisees():
    assert df["heure"].between(0, 23).all()
    assert df["velos_dispo"].between(0, 35).all()
    assert set(df["meteo"]) <= {"soleil", "nuageux", "pluie"}
    assert set(df["evenement_arena"]) <= {"aucun", "concert", "spectacle"}
    assert set(df["vide_dans_1h"]) <= {0, 1}
