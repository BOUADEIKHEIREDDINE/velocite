#!/usr/bin/env bash
# Lance toute la chaîne : préparation -> entraînement -> évaluation
set -euo pipefail

python src/verifier_donnees.py
python src/prepare.py
python src/train.py
python src/evaluate.py
