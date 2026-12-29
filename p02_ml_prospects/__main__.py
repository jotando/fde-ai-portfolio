"""Entraîne, compare et classe : uv run python -m p02_ml_prospects"""

from pathlib import Path

import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .donnees import BINAIRES, CATEGORIELLES, NUMERIQUES, VARIABLES, generer

TIRAGES = range(11, 19)  # huit jeux de données : un seul tirage peut tromper
CAPACITE = 0.10  # part des prospects que l'équipe commerciale peut réellement appeler
SORTIE = Path("sorties/p02_prospects_a_appeler.csv")


def separer(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Coupe dans le temps : on apprend sur le passé, on évalue sur la suite."""
    df = df.sort_values("date_contact")
    coupe = int(len(df) * 0.75)
    return df.iloc[:coupe], df.iloc[coupe:]


def modeles() -> dict:
    numerique = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    lineaire = make_column_transformer(
        (numerique, NUMERIQUES), (OneHotEncoder(), CATEGORIELLES), ("passthrough", BINAIRES)
    )
    arbres = make_column_transformer(
        ("passthrough", NUMERIQUES), (OneHotEncoder(sparse_output=False), CATEGORIELLES),
        ("passthrough", BINAIRES),
    )
    return {
        "Régression logistique": make_pipeline(lineaire, LogisticRegression(max_iter=1000)),
        "Gradient boosting": make_pipeline(arbres, HistGradientBoostingClassifier(
            learning_rate=0.05, max_iter=120, max_leaf_nodes=8, min_samples_leaf=40, random_state=0)),
    }


def signatures_parmi_les_appels(score, signe: pd.Series) -> int:
    """Nombre de signatures obtenues en appelant les meilleurs scores, à capacité fixe."""
    n = int(len(signe) * CAPACITE)
    ordre = pd.Series(score, index=signe.index).sort_values(ascending=False, kind="stable")
    return int(signe.loc[ordre.index[:n]].sum())


def comparer(passe: pd.DataFrame, suite: pd.DataFrame) -> tuple[dict, dict]:
    """Retourne {méthode: (AUC, Brier, signatures)} et les modèles entraînés."""
    signe = suite["signe"]
    mesures = {}
    for nom, colonne in [("Tri par chiffre d'affaires", "ca_en_ligne_k"),
                         ("Tri par visites du site", "visites_site_offre")]:
        score = suite[colonne]
        mesures[nom] = (roc_auc_score(signe, score), None, signatures_parmi_les_appels(score, signe))
    entraines = {}
    for nom, modele in modeles().items():
        entraines[nom] = modele.fit(passe[VARIABLES], passe["signe"])
        proba = modele.predict_proba(suite[VARIABLES])[:, 1]
        mesures[nom] = (roc_auc_score(signe, proba), brier_score_loss(signe, proba),
                        signatures_parmi_les_appels(proba, signe))
    return mesures, entraines


def main() -> None:
    tirages = [separer(generer(graine=graine)) for graine in TIRAGES]
    resultats = [comparer(passe, suite) for passe, suite in tirages]
    suite = tirages[0][1]
    entraines = resultats[0][1]
    appels = int(len(suite) * CAPACITE)
    hasard = sum(s["signe"].mean() for _, s in tirages) / len(tirages) * appels

    print(f"{len(suite)} prospects de test, {appels} appels possibles, {len(tirages)} tirages\n")
    print(f"{'Méthode':<30}{'AUC':>7}{'Brier':>8}{'Signatures (moyenne, min-max)':>32}")
    print(f"{'Appels au hasard (espérance)':<30}{0.5:>7.3f}{'-':>8}{hasard:>18.0f}")
    for nom in resultats[0][0]:
        auc, brier, signatures = zip(*(mesures[nom] for mesures, _ in resultats))
        texte_brier = f"{sum(brier) / len(brier):.3f}" if brier[0] is not None else "-"
        print(f"{nom:<30}{sum(auc) / len(auc):>7.3f}{texte_brier:>8}"
              f"{sum(signatures) / len(signatures):>18.0f}  ({min(signatures)}-{max(signatures)})")
    duels = [m["Gradient boosting"][2] - m["Régression logistique"][2] for m, _ in resultats]
    print(f"Écart boosting - régression, par tirage : {duels}")

    modele = entraines["Gradient boosting"]
    importance = permutation_importance(
        modele, suite[VARIABLES], suite["signe"], scoring="roc_auc", n_repeats=5, random_state=0)
    print("\nCe qui pèse dans le gradient boosting (perte d'AUC si la variable est brouillée) :")
    for valeur, nom in sorted(zip(importance.importances_mean, VARIABLES), reverse=True):
        print(f"  {valeur:+.3f}  {nom}")

    SORTIE.parent.mkdir(exist_ok=True)
    liste = suite.drop(columns="signe").assign(
        probabilite=modele.predict_proba(suite[VARIABLES])[:, 1].round(3))
    liste.nlargest(appels, "probabilite").to_csv(SORTIE, sep=";", index=False, encoding="utf-8-sig")
    print(f"\nListe d'appels : {SORTIE}")


if __name__ == "__main__":
    main()
