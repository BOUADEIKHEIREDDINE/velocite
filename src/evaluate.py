"""Évalue le modèle sur le jeu de test, écrit metrics.json et applique la porte de qualité."""
import json
import pickle
import sys

import pandas as pd
import yaml
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

from qualite import porte_qualite

seuils = yaml.safe_load(open("params.yaml"))["evaluate"]
model = pickle.load(open("models/model.pkl", "rb"))
test = pd.read_csv("data/processed/test.csv")
X = test.drop(columns=["vide_dans_1h"])
y = test["vide_dans_1h"]

pred = model.predict(X)
proba = model.predict_proba(X)[:, 1]
metrics = {
    "accuracy": round(accuracy_score(y, pred), 4),
    "f1": round(f1_score(y, pred), 4),
    "roc_auc": round(roc_auc_score(y, proba), 4),
}
json.dump(metrics, open("metrics.json", "w"), indent=2)
print(metrics)

problemes = porte_qualite(metrics, seuils)
if problemes:
    print("PORTE DE QUALITÉ : modèle refusé ->", ", ".join(problemes))
    sys.exit(1)
print("Porte de qualité OK")
