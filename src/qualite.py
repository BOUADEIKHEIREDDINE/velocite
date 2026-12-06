"""Porte de qualité : le modèle doit dépasser les seuils de params.yaml."""


def porte_qualite(metrics, seuils):
    """Renvoie la liste des problèmes (liste vide = le modèle passe)."""
    problemes = []
    if metrics["roc_auc"] < seuils["min_roc_auc"]:
        problemes.append(f"roc_auc {metrics['roc_auc']} < {seuils['min_roc_auc']}")
    if metrics["f1"] < seuils["min_f1"]:
        problemes.append(f"f1 {metrics['f1']} < {seuils['min_f1']}")
    return problemes
