"""Vérifie que data/raw/releves.csv n'a pas changé, grâce à l'empreinte md5 de params.yaml.

En Python (hashlib) plutôt qu'avec md5sum : marche pareil sur Linux, Mac, Windows et dans la CI.
Usage : python src/verifier_donnees.py (depuis la racine du projet)
"""
import hashlib
import sys

import yaml

CHEMIN = "data/raw/releves.csv"

attendu = yaml.safe_load(open("params.yaml"))["data"]["md5"]

with open(CHEMIN, "rb") as f:
    obtenu = hashlib.md5(f.read()).hexdigest()

if obtenu != attendu:
    print(f"ERREUR : {CHEMIN} a changé (md5 attendu {attendu}, obtenu {obtenu})")
    sys.exit(1)

print(f"Données OK : {CHEMIN} (md5 {obtenu})")
